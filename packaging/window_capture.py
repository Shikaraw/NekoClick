"""开发用：通过 Win32 PrintWindow 截取 Tk 窗口（不抢焦点，可截被遮挡窗口）。

仅用于生成文档截图。
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from pathlib import Path


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


def capture_window(widget, destination: str | Path) -> Path:
    """把 Tk 顶层窗口渲染为 PNG。"""
    from PIL import Image

    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32

    hwnd = _top_level_handle(widget)
    user32.GetWindowRect(hwnd, ctypes.byref(_rect := RECT()))
    width = _rect.right - _rect.left
    height = _rect.bottom - _rect.top

    window_dc = user32.GetWindowDC(hwnd)
    memory_dc = gdi32.CreateCompatibleDC(window_dc)
    bitmap = gdi32.CreateCompatibleBitmap(window_dc, width, height)
    gdi32.SelectObject(memory_dc, bitmap)

    # PW_RENDERFULLCONTENT = 2，可截取 DWM 合成内容
    if not user32.PrintWindow(hwnd, memory_dc, 2):
        gdi32.BitBlt(memory_dc, 0, 0, width, height, window_dc, 0, 0, 0x00CC0020)

    info = BITMAPINFO()
    info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    info.bmiHeader.biWidth = width
    info.bmiHeader.biHeight = -height  # 负数表示自上而下
    info.bmiHeader.biPlanes = 1
    info.bmiHeader.biBitCount = 32
    info.bmiHeader.biCompression = 0  # BI_RGB

    buffer_size = width * height * 4
    buffer = ctypes.create_string_buffer(buffer_size)
    gdi32.GetDIBits(
        memory_dc, bitmap, 0, height, buffer, ctypes.byref(info), 0
    )
    image = Image.frombuffer("RGB", (width, height), buffer, "raw", "BGRX", 0, 1)

    gdi32.DeleteObject(bitmap)
    gdi32.DeleteDC(memory_dc)
    user32.ReleaseDC(hwnd, window_dc)

    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target)
    return target


def _top_level_handle(widget) -> int:
    """Tk 的 wm_frame 返回带标题栏的顶层窗口句柄。"""
    try:
        frame = widget.frame()
        if frame:
            return int(frame, 16)
    except Exception:
        pass
    return int(widget.winfo_id())
