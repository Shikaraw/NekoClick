"""可复用界面组件：悬浮按钮、卡片、滚动容器、操作行。"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from ..core.model import Operation, OperationError, OperationType
from . import theme

# 下拉框中的操作顺序（与 OperationType 定义一致）
TYPE_ORDER: tuple[OperationType, ...] = (
    OperationType.CLICK,
    OperationType.DOUBLE_CLICK,
    OperationType.RIGHT_CLICK,
    OperationType.MOVE,
    OperationType.PRESS_DOWN,
    OperationType.RELEASE,
    OperationType.DELAY,
)
TYPE_LABELS: tuple[str, ...] = tuple(item.label for item in TYPE_ORDER)


class HoverButton(tk.Button):
    """扁平风格按钮，带悬浮/按下配色与禁用态。"""

    PALETTE = {
        "primary": (theme.ACCENT, theme.ACCENT_HOVER, "#FFFFFF"),
        "success": (theme.SUCCESS, theme.SUCCESS_HOVER, "#FFFFFF"),
        "warning": (theme.WARNING, theme.WARNING_HOVER, "#FFFFFF"),
        "danger": (theme.DANGER, theme.DANGER_HOVER, "#FFFFFF"),
        "neutral": (theme.NEUTRAL, theme.NEUTRAL_HOVER, "#FFFFFF"),
        "ghost": (theme.CARD, "#EFF4FA", theme.TEXT),
        "soft": (theme.ACCENT_SOFT, "#D8E6F7", theme.ACCENT),
    }

    def __init__(
        self,
        master,
        text: str,
        command: Callable[[], None] | None = None,
        *,
        kind: str = "primary",
        font_size: int = 10,
        bold: bool = True,
        padx: int = 14,
        pady: int = 7,
        width: int | None = None,
        **kwargs,
    ) -> None:
        self._kind = kind if kind in self.PALETTE else "primary"
        base, hover, fg = self.PALETTE[self._kind]
        self._base = base
        self._hover = hover
        self._fg = fg
        super().__init__(
            master,
            text=text,
            command=command,
            bg=base,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            disabledforeground="#A7B0BD",
            relief="flat",
            bd=0,
            highlightthickness=1 if self._kind == "ghost" else 0,
            highlightbackground=theme.BORDER if self._kind == "ghost" else base,
            highlightcolor=theme.BORDER if self._kind == "ghost" else base,
            font=theme.ui_font(font_size, bold),
            cursor="hand2",
            padx=padx,
            pady=pady,
            width=width,
            takefocus=False,
            **kwargs,
        )
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self._enabled = True

    def _on_enter(self, _event=None):
        if self._enabled:
            self.configure(bg=self._hover)

    def _on_leave(self, _event=None):
        if self._enabled:
            self.configure(bg=self._base)

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        if enabled:
            self.configure(state="normal", bg=self._base, fg=self._fg, cursor="hand2")
        else:
            self.configure(state="disabled", bg="#E9EDF3", fg="#A7B0BD", cursor="arrow")

    def set_text(self, text: str) -> None:
        self.configure(text=text)


class Card(tk.Frame):
    """白色圆角感卡片：外层 1px 边框，内层白底。"""

    def __init__(self, master, *, padding: int = 0, bg: str = theme.CARD, **kwargs):
        super().__init__(master, bg=theme.BORDER, **kwargs)
        self.body = tk.Frame(self, bg=bg)
        self.body.pack(fill="both", expand=True, padx=1, pady=1)
        if padding:
            self.body.configure(padx=padding, pady=padding)


class ScrollableFrame(tk.Frame):
    """带垂直滚动条的容器，鼠标位于区域内时滚轮生效。"""

    def __init__(self, master, *, bg: str = theme.BG, **kwargs):
        super().__init__(master, bg=bg, **kwargs)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(
            self, orient="vertical", command=self.canvas.yview, style="Neko.TScrollbar"
        )
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window(
            (0, 0), window=self.inner, anchor="nw"
        )
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns", padx=(4, 0))
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<Enter>", self._bind_wheel)
        self.canvas.bind("<Leave>", self._unbind_wheel)
        self.inner.bind("<Enter>", self._bind_wheel)
        self._wheel_bound = False

    # -- 尺寸同步 ----------------------------------------------------------
    def _on_inner_configure(self, _event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfigure(self._window, width=event.width)

    # -- 滚轮 --------------------------------------------------------------
    def _bind_wheel(self, _event=None):
        if not self._wheel_bound:
            self.canvas.bind_all("<MouseWheel>", self._on_wheel, add="+")
            self.canvas.bind_all("<Button-4>", self._on_wheel_linux, add="+")
            self.canvas.bind_all("<Button-5>", self._on_wheel_linux, add="+")
            self._wheel_bound = True

    def _unbind_wheel(self, _event=None):
        # 指针离开时解绑；进入子控件会先触发 Leave，再触发子控件的 Enter，
        # 因此只在确实移出整个滚动区域后才解绑。
        self.after(80, self._maybe_unbind)

    def _maybe_unbind(self):
        try:
            widget = self.winfo_containing(*self.winfo_pointerxy())
        except (KeyError, tk.TclError):
            widget = None
        if widget is not None:
            parent = widget
            while parent is not None:
                if parent is self or parent is self.canvas or parent is self.inner:
                    return
                parent = getattr(parent, "master", None)
        if self._wheel_bound:
            try:
                self.canvas.unbind_all("<MouseWheel>")
                self.canvas.unbind_all("<Button-4>")
                self.canvas.unbind_all("<Button-5>")
            except tk.TclError:
                pass
            self._wheel_bound = False

    def _on_wheel(self, event):
        if not self._pointer_inside():
            return None
        if event.delta == 0:
            return None
        step = -int(event.delta / 120) or (-1 if event.delta > 0 else 1)
        self.canvas.yview_scroll(step, "units")
        return "break"

    def _on_wheel_linux(self, event):
        if not self._pointer_inside():
            return None
        self.canvas.yview_scroll(-1 if event.num == 4 else 1, "units")
        return "break"

    def _pointer_inside(self) -> bool:
        try:
            x, y = self.winfo_pointerxy()
            left = self.canvas.winfo_rootx()
            top = self.canvas.winfo_rooty()
            return (
                left <= x <= left + self.canvas.winfo_width()
                and top <= y <= top + self.canvas.winfo_height()
            )
        except tk.TclError:
            return False


class OperationRow(tk.Frame):
    """一行操作编辑器：类型选择 + 动态参数 + 行内操作按钮。"""

    def __init__(
        self,
        master,
        *,
        number: int,
        on_change: Callable[[], None],
        on_delete: Callable[[OperationRow], None],
        on_move: Callable[[OperationRow, int], None],
        on_duplicate: Callable[[OperationRow], None],
        on_capture: Callable[[OperationRow], None],
        on_focus: Callable[[OperationRow], None],
    ) -> None:
        super().__init__(master, bg=theme.BORDER, padx=1, pady=1)
        self.number = number
        self._on_change = on_change
        self._on_capture = on_capture
        self._on_move = on_move
        self._on_focus = on_focus
        self._editable = True

        self.body = tk.Frame(self, bg=theme.CARD)
        self.body.pack(fill="x", expand=True)
        self.body.grid_columnconfigure(2, weight=1)

        self.index_label = tk.Label(
            self.body,
            text=f"{number:02d}",
            bg=theme.CARD,
            fg=theme.TEXT_FAINT,
            font=theme.mono_font(10, True),
            width=3,
            anchor="w",
        )
        self.index_label.grid(row=0, column=0, padx=(12, 6), pady=10, sticky="w")

        self.type_var = tk.StringVar(value=TYPE_LABELS[0])
        self.combo = ttk.Combobox(
            self.body,
            textvariable=self.type_var,
            values=list(TYPE_LABELS),
            state="readonly",
            width=6,
            font=theme.ui_font(10),
            takefocus=True,
        )
        self.combo.grid(row=0, column=1, padx=(0, 10), pady=9, sticky="w")
        self.combo.bind("<<ComboboxSelected>>", self._on_type_selected)
        self.combo.bind("<FocusIn>", lambda e: self._focus())

        self.params = tk.Frame(self.body, bg=theme.CARD)
        self.params.grid(row=0, column=2, sticky="ew", pady=6)

        actions = tk.Frame(self.body, bg=theme.CARD)
        actions.grid(row=0, column=3, padx=(6, 10), pady=6, sticky="e")
        self.capture_button = self._small_button(actions, "◎", "获取坐标", self._capture)
        self.up_button = self._small_button(actions, "↑", "上移", lambda: self._move(-1))
        self.down_button = self._small_button(actions, "↓", "下移", lambda: self._move(1))
        self.duplicate_button = self._small_button(
            actions, "＋", "复制本行", lambda: on_duplicate(self)
        )
        self.delete_button = self._small_button(
            actions, "✕", "删除本行", lambda: on_delete(self), danger=True
        )

        self._entries: dict[str, tk.Entry] = {}
        self._build_params(OperationType.CLICK)
        self._bind_focus_recursive(self)
        self.after_idle(self._refresh_capture_button)

    # -- 构建 --------------------------------------------------------------
    def _small_button(
        self,
        parent,
        text: str,
        tooltip: str,
        command: Callable[[], None],
        *,
        danger: bool = False,
    ) -> tk.Button:
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=theme.CARD,
            fg=theme.DANGER if danger else theme.TEXT_MUTED,
            activebackground=theme.DANGER_SOFT if danger else "#EFF4FA",
            activeforeground=theme.DANGER if danger else theme.ACCENT,
            relief="flat",
            bd=0,
            width=2,
            font=theme.ui_font(11),
            cursor="hand2",
            takefocus=False,
        )
        button.pack(side="left", padx=1)
        _Tooltip(button, tooltip)
        return button

    def _bind_focus_recursive(self, widget) -> None:
        widget.bind("<Button-1>", lambda e: self._focus(), add="+")
        for child in widget.winfo_children():
            self._bind_focus_recursive(child)

    def _focus(self) -> None:
        self._on_focus(self)

    def _on_type_selected(self, _event=None) -> None:
        op_type = self.current_type
        self._build_params(op_type)
        self._refresh_capture_button()
        self._on_change()

    @property
    def current_type(self) -> OperationType:
        label = self.type_var.get()
        try:
            index = TYPE_LABELS.index(label)
            return TYPE_ORDER[index]
        except ValueError:
            return OperationType.CLICK

    def _clear_params(self) -> None:
        for child in self.params.winfo_children():
            child.destroy()
        self._entries.clear()

    def _build_params(self, op_type: OperationType, *, x=None, y=None, seconds=None) -> None:
        self._clear_params()
        if op_type.needs_position:
            self._label("X")
            entry_x = self._entry("x", width=7)
            self._label("Y")
            entry_y = self._entry("y", width=7)
            if x is not None:
                entry_x.insert(0, str(x))
            if y is not None:
                entry_y.insert(0, str(y))
        elif op_type.needs_seconds:
            entry_seconds = self._entry("seconds", width=8)
            if seconds is not None:
                entry_seconds.insert(0, _format_number(seconds))
            self._label("秒")
            self._hint("等待指定时间后再执行下一步")
        else:
            self._hint("松开鼠标左键，无需参数")

    def _label(self, text: str) -> None:
        tk.Label(
            self.params,
            text=text,
            bg=theme.CARD,
            fg=theme.TEXT_MUTED,
            font=theme.ui_font(9),
        ).pack(side="left", padx=(0, 3))

    def _entry(self, key: str, *, width: int) -> tk.Entry:
        entry = tk.Entry(
            self.params,
            width=width,
            font=theme.mono_font(10),
            bg=theme.CARD_ALT,
            fg=theme.TEXT,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=theme.BORDER,
            highlightcolor=theme.ACCENT,
            insertbackground=theme.ACCENT,
            justify="center",
        )
        entry.pack(side="left", padx=(0, 10), ipady=3)
        entry.bind("<FocusIn>", lambda e: self._focus())
        entry.bind("<KeyRelease>", lambda e: self._on_change())
        self._entries[key] = entry
        return entry

    def _hint(self, text: str) -> None:
        tk.Label(
            self.params,
            text=text,
            bg=theme.CARD,
            fg=theme.TEXT_FAINT,
            font=theme.ui_font(9),
        ).pack(side="left")

    # -- 数据 --------------------------------------------------------------
    def set_operation(self, operation: Operation) -> None:
        self.type_var.set(operation.type.label)
        self._build_params(
            operation.type,
            x=operation.x,
            y=operation.y,
            seconds=operation.seconds,
        )
        self._refresh_capture_button()

    def get_operation(self) -> Operation:
        op_type = self.current_type
        if op_type.needs_position:
            x = self._parse_int("x", "X 坐标")
            y = self._parse_int("y", "Y 坐标")
            operation = Operation(op_type, x=x, y=y)
        elif op_type.needs_seconds:
            raw = self._entries["seconds"].get().strip()
            if not raw:
                raise OperationError("请填写延迟秒数")
            try:
                seconds = float(raw)
            except ValueError as exc:
                raise OperationError("延迟秒数必须是数字") from exc
            operation = Operation(op_type, seconds=seconds)
        else:
            operation = Operation(op_type)
        operation.validate()
        return operation

    def _parse_int(self, key: str, label: str) -> int:
        raw = self._entries[key].get().strip()
        if not raw:
            raise OperationError(f"请填写 {label}")
        try:
            return int(raw)
        except ValueError as exc:
            raise OperationError(f"{label}必须是整数") from exc

    def set_number(self, number: int) -> None:
        self.number = number
        self.index_label.configure(text=f"{number:02d}")

    def set_coordinates(self, x: int, y: int) -> None:
        if not self.current_type.needs_position:
            raise OperationError("当前操作不需要坐标")
        for key, value in (("x", x), ("y", y)):
            entry = self._entries[key]
            entry.delete(0, "end")
            entry.insert(0, str(value))
        self._on_change()

    def set_editable(self, editable: bool) -> None:
        self._editable = editable
        state = "normal" if editable else "disabled"
        self.combo.configure(state="readonly" if editable else "disabled")
        for entry in self._entries.values():
            entry.configure(state=state)
        for button in (
            self.capture_button,
            self.up_button,
            self.down_button,
            self.duplicate_button,
            self.delete_button,
        ):
            button.configure(state=state, cursor="hand2" if editable else "arrow")
        self._refresh_capture_button()
        self.index_label.configure(fg=theme.TEXT_FAINT if editable else "#C5CBD4")

    def flash_error(self) -> None:
        """参数错误时短暂高亮该行。"""
        self.configure(bg=theme.DANGER)
        self.after(1200, lambda: self.configure(bg=theme.BORDER))

    # -- 行内按钮 ----------------------------------------------------------
    def _capture(self) -> None:
        self._on_capture(self)

    def _move(self, offset: int) -> None:
        self._on_move(self, offset)

    def _refresh_capture_button(self) -> None:
        enabled = self._editable and self.current_type.needs_position
        self.capture_button.configure(
            state="normal" if enabled else "disabled",
            cursor="hand2" if enabled else "arrow",
            fg=theme.TEXT_MUTED if enabled else "#C5CBD4",
        )


class _Tooltip:
    """轻量悬浮提示。"""

    def __init__(self, widget: tk.Widget, text: str, delay_ms: int = 450):
        self.widget = widget
        self.text = text
        self.delay_ms = delay_ms
        self._job = None
        self._window = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self._job = self.widget.after(self.delay_ms, self._show)

    def _cancel(self):
        if self._job is not None:
            try:
                self.widget.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None

    def _show(self):
        if self._window is not None or not self.widget.winfo_exists():
            return
        try:
            x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
            self._window = tk.Toplevel(self.widget)
            self._window.wm_overrideredirect(True)
            self._window.wm_geometry(f"+{x}+{y}")
            self._window.wm_attributes("-topmost", True)
            tk.Label(
                self._window,
                text=self.text,
                bg="#2B3440",
                fg="#FFFFFF",
                font=theme.ui_font(9),
                padx=8,
                pady=4,
            ).pack()
        except tk.TclError:
            self._window = None

    def _hide(self, _event=None):
        self._cancel()
        if self._window is not None:
            try:
                self._window.destroy()
            except tk.TclError:
                pass
            self._window = None


def _format_number(value: float) -> str:
    text = f"{float(value):g}"
    return text
