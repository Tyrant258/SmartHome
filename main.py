"""智能家居命令行版。运行 python main.py，输入数字后按回车。"""

import sys
from pathlib import Path
from home.controller import B, Home, sensors

HAND = ["张掌", "握拳", "指向", "OK"]
POSE = ["屈膝", "直立", "举手"]


def numbers(prompt, count, kind=int):
    text = input(prompt).replace("，", " ").replace(",", " ")
    if len(text.split()) != count:
        raise ValueError(f"请输入 {count} 个数字，用空格或逗号分隔")
    return [kind(x) for x in text.split()]


def signals():
    print("口令  " + "  ".join(f"{i + 1}.{s}" for i, s in enumerate(B["words"])))
    print("      7.无关语音")
    print("手势  1.张掌  2.握拳  3.指向  4.OK")
    print("姿态  1.屈膝  2.直立  3.举手")
    ids = numbers("输入口令、手势、姿态编号（如 2 4 1）> ", 3)
    if not all(1 <= x <= m for x, m in zip(ids, [7, 4, 3])):
        raise ValueError("编号超出范围")
    return [x - 1 for x in ids]


def show(home, result):
    score = result["confidence"]
    info = result["source"]
    if score is not None:
        info += f"  模型分数 {score:.1%}"
    print(f"\n{result['scene']}  |  {info}")
    print("MQTT 已确认" if result["accepted"] else "未下发", result["note"])
    d = home.devices
    if d:
        print(
            f"灯光 {d['light']}%  窗帘开度 {d['curtain']}%  音量 {d['volume']}%  "
            f"空调 {d['ac']}℃  除湿{'开' if d['dry'] else '关'}"
        )


def settings(home):
    for i, rule in enumerate(home.rules, 1):
        print(
            i, rule["name"], *rule["params"], "自动调节" if rule["auto"] else "固定值"
        )
    cmd = input("输入编号修改，+ 新增，- 删除自定义场景，回车返回 > ").strip()
    if not cmd:
        return
    if cmd == "-":
        home.delete(int(input("要删除的自定义场景编号 > ")) - 1)
        print("已删除")
        return
    if cmd == "+":
        index = len(home.rules)
        rule = {"name": input("新场景名称 > ").strip(), "trigger": signals()}
    else:
        index = int(cmd) - 1
        if not 0 <= index < len(home.rules):
            raise ValueError("场景编号不存在")
        rule = home.rules[index].copy()
    rule["index"] = index
    rule["params"] = numbers("灯光%、窗帘开度%、音量%、空调℃（如 12 0 0 25）> ", 4)
    rule["auto"] = (
        input("是否随环境自动调节？输入 y 开启，回车使用固定值 > ").lower().strip()
        == "y"
    )
    home.update(rule)
    print("已保存。输入场景编号", index + 1, "即可执行。")


def advanced(home):
    """仅在用户主动选择后加载采集依赖。"""
    choice = input("1.文件识别  2.麦克风与摄像头  3.读取串口  回车返回 > ").strip()
    if not choice:
        return
    if choice == "3":
        from home.capture import read_environment

        home.env = sensors(read_environment(input("串口名（如 COM3）> ").strip()))
        return
    if choice == "1":
        files = []
        for caption in ["英文录音", "手势图片", "全身图片"]:
            path = Path(input(caption + "路径 > ").strip().strip('"')).expanduser()
            if not path.is_file():
                raise ValueError(f"文件不存在：{path}")
            files.append(path)
    elif choice == "2":
        from home.capture import capture_inputs

        if (
            input("将使用摄像头和麦克风录制 3 秒，输入 y 开始 > ").lower().strip()
            != "y"
        ):
            return
        from home.model_input import predict

        files = capture_inputs()
    else:
        raise ValueError("请选择 1、2 或 3")
    from home.model_input import predict

    key, prediction = predict(home.env, *files)
    show(home, home.run(key, prediction))


def execute(home, cmd):
    if cmd.isdecimal() and 1 <= int(cmd) <= len(home.rules):
        show(home, home.sample(int(cmd) - 1))
    elif cmd == "a":
        for i in range(6):
            show(home, home.sample(i))
    elif cmd == "e":
        home.env = sensors(numbers("温度℃、湿度%、照度 lx（如 30 80 60）> ", 3, float))
    elif cmd == "m":
        show(home, home.run(signals()))
    elif cmd == "s":
        settings(home)
    elif cmd == "x":
        try:
            advanced(home)
        except (EOFError, ImportError):
            raise
        except Exception as exc:
            print("采集失败，保持设备状态。", exc)
    elif cmd:
        print("请使用菜单中的编号或字母。")


def main():
    home = Home()
    try:
        print("智能家居命令行版  |  本机 MQTT 模拟，不控制实际电器")
        if sys.argv[1:] == ["--demo"]:
            execute(home, "a")
            return
        while True:
            t, h, lux = home.env
            print(f"\n当前环境  {t:g}℃  湿度 {h:g}%  照度 {lux:g} lx")
            print("  ".join(f"{i}.{r['name']}" for i, r in enumerate(home.rules, 1)))
            print("A.演示全部  E.改环境  M.组合输入  S.自定义  X.采集识别  0.退出")
            cmd = input("输入编号或字母 > ").strip().lower()
            if cmd in ("0", "q", "exit"):
                break
            try:
                execute(home, cmd)
            except ImportError as exc:
                print("该功能需要可选依赖，请查看使用说明。", exc)
            except (ValueError, OSError, RuntimeError, IndexError) as exc:
                print("操作未完成。", exc)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        home.bus.close()


if __name__ == "__main__":
    main()
