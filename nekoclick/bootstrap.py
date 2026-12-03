"""命令行入口：初始化日志、DPI 后启动主窗口。"""

from __future__ import annotations

import logging
import sys

from .logging_setup import enable_dpi_awareness, setup_logging

LOGGER = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    setup_logging()
    enable_dpi_awareness()

    if "--version" in argv:
        from .version import __version__

        print(f"NekoClick {__version__}")
        return 0

    try:
        from .ui.app import NekoClickApp
    except ImportError as exc:  # pragma: no cover - 依赖缺失
        LOGGER.exception("无法加载界面")
        print(f"启动失败：{exc}", file=sys.stderr)
        return 1

    try:
        app = NekoClickApp()
    except Exception as exc:
        LOGGER.exception("主窗口初始化失败")
        try:
            import tkinter as tk
            import tkinter.messagebox as messagebox

            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("NekoClick 启动失败", f"{type(exc).__name__}: {exc}")
            root.destroy()
        except Exception:
            pass
        return 1

    try:
        app.mainloop()
    except KeyboardInterrupt:
        try:
            app.destroy()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
