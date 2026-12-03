"""pytest 公共夹具：隔离用户数据目录，提供假鼠标后端。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture()
def data_dir(tmp_path, monkeypatch):
    """把 %APPDATA%/NekoClick 重定向到临时目录。"""
    target = tmp_path / "appdata"
    monkeypatch.setenv("NEKOCLICK_HOME", str(target))
    return target


class FakeBackend:
    """记录调用序列的鼠标后端，测试中不会真的移动鼠标。"""

    def __init__(self, screen=(1920, 1080)):
        self.calls: list[tuple] = []
        self.screen = screen
        self.position_value = (10, 20)
        self.sleeps: list[float] = []
        self.fail_on: dict[str, Exception] = {}

    def _record(self, name, *args):
        exc = self.fail_on.get(name)
        if exc is not None:
            raise exc
        self.calls.append((name,) + args)

    def screen_size(self):
        return self.screen

    def position(self):
        return self.position_value

    def click(self, x, y):
        self._record("click", x, y)

    def double_click(self, x, y):
        self._record("double_click", x, y)

    def right_click(self, x, y):
        self._record("right_click", x, y)

    def move(self, x, y, duration):
        self._record("move", x, y, duration)

    def press_down(self, x, y):
        self._record("press_down", x, y)

    def release(self):
        self._record("release")

    def sleep(self, seconds):
        self.sleeps.append(seconds)


@pytest.fixture()
def backend():
    return FakeBackend()


@pytest.fixture()
def fake_backend_class():
    return FakeBackend
