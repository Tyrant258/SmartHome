"""文件识别与多任务训练。仅在使用识别或训练功能时才需要第三方库。"""

import csv
import json
from functools import lru_cache
from pathlib import Path

import cv2
import librosa
import mediapipe as mp
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

torch.set_num_threads(2)
ROOT = Path(__file__).resolve().parent
M = ROOT / ("trained" if (ROOT / "trained/bundle.json").is_file() else "model")


def sound(path):
    x, _ = librosa.load(path, sr=16000, mono=True)
    if len(x) < 1600 or np.max(abs(x)) < 1e-5:
        raise ValueError("无有效语音")
    x = librosa.effects.trim(x, top_db=26, frame_length=512, hop_length=160)[0][:48000]
    m = librosa.feature.melspectrogram(
        y=x, sr=16000, n_fft=512, hop_length=160, n_mels=40, fmin=60, fmax=7800
    )
    m = np.maximum(m - 0.7 * np.quantile(m, 0.1, axis=1, keepdims=True), 1e-9)
    m = librosa.power_to_db(m, ref=np.max, top_db=70)
    m = (m - m.mean()) / (m.std() + 1e-5)
    n = m.shape[1]
    return np.array(
        [np.interp(np.linspace(0, n - 1, 96), np.arange(n), v) for v in m], np.float32
    )


@lru_cache(None)
def detector(hand):
    if hand:
        return mp.solutions.hands.Hands(static_image_mode=True, max_num_hands=1)
    return mp.solutions.pose.Pose(static_image_mode=True)


def points(path, hand):
    img = (
        cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if isinstance(path, (str, Path))
        else path
    )
    if img is None:
        raise ValueError("无法读取 " + str(path))
    r = detector(hand).process(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    if hand:
        if not r.multi_hand_landmarks:
            raise ValueError("未检测到手")
        pts = r.multi_hand_landmarks[0].landmark
        x = np.array([[p.x * img.shape[1], p.y * img.shape[0]] for p in pts])
        x = x - x[0]
    else:
        if not r.pose_landmarks:
            raise ValueError("未检测到人体")
        ids = [0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
        pts = [r.pose_landmarks.landmark[i] for i in ids]
        if min(pts[i].visibility for i in [5, 6, 11, 12, 13, 14]) < 0.5:
            raise ValueError("肩髋膝需可见")
        x = np.array([[p.x, p.y] for p in pts])
        x -= x[11:13].mean(0)
        x[[p.visibility <= 0.5 for p in pts]] = 0
    return (x / (abs(x).max() + 1e-8)).T.astype("float32")


class Audio(nn.Module):
    def __init__(self):
        super().__init__()
        layers = []
        c = 1
        for k in (12, 24, 32):
            layers.extend(
                [
                    nn.Conv2d(c, k, 3, padding=1),
                    nn.BatchNorm2d(k),
                    nn.ReLU(),
                    nn.MaxPool2d(2),
                ]
            )
            c = k
        self.cnn = nn.Sequential(*layers)
        self.lstm = nn.LSTM(160, 24, batch_first=True, bidirectional=True)
        self.head = nn.Linear(48, 7)

    def forward(self, x):
        x = self.cnn(x[:, None]).flatten(1, 2).transpose(1, 2)
        return self.lstm(x)[0].mean(1)


class Points(nn.Module):
    def __init__(self, n, k):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Conv1d(2, 24, 3, padding=1),
            nn.ReLU(),
            nn.Conv1d(24, 24, 3, padding=1),
            nn.ReLU(),
            nn.Flatten(),
            nn.Linear(24 * n, 24),
            nn.ReLU(),
        )
        self.head = nn.Linear(24, k)

    def forward(self, x):
        return self.encoder(x)


def build():
    return [Audio(), Points(21, 4), Points(17, 3)], nn.Sequential(
        nn.Linear(99, 32), nn.ReLU(), nn.Linear(32, 6)
    )


def forward(nets, fusion, x, env):
    z = [net(v) for net, v in zip(nets, x)]
    outputs = [net.head(t) for net, t in zip(nets, z)]
    features = torch.cat([F.normalize(t, dim=1) for t in z] + [env], dim=1)
    return outputs, fusion(features)


keys = ["audio", "hand", "pose"]


@lru_cache(None)
def load():
    nets, fusion = build()
    b = json.loads((M / "bundle.json").read_text(encoding="utf8"))
    for k, n in zip(keys, nets):
        n.load_state_dict(
            torch.load(M / (k + ".pt"), map_location="cpu", weights_only=True)
        )
        n.eval()
    for layer, (w, bias) in zip([fusion[0], fusion[2]], b["layers"]):
        layer.load_state_dict({"weight": torch.tensor(w), "bias": torch.tensor(bias)})
    return nets, fusion.eval(), b["env"]


@torch.inference_mode()
def predict(
    env, wav=ROOT / "command.wav", hand=ROOT / "hand.jpg", body=ROOT / "body.jpg"
):
    nets, fusion, e = load()
    x = [
        torch.from_numpy(v)[None]
        for v in [sound(wav), points(hand, True), points(body, False)]
    ]
    s = (
        torch.tensor([env], dtype=torch.float32) - torch.tensor(e["mean"])
    ) / torch.tensor(e["sd"])
    out, logits = forward(nets, fusion, x, s.clamp(-3, 3) * 0.05)
    key = tuple(int(y.argmax(1).item()) for y in out)
    prob, i = logits.softmax(1).max(1)
    return key, (i.item(), prob.item())


def train(file=ROOT / "train.csv", epochs=25):
    """文件路径相对 CSV 所在目录，未知类别填 -1。"""
    file = Path(file)
    root = file.resolve().parent
    torch.manual_seed(42)
    with open(file, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("请先按示例填写 train.csv，并准备对应的录音与图像。")
    data = [
        [
            sound(root / r["wav"]),
            points(root / r["hand"], True),
            points(root / r["body"], False),
        ]
        for r in rows
    ]
    x = [torch.tensor(np.stack(v)) for v in zip(*data)]
    env = torch.tensor([[float(r[k]) for k in ("t", "rh", "lux")] for r in rows])
    y = torch.tensor([[int(r[k]) for k in ("a", "h", "p", "scene")] for r in rows])
    mu = env.mean(0)
    sd = env.std(0, unbiased=False).clamp_min(1e-6)
    env = ((env - mu) / sd).clamp(-3, 3) * 0.05
    nets, fusion = build()
    opt = torch.optim.AdamW(nn.ModuleList(nets + [fusion]).parameters(), lr=0.003)
    for epoch in range(epochs):
        for ids in torch.randperm(len(rows)).split(32):
            out, z = forward(nets, fusion, [v[ids] for v in x], env[ids])
            loss = 0
            for j, v in enumerate(out + [z]):
                label = y[ids, j]
                valid = label >= 0
                if valid.any():
                    loss = loss + F.cross_entropy(v[valid], label[valid])
            if isinstance(loss, int):
                continue
            opt.zero_grad()
            loss.backward()
            opt.step()
        print("轮次", epoch + 1)
    dest = ROOT / "trained"
    dest.mkdir(exist_ok=True)
    for k, n in zip(keys, nets):
        torch.save(n.state_dict(), dest / (k + ".pt"))
    b = {
        "env": {"mean": mu.tolist(), "sd": sd.tolist()},
        "layers": [
            [l.weight.tolist(), l.bias.tolist()] for l in (fusion[0], fusion[2])
        ],
    }
    (dest / "bundle.json").write_text(json.dumps(b), encoding="utf8")


def train_environment(x_train, y_train, x_test, y_test):
    """用温度、湿度和照度训练房间占用分类器。"""
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeClassifier

    classifier = make_pipeline(
        StandardScaler(),
        DecisionTreeClassifier(max_depth=4, min_samples_leaf=30, random_state=42),
    )
    classifier.fit(x_train, y_train)
    print("环境识别准确率", classifier.score(x_test, y_test))
    return classifier


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser(description="训练或识别本地文件")
    cli.add_argument("--train", action="store_true")
    cli.add_argument("--epochs", type=int, default=25)
    args = cli.parse_args()
    if args.train:
        if args.epochs < 1:
            cli.error("训练轮数须大于零")
        train(epochs=args.epochs)
        print("训练完成。重启 main.py 后，文件识别将使用 trained 目录内的模型。")
    else:
        print(predict([26, 52, 180]))
