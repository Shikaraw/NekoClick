"""
NekoClick — 自动鼠标点击器主程序入口（中文版）
"""
import tkinter as tk
from tkinter import ttk

import config
import menubar as mb
import basicOperation as bo
import buttons
import radiobutton as rb


# 配色方案
BG = '#F5F7FA'
ACCENT = '#1565C0'
BORDER = '#CFD8DC'


# 创建主窗口
mainWindow = tk.Tk()
mainWindow.title(f'{config.APP_NAME} 自动点击器')
mainWindow.geometry('1300x750')
mainWindow.resizable(False, False)
mainWindow.configure(bg=BG)

# 设置窗口图标
try:
    import sys, os
    icon_path = os.path.join(
        getattr(sys, '_MEIPASS', os.path.abspath('.')),
        'nekoclick_icon.ico'
    )
    mainWindow.iconbitmap(icon_path)
except Exception:
    pass

# 应用 ttk 主题
style = ttk.Style()
available_themes = style.theme_names()
for preferred in ('clam', 'alt', 'default'):
    if preferred in available_themes:
        style.theme_use(preferred)
        break

style.configure('TScrollbar', gripcount=0, background='#BDBDBD',
                troughcolor='#EEEEEE', arrowcolor='#616161')

# 传递 mainWindow 引用
mb.mainWindow = mainWindow
buttons.mainWindow = mainWindow
buttons.operation_delay = config.operation_delay


# 顶部按钮悬浮效果
def _hover_enter(event, widget, hover_bg):
    widget['bg'] = hover_bg


def _hover_leave(event, widget, normal_bg):
    widget['bg'] = normal_bg


def _apply_hover(widget, normal_bg, hover_bg):
    widget.bind('<Enter>', lambda e: _hover_enter(e, widget, hover_bg))
    widget.bind('<Leave>', lambda e: _hover_leave(e, widget, normal_bg))


# ======================== grid 布局 ========================
mainWindow.grid_rowconfigure(0, weight=0)  # top — 固定
mainWindow.grid_rowconfigure(1, weight=0)  # sep — 固定
mainWindow.grid_rowconfigure(2, weight=1, minsize=200)  # 滚动区域 — 至少200px，可扩展
mainWindow.grid_rowconfigure(3, weight=0)  # bottom — 固定
mainWindow.grid_columnconfigure(0, weight=1)

# -------------------------- (row 0) 顶部工具栏 ---------------------------
top_frame = tk.Frame(mainWindow, bg=BG, height=70)
top_frame.grid(row=0, column=0, sticky='ew', padx=10, pady=(10, 0))
top_frame.pack_propagate(False)

# 左上角标题
title_label = tk.Label(top_frame, text='🐱 NekoClick', bg=BG, fg=ACCENT,
                       font=('Microsoft YaHei', 14, 'bold'))
title_label.pack(side=tk.LEFT, padx=(4, 16), pady=8)

top_buttons = [
    ('🎯 获取位置', lambda: buttons.getting_position(mainWindow), '#1565C0', '#0D47A1'),
    ('▶ 执行', buttons.operationPlan, '#2E7D32', '#1B5E20'),
    ('💾 保存', buttons.savePlan, '#E65100', '#BF360C'),
    ('📂 打开', buttons.openPlan, '#6A1B9A', '#4A148C'),
    ('🔁 重复', buttons.repeatOperation, '#00838F', '#006064'),
    ('🗑 清空', rb.clear_all, '#C62828', '#8E0000'),
]

for text, cmd, color, hover_color in top_buttons:
    btn = tk.Button(
        top_frame, text=text, command=cmd,
        bg=color, fg='white', width=14,
        font=('Microsoft YaHei', 10, 'bold'),
        relief='flat', cursor='hand2',
        activebackground=hover_color, activeforeground='white',
        padx=5, pady=4,
    )
    btn.pack(side=tk.LEFT, padx=6, pady=8)
    _apply_hover(btn, color, hover_color)

# -------------------------- (row 1) 分隔线 ---------------------------
sep = tk.Frame(mainWindow, bg='#BDBDBD', height=1)
sep.grid(row=1, column=0, sticky='ew', padx=10, pady=(5, 0))

# -------------------------- (row 2) 滚动区域 ---------------------------
scroll_canvas = tk.Canvas(mainWindow, bg=BG, highlightthickness=0)
scroll_bar = ttk.Scrollbar(mainWindow, orient='vertical')
scrollable_frame = tk.Frame(scroll_canvas, bg=BG)
rb.scrollable_frame = scrollable_frame

scrollable_frame.bind(
    "<Configure>",
    lambda e: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all"))
)
scroll_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
scroll_canvas.configure(yscrollcommand=scroll_bar.set)
scroll_bar.configure(command=scroll_canvas.yview)

scroll_canvas.grid(row=2, column=0, sticky='nsew', padx=(10, 0), pady=5)
scroll_bar.grid(row=2, column=0, sticky='nse', pady=5)


def on_mousewheel(event):
    """鼠标位于滚动区域内时，用滚轮滚动操作列表"""
    cx = scroll_canvas.winfo_rootx()
    cy = scroll_canvas.winfo_rooty()
    cw = scroll_canvas.winfo_width()
    ch = scroll_canvas.winfo_height()
    if not (cx <= event.x_root <= cx + cw and cy <= event.y_root <= cy + ch):
        return
    if event.delta == 0:
        return
    step = -int(event.delta / 120)
    scroll_canvas.yview_scroll(step, "units")
    return "break"


# 绑定到所有子控件；仅在指针位于滚动区域时生效
scroll_canvas.bind_all("<MouseWheel>", on_mousewheel)

# -------------------------- (row 3) 底部状态栏 ---------------------------
bottom_frame = tk.Frame(mainWindow, bg='#E0E0E0', height=30)
bottom_frame.grid(row=3, column=0, sticky='ew')
bottom_frame.pack_propagate(False)

status_label = tk.Label(
    bottom_frame, text='就绪',
    bg='#E0E0E0', fg='#616161',
    font=('Microsoft YaHei', 9), anchor='w'
)
status_label.pack(side='left', padx=10)

version_label = tk.Label(
    bottom_frame, text=f'v{config.__version__}',
    bg='#E0E0E0', fg='#757575',
    font=('Microsoft YaHei', 9), anchor='e'
)
version_label.pack(side='right', padx=10)

# -------------------------- 菜单栏 ---------------------------
menu_bar = tk.Menu(mainWindow, font=('Microsoft YaHei', 9))
menu_config = tk.Menu(menu_bar, tearoff=0, font=('Microsoft YaHei', 9))
menu_bar.add_cascade(label='设置', menu=menu_config)
menu_config.add_command(label='修改捕获位置静止时间', command=mb.changetime)
menu_config.add_command(label='修改操作间隔时间', command=mb.change_operation_delay)
menu_config.add_command(label='修改鼠标移动时长', command=mb.change_move_time)
menu_config.add_separator()
menu_config.add_command(label='恢复默认设置', command=mb.reset_config)
menu_config.add_command(label='关于', command=mb.about)
menu_bar.add_command(label='帮助', command=mb.openhelp)
mainWindow.config(menu=menu_bar)

# -------------------------- 创建第一个操作组 ---------------------------
rb.newRadioGroup()


def on_closing():
    mainWindow.destroy()


mainWindow.protocol("WM_DELETE_WINDOW", on_closing)

if __name__ == '__main__':
    try:
        mainWindow.mainloop()
    except tk.TclError:
        pass
