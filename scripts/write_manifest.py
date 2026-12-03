#!/usr/bin/env python3
"""生成 update/version.json 更新清单。

用法：
  # 只写版本与下载地址（不包含大小/哈希）
  python scripts/write_manifest.py --version 0.1.0 --notes-file docs/release-notes-v0.1.0.md

  # 发布流水线：包含实际文件大小与 SHA-256
  python scripts/write_manifest.py --version 0.1.0 \
      --windows NekoClick-Setup-0.1.0.exe \
      --android NekoClick-0.1.0-android.apk \
      --output update/version.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_REPO = "Shikaraw/NekoClick"
DEFAULT_OUTPUT = Path("update/version.json")
NOTES_LIMIT = 4000


def sha256_of(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def asset_entry(
    version: str,
    repo: str,
    filename: str | None,
    path: Path | None,
) -> dict | None:
    if filename is None:
        return None
    entry: dict = {
        "name": filename,
        "url": f"https://github.com/{repo}/releases/download/v{version}/{filename}",
    }
    if path is not None:
        size, digest = sha256_of(path)
        entry["size"] = size
        entry["sha256"] = digest
    return entry


def main() -> int:
    parser = argparse.ArgumentParser(description="生成 NekoClick 更新清单")
    parser.add_argument("--version", required=True, help="版本号，例如 0.1.0")
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--page-url", default=None)
    parser.add_argument("--notes-file", default=None)
    parser.add_argument("--notes", default=None)
    parser.add_argument("--windows", default=None, help="Windows 安装包文件名")
    parser.add_argument("--android", default=None, help="Android APK 文件名")
    parser.add_argument("--windows-path", default=None, help="用于计算哈希的本地路径")
    parser.add_argument("--android-path", default=None, help="用于计算哈希的本地路径")
    parser.add_argument("--channel", default="stable")
    args = parser.parse_args()

    version = args.version.lstrip("vV")
    page_url = args.page_url or f"https://github.com/{args.repo}/releases/tag/v{version}"

    notes = args.notes or ""
    if args.notes_file:
        notes_path = Path(args.notes_file)
        if notes_path.is_file():
            notes = notes_path.read_text(encoding="utf-8")
    notes = notes.strip()
    if len(notes) > NOTES_LIMIT:
        notes = notes[:NOTES_LIMIT].rstrip() + "\n\n…（完整说明请查看发布页）"

    windows_name = args.windows or f"NekoClick-Setup-{version}.exe"
    android_name = args.android or f"NekoClick-{version}-android.apk"

    assets = {}
    windows_entry = asset_entry(
        version,
        args.repo,
        windows_name,
        Path(args.windows_path) if args.windows_path else None,
    )
    android_entry = asset_entry(
        version,
        args.repo,
        android_name,
        Path(args.android_path) if args.android_path else None,
    )
    if windows_entry:
        assets["windows"] = windows_entry
    if android_entry:
        assets["android"] = android_entry

    manifest = {
        "schema": 1,
        "version": version,
        "channel": args.channel,
        "published_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "page_url": page_url,
        "notes": notes,
        "assets": assets,
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"更新清单已写入：{output}（v{version}）")
    for platform, entry in assets.items():
        extra = f", {entry.get('size')} 字节" if entry.get("size") else ""
        print(f"  {platform}: {entry['name']}{extra}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
