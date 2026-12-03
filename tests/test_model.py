"""操作与计划模型的单元测试。"""

from __future__ import annotations

import pytest

from nekoclick.core.model import (
    MAX_OPERATIONS,
    Operation,
    OperationError,
    OperationType,
    Plan,
    format_seconds,
)


class TestOperationType:
    def test_labels_are_chinese(self):
        assert OperationType.CLICK.label == "单击"
        assert OperationType.RELEASE.label == "释放"

    def test_position_flags(self):
        assert OperationType.CLICK.needs_position
        assert OperationType.MOVE.needs_position
        assert not OperationType.RELEASE.needs_position
        assert not OperationType.DELAY.needs_position
        assert OperationType.DELAY.needs_seconds


class TestOperation:
    def test_validate_click_requires_coords(self):
        with pytest.raises(OperationError, match="X / Y"):
            Operation(OperationType.CLICK).validate()

    def test_validate_rejects_negative_coords(self):
        with pytest.raises(OperationError, match="不能为负数"):
            Operation(OperationType.CLICK, -1, 10).validate()

    def test_validate_screen_bounds(self):
        operation = Operation(OperationType.CLICK, 1920, 10)
        with pytest.raises(OperationError, match="超出屏幕范围"):
            operation.validate((1920, 1080))
        Operation(OperationType.CLICK, 1919, 1079).validate((1920, 1080))

    def test_validate_delay(self):
        with pytest.raises(OperationError, match="延迟秒数"):
            Operation(OperationType.DELAY).validate()
        with pytest.raises(OperationError, match="负数"):
            Operation(OperationType.DELAY, seconds=-1).validate()
        with pytest.raises(OperationError, match="3600"):
            Operation(OperationType.DELAY, seconds=3601).validate()
        Operation(OperationType.DELAY, seconds=0).validate()
        Operation(OperationType.DELAY, seconds=12.5).validate()

    def test_release_has_no_parameters(self):
        Operation(OperationType.RELEASE).validate()
        assert Operation(OperationType.RELEASE).to_text() == "rl()"

    def test_to_text_formats(self):
        assert Operation(OperationType.CLICK, 10, 20).to_text() == "cl(10,20)"
        assert Operation(OperationType.DOUBLE_CLICK, 10, 20).to_text() == "dc(10,20)"
        assert Operation(OperationType.RIGHT_CLICK, 1, 2).to_text() == "rc(1,2)"
        assert Operation(OperationType.MOVE, 3, 4).to_text() == "mv(3,4)"
        assert Operation(OperationType.PRESS_DOWN, 5, 6).to_text() == "pd(5,6)"
        assert Operation(OperationType.DELAY, seconds=1.0).to_text() == "dl(1)"
        assert Operation(OperationType.DELAY, seconds=0.25).to_text() == "dl(0.25)"

    def test_from_text_roundtrip(self):
        for operation in [
            Operation(OperationType.CLICK, 100, 200),
            Operation(OperationType.DOUBLE_CLICK, 0, 0),
            Operation(OperationType.RIGHT_CLICK, 1919, 1079),
            Operation(OperationType.MOVE, 5, 6),
            Operation(OperationType.PRESS_DOWN, 7, 8),
            Operation(OperationType.RELEASE),
            Operation(OperationType.DELAY, seconds=0.5),
        ]:
            text = operation.to_text()
            command = text[:2]
            arguments = text[3:-1].split(",") if text[3:-1] else []
            assert Operation.from_text(command, arguments) == operation

    def test_from_text_rejects_wrong_arguments(self):
        with pytest.raises(OperationError, match="2 个参数"):
            Operation.from_text("cl", ["1"])
        with pytest.raises(OperationError, match="整数"):
            Operation.from_text("cl", ["a", "2"])
        with pytest.raises(OperationError, match="不接受参数"):
            Operation.from_text("rl", ["1"])
        with pytest.raises(OperationError, match="未知操作"):
            Operation.from_text("zz", ["1"])

    def test_summary(self):
        assert Operation(OperationType.CLICK, 1, 2).summary() == "单击 (1, 2)"
        assert Operation(OperationType.DELAY, seconds=0.5).summary() == "延迟 0.5 秒"
        assert Operation(OperationType.RELEASE).summary() == "释放"

    def test_copy_is_independent(self):
        original = Operation(OperationType.CLICK, 1, 2)
        clone = original.copy()
        clone.x = 9
        assert original.x == 1


class TestPlan:
    def test_add_remove_move_duplicate(self):
        plan = Plan()
        plan.add(Operation(OperationType.CLICK, 1, 2))
        plan.add(Operation(OperationType.DELAY, seconds=0.1))
        plan.add(Operation(OperationType.RELEASE))
        assert [op.type for op in plan] == [
            OperationType.CLICK,
            OperationType.DELAY,
            OperationType.RELEASE,
        ]

        assert plan.move(2, -1) == 1
        assert [op.type for op in plan][1] == OperationType.RELEASE
        plan.move(0, 1)
        assert plan[0].type is OperationType.RELEASE
        assert plan[1].type is OperationType.CLICK

        index = plan.duplicate(0)
        assert index == 1
        assert len(plan) == 4
        assert plan[1] is not plan[0]

        removed = plan.remove(0)
        assert removed.type is OperationType.RELEASE
        assert len(plan) == 3

    def test_move_clamps(self):
        plan = Plan([Operation(OperationType.RELEASE)])
        assert plan.move(0, -1) == 0
        assert plan.move(0, 5) == 0

    def test_add_limit(self):
        plan = Plan([Operation(OperationType.RELEASE) for _ in range(MAX_OPERATIONS)])
        with pytest.raises(OperationError, match="不能超过"):
            plan.add(Operation(OperationType.RELEASE))

    def test_clear_and_copy(self):
        plan = Plan([Operation(OperationType.CLICK, 1, 2)])
        clone = plan.copy()
        plan.clear()
        assert plan.is_empty
        assert len(clone) == 1
        assert clone[0].x == 1

    def test_to_text(self):
        plan = Plan(
            [
                Operation(OperationType.CLICK, 1, 2),
                Operation(OperationType.DELAY, seconds=0.5),
                Operation(OperationType.RELEASE),
            ]
        )
        assert plan.to_text() == "cl(1,2) dl(0.5) rl()"

    def test_validate_collects_errors(self):
        plan = Plan(
            [
                Operation(OperationType.CLICK, 5000, 2),
                Operation(OperationType.DELAY, seconds=0.5),
            ]
        )
        errors = plan.validate((1920, 1080))
        assert len(errors) == 1
        assert errors[0].startswith("第 1 个操作")

    def test_index_out_of_range(self):
        with pytest.raises(IndexError):
            Plan().remove(0)
        with pytest.raises(IndexError):
            Plan().duplicate(3)


@pytest.mark.parametrize(
    "value,expected",
    [(1.0, "1"), (0.5, "0.5"), (0.25, "0.25"), (1.23456, "1.235"), (0.0, "0")],
)
def test_format_seconds(value, expected):
    assert format_seconds(value) == expected
