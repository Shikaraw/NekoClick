# 第三方组件与许可

NekoClick 本体以 GPL-3.0 发布。以下组件随项目分发或参与构建，版权归各自作者所有。

## 桌面端

| 组件 | 版本 | 许可 | 用途 |
| --- | --- | --- | --- |
| [Python](https://www.python.org/) | 3.10+ | PSF License | 运行时 |
| [Tcl/Tk](https://www.tcl.tk/) | 8.6 | Tcl/Tk License | 图形界面 |
| [PyAutoGUI](https://github.com/asweigart/pyautogui) | ≥0.9.54 | BSD-3-Clause | 鼠标控制 |
| [PyScreeze](https://github.com/asweigart/pyscreeze) | 随 PyAutoGUI | BSD-3-Clause | 屏幕尺寸/定位 |
| [PyMsgBox](https://github.com/asweigart/pymsgbox) | 随 PyAutoGUI | BSD-3-Clause | 对话框（间接依赖） |
| [PyGetWindow](https://github.com/asweigart/pygetwindow) | 随 PyAutoGUI | BSD-3-Clause | 窗口信息（间接依赖） |
| [MouseInfo](https://github.com/asweigart/mouseinfo) | 随 PyAutoGUI | BSD-3-Clause | 鼠标信息（间接依赖） |
| [Pyperclip](https://github.com/asweigart/pyperclip) | 随 PyAutoGUI | BSD-3-Clause | 剪贴板（间接依赖） |
| [Pillow](https://python-pillow.org/) | ≥9.0 | MIT-CMU | 图标生成 / PyScreeze 依赖 |
| [PyInstaller](https://pyinstaller.org/) | ≥6.10 | GPL-2.0-or-later with bootloader exception | 打包 exe |
| [Inno Setup](https://jrsoftware.org/isinfo.php) | 6.x | Inno Setup License | 安装程序 |
| [Inno Setup 简体中文语言文件](https://github.com/kira-96/Inno-Setup-Chinese-Simplified-Translation) | 6.5+ | 随 Inno Setup 分发 | 安装向导中文 |
| [Ruff](https://docs.astral.sh/ruff/) | ≥0.6 | MIT | 代码检查（开发依赖） |
| [pytest](https://pytest.org/) | ≥8.0 | MIT | 测试（开发依赖） |

## 安卓端

| 组件 | 版本 | 许可 | 用途 |
| --- | --- | --- | --- |
| [Kotlin](https://kotlinlang.org/) | 2.1.20 | Apache-2.0 | 开发语言 |
| [AndroidX Core](https://developer.android.com/jetpack/androidx) | 1.16.0 | Apache-2.0 | 基础库 |
| [Activity Compose](https://developer.android.com/jetpack/androidx/releases/activity) | 1.10.1 | Apache-2.0 | Compose 宿主 |
| [Lifecycle Runtime](https://developer.android.com/jetpack/androidx/releases/lifecycle) | 2.9.0 | Apache-2.0 | 生命周期 |
| [Jetpack Compose UI](https://developer.android.com/jetpack/compose) | 1.7.8 | Apache-2.0 | 声明式界面 |
| [Material 3](https://m3.material.io/) | 1.3.1 | Apache-2.0 | 设计系统 |
| [Material Icons Extended](https://developer.android.com/jetpack/compose) | 1.7.8 | Apache-2.0 | 图标 |
| [JUnit 4](https://junit.org/junit4/) | 4.13.2 | EPL-1.0 | 单元测试（开发依赖） |
| [Gradle](https://gradle.org/) | 8.13 | Apache-2.0 | 构建工具 |
| [Android Gradle Plugin](https://developer.android.com/build) | 8.11.1 | Apache-2.0 | 构建插件 |

## 图标

`assets/nekoclick.ico` / `assets/nekoclick.png` 与安卓自适应图标由本项目的
`packaging/make_icon.py`（Pillow 绘制）生成，采用与项目一致的 GPL-3.0 许可。

> 若你是版权持有人并认为本项目使用某组件的方式不当，请提交 Issue，我们会及时处理。
