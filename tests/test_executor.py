"""执行器测试：顺序、重复、停止、错误汇总与安全中止。"""

from __future__ import annotations

import threading

import pytest

from nekoclick.core.backend import BackendError, ExecutionAborted
from nekoclick.core.executor import Executor
from nekoclick.core.model import Operation, OperationType, Plan


class RecordingBackend:
    def __init__(self, calls, screen=(1920, 1080)):
        self.calls = calls
        self.screen = screen
        self.sleeps = []
        self.fail_on = {}

    def _maybe_fail(self, name):
        exc = self.fail_on.get(name)
        if exc is not None:
            raise exc

    def screen_size(self):
        return self.screen

    def position(self):
        return (0, 0)

    def click(self, x, y):
        self._maybe_fail("click")
        self.calls.append(("click", x, y))

    def double_click(self, x, y):
        self._maybe_fail("double_click")
        self.calls.append(("double_click", x, y))

    def right_click(self, x, y):
        self._maybe_fail("right_click")
        self.calls.append(("right_click", x, y))

    def move(self, x, y, duration):
        self._maybe_fail("move")
        self.calls.append(("move", x, y, duration))

    def press_down(self, x, y):
        self._maybe_fail("press_down")
        self.calls.append(("press_down", x, y))

    def release(self):
        self._maybe_fail("release")
        self.calls.append(("release",))

    def sleep(self, seconds):
        self.sleeps.append(seconds)


@pytest.fixture()
def calls():
    return []


@pytest.fixture()
def rec(calls):
    return RecordingBackend(calls)


def build_plan():
    return Plan(
        [
            Operation(OperationType.CLICK, 10, 20),
            Operation(OperationType.RELEASE),
            Operation(OperationType.DELAY, seconds=0.1),
            Operation(OperationType.CLICK, 30, 40),
        ]
    )


def test_executes_in_order(rec, calls):
    executor = Executor(rec, interval=0, move_duration=0.2)
    result = executor.run(build_plan())
    assert calls == [("click", 10, 20), ("release",), ("click", 30, 40)]
    assert result.success == 4
    assert result.failed == 0
    assert result.aborted is False
    assert result.total_operations == 4


def test_repeat_runs_multiple_rounds(rec, calls):
    executor = Executor(rec, interval=0)
    result = executor.run(Plan([Operation(OperationType.CLICK, 1, 1)]), repeat=3)
    assert calls == [("click", 1, 1)] * 3
    assert result.rounds == 3
    assert result.success == 3


def test_interval_only_between_operations(rec):
    plan = Plan(
        [Operation(OperationType.CLICK, 1, 1), Operation(OperationType.CLICK, 2, 2)]
    )
    executor = Executor(rec, interval=0.3)
    executor.run(plan)
    # 0.3 秒按 0.05 秒切片 => 6 次；最后一个操作后不再等待
    assert len(rec.sleeps) == 6
    assert sum(rec.sleeps) == pytest.approx(0.3)


def test_delay_operation_is_sliced(rec):
    executor = Executor(rec, interval=0)
    executor.run(Plan([Operation(OperationType.DELAY, seconds=0.1)]))
    assert len(rec.sleeps) == 2


def test_invalid_operation_is_collected(rec, calls):
    plan = Plan(
        [
            Operation(OperationType.CLICK, 10, 10),
            Operation(OperationType.CLICK, 5000, 10),  # 超出屏幕
            Operation(OperationType.RELEASE),
        ]
    )
    result = Executor(rec, interval=0).run(plan)
    assert calls == [("click", 10, 10), ("release",)]
    assert result.success == 2
    assert result.failed == 1
    assert "超出屏幕范围" in result.errors[0]
    assert result.errors[0].startswith("第 2 个操作")


def test_empty_plan(rec):
    result = Executor(rec, interval=0).run(Plan())
    assert result.success == 0
    assert result.failed == 0
    assert result.errors == ["计划为空，没有可执行的操作"]


def test_backend_failure_is_recorded(rec, calls):
    rec.fail_on["click"] = BackendError("驱动异常")
    result = Executor(rec, interval=0).run(
        Plan([Operation(OperationType.CLICK, 1, 1), Operation(OperationType.RELEASE)])
    )
    assert calls == [("release",)]
    assert result.failed == 1
    assert "驱动异常" in result.errors[0]


def test_repeated_backend_failures_abort(rec):
    rec.fail_on["click"] = BackendError("持续失败")
    plan = Plan([Operation(OperationType.CLICK, 1, 1) for _ in range(5)])
    result = Executor(rec, interval=0).run(plan)
    assert result.aborted is True
    assert any("连续失败" in message for message in result.errors)
    assert result.failed == 3


def test_failsafe_aborts_immediately(rec, calls):
    rec.fail_on["click"] = ExecutionAborted("已触发安全中止")
    result = Executor(rec, interval=0).run(
        Plan(
            [
                Operation(OperationType.CLICK, 1, 1),
                Operation(OperationType.CLICK, 2, 2),
            ]
        )
    )
    assert result.aborted is True
    assert result.failed == 1
    assert calls == []


def test_stop_before_start(rec, calls):
    stop = threading.Event()
    stop.set()
    result = Executor(rec, stop_event=stop).run(
        Plan([Operation(OperationType.CLICK, 1, 1)])
    )
    assert result.aborted is True
    assert calls == []


def test_stop_during_execution(rec, calls):
    stop = threading.Event()

    def on_event(event):
        if event["type"] == "operation" and event["index"] == 1:
            stop.set()

    result = Executor(rec, interval=0, stop_event=stop).run(
        Plan(
            [
                Operation(OperationType.CLICK, 1, 1),
                Operation(OperationType.CLICK, 2, 2),
            ]
        ),
        on_event=on_event,
    )
    assert result.aborted is True
    assert calls == [("click", 1, 1)]
    assert result.success == 1


def test_progress_events(rec):
    events = []
    Executor(rec, interval=0).run(build_plan(), on_event=events.append)
    types = [event["type"] for event in events]
    assert types[0] == "round_start"
    assert types[-1] == "finished"
    operations = [e for e in events if e["type"] == "operation"]
    assert [e["index"] for e in operations] == [1, 2, 3, 4]
    assert operations[-1]["completed"] == 4
    assert operations[0]["operation"].type is OperationType.CLICK
    assert events[-1]["result"].success == 4


def test_event_callback_errors_do_not_break_run(rec):
    def bad_callback(event):
        raise RuntimeError("回调失败")

    result = Executor(rec, interval=0).run(build_plan(), on_event=bad_callback)
    assert result.success == 4


def test_error_prefix_includes_round(rec):
    plan = Plan([Operation(OperationType.CLICK, 9000, 9000)])
    result = Executor(rec, interval=0).run(plan, repeat=2)
    assert len(result.errors) == 2
    assert result.errors[0].startswith("第 1 轮 · 第 1 个操作")
    assert result.errors[1].startswith("第 2 轮 · 第 1 个操作")


def test_result_summary_text(rec):
    result = Executor(rec, interval=0).run(Plan([Operation(OperationType.RELEASE)]))
    assert "执行完毕" in result.summary()
    assert "成功 1 次" in result.summary()
    assert result.ok is True
