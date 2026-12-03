"""开发用：启动主窗口并截图到 docs/images/。

用法：python packaging/screenshot_ui.py [输出路径]
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "packaging"))

from window_capture import capture_window  # noqa: E402

from nekoclick.core.model import Operation, OperationType  # noqa: E402
from nekoclick.ui.app import NekoClickApp  # noqa: E402


def pump(app, seconds: float) -> None:
    deadline = time.time() + seconds
    while time.time() < deadline:
        app.update_idletasks()
        app.update()
        time.sleep(0.02)


def main() -> None:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "images" / "desktop-main.png"
    output.parent.mkdir(parents=True, exist_ok=True)

    app = NekoClickApp(auto_check=False)
    pump(app, 0.3)

    demo = [
        Operation(OperationType.CLICK, 860, 420),
        Operation(OperationType.DELAY, seconds=0.6),
        Operation(OperationType.MOVE, 1120, 640, ),
        Operation(OperationType.DOUBLE_CLICK, 1120, 640),
        Operation(OperationType.RELEASE),
    ]
    # 首行已存在，其余补上
    for index, operation in enumerate(demo):
        if index < len(app.rows):
            app.rows[index].set_operation(operation)
        else:
            app._add_row(operation, scroll_to=False)
    app._on_row_focus(app.rows[0])
    app._set_status("示例计划：单击 → 延迟 → 移动 → 双击 → 释放", "info")
    app.update_idletasks()
    pump(app, 0.8)

    width = app.winfo_width()
    height = app.winfo_height()
    captured = capture_window(app, output)
    print(f"saved {captured} ({width}x{height})")
    app.destroy()


if __name__ == "__main__":
    main()
