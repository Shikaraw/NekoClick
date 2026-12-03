"""设置读写与容错测试。"""

from __future__ import annotations

import json
import time

from nekoclick.config import (
    AUTO_CHECK_INTERVAL,
    MAX_REPEAT,
    Settings,
    load_settings,
    save_settings,
)


def test_defaults(data_dir):
    settings = load_settings()
    assert settings.capture_still_seconds == 1.0
    assert settings.operation_interval == 0.3
    assert settings.auto_check_updates is True
    assert settings.update_source == "auto"


def test_save_and_load_roundtrip(data_dir):
    settings = Settings(
        capture_still_seconds=2.5,
        operation_interval=0.05,
        move_duration=0.8,
        repeat_count=7,
        auto_check_updates=False,
        update_source="mirror",
        failsafe=False,
    )
    save_settings(settings)
    loaded = load_settings()
    assert loaded == settings


def test_corrupt_json_falls_back_to_defaults(data_dir):
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "settings.json").write_text("{not json", encoding="utf-8")
    assert load_settings() == Settings().validate()


def test_unknown_fields_ignored(data_dir):
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "settings.json").write_text(
        json.dumps({"operation_interval": 0.6, "future_field": 1}), encoding="utf-8"
    )
    assert load_settings().operation_interval == 0.6


def test_values_are_clamped(data_dir):
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "settings.json").write_text(
        json.dumps(
            {
                "capture_still_seconds": 999,
                "operation_interval": -5,
                "move_duration": 100,
                "repeat_count": 0,
                "update_source": "something",
            }
        ),
        encoding="utf-8",
    )
    settings = load_settings()
    assert settings.capture_still_seconds == 30.0
    assert settings.operation_interval == 0.0
    assert settings.move_duration == 5.0
    assert settings.repeat_count == 1
    assert settings.update_source == "auto"


def test_wrong_types_are_tolerated(data_dir):
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "settings.json").write_text(
        json.dumps(
            {
                "capture_still_seconds": "abc",
                "operation_interval": True,
                "repeat_count": "12",
                "auto_check_updates": "false",
            }
        ),
        encoding="utf-8",
    )
    settings = load_settings()
    assert settings.capture_still_seconds == 1.0
    assert settings.operation_interval == 0.3
    assert settings.repeat_count == 12
    assert settings.auto_check_updates is False


def test_repeat_clamped(data_dir):
    settings = Settings(repeat_count=10**9).validate()
    assert settings.repeat_count == MAX_REPEAT


def test_auto_check_due():
    now = time.time()
    enabled = Settings(auto_check_updates=True, last_update_check=0.0)
    assert enabled.auto_check_due(now)
    recent = Settings(auto_check_updates=True, last_update_check=now - 10)
    assert not recent.auto_check_due(now)
    stale = Settings(
        auto_check_updates=True, last_update_check=now - AUTO_CHECK_INTERVAL - 1
    )
    assert stale.auto_check_due(now)
    disabled = Settings(auto_check_updates=False, last_update_check=0.0)
    assert not disabled.auto_check_due(now)


def test_save_is_atomic(data_dir):
    settings = Settings(repeat_count=3)
    save_settings(settings)
    payload = json.loads((data_dir / "settings.json").read_text(encoding="utf-8"))
    assert payload["repeat_count"] == 3
    # 不应残留临时文件
    assert not list(data_dir.glob("settings-*.tmp"))
