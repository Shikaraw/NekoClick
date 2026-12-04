# 安卓签名材料（不随仓库提交）

**本目录不再存放任何密钥或口令。** 自 v0.1.1 起，Android 发布签名通过环境变量注入：

| 环境变量 | 内容 |
| --- | --- |
| `NEKOCLICK_KEYSTORE_FILE` | keystore 文件路径 |
| `NEKOCLICK_KEYSTORE_PASSWORD` | keystore 口令 |
| `NEKOCLICK_KEY_ALIAS` | 密钥别名 |
| `NEKOCLICK_KEY_PASSWORD` | 密钥口令 |

## CI

发布工作流从 GitHub Actions Secrets 读取并解码 keystore：

- `ANDROID_KEYSTORE_BASE64`：keystore 的 Base64（单行，无换行）
- `ANDROID_KEYSTORE_PASSWORD`
- `ANDROID_KEY_ALIAS`
- `ANDROID_KEY_PASSWORD`

缺少任意一个，`release.yml` 会直接失败，不会产出未签名或 debug 签名的 APK。

## 本地发布构建

```powershell
$env:NEKOCLICK_KEYSTORE_FILE = "C:\path\to\nekoclick-release.jks"
$env:NEKOCLICK_KEYSTORE_PASSWORD = "..."
$env:NEKOCLICK_KEY_ALIAS = "nekoclick"
$env:NEKOCLICK_KEY_PASSWORD = "..."
cd android
.\gradlew.bat assembleRelease
```

未设置变量时，release 构建会回退到 debug 签名并输出警告，**该产物不能发布**。

## 证书指纹

当前发布证书 SHA-256：

```text
D1:6C:8B:DC:F4:CE:26:04:B3:76:32:31:A5:58:92:62:6F:40:25:FA:BF:1F:DF:B1:D8:99:3C:3E:2E:54:FA:19
```

后续所有版本必须使用同一把密钥签名，否则用户无法覆盖升级（只能卸载重装）。

## v0.1.0 密钥已作废

v0.1.0 使用的 keystore 与口令曾随仓库公开，已被 GitGuardian 标记为泄露。
该密钥**永久作废**，不得再用于任何发布；v0.1.1 已更换为新密钥，升级需卸载旧版后重装。
