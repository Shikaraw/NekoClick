"""主窗口回归测试（真实 Tk 控件 + 假鼠标后端）。"""

from __future__ import annotations

import gc
import time
import tkinter as tk

import pytest

from nekoclick.config import Settings
from nekoclick.core.model import Operation, OperationType
from nekoclick.ui import app as app_module
from nekoclick.ui.app import NekoClickApp
from nekoclick.updater.client import CheckResult
from nekoclick.updater.sources import ReleaseAsset, ReleaseInfo


class FakeChecker:
    def __init__(self, result):
        self.result = result
        self.calls = 0

    def check(self, **_kwargs):
        self.calls += 1
        return self.result


class MessageBoxRecorder:
    def __init__(self):
        self.info = []
        self.errors = []
        self.warnings = []
        self.answer = True

    def showinfo(self, title, message, **kwargs):
        self.info.append((title, message))

    def showerror(self, title, message, **kwargs):
        self.errors.append((title, message))

    def showwarning(self, title, message, **kwargs):
        self.warnings.append((title, message))

    def askyesno(self, title, message, **kwargs):
        return self.answer


def make_settings(**overrides) -> Settings:
    base = dict(
        auto_check_updates=False,
        operation_interval=0.0,
        move_duration=0.0,
        repeat_count=1,
    )
    base.update(overrides)
    return Settings(**base).validate()


def create_app_with_retry(backend) -> NekoClickApp:
    """Windows 上连续创建 Tk 解释器偶发初始化失败，重试几次保证测试稳定。"""
    last_error = None
    for attempt in range(4):
        try:
            return NekoClickApp(
                settings=make_settings(), backend=backend, auto_check=False
            )
        except tk.TclError as exc:  # pragma: no cover - 环境相关
            last_error = exc
            gc.collect()
            time.sleep(0.25 * (attempt + 1))
    raise AssertionError(f"无法创建 Tk 窗口：{last_error}")


@pytest.fixture()
def msg(monkeypatch):
    recorder = MessageBoxRecorder()
    monkeypatch.setattr(app_module.messagebox, "showinfo", recorder.showinfo)
    monkeypatch.setattr(app_module.messagebox, "showerror", recorder.showerror)
    monkeypatch.setattr(app_module.messagebox, "showwarning", recorder.showwarning)
    monkeypatch.setattr(app_module.messagebox, "askyesno", recorder.askyesno)
    return recorder


@pytest.fixture()
def app(data_dir, backend, msg):
    instance = create_app_with_retry(backend)
    instance.withdraw()
    yield instance
    try:
        instance.destroy()
    except tk.TclError:
        pass
    # 等待 Tcl 解释器完全释放，避免下一个用例创建 Tk 时偶发初始化失败
    gc.collect()
    time.sleep(0.05)


def pump(app: NekoClickApp, seconds: float = 0.6) -> None:
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.005)


def pump_until(app: NekoClickApp, predicate, timeout: float = 5.0) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        app.update()
        if predicate():
            return True
        time.sleep(0.01)
    return False


def set_row(row, operation: Operation) -> None:
    row.set_operation(operation)


def test_initial_state(app):
    assert len(app.rows) == 1
    assert app.dirty is False
    assert "未命名计划" in app.title()
    assert app._count_label.cget("text") == "1 个操作"


def test_add_and_reorder_rows(app):
    app.rows[0].set_operation(Operation(OperationType.CLICK, 10, 20))
    app._add_row(Operation(OperationType.DELAY, seconds=0.5))
    app._add_row(Operation(OperationType.RELEASE))
    assert len(app.rows) == 3
    assert app._count_label.cget("text") == "3 个操作"

    app._move_row(app.rows[2], -1)
    assert [row.current_type for row in app.rows] == [
        OperationType.CLICK,
        OperationType.RELEASE,
        OperationType.DELAY,
    ]

    app._duplicate_row(app.rows[0])
    assert len(app.rows) == 4
    assert app.rows[1].current_type is OperationType.CLICK

    app._delete_row(app.rows[0])
    assert len(app.rows) == 3


def test_delete_last_row_resets_to_click(app):
    app.rows[0].set_operation(Operation(OperationType.DELAY, seconds=1))
    app._delete_row(app.rows[0])
    assert len(app.rows) == 1
    assert app.rows[0].current_type is OperationType.CLICK


def test_collect_plan_detects_empty_coordinates(app):
    plan, errors = app._collect_plan()
    assert plan.is_empty
    assert errors and errors[0].startswith("第 1 行")

    app.rows[0].set_operation(Operation(OperationType.CLICK, 100, 200))
    plan, errors = app._collect_plan()
    assert not errors
    assert plan[0].x == 100


def test_save_and_open_plan(app, tmp_path, monkeypatch):
    target = tmp_path / "plan.txt"
    app.rows[0].set_operation(Operation(OperationType.CLICK, 120, 240))
    app._add_row(Operation(OperationType.DELAY, seconds=0.5))
    monkeypatch.setattr(
        app_module.filedialog, "asksaveasfilename", lambda **_k: str(target)
    )

    app._save_plan()
    assert target.exists()
    assert target.read_text(encoding="utf-8").strip() == "cl(120,240) dl(0.5)"
    assert app.dirty is False
    assert app.current_path == target

    # 清空后重新打开
    for row in list(app.rows):
        row.destroy()
    app.rows.clear()
    app._add_row(scroll_to=False)
    monkeypatch.setattr(
        app_module.filedialog, "askopenfilename", lambda **_k: str(target)
    )
    app._open_plan()
    assert len(app.rows) == 2
    assert app.rows[0].current_type is OperationType.CLICK
    assert app.rows[1].current_type is OperationType.DELAY


def test_open_plan_reports_format_error(app, tmp_path, monkeypatch, msg):
    broken = tmp_path / "broken.txt"
    broken.write_text("cl(1,2) nope", encoding="utf-8")
    monkeypatch.setattr(
        app_module.filedialog, "askopenfilename", lambda **_k: str(broken)
    )
    app._open_plan()
    assert msg.errors
    assert "无法打开计划" in msg.errors[0][0]


def test_execute_plan_calls_backend(app, backend, msg):
    app.rows[0].set_operation(Operation(OperationType.CLICK, 11, 22))
    app._add_row(Operation(OperationType.DELAY, seconds=0.01))
    app._add_row(Operation(OperationType.RELEASE))

    app._start_execution(1)
    assert pump_until(app, lambda: not app._running, timeout=5.0)

    assert backend.calls == [("click", 11, 22), ("release",)]
    assert len(msg.info) == 1
    assert "执行完毕" in msg.info[0][1]
    assert "成功 3 次" in msg.info[0][1]


def test_execute_with_invalid_row_is_blocked(app, backend, msg):
    app.rows[0].set_operation(Operation(OperationType.CLICK, 10, 10))
    app._add_row(Operation(OperationType.CLICK))  # 空坐标
    app._start_execution(1)
    assert not app._running
    assert backend.calls == []
    assert msg.errors
    assert "无法执行" in msg.errors[0][0]


def test_capture_fills_row(app, backend):
    backend.position_value = (321, 654)
    from nekoclick.ui.dialogs import PositionCaptureDialog

    dialogs = []
    original = PositionCaptureDialog

    def factory(*args, **kwargs):
        dialog = original(*args, **kwargs)
        dialogs.append(dialog)
        return dialog

    app_module.PositionCaptureDialog = factory
    try:
        app.rows[0].set_operation(Operation(OperationType.CLICK))
        app._capture_for_row(app.rows[0])
        assert dialogs
        dialog = dialogs[0]
        pump(app, 0.2)
        dialog._apply()
        assert app.rows[0].get_operation().x == 321
        assert app.rows[0].get_operation().y == 654
    finally:
        app_module.PositionCaptureDialog = original


def test_settings_dialog_validates_and_saves(app, msg):
    from nekoclick.ui.dialogs import SettingsDialog

    captured = []
    dialog = SettingsDialog(app, app.settings, captured.append)
    dialog._vars["capture_still_seconds"].set("abc")
    dialog._save()
    assert not captured
    assert "必须是数字" in dialog._error_label.cget("text")

    dialog._vars["capture_still_seconds"].set("1.5")
    dialog._vars["operation_interval"].set("0.2")
    dialog._vars["repeat_count"].set("3")
    dialog._save()
    assert captured
    assert captured[0].capture_still_seconds == 1.5
    assert captured[0].operation_interval == 0.2
    assert captured[0].repeat_count == 3


def test_update_check_sets_badge(app, monkeypatch, msg):
    release = ReleaseInfo(
        version="0.2.0",
        notes="新版本说明",
        page_url="https://github.com/Shikaraw/NekoClick/releases/tag/v0.2.0",
        source="测试源",
        assets={
            "windows": ReleaseAsset(
                name="NekoClick-Setup-0.2.0.exe",
                url="https://example.com/setup.exe",
                size=1024,
            )
        },
    )
    result = CheckResult(
        current_version="0.1.0", release=release, update_available=True,
        asset=release.assets["windows"],
    )
    checker = FakeChecker(result)
    app._checker_factory = lambda mode: checker
    shown = []
    monkeypatch.setattr(app, "_show_update_dialog", lambda: shown.append(True))

    app._start_update_check(manual=True)
    assert pump_until(app, lambda: app._pending_update is not None)
    assert app._pending_update is result
    assert shown == [True]
    assert "0.2.0" in app._update_badge.cget("text")
    assert float(app.settings.last_update_check) > 0


def test_update_check_reports_latest(app, monkeypatch, msg):
    release = ReleaseInfo(
        version="0.1.0",
        notes="",
        page_url="https://github.com/Shikaraw/NekoClick/releases",
        source="测试源",
        assets={},
    )
    result = CheckResult(
        current_version="0.1.0", release=release, update_available=False
    )
    checker = FakeChecker(result)
    app._checker_factory = lambda mode: checker
    app._start_update_check(manual=True)
    assert pump_until(app, lambda: not app._update_checking)
    assert any("已是最新版本" in message for _title, message in msg.info)


def test_update_check_all_sources_failed_is_not_reported_as_latest(app, msg):
    result = CheckResult(
        current_version="0.1.0",
        release=None,
        update_available=False,
        errors=[("GitHub API", "网络不可达")],
    )
    app._checker_factory = lambda mode: FakeChecker(result)
    app._start_update_check(manual=True)
    assert pump_until(app, lambda: not app._update_checking)
    assert "检查更新失败" in app._status_label.cget("text")
    assert any("检查更新失败" in title for title, _m in msg.errors)
    assert not any("已是最新版本" in message for _t, message in msg.info)


def test_close_clean_app(app, msg):
    app._on_close()
    with pytest.raises(tk.TclError):
        app.winfo_exists()
