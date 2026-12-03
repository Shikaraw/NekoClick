# 架构说明

## 总览

```text
┌──────────────────────────── Windows 桌面端 ────────────────────────────┐
│  main.py → bootstrap.main()                                            │
│      ├── logging_setup（滚动日志 / DPI 感知）                           │
│      └── ui.app.NekoClickApp (tkinter)                                 │
│             ├── ui.widgets / ui.dialogs / ui.theme                     │
│             ├── core.Executor ── core.OperationBackend ── PyAutoGUI     │
│             ├── core.Plan / plan_io（计划文本格式）                      │
│             ├── config.Settings（JSON 持久化）                          │
│             └── updater.UpdateChecker / AssetDownloader / installer    │
└────────────────────────────────────────────────────────────────────────┘

┌───────────────────────────── Android 端 ───────────────────────────────┐
│  MainActivity (Compose + Material3)                                    │
│      ├── ui/ 计划编辑、坐标拾取、设置、更新对话框                          │
│      ├── model/ Operation、Plan、PlanTextParser（与桌面同格式）            │
│      ├── service/ ClickAccessibilityService ── GestureRunner           │
│      ├── overlay/ FloatingBubble（TYPE_ACCESSIBILITY_OVERLAY）           │
│      └── update/ 多源检查、APK 下载、安装引导                             │
└────────────────────────────────────────────────────────────────────────┘
```

## 桌面端分层

| 模块 | 职责 | 关键约束 |
| --- | --- | --- |
| `version.py` | 应用名、版本号、仓库地址、资源命名约定 | 版本唯一来源 |
| `paths.py` | 用户数据目录、资源定位 | 兼容 PyInstaller `_MEIPASS` |
| `config.py` | 设置读写、范围校验、默认值 | 损坏文件必须回退默认 |
| `core.model` | `Operation` / `Plan`、参数校验、文本序列化 | 不依赖 tkinter / pyautogui |
| `core.plan_io` | 计划文本解析与原子保存 | 兼容旧版格式，错误带序号 |
| `core.backend` | 鼠标后端协议与 PyAutoGUI 实现 | 延迟导入，可注入假后端 |
| `core.executor` | 顺序执行、重复轮次、停止、错误汇总 | 纯逻辑，可被工作线程调用 |
| `ui.*` | 窗口、组件、对话框、主题 | 所有 Tk 调用只在主线程 |
| `updater.*` | 多源检查、下载校验、安装 | 仅标准库 urllib，可注入 fetcher |

### 执行线程模型

1. 主线程收集并校验计划；
2. 新建 `threading.Event`（停止标志）与 `queue.Queue`（事件）；
3. 工作线程运行 `Executor.run(plan, repeat, on_event=queue.put)`；
4. 主线程用 `after(60ms)` 轮询队列，更新进度条/状态栏；
5. 收到 `finished` 后恢复控件并汇总错误。

`Executor` 只通过 `stop_event` 判断停止，在操作之间与延迟切片（50ms）中检查，因此停止响应及时。
回调异常被捕获，不会中断执行；连续 3 次后端失败会主动中止，避免错误刷屏。

### 设置与数据

| 路径 | 内容 |
| --- | --- |
| `%APPDATA%\NekoClick\settings.json` | 用户偏好（原子写入） |
| `%APPDATA%\NekoClick\nekoclick.log` | 滚动日志（512KB × 3） |
| `%APPDATA%\NekoClick\updates\` | 已下载的安装包 |

## 安卓端架构

| 组件 | 说明 |
| --- | --- |
| `MainActivity` + Compose | 单 Activity + 状态驱动 UI；计划、设置、更新状态由 ViewModel/状态持有 |
| `ClickAccessibilityService` | 单例；暴露连接状态；在后台线程顺序执行计划 |
| `GestureRunner` | 用 `dispatchGesture` 执行点击/双击/长按/滑动，`GestureResultCallback` + 锁等待完成 |
| `FloatingBubble` / `OverlayController` | 无障碍悬浮层，拖动、点击开始/停止、进度显示 |
| `PickPointActivity` | 半透明全屏，准星跟随手指，`rawX/rawY` 即屏幕坐标 |
| `model.PlanTextParser` | 与桌面端一致的文本格式，附加 `lp/sw/bk/hm/rn` |
| `update.*` | 与桌面端相同的多源清单/API 解析与版本比较，下载 APK 后调起安装器 |

### 为什么选择 Kotlin + Compose

安卓上「无需 root 执行任意坐标手势」的唯一稳定通道是 **AccessibilityService.dispatchGesture**（API 24+）。
该能力只能由原生 Android 组件访问：

- Python（Kivy / BeeWare）无法注册并实现 `AccessibilityService`，也无法派发系统级手势；
- Flutter 同样需要编写原生插件才能实现，收益仅剩 UI 层；
- Kotlin + Jetpack Compose 可直接使用 `canPerformGestures`、悬浮窗、FileProvider、包管理安装 Intent，
  依赖少、包体小（APK 约 10MB），且与 Android 生命周期/权限模型一致。

### 手势语义限制

`dispatchGesture` 的一次手势是原子的（按下→移动→抬起），因此无法表达桌面端的「按下后保持」：

- `pd` / `rl`（按下 / 释放）在安卓端不支持，导入时跳过；
- 需要拖拽时使用 `sw(x1,y1,x2,y2,ms)`；
- 需要按住时使用 `lp(x,y)`（长按固定或可配置时长）。

## 测试策略

| 层 | 方式 | 数量 |
| --- | --- | --- |
| 模型 / 解析 / 设置 | 纯单元测试 | 50+ |
| 执行器 | 注入 `FakeBackend`，记录调用与睡眠切片 | 18 |
| 更新器 | 注入 fetcher / opener，模拟多源失败、镜像回退、校验失败、取消 | 22 |
| 界面 | 真实 Tk 控件 + 假后端 + 假弹窗，覆盖保存/打开/执行/更新 | 15 |
| 安卓 | JUnit：计划解析、版本比较 | 见 `android/app/src/test` |

界面测试不移动真实鼠标；执行器测试不调用 PyAutoGUI。

## 设计取舍

- **保留旧计划格式**：文本格式简单、可手工编辑、跨平台；新增注释与空白容错，不破坏兼容。
- **不使用第三方 UI 框架**：tkinter 随 Python 分发，安装包仅 15MB；卡片式布局通过 Canvas/Frame 实现。
- **更新逻辑不依赖 GitHub SDK**：仅用 urllib，便于审计与离线打包；镜像地址可配置。
- **设置集中在 JSON**：便于用户排障与手动修改；读取时容错，避免因一个坏字段无法启动。
