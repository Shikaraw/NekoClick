# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置：生成单文件 NekoClick.exe。"""

from pathlib import Path

ROOT = Path(SPECPATH).parent
VERSION_FILE = ROOT / "build" / "version_info.txt"

analysis = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ROOT / "nekoclick" / "resources"), "nekoclick/resources")],
    hiddenimports=[
        "pyautogui",
        "pyautogui._pyautogui_win",
        "pyscreeze",
        "pymsgbox",
        "pygetwindow",
        "mouseinfo",
        "pyperclip",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6",
        "PyQt5",
        "PyQt6",
        "numpy",
        "pandas",
        "matplotlib",
        "scipy",
        "cv2",  # pyscreeze 的可选依赖，本项目不使用图像识别
        "PIL._avif",
        "PIL._webp",
        "pytest",
        "unittest",
        "pydoc_data",
        "tkinter.test",
        "test",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="NekoClick",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "nekoclick.ico"),
    version=str(VERSION_FILE) if VERSION_FILE.exists() else None,
)
