"""桌面端对话框：偏好设置、帮助、关于、坐标捕获、重复次数。"""

from __future__ import annotations

import platform
import sys
import time
import tkinter as tk
import webbrowser
from collections.abc import Callable
from tkinter import messagebox, ttk

from ..config import (
    MAX_INTERVAL_SECONDS,
    MAX_MOVE_SECONDS,
    MAX_REPEAT,
    MAX_STILL_SECONDS,
    MIN_INTERVAL_SECONDS,
    MIN_MOVE_SECONDS,
    MIN_REPEAT,
    MIN_STILL_SECONDS,
    UPDATE_SOURCE_LABELS,
    UPDATE_SOURCES,
    Settings,
)
from ..core.backend import BackendError, OperationBackend
from ..version import (
    APP_NAME,
    COPYRIGHT,
    GITHUB_URL,
    LICENSE_NAME,
    RELEASES_URL,
    __version__,
)
from . import theme
from .widgets import HoverButton

HELP_TEXT = """
【快速开始】

  1. 在“操作计划”区域选择操作类型（单击 / 双击 / 右键 / 移动 / 按下 / 释放 / 延迟）。
  2. 坐标类操作填写 X / Y；延迟操作填写秒数。
  3. 点击行尾「⌖」或顶部「⌖ 获取坐标」，把鼠标停在目标位置，静止片刻后点「使用此坐标」。
  4. 点击「＋」新增操作行，按顺序从上到下执行。
  5. 点击「▶ 执行」运行一次；点击「重复」可设置循环次数。
  6. 「保存」把计划存为 .txt 文本，「打开」可以恢复。

【七种操作】

  • 单击    在 (X, Y) 点击鼠标左键
  • 双击    在 (X, Y) 双击鼠标左键
  • 右键    在 (X, Y) 点击鼠标右键
  • 移动    把鼠标移动到 (X, Y)，时长由「鼠标移动时长」决定
  • 按下    在 (X, Y) 按住鼠标左键不放（拖拽起点）
  • 释放    松开鼠标左键（拖拽终点）
  • 延迟    等待指定秒数

【计划文件格式】

  多个操作以空格分隔，格式与旧版 NekoClick 完全兼容：

    cl(x,y)   单击          dc(x,y)   双击
    rc(x,y)   右键          mv(x,y)   移动
    pd(x,y)   按下          rl()      释放
    dl(秒数)  延迟

  示例：

    cl(100,200) dl(0.5) mv(500,300) rl()

  支持换行、参数内空格与 # 行内注释，例如：

    cl(100, 200)   # 打开菜单
    dl(0.3)

  安卓版使用同一套文本格式，并额外支持 lp（长按）、sw（滑动）、
  bk/hm/rn（返回/主页/最近任务）；不支持的 rc/mv/pd/rl 会在导入时跳过。

【设置说明】

  • 捕获静止时间：鼠标静止多久后判定“已捕获”，默认 1.0 秒。
  • 操作间隔：每两个操作之间的等待时间，默认 0.3 秒。
  • 鼠标移动时长：仅“移动”操作使用的动画时长，默认 0.2 秒。
  • 失效保护：开启后，把鼠标移到屏幕左上角即可立即中止执行。
  • 自动检查更新：启动后每天最多检查一次，使用 GitHub 官方与镜像多源。

【快捷键】

  Ctrl+N 新建计划      Ctrl+O 打开计划      Ctrl+S 保存计划
  F5 执行              Ctrl+F5 重复执行     Esc 停止
  Ctrl+, 偏好设置      F1 帮助

【安全提示】

  • 自动点击会控制真实鼠标，请勿在网银、支付等敏感界面无人值守运行。
  • 执行前确认目标窗口已就绪；可按 Esc 或把鼠标甩到左上角立即停止。
  • 坐标必须在当前屏幕分辨率范围内，否则该条操作会被跳过并在结束时汇总提示。

【常见问题】

  • 提示“无法加载 PyAutoGUI”：请安装依赖，或使用安装版。
  • 检查更新失败：可在「偏好设置 → 更新源」切换“仅 GitHub 官方 / 仅镜像加速”。
  • 安卓版如何安装：下载 APK 后允许“安装未知应用”，并在系统设置中开启
    NekoClick 的无障碍服务。
"""


def center_window(
    window: tk.Toplevel, width: int, height: int, parent: tk.Misc | None = None
) -> None:
    window.update_idletasks()
    if parent is not None and parent.winfo_exists():
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = max(0, px + (pw - width) // 2)
        y = max(0, py + (ph - height) // 2)
    else:
        x = max(0, (window.winfo_screenwidth() - width) // 2)
        y = max(0, (window.winfo_screenheight() - height) // 2)
    window.geometry(f"{width}x{height}+{x}+{y}")


class _BaseDialog(tk.Toplevel):
    def __init__(self, parent: tk.Misc, title: str, width: int, height: int):
        super().__init__(parent, bg=theme.BG)
        self.title(title)
        self.configure(bg=theme.BG)
        self.resizable(False, False)
        self.transient(parent)
        center_window(self, width, height, parent)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda _e: self.close())
        self.after(10, self._grab)

    def _grab(self) -> None:
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def close(self) -> None:
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()


class SettingsDialog(_BaseDialog):
    """偏好设置对话框。"""

    def __init__(self, parent: tk.Misc, settings: Settings, on_save: Callable[[Settings], None]):
        super().__init__(parent, "偏好设置", 600, 620)
        self._settings = settings.copy()
        self._on_save = on_save
        self._vars: dict[str, tk.StringVar] = {}
        self._bool_vars: dict[str, tk.BooleanVar] = {}
        self._build()
        self._load_values(settings)

    def _build(self) -> None:
        header = tk.Frame(self, bg=theme.BG)
        header.pack(fill="x", padx=26, pady=(20, 8))
        tk.Label(
            header,
            text="偏好设置",
            bg=theme.BG,
            fg=theme.TEXT,
            font=theme.ui_font(16, True),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            header,
            text="调整执行节奏、更新方式与安全选项",
            bg=theme.BG,
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(9),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        body = tk.Frame(self, bg=theme.BG)
        body.pack(fill="both", expand=True, padx=26, pady=8)

        self._section(body, "运行节奏")
        self._number_row(body, "capture_still_seconds", "捕获静止时间", "秒", "0.1 – 30")
        self._number_row(body, "operation_interval", "操作间隔", "秒", "0 – 10")
        self._number_row(body, "move_duration", "鼠标移动时长", "秒", "0 – 5")
        self._number_row(body, "repeat_count", "默认重复次数", "次", "1 – 9999")

        self._section(body, "安全检查")
        check = ttk.Checkbutton(
            body,
            text="启用失效保护（鼠标移到屏幕左上角立即中止）",
            variable=self._bool_vars.setdefault("failsafe", tk.BooleanVar()),
            style="Neko.TCheckbutton",
        )
        check.pack(anchor="w", padx=4, pady=(2, 6))

        self._section(body, "自动更新")
        ttk.Checkbutton(
            body,
            text="启动时自动检查更新（每 24 小时最多一次）",
            variable=self._bool_vars.setdefault("auto_check_updates", tk.BooleanVar()),
            style="Neko.TCheckbutton",
        ).pack(anchor="w", padx=4, pady=(2, 10))

        source_row = tk.Frame(body, bg=theme.BG)
        source_row.pack(fill="x", padx=4, pady=(0, 8))
        tk.Label(
            source_row,
            text="更新源",
            bg=theme.BG,
            fg=theme.TEXT,
            font=theme.ui_font(10),
            width=14,
            anchor="w",
        ).pack(side="left")
        self._source_var = tk.StringVar()
        self._source_combo = ttk.Combobox(
            source_row,
            textvariable=self._source_var,
            values=[UPDATE_SOURCE_LABELS[key] for key in UPDATE_SOURCES],
            state="readonly",
            width=30,
            font=theme.ui_font(9),
        )
        self._source_combo.pack(side="left")

        tk.Label(
            body,
            text="自动模式会优先尝试 gh-proxy / jsDelivr 等镜像，再回退到 GitHub 官方。",
            bg=theme.BG,
            fg=theme.TEXT_FAINT,
            font=theme.ui_font(8),
            anchor="w",
        ).pack(fill="x", padx=4, pady=(0, 4))

        self._error_label = tk.Label(
            body,
            text="",
            bg=theme.BG,
            fg=theme.DANGER,
            font=theme.ui_font(9),
            anchor="w",
        )
        self._error_label.pack(fill="x", padx=4, pady=(8, 0))

        footer = tk.Frame(self, bg=theme.BG)
        footer.pack(fill="x", padx=26, pady=(4, 20))
        HoverButton(
            footer, "恢复默认", self._restore_defaults, kind="ghost", bold=False
        ).pack(side="left")
        HoverButton(footer, "保存", self._save, kind="primary").pack(side="right")
        HoverButton(footer, "取消", self.close, kind="ghost", bold=False).pack(
            side="right", padx=(0, 8)
        )

    def _section(self, parent: tk.Misc, title: str) -> None:
        tk.Label(
            parent,
            text=title,
            bg=theme.BG,
            fg=theme.ACCENT,
            font=theme.ui_font(10, True),
            anchor="w",
        ).pack(fill="x", padx=4, pady=(12, 6))

    def _number_row(
        self, parent: tk.Misc, key: str, label: str, unit: str, hint: str
    ) -> None:
        row = tk.Frame(parent, bg=theme.BG)
        row.pack(fill="x", padx=4, pady=3)
        tk.Label(
            row,
            text=label,
            bg=theme.BG,
            fg=theme.TEXT,
            font=theme.ui_font(10),
            width=14,
            anchor="w",
        ).pack(side="left")
        var = tk.StringVar()
        self._vars[key] = var
        entry = ttk.Entry(row, textvariable=var, width=10, justify="center", font=theme.mono_font(10))
        entry.pack(side="left")
        tk.Label(
            row, text=unit, bg=theme.BG, fg=theme.TEXT_MUTED, font=theme.ui_font(9)
        ).pack(side="left", padx=(6, 10))
        tk.Label(
            row, text=hint, bg=theme.BG, fg=theme.TEXT_FAINT, font=theme.ui_font(8)
        ).pack(side="left")

    def _load_values(self, settings: Settings) -> None:
        self._vars["capture_still_seconds"].set(f"{settings.capture_still_seconds:g}")
        self._vars["operation_interval"].set(f"{settings.operation_interval:g}")
        self._vars["move_duration"].set(f"{settings.move_duration:g}")
        self._vars["repeat_count"].set(str(settings.repeat_count))
        self._bool_vars["failsafe"].set(settings.failsafe)
        self._bool_vars["auto_check_updates"].set(settings.auto_check_updates)
        self._source_var.set(
            UPDATE_SOURCE_LABELS.get(settings.update_source, UPDATE_SOURCE_LABELS["auto"])
        )

    def _restore_defaults(self) -> None:
        self._load_values(Settings())
        self._error_label.configure(text="已填入默认值，点击「保存」生效。")

    def _parse_float(self, key: str, label: str, low: float, high: float) -> float:
        raw = self._vars[key].get().strip()
        try:
            value = float(raw)
        except ValueError as exc:
            raise ValueError(f"{label}必须是数字") from exc
        if not low <= value <= high:
            raise ValueError(f"{label}需在 {low:g} – {high:g} 之间")
        return value

    def _parse_int(self, key: str, label: str, low: int, high: int) -> int:
        raw = self._vars[key].get().strip()
        try:
            value = int(raw)
        except ValueError as exc:
            raise ValueError(f"{label}必须是整数") from exc
        if not low <= value <= high:
            raise ValueError(f"{label}需在 {low} – {high} 之间")
        return value

    def _save(self) -> None:
        try:
            updated = Settings(
                capture_still_seconds=self._parse_float(
                    "capture_still_seconds",
                    "捕获静止时间",
                    MIN_STILL_SECONDS,
                    MAX_STILL_SECONDS,
                ),
                operation_interval=self._parse_float(
                    "operation_interval",
                    "操作间隔",
                    MIN_INTERVAL_SECONDS,
                    MAX_INTERVAL_SECONDS,
                ),
                move_duration=self._parse_float(
                    "move_duration", "鼠标移动时长", MIN_MOVE_SECONDS, MAX_MOVE_SECONDS
                ),
                repeat_count=self._parse_int(
                    "repeat_count", "默认重复次数", MIN_REPEAT, MAX_REPEAT
                ),
                failsafe=self._bool_vars["failsafe"].get(),
                auto_check_updates=self._bool_vars["auto_check_updates"].get(),
                update_source=next(
                    key
                    for key in UPDATE_SOURCES
                    if UPDATE_SOURCE_LABELS[key] == self._source_var.get()
                ),
                last_update_check=self._settings.last_update_check,
                skipped_version=self._settings.skipped_version,
                overlay_enabled=self._settings.overlay_enabled,
            ).validate()
        except (ValueError, StopIteration) as exc:
            self._error_label.configure(text=str(exc))
            return
        self.close()
        self._on_save(updated)


class RepeatDialog(_BaseDialog):
    """设置重复执行次数。"""

    def __init__(self, parent: tk.Misc, default: int, on_start: Callable[[int], None]):
        super().__init__(parent, "重复执行", 380, 240)
        self._on_start = on_start
        self._var = tk.StringVar(value=str(default))
        self._error = tk.Label(
            self, text="", bg=theme.BG, fg=theme.DANGER, font=theme.ui_font(9)
        )

        tk.Label(
            self,
            text="重复执行",
            bg=theme.BG,
            fg=theme.TEXT,
            font=theme.ui_font(14, True),
        ).pack(pady=(24, 4))
        tk.Label(
            self,
            text="整份计划按顺序循环执行的次数",
            bg=theme.BG,
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(9),
        ).pack()
        row = tk.Frame(self, bg=theme.BG)
        row.pack(pady=16)
        ttk.Entry(row, textvariable=self._var, width=10, justify="center", font=theme.mono_font(12)).pack(side="left")
        tk.Label(row, text="次", bg=theme.BG, fg=theme.TEXT_MUTED, font=theme.ui_font(10)).pack(
            side="left", padx=6
        )
        self._error.pack()
        buttons = tk.Frame(self, bg=theme.BG)
        buttons.pack(pady=(10, 20))
        HoverButton(buttons, "开始", self._start, kind="primary").pack(side="left", padx=6)
        HoverButton(buttons, "取消", self.close, kind="ghost", bold=False).pack(side="left", padx=6)
        self.bind("<Return>", lambda _e: self._start())

    def _start(self) -> None:
        raw = self._var.get().strip()
        try:
            count = int(raw)
        except ValueError:
            self._error.configure(text="请输入整数次数")
            return
        if not MIN_REPEAT <= count <= MAX_REPEAT:
            self._error.configure(text=f"次数需在 {MIN_REPEAT} – {MAX_REPEAT} 之间")
            return
        self.close()
        self._on_start(count)


class PositionCaptureDialog(_BaseDialog):
    """实时显示鼠标坐标，静止达到阈值后自动标记为已捕获。"""

    POLL_MS = 40

    def __init__(
        self,
        parent: tk.Misc,
        backend: OperationBackend,
        still_seconds: float,
        on_apply: Callable[[int, int], None],
    ):
        super().__init__(parent, "获取鼠标位置", 460, 330)
        self._backend = backend
        self._still_seconds = max(0.1, float(still_seconds))
        self._on_apply = on_apply
        self._last = (0, 0)
        self._still_since = time.monotonic()
        self._captured = False
        self._closed = False
        self._build()
        self.after(self.POLL_MS, self._poll)

    def _build(self) -> None:
        tk.Label(
            self,
            text="⌖ 获取鼠标位置",
            bg=theme.BG,
            fg=theme.TEXT,
            font=theme.ui_font(14, True),
        ).pack(pady=(20, 4))
        tk.Label(
            self,
            text=f"把鼠标停在目标位置并保持静止 {self._still_seconds:g} 秒",
            bg=theme.BG,
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(9),
        ).pack()
        coords = tk.Frame(self, bg=theme.CARD)
        coords.pack(pady=16, ipadx=24, ipady=10)
        self._x_label = tk.Label(
            coords, text="X  —", bg=theme.CARD, fg=theme.ACCENT, font=theme.mono_font(20, True)
        )
        self._x_label.pack(side="left", padx=16)
        self._y_label = tk.Label(
            coords, text="Y  —", bg=theme.CARD, fg=theme.ACCENT, font=theme.mono_font(20, True)
        )
        self._y_label.pack(side="left", padx=16)

        self._progress = ttk.Progressbar(
            self, orient="horizontal", mode="determinate", maximum=100,
            style="Neko.Horizontal.TProgressbar", length=360,
        )
        self._progress.pack(pady=(0, 8))
        self._status = tk.Label(
            self,
            text="正在读取鼠标位置…",
            bg=theme.BG,
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(9),
        )
        self._status.pack()

        buttons = tk.Frame(self, bg=theme.BG)
        buttons.pack(pady=18)
        self._apply_button = HoverButton(buttons, "使用此坐标", self._apply, kind="primary")
        self._apply_button.pack(side="left", padx=6)
        HoverButton(buttons, "重新计时", self._reset, kind="ghost", bold=False).pack(
            side="left", padx=6
        )
        HoverButton(buttons, "取消", self.close, kind="ghost", bold=False).pack(
            side="left", padx=6
        )

    def _poll(self) -> None:
        if self._closed or not self.winfo_exists():
            return
        try:
            x, y = self._backend.position()
        except BackendError as exc:
            self._status.configure(text=f"无法读取鼠标位置：{exc}", fg=theme.DANGER)
            self.after(self.POLL_MS, self._poll)
            return

        if (x, y) != self._last:
            self._last = (x, y)
            self._still_since = time.monotonic()
            self._captured = False
            self._apply_button.set_text("使用此坐标")
        self._x_label.configure(text=f"X  {x}")
        self._y_label.configure(text=f"Y  {y}")

        elapsed = time.monotonic() - self._still_since
        ratio = min(1.0, elapsed / self._still_seconds)
        self._progress["value"] = ratio * 100
        if ratio >= 1.0 and not self._captured:
            self._captured = True
            self._status.configure(text="已捕获，点击「使用此坐标」填入", fg=theme.SUCCESS)
        elif not self._captured:
            self._status.configure(
                text=f"保持静止… {elapsed:.1f} / {self._still_seconds:g} 秒",
                fg=theme.TEXT_MUTED,
            )
        self.after(self.POLL_MS, self._poll)

    def _reset(self) -> None:
        self._still_since = time.monotonic()
        self._captured = False
        self._progress["value"] = 0
        self._status.configure(text="已重新计时", fg=theme.TEXT_MUTED)

    def _apply(self) -> None:
        x, y = self._last
        callback = self._on_apply
        self.close()
        callback(x, y)

    def close(self) -> None:
        self._closed = True
        super().close()


class HelpDialog(_BaseDialog):
    def __init__(self, parent: tk.Misc):
        super().__init__(parent, "使用帮助 — NekoClick", 780, 660)
        header = tk.Frame(self, bg=theme.BG)
        header.pack(fill="x", padx=24, pady=(18, 6))
        tk.Label(
            header,
            text="NekoClick 使用帮助",
            bg=theme.BG,
            fg=theme.TEXT,
            font=theme.ui_font(16, True),
        ).pack(anchor="w")
        tk.Label(
            header,
            text=f"版本 {__version__} · Windows 桌面端",
            bg=theme.BG,
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(9),
        ).pack(anchor="w", pady=(2, 0))

        container = tk.Frame(self, bg=theme.BORDER, padx=1, pady=1)
        container.pack(fill="both", expand=True, padx=24, pady=8)
        text = tk.Text(
            container,
            wrap="word",
            font=theme.ui_font(10),
            bg=theme.CARD,
            fg=theme.TEXT,
            relief="flat",
            padx=18,
            pady=14,
            spacing1=2,
            spacing3=4,
            insertbackground=theme.ACCENT,
        )
        scrollbar = ttk.Scrollbar(
            container, orient="vertical", command=text.yview, style="Neko.TScrollbar"
        )
        text.configure(yscrollcommand=scrollbar.set)
        text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        text.tag_configure("title", font=theme.ui_font(12, True), foreground=theme.ACCENT,
                           spacing1=10, spacing3=6)
        text.tag_configure("body", font=theme.ui_font(10), lmargin1=4, lmargin2=16)
        text.tag_configure("code", font=theme.mono_font(9), background="#F1F5FA",
                           lmargin1=18, lmargin2=18)
        for line in HELP_TEXT.splitlines():
            stripped = line.strip()
            if trimmed_heading(stripped):
                text.insert("end", stripped + "\n", "title")
            elif not stripped:
                text.insert("end", "\n", "body")
            else:
                text.insert("end", line + "\n", "body")
        text.configure(state="disabled")

        footer = tk.Frame(self, bg=theme.BG)
        footer.pack(fill="x", padx=24, pady=(0, 16))
        HoverButton(footer, "关闭", self.close, kind="primary").pack(side="right")


def trimmed_heading(line: str) -> bool:
    return line.startswith("【") and line.endswith("】")


class AboutDialog(_BaseDialog):
    def __init__(self, parent: tk.Misc):
        super().__init__(parent, f"关于 {APP_NAME}", 480, 420)
        tk.Label(
            self,
            text="🐱",
            bg=theme.BG,
            font=theme.ui_font(30),
        ).pack(pady=(22, 0))
        tk.Label(
            self,
            text=APP_NAME,
            bg=theme.BG,
            fg=theme.ACCENT,
            font=theme.ui_font(22, True),
        ).pack()
        tk.Label(
            self,
            text="轻量级自动鼠标点击器",
            bg=theme.BG,
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(10),
        ).pack(pady=(2, 4))
        tk.Label(
            self,
            text=f"版本 {__version__}",
            bg=theme.BG,
            fg=theme.TEXT,
            font=theme.mono_font(11, True),
        ).pack()

        info = tk.Frame(self, bg=theme.CARD)
        info.pack(fill="x", padx=34, pady=14, ipady=10)
        lines = [
            ("桌面端", "Python + tkinter + PyAutoGUI"),
            ("安卓端", "Kotlin + Jetpack Compose + AccessibilityService"),
            (
                "运行环境",
                f"Python {platform.python_version()} · Tk {tk.TkVersion} · "
                f"{'打包版' if getattr(sys, 'frozen', False) else '源码版'}",
            ),
            ("许可证", LICENSE_NAME),
        ]
        for label, value in lines:
            row = tk.Frame(info, bg=theme.CARD)
            row.pack(fill="x", padx=14, pady=2)
            tk.Label(
                row, text=label, bg=theme.CARD, fg=theme.TEXT_MUTED,
                font=theme.ui_font(9), width=7, anchor="w",
            ).pack(side="left")
            tk.Label(
                row, text=value, bg=theme.CARD, fg=theme.TEXT,
                font=theme.ui_font(9), anchor="w",
            ).pack(side="left")

        link = tk.Label(
            self,
            text=GITHUB_URL,
            bg=theme.BG,
            fg=theme.ACCENT,
            font=theme.ui_font(9, True),
            cursor="hand2",
        )
        link.pack()
        link.bind("<Button-1>", lambda _e: webbrowser.open(GITHUB_URL, new=2))

        tk.Label(
            self,
            text=COPYRIGHT,
            bg=theme.BG,
            fg=theme.TEXT_FAINT,
            font=theme.ui_font(8),
        ).pack(pady=(8, 0))

        buttons = tk.Frame(self, bg=theme.BG)
        buttons.pack(pady=16)
        HoverButton(
            buttons, "打开发布页", lambda: webbrowser.open(RELEASES_URL, new=2),
            kind="ghost", bold=False,
        ).pack(side="left", padx=6)
        HoverButton(buttons, "关闭", self.close, kind="primary").pack(side="left", padx=6)


def show_error(parent: tk.Misc, title: str, message: str) -> None:
    messagebox.showerror(title, message, parent=parent)
