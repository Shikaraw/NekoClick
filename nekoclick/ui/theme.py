"""界面配色、字体与 ttk 样式。"""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

# ---------------------------------------------------------------------------
# 配色
# ---------------------------------------------------------------------------
BG = "#F4F6FA"
CARD = "#FFFFFF"
CARD_ALT = "#F8FAFD"
BORDER = "#DFE5EE"
BORDER_STRONG = "#C9D4E3"
TEXT = "#1F2937"
TEXT_MUTED = "#6B7280"
TEXT_FAINT = "#9CA3AF"
ACCENT = "#1565C0"
ACCENT_HOVER = "#0D47A1"
ACCENT_SOFT = "#E8F1FB"
SUCCESS = "#2E7D32"
SUCCESS_HOVER = "#1B5E20"
WARNING = "#EF6C00"
WARNING_HOVER = "#BF4A00"
DANGER = "#C62828"
DANGER_HOVER = "#8E0000"
DANGER_SOFT = "#FDECEC"
NEUTRAL = "#546E7A"
NEUTRAL_HOVER = "#37474F"

_FONT_FAMILY: str | None = None
_MONO_FAMILY: str | None = None


def init_theme(root: tk.Misc) -> ttk.Style:
    """初始化字体与 ttk 样式，返回 Style 对象。"""
    global _FONT_FAMILY, _MONO_FAMILY
    families = set(tkfont.families(root))
    _FONT_FAMILY = _first_available(
        families, ("Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", "DejaVu Sans")
    )
    _MONO_FAMILY = _first_available(
        families, ("Cascadia Mono", "Consolas", "Courier New", "DejaVu Sans Mono")
    )

    style = ttk.Style(root)
    for preferred in ("clam", "vista", "default"):
        if preferred in style.theme_names():
            try:
                style.theme_use(preferred)
                break
            except tk.TclError:
                continue

    # 自定义样式需要显式继承基础布局，否则 ttk 会报 "Layout ... not found"
    style.layout("Neko.TScrollbar", style.layout("Vertical.TScrollbar"))
    style.layout("Neko.TCheckbutton", style.layout("TCheckbutton"))
    style.layout(
        "Neko.Horizontal.TProgressbar", style.layout("Horizontal.TProgressbar")
    )
    style.configure(
        "TCombobox",
        padding=(6, 4),
        relief="flat",
        fieldbackground=CARD,
        background=CARD,
        foreground=TEXT,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
        arrowcolor=TEXT_MUTED,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", CARD)],
        foreground=[("disabled", TEXT_FAINT)],
        bordercolor=[("focus", ACCENT)],
        arrowcolor=[("disabled", TEXT_FAINT)],
    )
    style.configure(
        "TEntry",
        padding=(6, 4),
        fieldbackground=CARD,
        foreground=TEXT,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
        insertcolor=ACCENT,
    )
    style.map("TEntry", bordercolor=[("focus", ACCENT)])

    style.configure(
        "Neko.Horizontal.TProgressbar",
        troughcolor="#E7ECF3",
        background=ACCENT,
        bordercolor="#E7ECF3",
        lightcolor=ACCENT,
        darkcolor=ACCENT,
        thickness=6,
    )
    style.configure(
        "Neko.TCheckbutton",
        background=CARD,
        foreground=TEXT,
        focuscolor=CARD,
        font=ui_font(10),
    )
    style.map("Neko.TCheckbutton", background=[("active", CARD)])
    style.configure(
        "Neko.TScrollbar",
        gripcount=0,
        background="#C7D2E1",
        troughcolor="#EEF2F7",
        bordercolor="#EEF2F7",
        arrowcolor=TEXT_MUTED,
        width=10,
    )
    style.map("Neko.TScrollbar", background=[("active", "#AEBCCD")])
    style.configure(
        "Neko.Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT
    )
    return style


def _first_available(candidates: set[str], preferences: tuple[str, ...]) -> str:
    for name in preferences:
        if name in candidates:
            return name
    return "TkDefaultFont"


def ui_font(size: int = 10, bold: bool = False) -> tuple[str, int, str]:
    family = _FONT_FAMILY or "TkDefaultFont"
    return (family, size, "bold" if bold else "normal")


def mono_font(size: int = 10, bold: bool = False) -> tuple[str, int, str]:
    family = _MONO_FAMILY or "Courier New"
    return (family, size, "bold" if bold else "normal")
