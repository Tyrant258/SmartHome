"""仅供回环模拟的 MQTT 3.1.1 子集。干净会话、精确主题、QoS 0，无外网监听。"""

import json
import socket
import socketserver
import struct
import threading
import uuid


def field(s):
    b = s.encode()
    return struct.pack("!H", len(b)) + b


def send(s, op, payload):
    n = len(payload)
    header = bytearray([op])
    while True:
        n, v = divmod(n, 128)
        header.append(v + (128 if n else 0))
        if not n:
            break
    s.sendall(header + payload)


def exact(s, n):
    b = bytearray()
    while len(b) < n:
        data = s.recv(n - len(b))
        if not data:
            raise EOFError
        b.extend(data)
    return bytes(b)


def packet(s):
    op = exact(s, 1)[0]
    size = 0
    for i in range(4):
        b = exact(s, 1)[0]
        size += (b & 127) << (i * 7)
        if b < 128 and size <= 65536:
            return op, exact(s, size)
    raise ValueError("无效 MQTT 帧")


def topic(b):
    n = int.from_bytes(b[:2], "big")
    return b[2 : 2 + n], b[2 + n :]


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        s = self.request
        sv = self.server
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        try:
            op, b = packet(s)
            if op != 16 or b[:8] != field("MQTT") + bytes([4, 2]):
                return
            send(s, 32, bytes(2))
            while True:
                op, b = packet(s)
                with sv.lock:
                    if op == 130:
                        name, q = topic(b[2:])
                        if q != bytes(1):
                            return
                        sv.subs[s] = name
                        send(s, 144, b[:2] + bytes(1))
                    elif op == 48:
                        name, _ = topic(b)
                        for dest, k in list(sv.subs.items()):
                            if k == name:
                                send(dest, 48, b)
                    elif op == 192:
                        send(s, 208, b"")
                    else:
                        return
        except (EOFError, ValueError, OSError):
            pass
        finally:
            with sv.lock:
                sv.subs.pop(s, None)


class Loop:
    def __init__(self):
        self.server = sv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
        sv.daemon_threads = True
        sv.lock = threading.RLock()
        sv.subs = {}
        threading.Thread(target=sv.serve_forever, args=(0.05,), daemon=True).start()
        self.ctrl = self.client("controller", "home/state")
        self.device = self.client("house", "home/set")
        self.state = {}
        threading.Thread(target=self.worker, daemon=True).start()

    def client(self, cid, sub):
        s = socket.create_connection(self.server.server_address, timeout=2)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        send(s, 16, field("MQTT") + bytes([4, 2, 0, 0]) + field(cid))
        if packet(s) != (32, bytes(2)):
            raise ConnectionError("MQTT 连接失败")
        send(s, 130, bytes([0, 1]) + field(sub) + bytes(1))
        if packet(s) != (144, bytes([0, 1, 0])):
            raise ConnectionError("订阅失败")
        return s

    def worker(self):
        self.device.settimeout(None)
        try:
            while True:
                _op, b = packet(self.device)
                cmd = json.loads(topic(b)[1])
                self.state.update(cmd["devices"])
                send(
                    self.device,
                    48,
                    field("home/state")
                    + json.dumps({"id": cmd["id"], "devices": self.state}).encode(),
                )
        except (EOFError, OSError, ValueError):
            return

    def apply(self, devices):
        tag = uuid.uuid4().hex
        send(
            self.ctrl,
            48,
            field("home/set") + json.dumps({"id": tag, "devices": devices}).encode(),
        )
        op, b = packet(self.ctrl)
        ack = json.loads(topic(b)[1])
        if op != 48 or ack["id"] != tag or ack["devices"] != devices:
            raise ConnectionError("状态回执不符")
        return ack["devices"]

    def close(self):
        for s in (self.ctrl, self.device):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            s.close()
        self.server.shutdown()
        self.server.server_close()
