import tkinter as tk
from tkinter import messagebox
import config as cfg

mainWindow = None


def _numeric_setting_dialog(title, prompt, current_value, on_confirm,
                            positive=False):
    """通用的数值设置弹窗：输入一个正数并确认"""
    win = tk.Toplevel(mainWindow)
    win.title(title)
    win.geometry('480x210')
    win.resizable(False, False)

    tk.Label(win,
             text=f'当前值：{current_value:.2f}\n{prompt}',
             font=('Microsoft YaHei', 10)).pack(pady=12)

    entry = tk.Entry(win, font=('Consolas', 11), width=15, justify='center')
    entry.pack(pady=6)

    def confirm():
        try:
            value = float(entry.get().strip())
        except ValueError:
            messagebox.showerror("错误", "请输入有效数字。")
            return
        if positive and value <= 0:
            messagebox.showerror("错误", "数值必须大于 0。")
            return
        on_confirm(value)
        win.destroy()

    btn_frame = tk.Frame(win)
    btn_frame.pack(pady=12)

    tk.Button(btn_frame, text='确认', command=confirm,
              bg='#4CAF50', fg='white', width=12, relief='flat',
              cursor='hand2', activebackground='#388E3C').pack(side='left', padx=5)
    tk.Button(btn_frame, text='取消', command=win.destroy,
              bg='#9E9E9E', fg='white', width=12, relief='flat',
              cursor='hand2', activebackground='#757575').pack(side='left', padx=5)


def changetime():
    """修改捕获鼠标位置前的静止判定时间"""
    _numeric_setting_dialog(
        '修改捕获位置静止时间',
        '请输入鼠标捕获等待时间（秒）：',
        cfg.delaytime,
        lambda v: setattr(cfg, 'delaytime', v),
        positive=True,
    )


def change_operation_delay():
    """修改操作之间的统一间隔（秒）"""
    _numeric_setting_dialog(
        '修改操作间隔时间',
        '请输入操作之间的等待时间（秒）：',
        cfg.operation_delay,
        lambda v: setattr(cfg, 'operation_delay', v),
        positive=True,
    )


def change_move_time():
    """修改鼠标移动到目标的持续时间（秒）"""
    _numeric_setting_dialog(
        '修改鼠标移动时长',
        '请输入鼠标移动的持续时间（秒）：',
        cfg.move_time,
        lambda v: setattr(cfg, 'move_time', v),
        positive=True,
    )


def reset_config():
    """恢复默认配置"""
    if not messagebox.askyesno("确认", "确定要恢复默认设置吗？"):
        return
    cfg.delaytime = cfg.DEFAULT_DELAYTIME
    cfg.operation_delay = cfg.DEFAULT_OPERATION_DELAY
    cfg.move_time = cfg.DEFAULT_MOVE_TIME
    messagebox.showinfo("成功", "已恢复默认设置。")


def about():
    """关于窗口"""
    messagebox.showinfo(
        "关于 NekoClick",
        f"{cfg.APP_NAME} 自动鼠标点击器\n\n"
        f"版本：{cfg.__version__}\n"
        f"功能：单击 / 双击 / 右键 / 移动 / 按下 / 释放 / 延迟\n"
        f"基于 Python + tkinter + PyAutoGUI",
    )


def openhelp():
    """打开帮助窗口（中文）"""
    help_window = tk.Toplevel(mainWindow)
    help_window.title('帮助 — NekoClick 使用指南')
    help_window.geometry('700x580')
    help_window.resizable(False, False)

    tk.Label(help_window, text='NekoClick 帮助',
             font=('Microsoft YaHei', 16, 'bold'), fg='#1565C0').pack(pady=(15, 5))

    text_frame = tk.Frame(help_window)
    text_frame.pack(fill='both', expand=True, padx=15, pady=5)

    text_widget = tk.Text(text_frame, wrap='word', font=('Microsoft YaHei', 10),
                          bg='#FAFAFA', fg='#212121',
                          padx=12, pady=12, relief='solid', bd=1)
    scrollbar = tk.Scrollbar(text_frame, command=text_widget.yview)
    text_widget.configure(yscrollcommand=scrollbar.set)
    text_widget.pack(side='left', fill='both', expand=True)
    scrollbar.pack(side='right', fill='y')

    help_content = """
【基本操作说明】

  • 单击     — 在指定坐标 (X,Y) 处点击鼠标左键一次
  • 双击     — 在指定坐标处双击鼠标左键
  • 右键     — 在指定坐标处点击鼠标右键
  • 移动     — 将鼠标指针移动到指定坐标
  • 按下     — 在指定坐标处按住鼠标左键不放
  • 释放     — 松开鼠标左键（与"按下"配合实现拖拽）
  • 延迟     — 等待指定秒数后再执行下一步操作

【使用步骤】

  1. 选择操作：点击某组中的一个按钮来选定操作类型
  2. 填写参数：坐标类操作填写 X / Y 坐标值，延迟操作填写等待秒数
  3. 获取坐标：点击顶部「获取位置」按钮，鼠标悬停在目标位置，
     静止几秒后自动捕获坐标，点击「填入」填入最后一组
  4. 编排计划：点击组尾的「＋新建」添加更多操作组，
     点击「✕」可删除不需要的组（至少保留一组）
  5. 执行：点击「执行」按钮按顺序执行所有操作
  6. 重复执行：点击「重复」可设置重复次数并批量执行
  7. 保存/加载：点击「保存」将计划存为文件，点击「打开」恢复

【设置菜单】

  • 修改捕获位置静止时间 — 捕获坐标前鼠标需静止的时长
  • 修改操作间隔时间     — 每步操作之间的等待时长
  • 修改鼠标移动时长     — 鼠标移动到目标位置的动画时长
  • 恢复默认设置         — 一键恢复上述三项默认值

【计划文件格式说明】

  cl(x,y)     — 单击（Click）
  dc(x,y)     — 双击（Double Click）
  rc(x,y)     — 右键（Right Click）
  mv(x,y)     — 移动（Move）
  pd(x,y)     — 按下（Press Down）
  rl()        — 释放（Release）
  dl(秒数)    — 延迟（Delay）

  多个操作用空格分隔。
  示例： cl(100,200) dl(0.5) mv(500,300) rl()

【小贴士】

  • 通过「设置」菜单可调整交互时长与操作节奏
  • 坐标值必须在屏幕分辨率范围内，超出会报错
  • 删除某个操作组后，后续组编号会自动重排
  • 任何操作参数为空时无法新建下一个操作
    """

    text_widget.insert('1.0', help_content)
    text_widget.configure(state='disabled')

    tk.Button(help_window, text='关闭', command=help_window.destroy,
              bg='#1565C0', fg='white', width=15, relief='flat',
              cursor='hand2', activebackground='#0D47A1').pack(pady=(5, 12))
