"""NekoClick 核心：计划模型、文本格式、鼠标后端与执行器。"""

from .backend import BackendError, ExecutionAborted, OperationBackend, PyAutoGUIBackend
from .executor import Executor, RunResult
from .model import (
    COMMAND_TYPES,
    MAX_OPERATIONS,
    Operation,
    OperationError,
    OperationType,
    Plan,
    format_seconds,
)
from .plan_io import PlanFormatError, dumps, load, loads, save

__all__ = [
    "BackendError",
    "ExecutionAborted",
    "OperationBackend",
    "PyAutoGUIBackend",
    "Executor",
    "RunResult",
    "COMMAND_TYPES",
    "MAX_OPERATIONS",
    "Operation",
    "OperationError",
    "OperationType",
    "Plan",
    "format_seconds",
    "PlanFormatError",
    "dumps",
    "loads",
    "load",
    "save",
]
