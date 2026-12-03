"""NekoClick 主窗口。"""

from __future__ import annotations

import logging
import queue
import threading
import time
import tkinter as tk
from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from ..config import (
    MAX_REPEAT,
    Settings,
    load_settings,
    save_settings,
)
from ..core.backend import BackendError, OperationBackend, PyAutoGUIBackend
from ..core.executor import Executor, RunResult
from ..core.model import Operation, OperationError, OperationType, Plan
from ..core.plan_io import PLAN_FILE_TYPES, PlanFormatError
from ..core.plan_io import load as load_plan
from ..core.plan_io import save as save_plan
from ..paths import resource_path
from ..updater import CheckResult, UpdateChecker
from ..updater.dialog import UpdateDialog
from ..version import APP_NAME, GITHUB_URL, __version__
from . import theme
from .dialogs import (
    AboutDialog,
    HelpDialog,
    PositionCaptureDialog,
    RepeatDialog,
    SettingsDialog,
    center_window,
)
from .widgets import Card, HoverButton, OperationRow, ScrollableFrame

LOGGER = logging.getLogger(__name__)

WINDOW_WIDTH = 1180
WINDOW_HEIGHT = 790

STATUS_COLORS = {
    "normal": theme.TEXT_MUTED,
    "info": theme.ACCENT,
    "success": theme.SUCCESS,
    "warning": theme.WARNING,
    "danger": theme.DANGER,
}


class NekoClickApp(tk.Tk):
    """应用主窗口。

    参数 backend / checker_factory 用于测试注入，生产环境使用默认实现。
    """

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        backend: OperationBackend | None = None,
        checker_factory: Callable[[str], UpdateChecker] | None = None,
        auto_check: bool | None = None,
    ) -> None:
        super().__init__()
        self.settings = (settings or load_settings()).validate()
        self.backend = backend or PyAutoGUIBackend(self.settings.failsafe)
        self._checker_factory = checker_factory
        self._auto_check = (
            self.settings.auto_check_updates if auto_check is None else auto_check
        )

        self.rows: list[OperationRow] = []
        self.active_row: OperationRow | None = None
        self.current_path: Path | None = None
        self.dirty = False

        self._running = False
        self._stop_event = threading.Event()
        self._event_queue: queue.Queue = queue.Queue()
        self._worker: threading.Thread | None = None

        self._update_checking = False
        self._pending_update: CheckResult | None = None
        self._update_queue: queue.Queue = queue.Queue()

        self.title(f"{APP_NAME} — 自动鼠标点击器")
        self.minsize(1000, 660)
        self.configure(bg=theme.BG)
        theme.init_theme(self)
        self._apply_icon()
        self._build_layout()
        self._build_menu()
        self._bind_shortcuts()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._add_row(scroll_to=False)
        self._update_plan_header()
        self._update_title()
        self._set_status("就绪")
        center_window(self, WINDOW_WIDTH, WINDOW_HEIGHT, None)

        if self._auto_check:
            self.after(900, self._auto_update_check)

    # ------------------------------------------------------------------
    # 构建界面
    # ------------------------------------------------------------------
    def _apply_icon(self) -> None:
        try:
            icon = resource_path("nekoclick_icon.ico")
            if icon.is_file():
                self.iconbitmap(default=str(icon))
        except tk.TclError:
            pass
        try:
            png = resource_path("nekoclick_icon.png")
            if png.is_file():
                self._icon_photo = tk.PhotoImage(file=str(png))
                self.iconphoto(True, self._icon_photo)
        except tk.TclError:
            pass

    def _build_layout(self) -> None:
        shell = tk.Frame(self, bg=theme.BG)
        shell.pack(fill="both", expand=True)
        shell.grid_rowconfigure(2, weight=1)
        shell.grid_columnconfigure(0, weight=1)

        self._build_header(shell).grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 8))
        self._build_toolbar(shell).grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 8))
        self._build_plan_card(shell).grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 10))
        self._build_status_bar(shell).grid(row=3, column=0, sticky="ew")

    def _build_header(self, parent: tk.Misc) -> tk.Widget:
        card = Card(parent)
        body = card.body
        left = tk.Frame(body, bg=theme.CARD)
        left.pack(side="left", padx=18, pady=13)
        title_row = tk.Frame(left, bg=theme.CARD)
        title_row.pack(anchor="w")
        tk.Label(
            title_row,
            text="🐱 NekoClick",
            bg=theme.CARD,
            fg=theme.ACCENT,
            font=theme.ui_font(17, True),
        ).pack(side="left")
        self._version_chip = tk.Label(
            title_row,
            text=f"v{__version__}",
            bg=theme.ACCENT_SOFT,
            fg=theme.ACCENT,
            font=theme.mono_font(9, True),
            padx=8,
            pady=2,
        )
        self._version_chip.pack(side="left", padx=(10, 0))
        tk.Label(
            left,
            text="自动鼠标点击器 · 计划编排 · 多源自动更新",
            bg=theme.CARD,
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(9),
        ).pack(anchor="w", pady=(3, 0))

        right = tk.Frame(body, bg=theme.CARD)
        right.pack(side="right", padx=18, pady=13)
        self.update_button = HoverButton(
            right,
            "检查更新",
            self._manual_update_check,
            kind="ghost",
            font_size=9,
            padx=12,
            pady=5,
            bold=False,
        )
        self.update_button.pack(side="right")
        self._update_badge = tk.Label(
            right,
            text="",
            bg=theme.WARNING,
            fg="#FFFFFF",
            font=theme.ui_font(9, True),
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self._update_badge.bind("<Button-1>", lambda _e: self._manual_update_check())
        return card

    def _build_toolbar(self, parent: tk.Misc) -> tk.Widget:
        card = Card(parent)
        body = card.body
        left = tk.Frame(body, bg=theme.CARD)
        left.pack(side="left", padx=14, pady=10)

        self.run_button = HoverButton(
            left, "▶ 执行", self._run_once, kind="success", font_size=10, padx=16
        )
        self.run_button.pack(side="left", padx=(0, 6))
        self.repeat_button = HoverButton(
            left, "重复执行", self._run_repeat, kind="warning", font_size=10, padx=14
        )
        self.repeat_button.pack(side="left", padx=(0, 6))
        self.stop_button = HoverButton(
            left, "■ 停止", self._stop_execution, kind="danger", font_size=10, padx=14
        )
        self.stop_button.pack(side="left", padx=(0, 10))
        self.stop_button.set_enabled(False)

        tk.Frame(left, bg=theme.BORDER, width=1, height=24).pack(
            side="left", padx=(0, 10), fill="y"
        )
        self.capture_button = HoverButton(
            left, "获取坐标", self._capture_position, kind="soft", font_size=9,
            padx=12, pady=6, bold=False,
        )
        self.capture_button.pack(side="left")

        right = tk.Frame(body, bg=theme.CARD)
        right.pack(side="right", padx=14, pady=10)
        self.clear_button = HoverButton(
            right, "清空", self._clear_plan, kind="ghost", font_size=9, padx=12,
            pady=6, bold=False,
        )
        self.clear_button.pack(side="right")
        self.open_button = HoverButton(
            right, "打开", self._open_plan, kind="ghost", font_size=9, padx=12,
            pady=6, bold=False,
        )
        self.open_button.pack(side="right", padx=(0, 6))
        self.save_button = HoverButton(
            right, "保存", self._save_plan, kind="ghost", font_size=9, padx=12,
            pady=6, bold=False,
        )
        self.save_button.pack(side="right", padx=(0, 6))
        return card

    def _build_plan_card(self, parent: tk.Misc) -> tk.Widget:
        card = Card(parent)
        body = card.body
        head = tk.Frame(body, bg=theme.CARD)
        head.pack(fill="x", padx=16, pady=(12, 10))
        tk.Label(
            head,
            text="操作计划",
            bg=theme.CARD,
            fg=theme.TEXT,
            font=theme.ui_font(12, True),
        ).pack(side="left")
        self._count_label = tk.Label(
            head,
            text="0 个操作",
            bg=theme.CARD_ALT,
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(8),
            padx=8,
            pady=2,
        )
        self._count_label.pack(side="left", padx=(10, 0))
        tk.Label(
            head,
            text="从上到下依次执行；参数为空的行不会被保存或执行",
            bg=theme.CARD,
            fg=theme.TEXT_FAINT,
            font=theme.ui_font(8),
        ).pack(side="left", padx=(12, 0))
        self.add_button = HoverButton(
            head,
            "＋ 添加操作",
            self._add_row_clicked,
            kind="soft",
            font_size=9,
            padx=12,
            pady=5,
            bold=False,
        )
        self.add_button.pack(side="right")

        tk.Frame(body, bg=theme.BORDER, height=1).pack(fill="x")
        self.scroll = ScrollableFrame(body, bg=theme.BG)
        self.scroll.pack(fill="both", expand=True, padx=10, pady=10)
        return card

    def _build_status_bar(self, parent: tk.Misc) -> tk.Widget:
        bar = tk.Frame(parent, bg="#E7EDF5", height=34)
        bar.pack_propagate(False)
        self._status_label = tk.Label(
            bar,
            text="就绪",
            bg="#E7EDF5",
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(9),
            anchor="w",
        )
        self._status_label.pack(side="left", padx=16)

        tk.Label(
            bar,
            text=f"v{__version__}",
            bg="#E7EDF5",
            fg=theme.TEXT_FAINT,
            font=theme.mono_font(8),
        ).pack(side="right", padx=16)

        self._progress = ttk.Progressbar(
            bar,
            orient="horizontal",
            mode="determinate",
            maximum=100,
            value=0,
            length=180,
            style="Neko.Horizontal.TProgressbar",
        )
        self._progress.pack(side="right", padx=(0, 16), pady=14)
        return bar

    def _build_menu(self) -> None:
        menubar = tk.Menu(self, font=theme.ui_font(9))
        file_menu = tk.Menu(menubar, tearoff=0, font=theme.ui_font(9))
        file_menu.add_command(label="新建计划", accelerator="Ctrl+N", command=self._new_plan)
        file_menu.add_command(label="打开计划…", accelerator="Ctrl+O", command=self._open_plan)
        file_menu.add_command(label="保存计划", accelerator="Ctrl+S", command=self._save_plan)
        file_menu.add_command(
            label="另存为…", accelerator="Ctrl+Shift+S", command=lambda: self._save_plan(force_dialog=True)
        )
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self._on_close)
        menubar.add_cascade(label="文件", menu=file_menu)

        run_menu = tk.Menu(menubar, tearoff=0, font=theme.ui_font(9))
        run_menu.add_command(label="执行一次", accelerator="F5", command=self._run_once)
        run_menu.add_command(
            label="重复执行…", accelerator="Ctrl+F5", command=self._run_repeat
        )
        run_menu.add_command(label="停止", accelerator="Esc", command=self._stop_execution)
        menubar.add_cascade(label="运行", menu=run_menu)

        settings_menu = tk.Menu(menubar, tearoff=0, font=theme.ui_font(9))
        settings_menu.add_command(
            label="偏好设置…", accelerator="Ctrl+,", command=self._open_settings
        )
        settings_menu.add_command(label="恢复默认设置", command=self._reset_settings)
        menubar.add_cascade(label="设置", menu=settings_menu)

        help_menu = tk.Menu(menubar, tearoff=0, font=theme.ui_font(9))
        help_menu.add_command(label="使用帮助", accelerator="F1", command=self._show_help)
        help_menu.add_command(label="检查更新", command=self._manual_update_check)
        help_menu.add_command(
            label="GitHub 项目主页", command=lambda: self._open_url(GITHUB_URL)
        )
        help_menu.add_separator()
        help_menu.add_command(label="关于 NekoClick", command=self._show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)
        self.configure(menu=menubar)

    def _bind_shortcuts(self) -> None:
        self.bind_all("<Control-n>", lambda _e: self._new_plan())
        self.bind_all("<Control-N>", lambda _e: self._new_plan())
        self.bind_all("<Control-o>", lambda _e: self._open_plan())
        self.bind_all("<Control-O>", lambda _e: self._open_plan())
        self.bind_all("<Control-s>", lambda _e: self._save_plan())
        self.bind_all("<Control-S>", lambda _e: self._save_plan())
        self.bind_all("<Control-Shift-S>", lambda _e: self._save_plan(force_dialog=True))
        self.bind_all("<F5>", lambda _e: self._run_once())
        self.bind_all("<Control-F5>", lambda _e: self._run_repeat())
        self.bind_all("<Escape>", lambda _e: self._stop_execution())
        self.bind_all("<F1>", lambda _e: self._show_help())
        self.bind_all("<Control-comma>", lambda _e: self._open_settings())

    # ------------------------------------------------------------------
    # 操作行
    # ------------------------------------------------------------------
    def _add_row(self, operation: Operation | None = None, index: int | None = None,
                 *, scroll_to: bool = True) -> OperationRow:
        row = OperationRow(
            self.scroll.inner,
            number=len(self.rows) + 1,
            on_change=self._on_plan_changed,
            on_delete=self._delete_row,
            on_move=self._move_row,
            on_duplicate=self._duplicate_row,
            on_capture=self._capture_for_row,
            on_focus=self._on_row_focus,
        )
        if operation is not None:
            try:
                row.set_operation(operation)
            except OperationError:
                pass
        if index is None:
            self.rows.append(row)
        else:
            index = max(0, min(len(self.rows), index))
            self.rows.insert(index, row)
        self._relayout_rows()
        self._update_plan_header()
        if scroll_to:
            self.after(30, lambda: self.scroll.canvas.yview_moveto(1.0))
        return row

    def _add_row_clicked(self) -> None:
        if self._running:
            return
        self._add_row()
        self._on_plan_changed()

    def _relayout_rows(self) -> None:
        for index, row in enumerate(self.rows, start=1):
            row.set_number(index)
            row.pack_forget()
            row.pack(fill="x", padx=6, pady=(0, 6))

    def _delete_row(self, row: OperationRow) -> None:
        if self._running or row not in self.rows:
            return
        if len(self.rows) == 1:
            row.set_operation(Operation(OperationType.CLICK))
            self._on_plan_changed()
            self._set_status("至少保留一个操作行，已重置为「单击」", "warning")
            return
        index = self.rows.index(row)
        self.rows.remove(row)
        row.destroy()
        if self.active_row is row:
            self.active_row = None
        self._relayout_rows()
        self._update_plan_header()
        self._on_plan_changed()
        if self.rows:
            self._on_row_focus(self.rows[min(index, len(self.rows) - 1)])

    def _move_row(self, row: OperationRow, offset: int) -> None:
        if self._running or row not in self.rows:
            return
        index = self.rows.index(row)
        target = max(0, min(len(self.rows) - 1, index + offset))
        if target == index:
            return
        self.rows.pop(index)
        self.rows.insert(target, row)
        self._relayout_rows()
        self._on_plan_changed()
        self._on_row_focus(row)

    def _duplicate_row(self, row: OperationRow) -> None:
        if self._running or row not in self.rows:
            return
        try:
            operation = row.get_operation()
        except OperationError as exc:
            row.flash_error()
            self._set_status(f"无法复制：{exc}", "danger")
            return
        index = self.rows.index(row)
        self._add_row(operation.copy(), index + 1)
        self._on_plan_changed()

    def _on_row_focus(self, row: OperationRow) -> None:
        self.active_row = row
        for candidate in self.rows:
            candidate.configure(
                bg=theme.ACCENT if candidate is row else theme.BORDER
            )

    def _on_plan_changed(self) -> None:
        self.dirty = True
        self._update_title()
        self._update_plan_header()
        self._set_status("计划已修改", "normal")

    def _update_plan_header(self) -> None:
        count = len(self.rows)
        self._count_label.configure(text=f"{count} 个操作")

    def _update_title(self) -> None:
        name = self.current_path.name if self.current_path else "未命名计划"
        star = " *" if self.dirty else ""
        self.title(f"{APP_NAME} — {name}{star}")

    # ------------------------------------------------------------------
    # 计划读写
    # ------------------------------------------------------------------
    def _collect_plan(self) -> tuple[Plan, list[str]]:
        plan = Plan()
        errors: list[str] = []
        for row in self.rows:
            try:
                plan.add(row.get_operation())
            except OperationError as exc:
                errors.append(f"第 {row.number} 行：{exc}")
        return plan, errors

    def _confirm_discard(self) -> bool:
        if not self.dirty:
            return True
        return messagebox.askyesno(
            "放弃未保存的修改？",
            "当前计划尚未保存，继续操作会丢失修改。确定继续吗？",
            parent=self,
        )

    def _new_plan(self) -> None:
        if self._running or not self._confirm_discard():
            return
        for row in self.rows:
            row.destroy()
        self.rows.clear()
        self.active_row = None
        self.current_path = None
        self.dirty = False
        self._add_row(scroll_to=False)
        self._update_title()
        self._update_plan_header()
        self._set_status("已新建空白计划", "normal")

    def _clear_plan(self) -> None:
        if self._running:
            return
        if not messagebox.askyesno(
            "清空计划", "确定清空全部操作吗？此操作不可撤销。", parent=self
        ):
            return
        for row in self.rows:
            row.destroy()
        self.rows.clear()
        self.active_row = None
        self._add_row(scroll_to=False)
        self._on_plan_changed()
        self._set_status("已清空计划", "normal")

    def _open_plan(self) -> None:
        if self._running or not self._confirm_discard():
            return
        path = filedialog.askopenfilename(
            parent=self,
            title="打开计划",
            filetypes=PLAN_FILE_TYPES,
            initialdir=str(self.current_path.parent) if self.current_path else None,
        )
        if not path:
            return
        try:
            plan = load_plan(path)
        except PlanFormatError as exc:
            messagebox.showerror("无法打开计划", str(exc), parent=self)
            self._set_status("打开计划失败", "danger")
            return
        self._rebuild_rows(plan)
        self.current_path = Path(path)
        self.dirty = False
        self._update_title()
        self._set_status(f"已打开 {Path(path).name}（{len(plan)} 个操作）", "success")

    def _rebuild_rows(self, plan: Plan) -> None:
        for row in self.rows:
            row.destroy()
        self.rows.clear()
        self.active_row = None
        if plan.is_empty:
            self._add_row(scroll_to=False)
        else:
            for operation in plan:
                self._add_row(operation, scroll_to=False)
        self._relayout_rows()
        self._update_plan_header()
        self.scroll.canvas.yview_moveto(0.0)

    def _save_plan(self, *, force_dialog: bool = False) -> None:
        if self._running:
            return
        plan, errors = self._collect_plan()
        if errors:
            self._flash_invalid_rows(errors)
            messagebox.showerror(
                "计划存在错误",
                "以下操作无法保存，请修正后再试：\n\n" + "\n".join(errors[:8]),
                parent=self,
            )
            return
        if plan.is_empty:
            messagebox.showinfo("提示", "计划为空，没有可保存的操作。", parent=self)
            return
        path = self.current_path
        if force_dialog or path is None:
            chosen = filedialog.asksaveasfilename(
                parent=self,
                title="保存计划",
                defaultextension=".txt",
                filetypes=PLAN_FILE_TYPES,
                initialdir=str(path.parent) if path else None,
                initialfile=path.name if path else "nekoclick-plan.txt",
            )
            if not chosen:
                return
            path = Path(chosen)
        try:
            save_plan(plan, path)
        except OSError as exc:
            messagebox.showerror("保存失败", str(exc), parent=self)
            self._set_status("保存失败", "danger")
            return
        self.current_path = Path(path)
        self.dirty = False
        self._update_title()
        self._set_status(f"已保存到 {self.current_path.name}", "success")

    def _flash_invalid_rows(self, errors: list[str]) -> None:
        for row in self.rows:
            try:
                row.get_operation()
            except OperationError:
                row.flash_error()

    # ------------------------------------------------------------------
    # 坐标获取
    # ------------------------------------------------------------------
    def _capture_for_row(self, row: OperationRow) -> None:
        if self._running:
            return
        if not row.current_type.needs_position:
            messagebox.showinfo(
                "无需坐标", "当前操作是「延迟」或「释放」，不需要填写坐标。", parent=self
            )
            return
        self._open_capture(row)

    def _capture_position(self) -> None:
        if self._running:
            return
        row = self.active_row if self.active_row in self.rows else None
        if row is None or not row.current_type.needs_position:
            coord_rows = [item for item in self.rows if item.current_type.needs_position]
            if coord_rows:
                row = coord_rows[-1]
            elif self.rows:
                row = self.rows[-1]
        if row is None:
            messagebox.showinfo("提示", "请先添加一个操作。", parent=self)
            return
        if not row.current_type.needs_position:
            messagebox.showinfo(
                "无需坐标",
                "最后一行是「延迟」或「释放」，不需要坐标；"
                "请把要定位的行切换为坐标类操作。",
                parent=self,
            )
            return
        self._open_capture(row)

    def _open_capture(self, row: OperationRow) -> None:
        def apply(x: int, y: int) -> None:
            try:
                row.set_coordinates(x, y)
            except OperationError as exc:
                self._set_status(str(exc), "danger")
                return
            self._on_row_focus(row)
            self._set_status(f"已填入坐标 ({x}, {y})", "success")

        try:
            PositionCaptureDialog(
                self, self.backend, self.settings.capture_still_seconds, apply
            )
        except BackendError as exc:
            messagebox.showerror("无法获取位置", str(exc), parent=self)

    # ------------------------------------------------------------------
    # 执行
    # ------------------------------------------------------------------
    def _run_once(self) -> None:
        self._start_execution(1)

    def _run_repeat(self) -> None:
        if self._running:
            return
        RepeatDialog(
            self,
            self.settings.repeat_count,
            lambda count: self._start_execution(count),
        )

    def _start_execution(self, repeat: int) -> None:
        if self._running:
            return
        plan, errors = self._collect_plan()
        if errors:
            self._flash_invalid_rows(errors)
            messagebox.showerror(
                "无法执行",
                "以下操作参数不完整，请修正后再执行：\n\n" + "\n".join(errors[:8]),
                parent=self,
            )
            return
        if plan.is_empty:
            messagebox.showinfo("提示", "计划为空，请先添加操作。", parent=self)
            return

        repeat = max(1, min(MAX_REPEAT, int(repeat)))
        self.settings.repeat_count = repeat
        self._stop_event = threading.Event()
        self._event_queue = queue.Queue()
        self._set_running(True)
        self._progress["maximum"] = max(1, len(plan) * repeat)
        self._progress["value"] = 0
        self._set_status(
            f"正在执行 {len(plan)} 个操作 × {repeat} 轮（按 Esc 可停止）", "info"
        )
        self._worker = threading.Thread(
            target=self._execute_worker, args=(plan, repeat), daemon=True
        )
        self._worker.start()
        self.after(60, self._poll_execution)

    def _execute_worker(self, plan: Plan, repeat: int) -> None:
        try:
            executor = Executor(
                self.backend,
                interval=self.settings.operation_interval,
                move_duration=self.settings.move_duration,
                stop_event=self._stop_event,
            )
            executor.run(plan, repeat, on_event=self._event_queue.put)
        except Exception as exc:  # noqa: BLE001 - 后端异常需要反馈给用户
            LOGGER.exception("执行线程异常")
            self._event_queue.put(
                {"type": "crashed", "error": f"{type(exc).__name__}: {exc}"}
            )

    def _poll_execution(self) -> None:
        finished = False
        while True:
            try:
                event = self._event_queue.get_nowait()
            except queue.Empty:
                break
            kind = event.get("type")
            if kind == "round_start":
                if event["rounds"] > 1:
                    self._set_status(
                        f"第 {event['round']} / {event['rounds']} 轮", "info"
                    )
            elif kind == "operation":
                self._progress["value"] = event["completed"]
                prefix = (
                    f"第 {event['round']} 轮 · "
                    if event.get("rounds", 1) > 1
                    else ""
                )
                self._set_status(
                    f"{prefix}第 {event['index']} 个操作：{event['operation'].summary()}",
                    "info",
                )
            elif kind == "finished":
                finished = True
                self._finish_execution(event["result"])
            elif kind == "crashed":
                finished = True
                self._set_running(False)
                self._progress["value"] = 0
                self._set_status("执行失败", "danger")
                messagebox.showerror(
                    "执行失败", f"执行过程中出现异常：\n{event['error']}", parent=self
                )
        if not finished:
            self.after(60, self._poll_execution)

    def _finish_execution(self, result: RunResult) -> None:
        self._set_running(False)
        self._progress["value"] = 0
        color = "success" if result.ok else ("warning" if result.aborted else "danger")
        self._set_status(result.summary(), color)
        lines = [result.summary()]
        if result.errors:
            limit = 8
            lines.append("")
            lines.extend(result.errors[:limit])
            if len(result.errors) > limit:
                lines.append(f"… 还有 {len(result.errors) - limit} 条错误未显示")
        messagebox.showinfo(
            "已停止" if result.aborted else "执行完成",
            "\n".join(lines),
            parent=self,
        )

    def _stop_execution(self) -> None:
        if not self._running:
            return
        if not self._stop_event.is_set():
            self._stop_event.set()
            self._set_status("正在停止…", "warning")
            self.stop_button.set_enabled(False)

    def _set_running(self, running: bool) -> None:
        self._running = running
        for row in self.rows:
            row.set_editable(not running)
        for button in (
            self.run_button,
            self.repeat_button,
            self.capture_button,
            self.add_button,
            self.save_button,
            self.open_button,
            self.clear_button,
        ):
            button.set_enabled(not running)
        self.stop_button.set_enabled(running)
        self.run_button.set_text("▶ 执行中…" if running else "▶ 执行")
        self.configure(cursor="watch" if running else "")

    # ------------------------------------------------------------------
    # 设置与帮助
    # ------------------------------------------------------------------
    def _open_settings(self) -> None:
        if self._running:
            messagebox.showinfo("提示", "请先停止正在执行的操作。", parent=self)
            return
        SettingsDialog(self, self.settings, self._apply_settings)

    def _apply_settings(self, settings: Settings) -> None:
        self.settings = settings
        try:
            save_settings(settings)
        except OSError as exc:
            LOGGER.warning("保存设置失败：%s", exc)
        setter = getattr(self.backend, "set_failsafe", None)
        if callable(setter):
            setter(settings.failsafe)
        self._set_status("设置已保存", "success")

    def _reset_settings(self) -> None:
        if not messagebox.askyesno(
            "恢复默认设置", "确定恢复所有设置为默认值吗？", parent=self
        ):
            return
        self._apply_settings(Settings())

    def _show_help(self) -> None:
        HelpDialog(self)

    def _show_about(self) -> None:
        AboutDialog(self)

    def _open_url(self, url: str) -> None:
        import webbrowser

        webbrowser.open(url, new=2)

    # ------------------------------------------------------------------
    # 自动更新
    # ------------------------------------------------------------------
    def _auto_update_check(self) -> None:
        if not self.settings.auto_check_due():
            return
        self._start_update_check(manual=False)

    def _manual_update_check(self) -> None:
        if self._update_checking:
            return
        if self._pending_update is not None:
            self._show_update_dialog()
            return
        self._start_update_check(manual=True)

    def _show_update_dialog(self) -> None:
        if self._pending_update is None:
            return
        existing = getattr(self, "_update_dialog", None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            existing.focus_set()
            return
        self._update_dialog = UpdateDialog(
            self, self._pending_update, on_quit=self._quit_after_update
        )

    def _make_checker(self, mode: str) -> UpdateChecker:
        if self._checker_factory is not None:
            return self._checker_factory(mode)
        return UpdateChecker(__version__, mode=mode, platform="windows")

    def _start_update_check(self, *, manual: bool) -> None:
        if self._update_checking:
            return
        self._update_checking = True
        self.update_button.set_enabled(False)
        self.update_button.set_text("检查中…")
        if manual:
            self._set_status("正在检查更新…", "info")
        mode = self.settings.update_source

        def worker() -> None:
            try:
                result = self._make_checker(mode).check()
                self._update_queue.put(("ok", result))
            except Exception as exc:  # noqa: BLE001
                LOGGER.exception("检查更新失败")
                self._update_queue.put(("error", f"{type(exc).__name__}: {exc}"))

        threading.Thread(target=worker, daemon=True).start()
        self.after(80, lambda: self._poll_update_check(manual))

    def _poll_update_check(self, manual: bool) -> None:
        try:
            kind, payload = self._update_queue.get_nowait()
        except queue.Empty:
            self.after(80, lambda: self._poll_update_check(manual))
            return

        self._update_checking = False
        self.update_button.set_enabled(True)
        self.update_button.set_text("检查更新")
        self.settings.last_update_check = time.time()
        try:
            save_settings(self.settings)
        except OSError:
            pass

        if kind == "error":
            self._set_status("检查更新失败", "danger")
            if manual:
                messagebox.showerror(
                    "检查更新失败",
                    f"无法完成更新检查：\n{payload}\n\n"
                    "可在「偏好设置 → 更新源」中切换为镜像或官方源后重试。",
                    parent=self,
                )
            return

        result: CheckResult = payload
        if result.release is None:
            # 所有更新源都失败：不能误报“已是最新版本”
            self._set_status("检查更新失败：所有更新源都不可用", "danger")
            if manual:
                detail = "无法连接任何更新源，请检查网络或更换更新源。"
                if result.errors:
                    detail += "\n\n尝试情况：\n" + "\n".join(
                        f"· {name}：{message}"
                        for name, message in result.errors[:5]
                    )
                messagebox.showerror("检查更新失败", detail, parent=self)
            return

        if result.update_available:
            self._pending_update = result
            self._update_badge.configure(text=f"新版本 v{result.release.version}")
            self._update_badge.pack(side="right", padx=(0, 8))
            self._set_status(
                f"发现新版本 v{result.release.version}（当前 v{__version__}）", "warning"
            )
            if manual:
                self._show_update_dialog()
        else:
            self._set_status(f"已是最新版本 v{__version__}", "success")
            if manual:
                detail = result.summary()
                if result.errors:
                    detail += "\n\n部分更新源不可用：\n" + "\n".join(
                        f"· {name}：{message}"
                        for name, message in result.errors[:4]
                    )
                messagebox.showinfo("检查更新", detail, parent=self)

    # ------------------------------------------------------------------
    # 状态与生命周期
    # ------------------------------------------------------------------
    def _set_status(self, text: str, kind: str = "normal") -> None:
        self._status_label.configure(
            text=text, fg=STATUS_COLORS.get(kind, theme.TEXT_MUTED)
        )

    def _quit_after_update(self) -> None:
        try:
            save_settings(self.settings)
        except OSError:
            pass
        self._stop_event.set()
        self.after(200, self.destroy)

    def _on_close(self) -> None:
        if self._running:
            if not messagebox.askyesno(
                "正在执行",
                "操作仍在执行，退出会立即停止。确定退出吗？",
                parent=self,
            ):
                return
            self._stop_event.set()
        if self.dirty:
            if not messagebox.askyesno(
                "计划尚未保存",
                "当前计划有未保存的修改，确定退出吗？",
                parent=self,
            ):
                return
        try:
            save_settings(self.settings)
        except OSError:
            pass
        if self._worker is not None and self._worker.is_alive():
            self._worker.join(timeout=0.6)
        self.destroy()


def run() -> None:
    """启动应用（供入口脚本调用）。"""
    app = NekoClickApp()
    try:
        app.mainloop()
    except KeyboardInterrupt:
        app.destroy()
