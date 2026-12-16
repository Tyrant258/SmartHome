"""知居智能家居。直接运行本文件即可体验六个场景，无需 pip 安装。"""

import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, font, messagebox, simpledialog, ttk

from controller import FIELDS, ROOT, B, Home, sensors

BG, INK, GREEN, GRAY = "#eff4f1", "#163d35", "#116952", "#557067"
FONT = "Microsoft YaHei UI" if sys.platform == "win32" else "Noto Sans CJK SC"
CHOICES = [
    B["words"] + ["无关语音"],
    ["张掌", "握拳", "指向", "OK"],
    ["屈膝 / 坐姿", "直立", "举手"],
]
DEVICES = ["灯光亮度", "窗帘开度", "音响音量", "空调温度"]


def label(parent, text, size=10, bold=False, color=INK, **kwargs):
    return tk.Label(
        parent,
        text=text,
        font=(FONT, size, "bold" if bold else "normal"),
        fg=color,
        bg=parent.cget("bg"),
        anchor="w",
        **kwargs,
    )


def dropdown(parent, values, width=17):
    item = ttk.Combobox(parent, values=values, state="readonly", width=width)
    item.current(0)
    return item


class Dashboard:
    def __init__(self, root, config=ROOT / "my_rules.json"):
        self.root = root
        root.title("知居  ·  多模态智能家居")
        root.configure(bg=BG)
        root.resizable(True, True)
        for family in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
            font.nametofont(family).configure(family=FONT, size=10)
        root.option_add("*TCombobox*Listbox.font", "TkDefaultFont")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(
            "TButton",
            font=(FONT, 10),
            foreground=INK,
            background="white",
            bordercolor="#d1dfd8",
            padding=(8, 6),
        )
        style.map("TButton", background=[("active", "#dceee7")])
        style.configure(
            "Go.TButton", background=GREEN, foreground="white", bordercolor=GREEN
        )
        style.map("Go.TButton", background=[("active", "#09533f")])
        style.configure("TCombobox", padding=5)
        self.home = Home(config)
        self.jobs = queue.Queue()
        self.busy = False
        self.shell = tk.Frame(root, bg=BG, padx=20, pady=14)
        self.shell.pack(expand=True, fill="both")
        head = tk.Frame(self.shell, bg=BG)
        head.pack(fill="x")
        label(head, "知居", 19, True).pack(side="left")
        label(head, "   多模态家居控制台", 11, color=GRAY).pack(side="left")
        ttk.Button(head, text="场景与联动设置", command=self.settings).pack(
            side="right"
        )
        label(head, "● 本机 MQTT 模拟    ", 10, color=GREEN).pack(side="right")
        self.bar = tk.Frame(self.shell, bg=BG)
        self.bar.pack(fill="x", pady=(10, 12))
        self.buttons()
        mid = tk.Frame(self.shell, bg=BG)
        mid.pack(fill="x")
        a = tk.Frame(mid, bg="white", padx=18, pady=12)
        a.pack(side="left", fill="both", expand=True, padx=(0, 6))
        b = tk.Frame(mid, bg=INK, padx=20, pady=14)
        b.pack(side="right", fill="both", expand=True, padx=(6, 0))
        label(a, "行为与环境输入", 12, True).pack(anchor="w")
        self.select = []
        for name, values in zip(["语音口令", "手势", "人体姿态"], CHOICES):
            line = tk.Frame(a, bg="white")
            line.pack(fill="x", pady=4)
            label(line, name, width=9).pack(side="left")
            w = dropdown(line, values, 29)
            w.pack(side="left", expand=True, fill="x")
            self.select.append(w)
        env = tk.Frame(a, bg="white")
        env.pack(fill="x", pady=(3, 10))
        self.env = []
        for j, (name, value) in enumerate(
            zip(["温度 °C", "湿度 %", "照度 lx"], self.home.env)
        ):
            env.columnconfigure(j, weight=1)
            label(env, name, 9, color=GRAY).grid(row=0, column=j, sticky="w")
            v = tk.StringVar(value=str(value))
            self.env.append(v)
            ttk.Entry(env, textvariable=v, width=9).grid(
                row=1, column=j, sticky="ew", padx=(0, 5), ipady=4
            )
        ttk.Button(a, text="识别意图并联动", style="Go.TButton", command=self.run).pack(
            fill="x"
        )
        label(b, "场景判断", 11, True, "#c6e5d8").pack(anchor="w")
        self.scene = label(b, "等待识别", 20, True, "white", width=17)
        self.scene.pack(anchor="w", pady=(3, 0))
        self.score = label(b, "", 10, color="#afe2c8")
        self.score.pack(anchor="w")
        frame = tk.Frame(b, bg=INK)
        frame.pack(fill="x", pady=(12, 6))
        self.cards = []
        for i, title in enumerate(DEVICES):
            frame.columnconfigure(i % 2, weight=1)
            tile = tk.Frame(frame, bg="#25554a", padx=10, pady=4)
            tile.grid(row=i // 2, column=i % 2, padx=3, pady=3, sticky="nsew")
            label(tile, title, 9, color="#c6e5d8").pack(anchor="w")
            val = label(tile, "—", 13, True, "white")
            val.pack(anchor="w")
            self.cards.append(val)
        self.note = label(b, "", 9, color="#e2f4eb", wraplength=345)
        self.note.pack(anchor="w")
        tools = tk.Frame(self.shell, bg=BG)
        tools.pack(fill="x", pady=(12, 8))
        for text, cmd in [
            ("文件识别", self.files),
            ("麦克风与摄像头", self.camera),
            ("读取串口", self.serial),
        ]:
            ttk.Button(tools, text=text, command=cmd).pack(side="left", padx=(0, 8))
        self.status = label(tools, "附加功能需要安装可选依赖", 9, color=GRAY)
        self.status.pack(side="left")
        self.history = ttk.Treeview(
            self.shell,
            columns=("t", "scene", "source", "result", "time"),
            show="headings",
            height=4,
        )
        for k, title, w in zip(
            self.history["columns"],
            ["时间", "场景", "输入来源", "设备反馈", "联动耗时"],
            [90, 110, 128, 260, 100],
        ):
            self.history.heading(k, text=title)
            self.history.column(k, width=w, anchor="center")
        style.configure("Treeview", rowheight=25, font=(FONT, 9))
        self.history.pack(fill="both", expand=True)
        label(
            self.shell,
            "设备均为模拟设备。样例使用训练集代表特征，模型分数低于 70% 时保持原状态。",
            9,
            color=GRAY,
        ).pack(anchor="w", pady=(6, 0))
        self.demo(1)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.poll()

    def buttons(self):
        for w in self.bar.winfo_children():
            w.destroy()
        self.scene_buttons = []
        for i, r in enumerate(self.home.rules):
            self.bar.columnconfigure(i % 6, weight=1, uniform="col")
            btn = ttk.Button(
                self.bar, text=r["name"], width=9, command=lambda k=i: self.demo(k)
            )
            btn.grid(row=i // 6, column=i % 6, sticky="ew", padx=2, pady=2)
            self.scene_buttons.append(btn)

    def demo(self, i):
        if self.busy:
            return
        key = self.home.rules[i].get("trigger") or [i, *B["pair"][i]]
        for item, val in zip(self.select, key):
            item.current(val)
        self.run()

    def readings(self):
        return sensors([float(v.get()) for v in self.env])

    def run(self, packet=None):
        if self.busy:
            return
        try:
            if packet is None:
                packet = {
                    "signals": [w.current() for w in self.select],
                    "env": self.readings(),
                }
            s = self.home.handle("/run", packet)
            r = s["result"]
            self.scene.configure(text=r["scene"])
            conf = r["confidence"]
            self.score.configure(
                text=r["source"]
                + ("  /  置信度 " + format(conf, ".1%") if conf is not None else "")
            )
            for j, btn in enumerate(self.scene_buttons):
                btn.configure(
                    style="Go.TButton"
                    if r["scene"] == s["rules"][j]["name"]
                    else "TButton"
                )
            for w, idx in zip(self.select, r["signals"]):
                w.current(idx)
            d = s["devices"]
            if d:
                for i, k in enumerate(FIELDS):
                    v = d[k]
                    self.cards[i].configure(
                        text=(str(v) + (" °C" if i == 3 else "%"))
                        if v
                        else ("闭合" if i == 1 else "关闭")
                    )
            msg = "MQTT 已确认" if r["accepted"] else "未下发"
            self.note.configure(
                text=msg + "   /   " + ("除湿开启" if d.get("dry") else "除湿关闭")
            )
            self.history.insert(
                "",
                0,
                values=(
                    r["clock"],
                    r["scene"],
                    r["source"],
                    r["note"],
                    f"{r['ms']:.2f} ms",
                ),
            )
            if len(self.history.get_children()) > 10:
                self.history.delete(self.history.get_children()[-1])
        except Exception as exc:
            messagebox.showerror("无法联动", str(exc))

    def settings(self):
        if self.busy:
            return
        win = tk.Toplevel(self.root)
        win.title("编辑场景")
        win.configure(bg="white", padx=20, pady=15)
        win.transient(self.root)
        win.grab_set()
        items = [r["name"] for r in self.home.rules] + ["＋ 新增自定义场景"]
        chooser = dropdown(win, items, 26)
        chooser.grid(row=0, column=1, pady=5)
        label(win, "编辑场景").grid(row=0, column=0, sticky="w")
        if self.home.result["scene"] in items:
            chooser.current(items.index(self.home.result["scene"]))
        fields = []
        for j, t in enumerate(
            ["名称", "灯光亮度 %", "窗帘开度 %", "音响音量 %", "空调 °C"], 1
        ):
            label(win, t).grid(row=j, column=0, sticky="w")
            v = tk.StringVar()
            fields.append(v)
            ttk.Entry(win, textvariable=v, width=28).grid(
                row=j, column=1, ipady=3, pady=3
            )
        auto = tk.BooleanVar()
        tk.Checkbutton(win, text="按环境自动调节", variable=auto, bg="white").grid(
            row=6, columnspan=2
        )
        trigger = []
        for j, (t, values) in enumerate(
            zip(["触发口令", "手势", "姿态"], [CHOICES[0][:-1], *CHOICES[1:]]), 7
        ):
            label(win, t).grid(row=j, column=0, sticky="w")
            w = dropdown(win, values, 26)
            w.grid(row=j, column=1, pady=4)
            trigger.append(w)

        def fill(event=None):
            i = chooser.current()
            r = (
                self.home.rules[i]
                if i < len(self.home.rules)
                else {
                    "name": "夜间起身",
                    "params": [12, 0, 0, 25],
                    "auto": False,
                    "trigger": [0, 0, 1],
                }
            )
            for v, x in zip(fields, [r["name"], *r["params"]]):
                v.set(str(x))
            auto.set(r["auto"])
            key = r.get("trigger") or [i, *B["pair"][i]]
            for w, k in zip(trigger, key):
                w.current(k)
                w.configure(state="readonly" if i >= 6 else "disabled")
            delete.configure(
                state="normal" if 6 <= i < len(self.home.rules) else "disabled"
            )

        def save(remove=False):
            try:
                data = {"index": chooser.current()}
                if remove:
                    if not messagebox.askyesno(
                        "删除", "确定删除此自定义场景？", parent=win
                    ):
                        return
                else:
                    data.update(
                        name=fields[0].get(),
                        params=[int(v.get()) for v in fields[1:]],
                        auto=auto.get(),
                        trigger=[w.current() for w in trigger],
                    )
                self.home.handle("/delete" if remove else "/save", data)
                self.buttons()
                self.status.configure(text="设置已更新，请点击场景体验")
                win.destroy()
            except Exception as exc:
                messagebox.showerror("请检查设置", str(exc), parent=win)

        delete = ttk.Button(win, text="删除", command=lambda: save(True))
        delete.grid(row=10, column=0, pady=10)
        ttk.Button(win, text="保存设置", style="Go.TButton", command=save).grid(
            row=10, column=1, pady=10, sticky="ew"
        )
        chooser.bind("<<ComboboxSelected>>", fill)
        fill()

    def files(self):
        if self.busy:
            return
        paths = []
        for title, pattern in [
            ("1/3 选择英文语音", "*.wav *.flac"),
            ("2/3 选择手势图", "*.png *.jpg *.jpeg"),
            ("3/3 选择全身图", "*.png *.jpg *.jpeg"),
        ]:
            f = filedialog.askopenfilename(
                title=title, filetypes=[("输入文件", pattern), ("全部文件", "*.*")]
            )
            if not f:
                return
            paths.append(f)
        self.task("files", paths)

    def camera(self):
        if not self.busy and messagebox.askokcancel(
            "实时采集",
            "将开启摄像头并录制 3 秒语音。数据仅在本机内存处理。等待下方录音提示后说一句英文口令。",
        ):
            self.task("camera")

    def serial(self):
        if self.busy:
            return
        port = simpledialog.askstring(
            "环境传感器",
            "串口名（9600 波特率，每行 温度,湿度,照度）",
            initialvalue="COM3",
        )
        if port:
            self.task("serial", port)

    def task(self, mode, source=None):
        if self.busy:
            return
        try:
            env = self.readings() if mode != "serial" else None
        except ValueError:
            messagebox.showerror("输入错误", "请先填写有效温度、湿度、照度")
            return
        self.busy = True
        self.status.configure(text="正在初始化，请稍候…")

        def worker():
            try:
                from capture import capture_inputs, read_environment

                if mode == "serial":
                    self.jobs.put(("env", sensors(read_environment(source))))
                    return
                from model_input import predict

                inputs = (
                    capture_inputs(notify=lambda t: self.jobs.put(("msg", t)))
                    if mode == "camera"
                    else source
                )
                self.jobs.put(("msg", "正在提取关键点和语音特征…"))
                key, pred = predict(env, *inputs)
                self.jobs.put(
                    ("result", {"signals": list(key), "env": env, "prediction": pred})
                )
            except ImportError as exc:
                self.jobs.put(
                    ("error", "请先安装可选依赖，详见使用说明。\n" + str(exc))
                )
            except Exception as exc:
                self.jobs.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        while not self.jobs.empty():
            kind, v = self.jobs.get_nowait()
            if kind == "msg":
                self.status.configure(text=v)
                continue
            self.busy = False
            self.status.configure(text="已完成" if kind != "error" else "未执行")
            if kind == "env":
                for item, val in zip(self.env, v):
                    item.set(str(val))
                self.status.configure(text="已读取环境，请点击场景")
            elif kind == "result":
                for item, val in zip(self.env, v["env"]):
                    item.set(str(val))
                self.run(v)
            else:
                messagebox.showerror("未执行联动", v)
        self.root.after(120, self.poll)

    def close(self):
        self.home.bus.close()
        self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    app = Dashboard(window)
    window.mainloop()
