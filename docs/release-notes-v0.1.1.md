# NekoClick v0.1.1 — 安全更新

这是一个**安全更新**，请所有用户尽快升级。

## 修复内容

- GitHub 安全扫描（GitGuardian）报告 v0.1.0 的 Android 签名 keystore 口令被公开在仓库中
- 已从仓库移除 keystore、`keystore.properties` 及文档中的口令
- CI 改为通过 GitHub Actions Secrets 注入签名材料，密钥不再进入 git
- 启用全新的 RSA 4096 发布密钥，旧密钥**永久作废**
- 发布流程新增证书指纹校验，签名不匹配时中止发布

新证书 SHA-256：

```text
D1:6C:8B:DC:F4:CE:26:04:B3:76:32:31:A5:58:92:62:6F:40:25:FA:BF:1F:DF:B1:D8:99:3C:3E:2E:54:FA:19
```

## 下载

| 平台 | 文件 |
| --- | --- |
| Windows 10/11 | `NekoClick-Setup-0.1.1.exe` |
| Android 8.0+ | `NekoClick-0.1.1-android.apk` |
| 校验 | `SHA256SUMS.txt` |

## 安卓升级必读

由于签名密钥已更换，**Android v0.1.0 无法直接覆盖安装 v0.1.1**：

1. 在 v0.1.0 中导出需要保留的计划；
2. 卸载 v0.1.0（会清除应用内计划）；
3. 安装 v0.1.1，重新导入计划并开启无障碍服务。

Windows 版可直接覆盖安装，无需卸载。

## 说明

- 本版本无功能变更
- v0.1.0 的 APK 由已泄露的旧密钥签名，请勿继续下载或分发
- 桌面端安装包仍未做 Windows 代码签名，SmartScreen 提示属正常现象，请核对 `SHA256SUMS.txt`
