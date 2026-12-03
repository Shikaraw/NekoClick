# 构建与发布

## 环境要求

| 组件 | 版本 | 用途 |
| --- | --- | --- |
| Python | 3.10 – 3.12 | 桌面端 |
| PyInstaller | ≥ 6.10 | 打包 exe |
| Inno Setup | 6.x | 生成安装程序 |
| JDK | 21 | 构建安卓端 |
| Android SDK | platform 35、build-tools 35 | 构建 APK |
| Gradle | 8.13（wrapper 已附带） | 安卓构建 |

## 桌面端

```powershell
python -m pip install -r requirements-dev.txt

# 源码运行
python main.py

# 代码检查与测试
python -m ruff check nekoclick tests packaging
python -m pytest tests -q

# 生成图标（可选，修改设计后运行）
python packaging\make_icon.py

# 打包 exe + 安装程序
powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
```

产物：

- `dist\NekoClick.exe`（单文件，约 15MB）
- `release-out\NekoClick-Setup-<version>.exe`（约 16MB）

脚本会依次执行：测试（可用 `-SkipTests` 跳过）→ 清空 `build/` `dist/` → 生成版本资源 →
PyInstaller → Inno Setup → 输出 SHA-256。

> 注意：`packaging/build_windows.ps1` 含中文，必须保存为 **UTF-8 with BOM**，否则 Windows PowerShell 5.1 会解析失败。

### 安装程序行为

- 按用户安装到 `%LOCALAPPDATA%\Programs\NekoClick`，无需管理员权限；
- 创建开始菜单快捷方式，可选桌面图标；
- 卸载保留 `%APPDATA%\NekoClick`（设置与下载缓存），如需彻底清理请手动删除；
- 静默参数：`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART`。

## 安卓端

```bash
cd android
# JDK 21
export JAVA_HOME=/path/to/jdk-21
export ANDROID_HOME=/path/to/android-sdk
./gradlew testDebugUnitTest
./gradlew assembleRelease
```

产物：`android/app/build/outputs/apk/release/app-release.apk`（签名取自 `keystore.properties`）。

### 签名

仓库中的 `android/keystore/nekoclick-release.jks` 是**公开的 CI 签名密钥**，口令写在
`android/keystore.properties`，任何人都能构建同签名 APK。它只用于让 CI 产物可连续升级，
不提供任何安全保证。正式发布请：

1. 生成自己的密钥：`keytool -genkeypair -v -keystore my-release.jks -alias nekoclick ...`；
2. 修改 `keystore.properties`（并妥善保管）；
3. 之后所有版本必须使用同一密钥签名，否则用户无法覆盖安装。

### 本地 SDK 配置

`android/local.properties`（已被 git 忽略）示例：

```properties
sdk.dir=C\:\\Users\\<you>\\AppData\\Local\\Android\\Sdk
```

## CI

| 工作流 | 触发 | 内容 |
| --- | --- | --- |
| `.github/workflows/ci.yml` | push / PR | Python lint + 105 项测试；Android 单元测试 + debug APK |
| `.github/workflows/release.yml` | 推送 `v*` tag | 构建安装程序与签名 APK、生成校验与清单、发布 Release |

## 发布步骤

```bash
# 1. 更新版本号
#    nekoclick/version.py       __version__ = "0.2.0"
#    android/app/build.gradle.kts versionCode += 1, versionName = "0.2.0"

# 2. 更新日志与发布说明
#    CHANGELOG.md
#    docs/release-notes-v0.2.0.md

# 3. 提交并打标签
git add -A
git commit -m "release: v0.2.0"
git tag v0.2.0
git push origin main --tags
```

发布作业完成后：

- Release 包含 `NekoClick-Setup-0.2.0.exe`、`NekoClick-0.2.0-android.apk`、`SHA256SUMS.txt`；
- `update/version.json` 被自动更新并提交回 `main`；
- 已安装客户端将在下一次检查时看到更新。

## 更新清单生成（手动）

```powershell
python scripts\write_manifest.py --version 0.1.0 `
  --windows NekoClick-Setup-0.1.0.exe --windows-path release-out\NekoClick-Setup-0.1.0.exe `
  --android NekoClick-0.1.0-android.apk --android-path release-out\NekoClick-0.1.0-android.apk `
  --notes-file docs\release-notes-v0.1.0.md
```
