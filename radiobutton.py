"""
AutoClick — UI 组件（RadioButton 操作组）管理模块（中文版）
支持动态添加/删除操作组
"""
import tkinter as tk
from tkinter import messagebox
import pyautogui as pg

scrollable_frame = None

# 操作类型列表（索引即对应的操作码）
RADIOLIST = ['单击', '双击', '右键', '移动',
             '按下', '释放', '延迟']
OPTION_COUNT = len(RADIOLIST)

# 需要坐标输入的操作类型
COORD_OPS = {0, 1, 2, 3, 4}  # 单击, 双击, 右键, 移动, 按下
# 需要延迟时间输入的操作类型
DELAY_OPS = {6}  # 延迟

# 全局状态
radiogroups = []           # 每组选中的操作类型 (IntVar)
radiobutton_groups = []    # 每组 Radiobutton 控件列表
input_frame_groups = []    # 每组输入框 Frame
group_containers = []      # 每组的外层容器 Frame（含 RadioButton + 按钮行）
opnum = -1                 # 最后一个操作组索引
current_new_button = None  # 当前"新建"按钮对象


def clear_all():
    """清空所有操作组并创建第一个新组"""
    global opnum, current_new_button

    for w in scrollable_frame.winfo_children():
        w.destroy()

    radiogroups.clear()
    radiobutton_groups.clear()
    input_frame_groups.clear()
    group_containers.clear()
    opnum = -1
    current_new_button = None
    newRadioGroup()


def _set_group_locked(idx, locked):
    """启用或锁定指定操作组的 RadioButton 与输入框"""
    state = 'disabled' if locked else 'normal'
    for rb in radiobutton_groups[idx]:
        rb.config(state=state)
    for widget in input_frame_groups[idx].winfo_children():
        widget.config(state=state)


def lock_old_group():
    """锁定上一组的 RadioButton 和输入框"""
    if not radiobutton_groups or not input_frame_groups:
        return
    _set_group_locked(len(radiogroups) - 1, True)


def _lock_all_except_last():
    """锁定除最后一组外的所有组，并确保最后一组可编辑"""
    for i in range(len(radiogroups) - 1):
        _set_group_locked(i, True)
    if radiogroups:
        _set_group_locked(len(radiogroups) - 1, False)


def _hover_enter(event, widget, hover_bg):
    widget['bg'] = hover_bg


def _hover_leave(event, widget, normal_bg):
    widget['bg'] = normal_bg


def _bind_hover(widget, normal_bg, hover_bg, fg=None):
    widget.bind('<Enter>', lambda e: _hover_enter(e, widget, hover_bg))
    widget.bind('<Leave>', lambda e: _hover_leave(e, widget, normal_bg))
    if fg is not None:
        widget.config(fg=fg, activeforeground=fg)


def _rebuild_new_button():
    """将新建按钮移到最后一组"""
    global current_new_button
    if current_new_button:
        current_new_button.destroy()
        current_new_button = None
    if group_containers:
        last_container = group_containers[-1]
        current_new_button = tk.Button(
            last_container, text='＋ 新建',
            command=add_new_group, width=8,
            bg='#4CAF50', fg='white', activebackground='#388E3C',
            activeforeground='white', relief='flat', cursor='hand2'
        )
        current_new_button.pack(side='left', padx=10, pady=2)
        _bind_hover(current_new_button, '#4CAF50', '#388E3C', fg='white')


def delete_group(container):
    """删除指定的操作组"""
    global opnum, current_new_button

    if container not in group_containers:
        return
    idx = group_containers.index(container)

    # 至少保留一个组
    if len(radiogroups) <= 1:
        return

    # 销毁控件
    container.destroy()
    input_frame_groups[idx].destroy()

    # 移除数据
    radiogroups.pop(idx)
    radiobutton_groups.pop(idx)
    input_frame_groups.pop(idx)
    group_containers.pop(idx)

    opnum = len(radiogroups) - 1 if radiogroups else -1

    # 重新锁定
    _lock_all_except_last()

    # 重建新建按钮
    _rebuild_new_button()


def validate_last_group() -> bool:
    """校验最后一组操作参数是否完整（用于禁止空参数时新建）"""
    if not group_containers or not radiogroups:
        return True
    idx = len(radiogroups) - 1
    op = radiogroups[idx].get()
    widgets = input_frame_groups[idx].winfo_children()

    if op in COORD_OPS:
        if len(widgets) < 4:
            return False
        try:
            x = int(widgets[1].get().strip())
            y = int(widgets[3].get().strip())
            screen_w, screen_h = pg.size()
            if not (0 <= x < screen_w and 0 <= y < screen_h):
                return False
        except ValueError:
            return False
    elif op in DELAY_OPS:
        if len(widgets) < 2:
            return False
        try:
            t = float(widgets[1].get().strip())
            return t >= 0
        except ValueError:
            return False
    # 释放等无需输入的操作类型
    return True


def add_new_group():
    """新建前先校验当前参数是否完整，避免留下空操作组"""
    if not validate_last_group():
        messagebox.showerror("错误", "当前操作参数不完整，请先填写后再新建操作。")
        return
    newRadioGroup()


def updateRadioGroup(group_idx: int):
    """为指定组生成对应的输入框（带单位标注）"""
    current_input_frame = input_frame_groups[group_idx]

    # 清空当前组框架
    for widget in current_input_frame.winfo_children():
        widget.destroy()

    selected_op = radiogroups[group_idx].get()

    if selected_op in COORD_OPS:
        # 坐标操作：显示 X / Y 输入框
        label_x = tk.Label(current_input_frame, text='X:', font=('Consolas', 10))
        entry_x = tk.Entry(current_input_frame, width=8, font=('Consolas', 10),
                           relief='flat', bd=1, highlightthickness=1,
                           highlightbackground='#CFD8DC', highlightcolor='#1565C0')
        label_y = tk.Label(current_input_frame, text='Y:', font=('Consolas', 10))
        entry_y = tk.Entry(current_input_frame, width=8, font=('Consolas', 10),
                           relief='flat', bd=1, highlightthickness=1,
                           highlightbackground='#CFD8DC', highlightcolor='#1565C0')
        label_x.pack(side='left', padx=(8, 1), pady=4)
        entry_x.pack(side='left', padx=1, pady=4)
        label_y.pack(side='left', padx=(8, 1), pady=4)
        entry_y.pack(side='left', padx=1, pady=4)

    elif selected_op in DELAY_OPS:
        # 延迟操作：显示时间输入框，标注单位 (秒)
        label_time = tk.Label(current_input_frame, text='延迟 (秒):', font=('Consolas', 10))
        label_time.pack(side='left', padx=8, pady=4)
        entry_time = tk.Entry(current_input_frame, width=8, font=('Consolas', 10),
                              relief='flat', bd=1, highlightthickness=1,
                              highlightbackground='#CFD8DC', highlightcolor='#1565C0')
        entry_time.pack(side='left', padx=1, pady=4)

    # op_type == 5 (释放) 无需输入框，保持空白

    current_input_frame.pack(fill='x', pady=4, padx=8)


def newRadioGroup():
    """创建新组：锁定旧组 + 新 RadioButton + 新输入框 + 删除按钮 + 新建按钮"""
    global opnum, current_new_button

    # 1. 锁定上一组
    lock_old_group()

    # 创建外层容器（包含 RadioButton 行 + 操作按钮）
    group_container = tk.Frame(scrollable_frame, bd=1, relief='solid',
                               bg='#FFFFFF', highlightthickness=0)
    group_container.pack(fill='x', pady=4, padx=8)
    group_containers.append(group_container)

    # 2. 创建当前组的 IntVar
    opnum += 1
    current_idx = opnum
    group_var = tk.IntVar()
    group_var.set(0)
    radiogroups.append(group_var)

    # 3. 创建当前组专属的输入框框架
    new_input_frame = tk.Frame(scrollable_frame, bd=1, relief='solid',
                               padx=5, pady=5, bg='#F0F4F8')
    input_frame_groups.append(new_input_frame)
    updateRadioGroup(current_idx)

    # 4. 创建 Radiobutton
    current_rb_list = []
    for value in range(OPTION_COUNT):
        rb = tk.Radiobutton(
            group_container,
            text=RADIOLIST[value],
            variable=group_var,
            value=value,
            command=lambda idx=current_idx: updateRadioGroup(idx),
            width=8,
            font=('Microsoft YaHei', 9),
            indicatoron=False,
            bg='#FFFFFF',
            fg='#333333',
            activebackground='#E3F2FD',
            activeforeground='#1565C0',
            selectcolor='#C8E6C9',
            relief='flat',
            bd=1,
            cursor='hand2',
        )
        rb.pack(side='left', padx=3, pady=4)
        current_rb_list.append(rb)

    radiobutton_groups.append(current_rb_list)

    # 5. 添加删除按钮（每个组都有）
    del_btn = tk.Button(
        group_container, text='✕',
        fg='white', bg='#EF5350', activebackground='#C62828',
        activeforeground='white', width=3, relief='flat', cursor='hand2',
        command=lambda c=group_container: delete_group(c)
    )
    del_btn.pack(side='left', padx=(12, 2), pady=2)
    _bind_hover(del_btn, '#EF5350', '#C62828', fg='white')

    # 6. 添加"新建"按钮（仅在最后一组）
    _rebuild_new_button()
