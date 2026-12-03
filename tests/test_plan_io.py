"""计划文本格式测试：兼容性、容错与错误定位。"""

from __future__ import annotations

import pytest

from nekoclick.core.model import Operation, OperationType, Plan
from nekoclick.core.plan_io import PlanFormatError, dumps, load, loads, save


def test_dumps_and_loads_roundtrip():
    plan = Plan(
        [
            Operation(OperationType.CLICK, 100, 200),
            Operation(OperationType.DELAY, seconds=0.5),
            Operation(OperationType.MOVE, 300, 400),
            Operation(OperationType.RELEASE),
        ]
    )
    text = dumps(plan)
    assert text == "cl(100,200) dl(0.5) mv(300,400) rl()"
    assert loads(text).to_text() == text


def test_legacy_format_is_unchanged():
    legacy = "cl(1322,824) mv(438,930) dl(1.0) rc(1876,1565)"
    plan = loads(legacy)
    assert len(plan) == 4
    assert plan[0] == Operation(OperationType.CLICK, 1322, 824)
    assert plan[2].seconds == 1.0


def test_accepts_newlines_tabs_and_comments():
    text = """
    # 我的计划
    cl(10, 20)   dl(0.2)
    # 收尾
    rl()
    """
    plan = loads(text)
    assert plan.to_text() == "cl(10,20) dl(0.2) rl()"


def test_accepts_argument_spaces():
    plan = loads("cl( 1 , 2 ) dl( 0.5 )")
    assert plan[0].x == 1 and plan[0].y == 2
    assert plan[1].seconds == 0.5


def test_command_case_insensitive():
    plan = loads("CL(1,2) Dl(0.1)")
    assert plan[0].type is OperationType.CLICK
    assert plan[1].type is OperationType.DELAY


def test_empty_text_rejected():
    with pytest.raises(PlanFormatError, match="为空"):
        loads("   \n  ")
    with pytest.raises(PlanFormatError, match="为空"):
        loads(None)


def test_garbage_rejected():
    with pytest.raises(PlanFormatError, match="没有识别到"):
        loads("hello world")
    with pytest.raises(PlanFormatError, match="无法识别"):
        loads("cl(1,2) ??? mv(3,4)")
    with pytest.raises(PlanFormatError, match="无法识别"):
        loads("cl(1,2) trailing")


def test_error_message_contains_operation_index():
    with pytest.raises(PlanFormatError, match="第 2 个操作"):
        loads("cl(1,2) xx(3,4)")


def test_unknown_op_and_bad_values():
    with pytest.raises(PlanFormatError, match="未知操作"):
        loads("zz(1,2)")
    with pytest.raises(PlanFormatError, match="整数"):
        loads("cl(1.5,2)")
    with pytest.raises(PlanFormatError, match="负数"):
        loads("cl(-1,2)")
    with pytest.raises(PlanFormatError, match="不接受参数"):
        loads("rl(1)")


def test_too_many_operations_rejected():
    from nekoclick.core.model import MAX_OPERATIONS

    text = " ".join(["rl()"] * (MAX_OPERATIONS + 1))
    with pytest.raises(PlanFormatError, match="上限"):
        loads(text)


def test_save_and_load_file(tmp_path):
    path = tmp_path / "plan.txt"
    plan = Plan([Operation(OperationType.CLICK, 5, 6)])
    saved = save(plan, path)
    assert saved == path
    assert path.read_text(encoding="utf-8") == "cl(5,6)\n"
    assert load(path) == plan


def test_load_utf8_bom(tmp_path):
    path = tmp_path / "bom.txt"
    path.write_text("\ufeffcl(1,2)\n", encoding="utf-8")
    assert load(path).to_text() == "cl(1,2)"


def test_load_gbk_fallback(tmp_path):
    path = tmp_path / "gbk.txt"
    path.write_bytes("cl(7,8) # 中文注释".encode("gbk"))
    assert load(path).to_text() == "cl(7,8)"


def test_save_creates_parent(tmp_path):
    path = tmp_path / "nested" / "dir" / "plan.txt"
    save(Plan([Operation(OperationType.RELEASE)]), path)
    assert path.exists()


def test_load_missing_file(tmp_path):
    with pytest.raises(PlanFormatError, match="无法读取"):
        load(tmp_path / "missing.txt")
