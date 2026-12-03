"""计划执行器（与 UI 解耦、可中断、可测试）。

执行器在调用线程里同步执行计划，UI 负责把它放进工作线程。
通过 ``stop_event`` 与事件回调实现进度、停止和错误汇总。
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from .backend import BackendError, ExecutionAborted, OperationBackend
from .model import Operation, OperationError, OperationType, Plan

#: 事件回调：event["type"] 为 round_start / operation / finished
EventCallback = Callable[[dict], None]

#: 连续多少次后端失败后放弃执行，避免错误刷屏
_MAX_CONSECUTIVE_BACKEND_ERRORS = 3

_SLEEP_SLICE = 0.05


@dataclass
class RunResult:
    """一次执行的结果汇总。"""

    total_operations: int = 0
    rounds: int = 0
    success: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)
    aborted: bool = False
    elapsed: float = 0.0

    @property
    def ok(self) -> bool:
        return self.failed == 0 and not self.aborted

    def summary(self) -> str:
        head = "已停止" if self.aborted else "执行完毕"
        return (
            f"{head}：成功 {self.success} 次 / 失败 {self.failed} 次"
            f"，共 {self.rounds} 轮、{self.total_operations} 个操作，"
            f"耗时 {self.elapsed:.1f} 秒"
        )


class Executor:
    """按顺序执行计划，支持重复轮次与中途停止。"""

    def __init__(
        self,
        backend: OperationBackend,
        *,
        interval: float = 0.3,
        move_duration: float = 0.2,
        stop_event: threading.Event | None = None,
    ) -> None:
        self.backend = backend
        self.interval = max(0.0, float(interval))
        self.move_duration = max(0.0, float(move_duration))
        self.stop_event = stop_event or threading.Event()

    # -- 公共接口 ----------------------------------------------------------
    def run(
        self,
        plan: Plan,
        repeat: int = 1,
        on_event: EventCallback | None = None,
    ) -> RunResult:
        started = time.perf_counter()
        rounds = max(1, int(repeat))
        total_operations = len(plan) * rounds
        result = RunResult(
            total_operations=total_operations, rounds=rounds
        )

        if plan.is_empty:
            result.errors.append("计划为空，没有可执行的操作")
            result.elapsed = 0.0
            self._emit(on_event, {"type": "finished", "result": result})
            return result

        try:
            screen_size = self.backend.screen_size()
        except BackendError as exc:
            result.failed = 1
            result.errors.append(str(exc))
            result.elapsed = time.perf_counter() - started
            self._emit(on_event, {"type": "finished", "result": result})
            return result

        overall = 0
        consecutive_backend_errors = 0
        stop_requested = False

        for round_index in range(rounds):
            if self._should_stop():
                stop_requested = True
                break
            self._emit(
                on_event,
                {"type": "round_start", "round": round_index + 1, "rounds": rounds},
            )
            for index, operation in enumerate(plan, start=1):
                if self._should_stop():
                    stop_requested = True
                    break
                overall += 1
                error: str | None = None
                try:
                    operation.validate(screen_size)
                    self._perform(operation)
                    result.success += 1
                    consecutive_backend_errors = 0
                except ExecutionAborted as exc:
                    result.failed += 1
                    result.errors.append(
                        self._format_error(round_index + 1, index, rounds, str(exc))
                    )
                    stop_requested = True
                    break
                except (OperationError, BackendError, OSError) as exc:
                    result.failed += 1
                    error = str(exc)
                    result.errors.append(
                        self._format_error(round_index + 1, index, rounds, error)
                    )
                    if isinstance(exc, BackendError):
                        consecutive_backend_errors += 1
                        if consecutive_backend_errors >= _MAX_CONSECUTIVE_BACKEND_ERRORS:
                            result.errors.append(
                                "鼠标控制连续失败，已停止执行以防误操作"
                            )
                            stop_requested = True
                            break
                    else:
                        consecutive_backend_errors = 0

                self._emit(
                    on_event,
                    {
                        "type": "operation",
                        "round": round_index + 1,
                        "rounds": rounds,
                        "index": index,
                        "total": len(plan),
                        "operation": operation,
                        "ok": error is None,
                        "error": error,
                        "completed": overall,
                        "total_operations": total_operations,
                    },
                )
                if overall >= total_operations:
                    continue
                self._sleep(self.interval)
                if self._should_stop():
                    stop_requested = True
                    break
            if stop_requested:
                break

        if stop_requested:
            result.aborted = True
        result.elapsed = time.perf_counter() - started
        self._emit(on_event, {"type": "finished", "result": result})
        return result

    # -- 单个操作 ----------------------------------------------------------
    def _perform(self, operation: Operation) -> None:
        op_type = operation.type
        if op_type is OperationType.CLICK:
            self.backend.click(operation.x, operation.y)  # type: ignore[arg-type]
        elif op_type is OperationType.DOUBLE_CLICK:
            self.backend.double_click(operation.x, operation.y)  # type: ignore[arg-type]
        elif op_type is OperationType.RIGHT_CLICK:
            self.backend.right_click(operation.x, operation.y)  # type: ignore[arg-type]
        elif op_type is OperationType.MOVE:
            self.backend.move(operation.x, operation.y, self.move_duration)  # type: ignore[arg-type]
        elif op_type is OperationType.PRESS_DOWN:
            self.backend.press_down(operation.x, operation.y)  # type: ignore[arg-type]
        elif op_type is OperationType.RELEASE:
            self.backend.release()
        elif op_type is OperationType.DELAY:
            self._sleep(operation.seconds or 0.0)
        else:  # pragma: no cover - 枚举已穷尽
            raise OperationError(f"不支持的操作：{op_type}")

    # -- 辅助 --------------------------------------------------------------
    def _sleep(self, seconds: float) -> None:
        """可被停止打断的睡眠。"""
        remaining = max(0.0, float(seconds))
        # 用 1e-9 容差避免浮点残差导致多睡一个切片
        while remaining > 1e-9:
            if self._should_stop():
                return
            chunk = min(_SLEEP_SLICE, remaining)
            try:
                self.backend.sleep(chunk)
            except BackendError:
                time.sleep(chunk)
            remaining -= chunk

    def _should_stop(self) -> bool:
        return self.stop_event.is_set()

    @staticmethod
    def _format_error(round_index: int, index: int, rounds: int, message: str) -> str:
        prefix = f"第 {round_index} 轮" if rounds > 1 else ""
        if prefix:
            return f"{prefix} · 第 {index} 个操作：{message}"
        return f"第 {index} 个操作：{message}"

    @staticmethod
    def _emit(callback: EventCallback | None, event: dict) -> None:
        if callback is None:
            return
        try:
            callback(event)
        except Exception:
            # 回调异常不应影响执行流程
            pass
