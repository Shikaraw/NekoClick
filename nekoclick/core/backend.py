"""鼠标操作后端。

UI 只依赖 :class:`OperationBackend` 协议，真实实现基于 PyAutoGUI；
测试与无鼠标环境可以注入假实现。PyAutoGUI 采用延迟导入，
这样仅运行核心测试时不需要模拟鼠标驱动。
"""

from __future__ import annotations

import time
from typing import Protocol, runtime_checkable


class BackendError(RuntimeError):
    """底层鼠标控制失败。"""


class ExecutionAborted(BackendError):
    """用户触发安全中止（PyAutoGUI 的左上角失效保护）。"""


@runtime_checkable
class OperationBackend(Protocol):
    """执行器所需的最小后端接口。"""

    def screen_size(self) -> tuple[int, int]: ...

    def position(self) -> tuple[int, int]: ...

    def click(self, x: int, y: int) -> None: ...

    def double_click(self, x: int, y: int) -> None: ...

    def right_click(self, x: int, y: int) -> None: ...

    def move(self, x: int, y: int, duration: float) -> None: ...

    def press_down(self, x: int, y: int) -> None: ...

    def release(self) -> None: ...

    def sleep(self, seconds: float) -> None: ...


class PyAutoGUIBackend:
    """基于 PyAutoGUI 的真实鼠标后端（仅 Windows 桌面使用）。"""

    def __init__(self, failsafe: bool = True) -> None:
        self._failsafe = failsafe
        self._module = None
        self._screen_size: tuple[int, int] | None = None

    # -- 内部工具 ----------------------------------------------------------
    def _pg(self):
        if self._module is None:
            try:
                import pyautogui  # 延迟导入，避免无桌面环境报错
            except Exception as exc:  # pragma: no cover - 依赖环境
                raise BackendError(
                    "无法加载鼠标控制组件 PyAutoGUI，请确认已安装依赖："
                    "pip install pyautogui"
                ) from exc
            pyautogui.FAILSAFE = bool(self._failsafe)
            pyautogui.PAUSE = 0.0
            self._module = pyautogui
        return self._module

    def _guard(self, action, /, **kwargs):
        try:
            return action(**kwargs)
        except Exception as exc:
            name = type(exc).__name__
            if name in {"FailSafeException", "FailSafeException2"}:
                raise ExecutionAborted("已触发安全中止（鼠标移动到屏幕角落）") from exc
            raise BackendError(f"{name}: {exc}") from exc

    # -- 协议实现 ----------------------------------------------------------
    def screen_size(self) -> tuple[int, int]:
        if self._screen_size is None:
            size = self._pg().size()
            self._screen_size = (int(size[0]), int(size[1]))
        return self._screen_size

    def position(self) -> tuple[int, int]:
        point = self._pg().position()
        return int(point[0]), int(point[1])

    def click(self, x: int, y: int) -> None:
        self._guard(self._pg().click, x=x, y=y)

    def double_click(self, x: int, y: int) -> None:
        self._guard(self._pg().doubleClick, x=x, y=y)

    def right_click(self, x: int, y: int) -> None:
        self._guard(self._pg().rightClick, x=x, y=y)

    def move(self, x: int, y: int, duration: float) -> None:
        self._guard(self._pg().moveTo, x=x, y=y, duration=max(0.0, duration))

    def press_down(self, x: int, y: int) -> None:
        self._guard(self._pg().mouseDown, x=x, y=y)

    def release(self) -> None:
        self._guard(self._pg().mouseUp)

    def sleep(self, seconds: float) -> None:
        if seconds > 0:
            time.sleep(seconds)
