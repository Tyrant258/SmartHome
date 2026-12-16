"""选装模块。只有主动点击采集按钮后才调用麦克风、摄像头或串口。"""

import io
import time


def read_environment(port, baud=9600):
    """读取一行温度、相对湿度和照度。支持串口连接后单片机短暂重启。"""
    import serial

    with serial.Serial(port, baud, timeout=1) as device:
        stop = time.monotonic() + 5
        while time.monotonic() < stop:
            line = device.readline().decode("utf-8", errors="replace").strip()
            if not line:
                continue
            parts = line.split(",")
            if len(parts) == 3:
                return [float(x) for x in parts]
    raise ValueError("未收到有效读数，例如 26.5,55.2,180")


def capture_inputs(index=0, notify=print):
    """录制三秒语音，同时抓取一张全身照。只在内存中保留采集结果。"""
    import cv2
    import sounddevice as sd
    import soundfile as sf

    cam = cv2.VideoCapture(index)
    try:
        if not cam.isOpened():
            raise RuntimeError("无法打开摄像头，请检查授权和占用情况。")
        notify("请让手掌和肩、髋、膝同时入镜，准备说英文口令…")
        time.sleep(1.5)
        notify("正在录音，请说出口令（3 秒）")
        audio = sd.rec(48000, samplerate=16000, channels=1, dtype="float32")
        try:
            start = time.monotonic()
            ok = False
            while time.monotonic() - start < 1.5:
                ok, frame = cam.read()
                if not ok:
                    break
            if not ok:
                raise RuntimeError("摄像头无画面")
            sd.wait()
        finally:
            sd.stop()
    finally:
        cam.release()
    stream = io.BytesIO()
    sf.write(stream, audio, 16000, format="WAV")
    stream.seek(0)
    return stream, frame, frame


if __name__ == "__main__":
    from model_input import predict

    print(predict([26, 52, 180], *capture_inputs()))
