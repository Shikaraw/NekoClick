# NekoClick

**轻量级自动鼠标点击器 · Windows + Android**

把一个个鼠标操作编排成可保存、可循环、可复用的计划，适合自动化重复点击、拖拽、定时操作等场景。
桌面端使用 Python / tkinter，安卓端使用 Kotlin + Jetpack Compose，两者共享同一套计划文本格式。

[![Release](https://img.shields.io/github/v/release/Shikaraw/NekoClick?label=release)](https://github.com/Shikaraw/NekoClick/releases/latest)
[![CI](https://github.com/Shikaraw/NekoClick/actions/workflows/ci.yml/badge.svg)](https://github.com/Shikaraw/NekoClick/actions/workflows/ci.yml)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Android-1565C0)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue.svg)](LICENSE)

![NekoClick 桌面端](docs/images/desktop-main.png)

## 下载

| 平台 | 文件 | 说明 |
| --- | --- | --- |
| Windows 10/11 | [`NekoClick-Setup-0.1.1.exe`](https://github.com/Shikaraw/NekoClick/releases/latest) | 安装程序，按用户安装，无需管理员权限 |
| Android 8.0+ | [`NekoClick-0.1.1-android.apk`](https://github.com/Shikaraw/NekoClick/releases/latest) | 已签名 APK，需开启无障碍服务 |

> **从 v0.1.0 升级的安卓用户请注意：** v0.1.1 更换了签名密钥（旧密钥已泄露作废），
> 无法直接覆盖安装。请先卸载 v0.1.0，再安装 v0.1.1；卸载会清除应用内保存的计划，请提前导出。

发布页同时提供 `SHA256SUMS.txt`，下载后可校验：

```powershell
Get-FileHash .\NekoClick-Setup-0.1.1.exe -Algorithm SHA256
```

> 安装包未购买代码签名证书，Windows SmartScreen 可能提示「未知发布者」；请以发布页提供的 SHA-256 为准。

## 功能特性

### 桌面端（Windows）

- 7 种操作：**单击 / 双击 / 右键 / 移动 / 按下 / 释放 / 延迟**，可任意排序、复制、删除
- **坐标拾取**：鼠标停在目标位置，静止达到设定时间后自动捕获坐标，可一键填入指定行
- **异步执行**：执行过程不阻塞界面，实时显示进度与当前操作，可随时停止
- **重复执行**：整份计划循环 N 轮，失败操作在执行结束后一次性汇总
- **计划保存 / 打开**：纯文本格式，兼容旧版 NekoClick 计划
- **失效保护**：鼠标移到屏幕左上角立即中止（默认开启）
- **多源自动更新**：GitHub 官方 + 镜像回退，下载后校验 SHA-256 并静默安装
- 高 DPI 适配、快捷键、深色/浅色友好的卡片式界面

### 安卓端（Android 8.0+）

- 基于 **AccessibilityService** 的免 root 手势执行：单击 / 双击 / 长按 / 滑动 / 延迟 / 返回 / 主页 / 最近任务
- **悬浮球控制**：可拖动，点击开始/停止，运行时显示进度
- **坐标拾取**：全屏准星跟随手指，松手即取屏幕坐标
- 计划编辑、重复次数、操作间隔、长按时长可调
- 计划文本与桌面端互通（导出 / 导入 `.txt`）
- **内置更新检查**：从 GitHub 与镜像获取新版 APK，下载后引导安装
- 深色模式、Edge-to-Edge、Material 3 界面

## 快速开始（Windows）

1. 运行 `NekoClick-Setup-0.1.1.exe`，按向导完成安装（默认安装到 `%LOCALAPPDATA%\Programs\NekoClick`）。
2. 启动后选择操作类型，填写 X / Y 或延迟秒数。
3. 点击行尾「◎」或顶部「获取坐标」，鼠标停在目标处，静止 1 秒后点击「使用此坐标」。
4. 点击「添加操作」编排更多步骤，点击「执行」运行一次，或「重复执行」循环多轮。
5. 点击「保存」把计划存为文本文件，下次用「打开」载入。

### 快捷键

| 快捷键 | 功能 |
| --- | --- |
| `Ctrl+N` / `Ctrl+O` / `Ctrl+S` | 新建 / 打开 / 保存计划 |
| `F5` / `Ctrl+F5` | 执行一次 / 重复执行 |
| `Esc` | 停止执行 |
| `Ctrl+,` | 偏好设置 |
| `F1` | 使用帮助 |

## 快速开始（Android）

1. 安装 APK，首次打开会提示授予「安装未知应用」权限（用于自动更新）。
2. 在应用内点击「开启无障碍服务」，在系统设置中找到 **NekoClick** 并启用。
3. 返回应用，点击「悬浮窗」开关授权悬浮球（使用无障碍悬浮层，无需额外权限）。
4. 添加操作、填写坐标或使用「拾取坐标」，设置重复次数后点击「执行」。
5. 运行中可点击悬浮球停止；在设置中可调整操作间隔与长按时长。

> 安卓端不采集、不上传任何数据；无障碍服务仅用于执行你编排的手势。

## 计划文件格式

多个操作以空格分隔，命令大小写不敏感；支持换行、参数内空格与 `#` 行内注释。

| 操作 | 桌面端 | 安卓端 | 说明 |
| --- | --- | --- | --- |
| 单击 | `cl(x,y)` | ✅ | 在坐标处点击左键 |
| 双击 | `dc(x,y)` | ✅ | 在坐标处双击 |
| 右键 | `rc(x,y)` | ❌ | 安卓无右键概念，导入时跳过 |
| 移动 | `mv(x,y)` | ❌ | 安卓无鼠标指针，导入时跳过 |
| 按下 | `pd(x,y)` | ❌ | 安卓手势为原子操作，导入时跳过 |
| 释放 | `rl()` | ❌ | 同上 |
| 延迟 | `dl(t)` | ✅ | 等待 t 秒 |
| 长按 | — | `lp(x,y)` | 安卓端扩展，默认 800ms |
| 滑动 | — | `sw(x1,y1,x2,y2,ms)` | 安卓端扩展 |
| 返回 / 主页 / 最近任务 | — | `bk()` / `hm()` / `rn()` | 安卓端扩展 |

示例：

```text
cl(100,200) dl(0.5) mv(500,300) rl()
```

示例文件见 [`examples/`](examples/)。

## 自动更新

更新检查不依赖第三方 SDK，按以下顺序尝试，取所有可用源中版本最高者：

1. `gh-proxy` 镜像的 GitHub Releases API
2. `jsDelivr` 上的 `update/version.json`
3. `gh-proxy` 上的 `update/version.json`
4. GitHub 官方 Releases API
5. GitHub Raw 上的 `update/version.json`

偏好设置中可切换「自动 / 仅 GitHub 官方 / 仅镜像加速」。发现更新后，桌面端下载安装包并校验大小与 SHA-256，
确认无误后以 `/SILENT /CLOSEAPPLICATIONS` 静默运行安装程序；安卓端下载 APK 后通过系统安装器引导安装。

更新源列表、清单结构与发布资源命名约定见 [`docs/UPDATE_PROTOCOL.md`](docs/UPDATE_PROTOCOL.md)。

## 从源码构建

### 桌面端

```powershell
python -m pip install -r requirements-dev.txt
python main.py                # 源码运行
python -m pytest tests -q     # 运行测试
powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
```

安装程序需要 [Inno Setup 6](https://jrsoftware.org/isinfo.php)（`winget install JRSoftware.InnoSetup`），
产物输出到 `release-out\NekoClick-Setup-0.1.1.exe`。

### 安卓端

需要 JDK 21 与 Android SDK（platform 35 / build-tools 35）：

```bash
cd android
./gradlew assembleRelease
# 产物：app/build/outputs/apk/release/app-release.apk
```

签名材料**不随仓库提交**，构建时从环境变量 `NEKOCLICK_KEYSTORE_FILE /
NEKOCLICK_KEYSTORE_PASSWORD / NEKOCLICK_KEY_ALIAS / NEKOCLICK_KEY_PASSWORD`
读取；CI 使用 GitHub Actions Secrets，详见 [`android/keystore/README.md`](android/keystore/README.md)。

### 发布流程

推送 `v*` 标签即可触发 `.github/workflows/release.yml`：Windows 作业构建安装程序，Android 作业构建签名 APK，
发布作业生成校验文件与更新清单，创建 GitHub Release 并回写 `update/version.json`。

## 项目结构

```text
NekoClick/
├── nekoclick/
│   ├── core/           # 计划模型、文本格式、鼠标后端、执行器
│   ├── ui/             # 主窗口、组件、对话框、主题
│   ├── updater/        # 多源更新检查、下载校验、安装
│   ├── config.py       # 设置读写与校验
│   └── version.py      # 版本号唯一来源
├── android/            # Kotlin + Compose 安卓端
├── tests/              # 桌面端测试（105 项）
├── packaging/          # PyInstaller / Inno Setup / 图标生成
├── scripts/            # 更新清单生成等工具
├── update/version.json # 静态更新清单（镜像回退用）
├── docs/               # 架构、协议、构建与发布说明
└── .github/workflows/  # CI 与发布流水线
```

## 常见问题

**Q：提示「无法加载鼠标控制组件 PyAutoGUI」？**
安装版不应出现；源码运行时执行 `python -m pip install -r requirements.txt`。

**Q：检查更新失败？**
在「偏好设置 → 更新源」切换为「仅 GitHub 官方」或「仅镜像加速」，也可手动打开发布页下载。

**Q：安卓端无法执行手势？**
确认无障碍服务已启用；部分系统需要允许后台运行并关闭电池优化。

**Q：安装新版本后设置丢失？**
设置保存在 `%APPDATA%\NekoClick\settings.json`，卸载不会删除（安装程序默认保留用户数据）。

## 许可证

本项目采用 [GPL-3.0](LICENSE) 许可证，Copyright © 2026 Shikaraw。

第三方组件：PyAutoGUI（BSD）、Pillow（MIT-CMU）、AndroidX / Jetpack Compose（Apache-2.0）、
Inno Setup 中文语言文件（Inno Setup 许可）。详见 [`docs/THIRD_PARTY.md`](docs/THIRD_PARTY.md)。
