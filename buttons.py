"""
AutoClick — 核心业务逻辑模块（中文版）
"""
import tkinter as tk
import time
import pyautogui as pg
from tkinter import filedialog, messagebox

import config
from radiobutton import radiogroups, input_frame_groups
from basicOperation import (
    click, doubleClick, rightClick, move,
    pressdown, release, delay
)

is_running = False
mainWindow = None
operation_delay = 0.30
last_x = 0
last_y = 0


# ===================== 获取鼠标位置 =====================

def getting_position(main_window):
    """
    打开弹窗实时追踪鼠标位置，鼠标静止超过设定时间后自动捕获坐标。
    使用 after() 定时器避免阻塞 tkinter 主循环。
    """
    get_pos_window = tk.Toplevel(main_window, relief='groove', bd=5)
    get_pos_window.geometry('450x120')
    get_pos_window.title('正在获取位置...')

    label_hint = tk.Label(get_pos_window,
                          text=f'将鼠标悬停在目标位置 {config.delaytime:.1f} 秒不动')
    label_hint.pack(pady=5)

    label_x = tk.Label(get_pos_window, text='X: 0')
    label_x.pack()
    label_y = tk.Label(get_pos_window, text='Y: 0')
    label_y.pack()

    state = {
        'pause_time': 0.0,
        'original_x': 0,
        'original_y': 0,
        'captured': False,
    }

    def on_close():
        if not state['captured']:
            get_pos_window.destroy()

    get_pos_window.protocol("WM_DELETE_WINDOW", on_close)

    def poll_mouse():
        if state['captured'] or not get_pos_window.winfo_exists():
            return

        px, py = pg.position()
        label_x.config(text=f'X: {px}')
        label_y.config(text=f'Y: {py}')

        if state['original_x'] == px and state['original_y'] == py:
            state['pause_time'] += 0.05
        else:
            state['pause_time'] = 0.0

        state['original_x'] = px
        state['original_y'] = py

        if state['pause_time'] >= config.delaytime:
            state['captured'] = True
            get_pos_window.destroy()
            show_position_dialog(main_window, px, py)
            return

        get_pos_window.after(50, poll_mouse)

    get_pos_window.after(50, poll_mouse)


def show_position_dialog(main_window, px, py):
    """显示捕获到的位置并提供填充按钮"""
    global last_x, last_y
    last_x, last_y = px, py

    result_window = tk.Toplevel(main_window, relief='groove', bd=5)
    result_window.geometry('450x120')
    result_window.title('位置已获取')

    label_info = tk.Label(result_window,
                          text=f'您选择的位置是\nX: {px}    Y: {py}')
    label_info.pack(pady=10)

    def fill_position():
        """将坐标填入最后一组操作的输入框"""
        import radiobutton as rblib

        if not rblib.input_frame_groups:
            messagebox.showerror("错误", "没有操作组！")
            return

        last_idx = len(rblib.input_frame_groups) - 1
        if rblib.radiogroups[last_idx].get() not in rblib.COORD_OPS:
            messagebox.showerror("错误", "当前操作不支持坐标！")
            return

        input_frame = rblib.input_frame_groups[last_idx]
        widgets = input_frame.winfo_children()

        if len(widgets) >= 4:
            entry_x = widgets[1]
            entry_y = widgets[3]
            entry_x.delete(0, tk.END)
            entry_y.delete(0, tk.END)
            entry_x.insert(0, str(last_x))
            entry_y.insert(0, str(last_y))
            result_window.destroy()
        else:
            messagebox.showerror("错误", "当前操作不支持坐标！")

    btn_fill = tk.Button(result_window, text='填入', command=fill_position)
    btn_fill.pack(pady=5)


# ===================== 执行操作计划 =====================

def _parse_coords(widgets) -> tuple:
    """从输入框组件列表中解析 X, Y 坐标"""
    if len(widgets) < 4:
        raise ValueError("缺少坐标输入框")
    entry_x = widgets[1]
    entry_y = widgets[3]
    x = int(entry_x.get().strip())
    y = int(entry_y.get().strip())
    screen_w, screen_h = pg.size()
    if x < 0 or y < 0 or x >= screen_w or y >= screen_h:
        raise ValueError(f"坐标 ({x},{y}) 超出屏幕范围 (0~{screen_w-1}, 0~{screen_h-1})")
    return x, y


def _parse_delay(widgets) -> float:
    """从输入框组件列表中解析延迟时间"""
    if len(widgets) < 2:
        raise ValueError("缺少延迟时间输入框")
    entry_t = widgets[1]
    t = float(entry_t.get().strip())
    if t < 0:
        raise ValueError("延迟时间不能为负数")
    return t


def operationPlan():
    """按顺序执行所有操作组"""
    global is_running
    if is_running:
        messagebox.showwarning("提示", "操作正在执行中！")
        return
    if len(radiogroups) < 1:
        messagebox.showerror("错误", "没有可执行的操作！")
        return

    is_running = True
    mainWindow.config(cursor="wait")
    success_count = 0
    failure_count = 0
    errors = []

    try:
        for idx in range(len(radiogroups)):
            op_type = radiogroups[idx].get()
            widgets = input_frame_groups[idx].winfo_children()

            try:
                if op_type == 0:
                    x, y = _parse_coords(widgets)
                    click(x, y)
                elif op_type == 1:
                    x, y = _parse_coords(widgets)
                    doubleClick(x, y)
                elif op_type == 2:
                    x, y = _parse_coords(widgets)
                    rightClick(x, y)
                elif op_type == 3:
                    x, y = _parse_coords(widgets)
                    move(x, y)
                elif op_type == 4:
                    x, y = _parse_coords(widgets)
                    pressdown(x, y)
                elif op_type == 5:
                    release()
                elif op_type == 6:
                    t = _parse_delay(widgets)
                    delay(t)
                else:
                    continue

                success_count += 1
            except (ValueError, IndexError) as e:
                errors.append(f'第 {idx + 1} 组数据有误：{e}')
                failure_count += 1

            time.sleep(config.operation_delay)

    finally:
        is_running = False
        mainWindow.config(cursor="arrow")
        msg = (f'操作执行完毕！\n成功：{success_count}\n失败：{failure_count}')
        if errors:
            msg += '\n\n错误详情：\n' + '\n'.join(errors[:10])
        messagebox.showinfo("完成", msg)


# ===================== 保存/加载计划 =====================

def savePlan():
    """将当前操作计划保存为文本文件"""
    operations = []

    for idx in range(len(radiogroups)):
        op_type = radiogroups[idx].get()
        widgets = input_frame_groups[idx].winfo_children()
        op_str = ""

        try:
            if op_type == 0:
                x, y = _parse_coords(widgets)
                op_str = f"cl({x},{y})"
            elif op_type == 1:
                x, y = _parse_coords(widgets)
                op_str = f"dc({x},{y})"
            elif op_type == 2:
                x, y = _parse_coords(widgets)
                op_str = f"rc({x},{y})"
            elif op_type == 3:
                x, y = _parse_coords(widgets)
                op_str = f"mv({x},{y})"
            elif op_type == 4:
                x, y = _parse_coords(widgets)
                op_str = f"pd({x},{y})"
            elif op_type == 5:
                op_str = "rl()"
            elif op_type == 6:
                t = _parse_delay(widgets)
                op_str = f"dl({t})"
            else:
                continue
        except (ValueError, IndexError) as e:
            messagebox.showerror("错误", f"第 {idx + 1} 组未填写完成：{e}")
            return

        operations.append(op_str)

    if not operations:
        messagebox.showerror("错误", "没有可保存的操作")
        return

    result_text = " ".join(operations)
    path = filedialog.asksaveasfilename(
        title="保存计划",
        defaultextension=".txt",
        filetypes=(("文本文件", "*.txt"), ("所有文件", "*.*"))
    )
    if not path:
        return

    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(result_text)
        messagebox.showinfo("成功", "保存成功！")
    except Exception as e:
        messagebox.showerror("错误", f"保存失败：{e}")


def openPlan():
    """从文本文件加载操作计划"""
    path = filedialog.askopenfilename(
        title="打开计划",
        filetypes=(("文本文件", "*.txt"), ("所有文件", "*.*"))
    )
    if not path:
        return

    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read().strip()

        op_strings = content.split(" ")
        from radiobutton import newRadioGroup, updateRadioGroup
        import radiobutton as rblib

        for w in rblib.scrollable_frame.winfo_children():
            w.destroy()

        rblib.radiogroups.clear()
        rblib.radiobutton_groups.clear()
        rblib.input_frame_groups.clear()
        rblib.group_containers.clear()
        rblib.current_new_button = None
        rblib.opnum = -1

        cmd_map = {
            "cl": 0, "dc": 1, "rc": 2,
            "mv": 3, "pd": 4, "rl": 5, "dl": 6,
        }

        for op_str in op_strings:
            op_str = op_str.strip()
            if not op_str:
                continue

            newRadioGroup()
            idx = len(radiogroups) - 1
            cmd = op_str[:2].lower()
            params = op_str[3:-1]

            if cmd in cmd_map:
                radiogroups[idx].set(cmd_map[cmd])

            updateRadioGroup(idx)

            widgets = input_frame_groups[idx].winfo_children()
            if cmd in ("cl", "dc", "rc", "mv", "pd") and params:
                x_str, y_str = params.split(",")
                widgets[1].insert(0, x_str.strip())
                widgets[3].insert(0, y_str.strip())
            elif cmd == "dl" and params:
                widgets[1].insert(0, params.strip())

        messagebox.showinfo("成功", "加载计划成功！")

    except Exception as e:
        messagebox.showerror("错误", f"加载失败：{e}")


# ===================== 重复执行 =====================

_repeat_count = 1
_repeat_running = False


def repeatOperation():
    """重复执行当前操作计划指定次数"""
    global _repeat_running

    if _repeat_running:
        messagebox.showwarning("提示", "重复执行正在进行中！")
        return

    if len(radiogroups) < 1:
        messagebox.showerror("错误", "没有可执行的操作！")
        return

    repeat_window = tk.Toplevel(mainWindow)
    repeat_window.title('重复执行')
    repeat_window.geometry('350x150')

    tk.Label(repeat_window, text='重复次数：').pack(pady=10)
    entry_count = tk.Entry(repeat_window)
    entry_count.insert(0, str(_repeat_count))
    entry_count.pack(pady=5)

    def do_repeat():
        global _repeat_count, _repeat_running
        try:
            count = int(entry_count.get().strip())
            if count < 1:
                raise ValueError("次数必须 >= 1")
        except ValueError as e:
            messagebox.showerror("错误", f"无效的次数：{e}")
            return

        _repeat_count = count
        _repeat_running = True
        repeat_window.destroy()

        mainWindow.config(cursor="wait")
        total_success = 0
        total_failure = 0
        errors = []

        try:
            for rep in range(count):
                for idx in range(len(radiogroups)):
                    op_type = radiogroups[idx].get()
                    widgets = input_frame_groups[idx].winfo_children()

                    try:
                        if op_type == 0:
                            x, y = _parse_coords(widgets)
                            click(x, y)
                        elif op_type == 1:
                            x, y = _parse_coords(widgets)
                            doubleClick(x, y)
                        elif op_type == 2:
                            x, y = _parse_coords(widgets)
                            rightClick(x, y)
                        elif op_type == 3:
                            x, y = _parse_coords(widgets)
                            move(x, y)
                        elif op_type == 4:
                            x, y = _parse_coords(widgets)
                            pressdown(x, y)
                        elif op_type == 5:
                            release()
                        elif op_type == 6:
                            t = _parse_delay(widgets)
                            delay(t)
                        else:
                            continue

                        total_success += 1
                    except (ValueError, IndexError) as e:
                        errors.append(f'[第 {rep + 1} 轮] 第 {idx + 1} 组：{e}')
                        total_failure += 1

                    time.sleep(config.operation_delay)

        finally:
            _repeat_running = False
            mainWindow.config(cursor="arrow")
            msg = (f'重复 {count} 次执行完毕！\n'
                   f'总计成功：{total_success}\n'
                   f'总计失败：{total_failure}')
            if errors:
                msg += '\n\n错误详情：\n' + '\n'.join(errors[:10])
            messagebox.showinfo("重复完成", msg)

    tk.Button(repeat_window, text='开始', command=do_repeat, width=15).pack(pady=10)
