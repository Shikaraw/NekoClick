"""操作与计划的数据模型。

设计目标：
- 与旧版计划文本格式完全兼容（cl/dc/rc/mv/pd/rl/dl）；
- 参数校验与 UI 解耦，方便单元测试；
- 坐标的屏幕范围校验放在执行前，由调用方传入屏幕尺寸。
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from enum import Enum


class OperationError(ValueError):
    """操作参数不合法（面向用户的中文错误信息）。"""


class OperationType(str, Enum):
    """七种基础操作，值即计划文件中的命令字。"""

    CLICK = "cl"
    DOUBLE_CLICK = "dc"
    RIGHT_CLICK = "rc"
    MOVE = "mv"
    PRESS_DOWN = "pd"
    RELEASE = "rl"
    DELAY = "dl"

    @property
    def label(self) -> str:
        return _LABELS[self]

    @property
    def needs_position(self) -> bool:
        return self in POSITION_TYPES

    @property
    def needs_seconds(self) -> bool:
        return self is OperationType.DELAY


_LABELS: dict[OperationType, str] = {
    OperationType.CLICK: "单击",
    OperationType.DOUBLE_CLICK: "双击",
    OperationType.RIGHT_CLICK: "右键",
    OperationType.MOVE: "移动",
    OperationType.PRESS_DOWN: "按下",
    OperationType.RELEASE: "释放",
    OperationType.DELAY: "延迟",
}

POSITION_TYPES = frozenset(
    {
        OperationType.CLICK,
        OperationType.DOUBLE_CLICK,
        OperationType.RIGHT_CLICK,
        OperationType.MOVE,
        OperationType.PRESS_DOWN,
    }
)

#: 计划文件里出现过的命令字（用于解析，允许大小写）
COMMAND_TYPES: dict[str, OperationType] = {item.value: item for item in OperationType}

#: 计划文件中单个操作的最大数量，防止病态文件拖垮界面
MAX_OPERATIONS = 1000


def format_seconds(value: float) -> str:
    """把秒数格式化为简洁文本：0.5 -> "0.5"，1.0 -> "1"。"""
    rounded = round(float(value), 3)
    text = f"{rounded:g}"
    return text


@dataclass(slots=True)
class Operation:
    """一个原子鼠标操作。"""

    type: OperationType
    x: int | None = None
    y: int | None = None
    seconds: float | None = None

    def __post_init__(self) -> None:
        if isinstance(self.type, str):
            self.type = OperationType(self.type)
        if self.x is not None:
            self.x = int(self.x)
        if self.y is not None:
            self.y = int(self.y)
        if self.seconds is not None:
            self.seconds = float(self.seconds)

    # -- 校验 --------------------------------------------------------------
    def validate(self, screen_size: tuple[int, int] | None = None) -> None:
        """校验参数，失败时抛出 :class:`OperationError`。"""
        if self.type.needs_position:
            if self.x is None or self.y is None:
                raise OperationError("请填写 X / Y 坐标")
            if self.x < 0 or self.y < 0:
                raise OperationError("坐标不能为负数")
            if screen_size is not None:
                width, height = screen_size
                if self.x >= width or self.y >= height:
                    raise OperationError(
                        f"坐标 ({self.x},{self.y}) 超出屏幕范围 "
                        f"(0~{width - 1}, 0~{height - 1})"
                    )
        elif self.type.needs_seconds:
            if self.seconds is None:
                raise OperationError("请填写延迟秒数")
            if self.seconds < 0:
                raise OperationError("延迟秒数不能为负数")
            if self.seconds > 3600:
                raise OperationError("延迟秒数不能超过 3600 秒")

    # -- 序列化 ------------------------------------------------------------
    def to_text(self) -> str:
        if self.type.needs_position:
            return f"{self.type.value}({self.x},{self.y})"
        if self.type.needs_seconds:
            return f"{self.type.value}({format_seconds(self.seconds or 0.0)})"
        return f"{self.type.value}()"

    @classmethod
    def from_text(cls, command: str, arguments: Sequence[str]) -> Operation:
        op_type = COMMAND_TYPES.get(command.lower())
        if op_type is None:
            raise OperationError(f"未知操作 “{command}”")
        args = [part.strip() for part in arguments if part.strip() != ""]
        if op_type.needs_position:
            if len(args) != 2:
                raise OperationError(f"{op_type.label} 需要 2 个参数：x,y")
            try:
                x, y = int(args[0]), int(args[1])
            except ValueError as exc:
                raise OperationError("坐标必须是整数") from exc
            operation = cls(type=op_type, x=x, y=y)
        elif op_type.needs_seconds:
            if len(args) != 1:
                raise OperationError(f"{op_type.label} 需要 1 个参数：秒数")
            try:
                seconds = float(args[0])
            except ValueError as exc:
                raise OperationError("延迟秒数必须是数字") from exc
            operation = cls(type=op_type, seconds=seconds)
        else:
            if args:
                raise OperationError(f"{op_type.label} 不接受参数")
            operation = cls(type=op_type)
        operation.validate()
        return operation

    def copy(self) -> Operation:
        return Operation(self.type, self.x, self.y, self.seconds)

    def summary(self) -> str:
        """给日志/状态栏使用的简短描述。"""
        if self.type.needs_position:
            return f"{self.type.label} ({self.x}, {self.y})"
        if self.type.needs_seconds:
            return f"{self.type.label} {format_seconds(self.seconds or 0.0)} 秒"
        return self.type.label


@dataclass
class Plan:
    """按顺序执行的操作集合。"""

    operations: list[Operation] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.operations)

    def __iter__(self) -> Iterator[Operation]:
        return iter(self.operations)

    def __getitem__(self, index: int) -> Operation:
        return self.operations[index]

    @property
    def is_empty(self) -> bool:
        return not self.operations

    def add(self, operation: Operation, index: int | None = None) -> int:
        if len(self.operations) >= MAX_OPERATIONS:
            raise OperationError(f"操作数量不能超过 {MAX_OPERATIONS} 个")
        if index is None or index >= len(self.operations):
            self.operations.append(operation)
            return len(self.operations) - 1
        index = max(0, index)
        self.operations.insert(index, operation)
        return index

    def remove(self, index: int) -> Operation:
        self._check_index(index)
        return self.operations.pop(index)

    def move(self, index: int, offset: int) -> int:
        """把第 index 个操作上移/下移 offset 位，返回新位置。"""
        self._check_index(index)
        target = max(0, min(len(self.operations) - 1, index + offset))
        if target == index:
            return index
        operation = self.operations.pop(index)
        self.operations.insert(target, operation)
        return target

    def duplicate(self, index: int) -> int:
        self._check_index(index)
        return self.add(self.operations[index].copy(), index + 1)

    def clear(self) -> None:
        self.operations.clear()

    def _check_index(self, index: int) -> None:
        if not 0 <= index < len(self.operations):
            raise IndexError(f"操作索引越界：{index}")

    def to_text(self) -> str:
        return " ".join(operation.to_text() for operation in self.operations)

    def validate(self, screen_size: tuple[int, int] | None = None) -> list[str]:
        """逐项校验，返回带序号的错误列表（空列表表示全部合法）。"""
        errors: list[str] = []
        for index, operation in enumerate(self.operations, start=1):
            try:
                operation.validate(screen_size)
            except OperationError as exc:
                errors.append(f"第 {index} 个操作：{exc}")
        return errors

    def copy(self) -> Plan:
        return Plan([operation.copy() for operation in self.operations])
