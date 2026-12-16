"""用 Python 标准库启动知居面板，所有服务仅监听本机。"""

import argparse
import json
import time
from threading import Lock
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from home.controller import B, FIELDS, Home, integer, sensors


class Panel:
    def __init__(self):
        self.h = Home()
        self.active = None
        self.manual = False

    def command(self, path, data):
        h = self.h
        if path == "/run":
            h.env = sensors(data["env"])
            r = h.run(data["signals"])
            if r["accepted"]:
                self.active = r
                self.manual = False
        elif path == "/manual":
            if not self.active:
                raise ValueError("请先选择场景")
            k = integer(data["k"], 0, 3)
            value = integer(data["v"], 0, 30 if k == 3 else 100)
            if k == 3 and 0 < value < 16:
                raise ValueError("空调范围为 16 至 30 °C")
            new = {**h.devices, FIELDS[k]: value}
            if k == 3 and not value:
                new["dry"] = False
            start = time.perf_counter()
            h.devices = h.bus.apply(new)
            self.manual = True
            unit = "°C" if k == 3 else "%"
            label = ["智能灯光", "电动窗帘", "智能音响", "智能空调"][k]
            status = f"{value}{unit}" if value else "关闭"
            record = dict(
                scene=self.active["scene"],
                accepted=True,
                manual=True,
                note=f"{label} · {status}",
                clock=time.strftime("%H:%M:%S"),
                source="本机 MQTT",
                ms=(time.perf_counter() - start) * 1000,
            )
            h.log = [record] + h.log[:9]
        elif path == "/save":
            h.update(data)
        elif path == "/delete":
            h.delete(data["index"])
        elif path != "/status":
            raise ValueError("无效操作")
        return dict(
            active=self.active,
            manual=self.manual,
            rules=h.rules,
            env=h.env,
            devices=h.devices,
            result=h.result,
            log=h.log,
            pair=B["pair"],
            words=B["words"],
        )


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, payload, mime="application/json"):
        if not isinstance(payload, bytes):
            payload = json.dumps(payload, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path != "/":
            return self.reply(404, {})
        self.reply(200, self.server.page, "text/html")

    def do_POST(self):
        if (
            self.headers.get("Origin") != self.server.url
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.reply(403, {"error": "请从启动窗口打开面板"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n < 2 or n > 8192:
                raise ValueError("请求长度无效")
            data = json.loads(self.rfile.read(n))
            with self.server.lock:
                result = self.server.panel.command(self.path, data)
        except (ValueError, KeyError, AttributeError, TypeError) as e:
            return self.reply(400, {"error": str(e)})
        except OSError:
            return self.reply(503, {"error": "请检查项目写入权限及本地 MQTT 服务"})
        self.reply(200, result)

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    html = Path(__file__).with_name("HomeSense.html").read_bytes()
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.url = "http://127.0.0.1:" + str(server.server_port)
        server.page = html.replace(b'data-backend="local"', b'data-backend="mqtt"', 1)
        server.lock = Lock()
        server.panel = Panel()
        print(server.url, flush=True)
        print("知居面板已启动。请保留此窗口，按 Ctrl+C 结束。", flush=True)
        try:
            if not args.no_browser:
                webbrowser.open(server.url)
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.panel.h.bus.close()


if __name__ == "__main__":
    main()
