# NekoClick 安卓版

NekoClick 安卓版是桌面版 [NekoClick](../README.md) 的完整原生移植：用 Kotlin + Jetpack Compose 编写，
通过 Android 无障碍服务（AccessibilityService）执行点击、双击、长按、滑动以及返回 / 主页 / 最近任务操作。

- applicationId：`com.shikaraw.nekoclick`
- 版本：`0.1.1`（versionCode 2）
- 最低系统：Android 8.0（API 26），targetSdk / compileSdk 35
- 界面：Material3、中文、支持深色模式

## 功能概览

- 操作计划编辑：类型选择、参数输入、上移 / 下移 / 复制 / 删除、添加任意类型操作
- 坐标拾取：全屏半透明取点界面，跟随手指显示准星与实时坐标，松手回填
- 计划持久化：SharedPreferences 保存 JSON，启动自动恢复
- 导入 / 导出：Storage Access Framework（`.txt`），计划文本与桌面端兼容
- 执行：重复次数、进度、当前操作、失败汇总、停止
- 无障碍服务状态检测与一键跳转系统设置
- 可拖动悬浮窗（`TYPE_ACCESSIBILITY_OVERLAY`，不需要悬浮窗权限）
- 自动 / 手动检查更新，多源回退，下载进度、SHA-256 校验、FileProvider 调起系统安装器

## 目录结构与架构

```
android/
├── app/src/main/java/com/shikaraw/nekoclick/
│   ├── model/       # 操作模型、文本解析/格式化、SharedPreferences 持久化、设置
│   ├── service/     # ClickAccessibilityService、手势执行、ExecutionState
│   ├── overlay/     # TYPE_ACCESSIBILITY_OVERLAY 悬浮按钮与拖动/点击
│   ├── update/      # 版本比较、更新源、JSON 解析、下载、FileProvider 安装
│   └── ui/          # MainActivity、Compose 界面、设置/关于/更新对话框、取点 Activity
├── app/src/test/    # JVM 单元测试（计划解析、版本比较、更新 JSON、下载候选地址）
├── keystore/        # 签名说明（不含密钥）
└── README.md
```

核心分层：

- **model** 不依赖 UI，计划文本解析器与版本比较器可在 JVM 单元测试中直接运行。
- **service** 在单线程 ExecutorService 上执行计划；每次 `dispatchGesture` 用 `CountDownLatch` 等待
  `GestureResultCallback`，并设置与手势时长相关的超时；停止标志在操作之间和分片睡眠中被检查。
- **ExecutionState** 是服务、Compose UI、悬浮窗共享的 `StateFlow`，携带当前步骤、总步骤、当前操作、
  完成汇总与失败详情。
- **update** 的更新检查与下载运行在 Application 级协程作用域中，旋转屏幕不会中断下载。

## 构建

### 环境

- JDK 21（Gradle / AGP 需要）
- Android SDK Platform 35、Build-Tools 35.0.0（34.0.0 也可）
- 项目自带 Gradle 8.13 wrapper，无需单独安装 Gradle

### 本地构建

在仓库的 `android/` 目录：

```powershell
$env:JAVA_HOME = "C:\path\to\jdk-21"
$env:Path = "$env:JAVA_HOME\bin;" + $env:Path
.\gradlew.bat testDebugUnitTest
.\gradlew.bat assembleRelease
```

`testDebugUnitTest` 当前包含 32 个用例（计划解析 14、版本比较 8、更新 JSON 7、下载候选地址 3）。

`local.properties` 需要指向本机 SDK（此文件被 `.gitignore` 忽略，不要提交）：

```properties
sdk.dir=C\:\\Users\\<user>\\AppData\\Local\\Android\\Sdk
```

产物：`android/app/build/outputs/apk/release/app-release.apk`。
发布产物已复制到仓库根目录 `release-out/NekoClick-0.1.1-android.apk`（该目录被根 `.gitignore` 忽略，
提交时需要单独保留或上传）。

### CI 构建（Linux）

```bash
cd android
chmod +x gradlew   # 如果 clone 后执行位丢失
./gradlew test
./gradlew assembleRelease
```

CI 需要：

1. JDK 21（例如 `actions/setup-java` 的 `temurin` 21）；
2. Android SDK Platform 35 与 Build-Tools 35.0.0（例如 `android-actions/setup-android`），并设置
   `ANDROID_HOME` / `ANDROID_SDK_ROOT`；
3. 不需要 `local.properties`（CI 由环境变量提供 SDK 路径）。

`android/.gitattributes` 已固定 `gradlew` 使用 LF，避免在 Windows 上提交后 CI 无法执行。
提交到 Git 时请确认 `android/gradlew` 保留可执行位（必要时执行
`git update-index --chmod=+x android/gradlew`），否则 CI 里的 `./gradlew` 会报 Permission denied。

## 签名

签名材料**不随仓库提交**。CI 通过 GitHub Actions Secrets 注入：

- `ANDROID_KEYSTORE_BASE64`：keystore 的 Base64（单行）
- `ANDROID_KEYSTORE_PASSWORD`
- `ANDROID_KEY_ALIAS`
- `ANDROID_KEY_PASSWORD`

`app/build.gradle.kts` 从 `NEKOCLICK_KEYSTORE_*` 环境变量读取；未配置时 release 构建回退到
debug 签名并输出警告，**该产物不能发布**。详见 [`keystore/README.md`](keystore/README.md)。

当前发布证书 SHA-256：

```text
D1:6C:8B:DC:F4:CE:26:04:B3:76:32:31:A5:58:92:62:6F:40:25:FA:BF:1F:DF:B1:D8:99:3C:3E:2E:54:FA:19
```

> **v0.1.0 的旧密钥已泄露并永久作废。** v0.1.1 更换为新密钥，旧版用户必须先卸载再安装
> （签名不同，系统会拒绝覆盖）。后续版本必须继续使用新密钥。

## 权限与隐私

AndroidManifest 中只声明了以下权限：

| 权限 | 用途 |
| --- | --- |
| `android.permission.INTERNET` | 检查更新、下载新版本安装包（仅 HTTPS） |
| `android.permission.REQUEST_INSTALL_PACKAGES` | 下载完成后调起系统安装器 |
| `android.permission.BIND_ACCESSIBILITY_SERVICE`（服务声明，不是运行时权限） | 系统绑定无障碍服务，用于执行手势与全局导航 |

**没有** `SYSTEM_ALERT_WINDOW`（悬浮窗使用 `TYPE_ACCESSIBILITY_OVERLAY`，由无障碍服务添加），
**没有**存储权限（导入导出走 SAF），**没有**任何统计 / 广告 SDK。

无障碍服务配置：

- `android:canPerformGestures="true"`
- `android:canRetrieveWindowContent="false"` —— 不读取屏幕内容
- 不申请通知、不读取剪贴板、不采集设备标识

应用不会上传计划或任何个人数据。计划只保存在本机 SharedPreferences。检查更新时只请求 README
下方列出的公开更新源；下载安装包仅保存到应用缓存目录，安装后可由系统清理。

## 计划格式

与桌面端兼容，多个操作以空白（空格 / 换行 / 制表符）分隔：

| 操作 | 写法 | 说明 |
| --- | --- | --- |
| 单击 | `cl(x,y)` | 在 (x, y) 单击 |
| 双击 | `dc(x,y)` | 在 (x, y) 双击 |
| 长按 | `lp(x,y)` | 在 (x, y) 长按，默认 800ms（设置可调） |
| 滑动 | `sw(x1,y1,x2,y2,ms)` | 从起点滑到终点，持续 ms 毫秒 |
| 延迟 | `dl(t)` | 等待 t 秒（支持小数） |
| 返回 | `bk()` | 系统返回 |
| 主页 | `hm()` | 系统主页 |
| 最近任务 | `rn()` | 最近任务 |

示例：

```text
cl(100,200) dl(0.5) sw(100,900,100,300,400) bk()
```

桌面端独有的 `rc`（右键）、`mv`（移动）、`pd`（按下）、`rl`（释放）在导入时会被跳过，并提示
“安卓端不支持”。坐标必须是 0–20000 的非负整数；滑动时长 1–60000ms；延迟 0–86400 秒。
解析会收集所有问题并在导入对话框中展示（未知操作、参数数量、非法数字、无法识别的内容等）。

本地持久化 JSON 示例：

```json
{
  "name": "我的计划",
  "operations": [
    {"type": "cl", "x1": "100", "y1": "200", "x2": "", "y2": "", "duration": ""},
    {"type": "dl", "x1": "", "y1": "", "x2": "", "y2": "", "duration": "0.5"}
  ]
}
```

参数保存为字符串，以便重启后完整恢复尚未填完的编辑状态。

## 自动检查更新

按顺序尝试以下更新源，每个源超时 8 秒。镜像优先，官方源兜底：

1. `https://gh-proxy.com/https://api.github.com/repos/Shikaraw/NekoClick/releases/latest`
2. `https://cdn.jsdelivr.net/gh/Shikaraw/NekoClick@main/update/version.json`
3. `https://gh-proxy.com/https://raw.githubusercontent.com/Shikaraw/NekoClick/main/update/version.json`
4. `https://api.github.com/repos/Shikaraw/NekoClick/releases/latest`
5. `https://raw.githubusercontent.com/Shikaraw/NekoClick/main/update/version.json`

同时支持两种 JSON：

- GitHub Release：`tag_name` / `body` / `html_url` / `assets` 中的 `NekoClick-*-android.apk`；
- 仓库清单：`version` / `notes` / `page_url` / `assets.android.{name,url,size,sha256}`。

版本比较实现 SemVer：支持 `v0.1.0`、`1.2.3-beta.1`、`1.2.3+build`，正式版大于同号预发布版。
所有成功响应中取版本最高者；全部失败时展示每个源的错误原因。

“启动时自动检查更新”默认开启，最多每 24 小时一次；“检查更新”入口可随时手动检查。下载安装包到
`cacheDir/updates`，若清单提供 `sha256` 则校验 SHA-256，否则校验文件大小；校验通过后通过
`FileProvider` + `ACTION_VIEW`（`application/vnd.android.package-archive`）调起系统安装器，并处理
`REQUEST_INSTALL_PACKAGES` 与“未知来源”授权引导。

下载阶段同样带镜像回退：对 GitHub 官方 asset 依次尝试原始地址、`https://gh-proxy.com/<原始地址>`、
`https://ghfast.top/<原始地址>`。每个候选都会删除旧 `.part`、从头下载并重新校验大小 / SHA-256，
失败清理临时文件后换下一个，全部失败才报错；读取结束后还会确认最终 URL 仍为 HTTPS，防止重定向降级。

## 图标

自适应图标位于 `app/src/main/res/mipmap-anydpi-v26/`（Android 13+ 另提供 `mipmap-anydpi-v33` 单色变体）。
前景 `drawable/ic_launcher_foreground.xml` 为手工绘制的矢量：白色猫耳轮廓、猫脸圆环与鼠标指针，
背景色 `#1565C0`。没有外部图片素材，全部由项目内矢量 XML 构成。

## 已知限制

- 尚未在真机或模拟器上完整验证：当前构建机未安装硬件加速 hypervisor，x86_64 模拟器无法启动。
  目前通过 32 个 JVM 单元测试、Android Lint、`aapt2` 与 `apksigner` 静态验证构建产物。
- 部分厂商系统会限制或杀掉无障碍服务；此时需要重新开启服务。
- 手势坐标为屏幕绝对坐标，屏幕旋转或多窗口模式下应重新拾取。
- 安卓端不支持桌面端的右键 / 移动 / 按下 / 释放，导入时会跳过。
- 计划执行依赖无障碍服务，请勿在涉及支付、密码等敏感场景无人值守运行。
- 当前 release 未开启 R8 混淆 / 资源压缩，优先保证可调试性。

## 版本

当前版本：**0.1.1**（versionCode 2）
