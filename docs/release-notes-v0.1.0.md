# NekoClick v0.1.0

NekoClick 的首个公开版本，同时提供 **Windows 安装程序** 与 **Android APK**。

## 下载

| 平台 | 文件 |
| --- | --- |
| Windows 10/11 | `NekoClick-Setup-0.1.0.exe` |
| Android 8.0+ | `NekoClick-0.1.0-android.apk` |
| 校验 | `SHA256SUMS.txt` |

## 亮点

### Windows 桌面端

- 重构为可测试的分层架构，执行移入后台线程，界面不再假死，支持随时停止
- 7 种操作（单击 / 双击 / 右键 / 移动 / 按下 / 释放 / 延迟）、行内排序/复制/删除、坐标拾取
- 多源自动更新：GitHub API + gh-proxy / ghfast / jsDelivr 镜像，下载后校验 SHA-256 并静默安装
- 设置持久化、失效保护、高 DPI、快捷键、卡片式界面

### Android 端

- Kotlin + Jetpack Compose 原生实现，基于无障碍服务免 root 执行手势
- 悬浮球控制、全屏坐标拾取、计划编辑、重复执行
- 支持单击 / 双击 / 长按 / 滑动 / 延迟 / 返回 / 主页 / 最近任务
- 与桌面端共享计划文本格式，支持导出/导入
- 内置 GitHub 镜像更新检查，下载 APK 后引导安装

## 安装说明

**Windows**：运行安装程序，按向导完成安装。安装包未做代码签名，SmartScreen 可能提示「未知发布者」，
请用 `SHA256SUMS.txt` 核对下载文件。

**Android**：安装 APK 后，在应用内开启无障碍服务；自动更新需要授予「安装未知应用」权限。

## 已知限制

- 安卓端无法模拟「按下不释放」，`pd` / `rl` / `mv` / `rc` 计划在导入时会跳过并提示
- 部分定制 Android 系统可能限制无障碍服务后台运行，请关闭电池优化
- 安装包未做代码签名（Windows SmartScreen / Android 未知来源提示属正常现象）

## 反馈

遇到问题请提交 [Issue](https://github.com/Shikaraw/NekoClick/issues)，并附上版本号与系统信息。
