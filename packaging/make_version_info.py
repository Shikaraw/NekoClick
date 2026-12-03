"""生成 PyInstaller 使用的 Windows 文件版本资源。

版本号从 nekoclick.version 读取，避免手工同步。
输出：build/version_info.txt
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nekoclick.version import (  # noqa: E402
    APP_NAME,
    COPYRIGHT,
    __version__,
    version_tuple,
)

TEMPLATE = """# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={version_tuple},
    prodvers={version_tuple},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        '040904B0',
        [StringStruct('CompanyName', 'Shikaraw'),
         StringStruct('FileDescription', 'NekoClick Auto Clicker'),
         StringStruct('FileVersion', '{version}'),
         StringStruct('InternalName', 'NekoClick'),
         StringStruct('LegalCopyright', '{copyright}'),
         StringStruct('OriginalFilename', 'NekoClick.exe'),
         StringStruct('ProductName', 'NekoClick'),
         StringStruct('ProductVersion', '{version}')])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def main() -> None:
    build_dir = ROOT / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    content = TEMPLATE.format(
        version_tuple=repr(version_tuple()),
        version=__version__,
        copyright=COPYRIGHT.replace("'", ""),
    )
    target = build_dir / "version_info.txt"
    target.write_text(content, encoding="utf-8")
    print(f"版本资源已生成：{target}（{APP_NAME} {__version__}）")


if __name__ == "__main__":
    main()
