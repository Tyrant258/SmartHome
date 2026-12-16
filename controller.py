"""使用 Python 标准库运行的本地家居控制台。"""

import json
import math
import threading
import time
from pathlib import Path

from mqtt_loop import Loop

ROOT = Path(__file__).resolve().parent
B = json.loads((ROOT / "model/bundle.json").read_text())
NAMES = ["休息", "观影", "睡眠", "阅读", "会客", "用餐"]
DEFAULT = [
    [22, 40, 0, 26],
    [0, 0, 45, 25],
    [0, 0, 0, 23],
    [75, 80, 0, 25],
    [85, 100, 20, 25],
    [65, 60, 12, 25],
]
FIELDS = ["light", "curtain", "volume", "ac"]


def integer(x, lo, hi):
    if type(x) != int or not lo <= x <= hi:
        raise ValueError(f"参数必须为 {lo} 至 {hi} 的整数")
    return x


def sensors(s):
    if (
        not isinstance(s, list)
        or len(s) != 3
        or any(
            type(x) not in [float, int] or not lo <= x <= hi
            for x, lo, hi in zip(s, [-30, 0, 0], [65, 100, 200000])
        )
    ):
        raise ValueError("请检查温度、湿度与照度范围")
    return s


def normalize(s):
    """以训练集均值、标准差缩放环境特征，并遍历导出的决策树。"""
    e = B["env"]
    z = [
        min(3, max(-3, (v - m) / sd))
        for v, m, sd in zip(sensors(s), e["mean"], e["sd"])
    ]
    i = 0
    while e["left"][i] != -1:
        i = e["left" if z[e["feature"][i]] <= e["threshold"][i] else "right"][i]
    return [v * 0.05 for v in z], e["occupied"][i]


def infer(codes, s):
    """标准库推理。将 48 + 24 + 24 + 3 维输入送入两层全连接网络。"""
    env, occ = normalize(s)
    if len(codes) != 3 or any(
        len(x) != n or any(type(t) not in (int, float) or not -1 <= t <= 1 for t in x)
        for x, n in zip(codes, [48, 24, 24])
    ):
        raise ValueError("输入特征无效")
    x = [value for code in codes for value in code] + env
    for k, (w, b) in enumerate(B["layers"]):
        x = [bias + sum(a * v for a, v in zip(row, x)) for row, bias in zip(w, b)]
        if k == 0:
            x = [max(0, t) for t in x]
    p = [math.exp(t - max(x)) for t in x]
    return [v / sum(p) for v in p], occ


class Home:
    """六种场景共用一个控制器。自定义组合优先，设备回执通过后更新状态。"""

    def __init__(self, path=ROOT / "my_rules.json"):
        self.path = path
        self.lock = threading.RLock()
        self.rules = (
            json.loads(path.read_text(encoding="utf8"))
            if path.exists()
            else [
                {"name": n, "params": p, "auto": True} for n, p in zip(NAMES, DEFAULT)
            ]
        )
        self.bus = Loop()
        self.env = [26, 52, 180]
        self.updated = 0
        self.log = []
        self.devices = {}
        self.result = None

    def status(self):
        with self.lock:
            return {
                "rules": self.rules,
                "env": self.env,
                "fresh": time.monotonic() - self.updated < 30
                if self.updated
                else False,
                "result": self.result,
                "devices": self.devices,
                "log": self.log,
                "pair": B["pair"],
                "words": B["words"],
            }

    def update(self, d):
        index = integer(d["index"], 0, len(self.rules))
        name = d["name"].strip()
        if not 1 <= len(name) <= 12 or any(
            i != index and name == r["name"] for i, r in enumerate(self.rules)
        ):
            raise ValueError("请使用不重复的 1 至 12 字场景名")
        if len(d["params"]) != 4:
            raise ValueError("设备参数缺失")
        params = [
            integer(x, 16 if i == 3 else 0, 30 if i == 3 else 100)
            for i, x in enumerate(d["params"])
        ]
        r = {"name": name, "params": params, "auto": bool(d["auto"])}
        if index >= 6:
            r["trigger"] = [integer(v, 0, m) for v, m in zip(d["trigger"], [5, 3, 2])]
            if len(r["trigger"]) != 3 or any(
                j != index and other.get("trigger") == r["trigger"]
                for j, other in enumerate(self.rules)
            ):
                raise ValueError("自定义触发组合缺失或重复")
        newer = self.rules[:]
        newer[index : index + 1] = [r]
        self.save(newer)

    def save(self, rules):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(rules, ensure_ascii=False, indent=2), encoding="utf8")
        tmp.replace(self.path)
        self.rules = rules

    def handle(self, route, d):
        with self.lock:
            if route == "/sensor":
                self.env = sensors(d["env"])
                self.updated = time.monotonic()
            elif route == "/save":
                self.update(d)
            elif route == "/delete":
                i = integer(d["index"], 6, len(self.rules) - 1)
                self.save(self.rules[:i] + self.rules[i + 1 :])
            elif route == "/run":
                self.run(d)
            else:
                raise ValueError("未知请求")
            return self.status()

    def run(self, d):
        start = time.perf_counter()
        if d.get("useSensor"):
            if not self.status()["fresh"]:
                raise ValueError("传感器超过 30 秒未更新，请重新采集")
        elif "env" in d:
            self.env = sensors(d["env"])
            self.updated = 0
        idx = d["signals"]
        if len(idx) != 3:
            raise ValueError("需要三种行为信号")
        standard = [
            B["prototypes"][k][integer(v, 0, m)]
            for k, v, m in zip(["audio", "hand", "pose"], idx, [6, 3, 2])
        ]
        codes = d.get("codes", standard)
        probs, occ = infer(codes, self.env)
        best = probs.index(max(probs))
        score = max(probs)
        if "prediction" in d:
            best, score = d["prediction"]
            integer(best, 0, 5)
            if not 0 <= score <= 1:
                raise ValueError("模型分数异常")
        custom = next(
            (i for i, r in enumerate(self.rules) if r.get("trigger") == idx), None
        )
        reject = idx[0] == 6 or (custom is None and score < 0.70)
        i = custom if custom is not None else best
        r = self.rules[i]
        env = self.env
        if reject:
            note = "非指令语音，保持原状" if idx[0] == 6 else "置信度不足，保持原状"
        else:
            light, curtain, vol, ac = r["params"]
            adjust = []
            if r["auto"]:
                if env[2] < 100 and light > 0:
                    light = min(100, light + 10)
                    adjust.append("低照度补光")
                if env[2] > 600 and light > 0:
                    light = max(1, light - 15)
                    adjust.append("日光充足，调暗")
                if env[0] >= 29:
                    ac = max(16, ac - 1)
                    adjust.append("高温降温")
                if env[1] >= 75:
                    adjust.append("开启除湿")
            devices = {
                "light": light,
                "curtain": curtain,
                "volume": vol,
                "ac": ac,
                "dry": r["auto"] and env[1] >= 75,
            }
            self.devices = self.bus.apply(devices)
            note = "、".join(adjust) or "按预设参数执行"
        self.result = {
            "scene": "待确认" if reject else r["name"],
            "confidence": None if custom is not None or idx[0] == 6 else score,
            "source": "自定义规则"
            if custom is not None
            else ("文件或实时采集" if "prediction" in d else "样例特征"),
            "recognized": NAMES[best] if idx[0] != 6 else "非指令",
            "occupied": occ,
            "accepted": not reject,
            "note": note,
            "ms": round((time.perf_counter() - start) * 1000, 3),
            "signals": idx,
            "clock": time.strftime("%H:%M:%S"),
        }
        self.log = [self.result] + self.log[:9]
