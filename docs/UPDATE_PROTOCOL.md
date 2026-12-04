# 自动更新协议

NekoClick 的桌面端与安卓端共用一套更新协议：多源探测、语义化版本比较、镜像回退、可选完整性校验。

## 1. 发布资源命名

| 资源 | 命名 | 示例 |
| --- | --- | --- |
| Windows 安装程序 | `NekoClick-Setup-<version>.exe` | `NekoClick-Setup-0.1.0.exe` |
| Android APK | `NekoClick-<version>-android.apk` | `NekoClick-0.1.0-android.apk` |
| 校验文件 | `SHA256SUMS.txt` | 每行 `sha256  filename` |

tag 固定为 `v<version>`（例如 `v0.1.0`），Release 标题为 `NekoClick v<version>`。

## 2. 更新源与回退顺序

`auto` 模式（默认）按以下顺序尝试，每个源超时 8 秒：

| # | 类型 | 地址 |
| --- | --- | --- |
| 1 | GitHub API 镜像 | `https://gh-proxy.com/https://api.github.com/repos/Shikaraw/NekoClick/releases/latest` |
| 2 | 静态清单镜像 | `https://cdn.jsdelivr.net/gh/Shikaraw/NekoClick@main/update/version.json` |
| 3 | 静态清单镜像 | `https://gh-proxy.com/https://raw.githubusercontent.com/Shikaraw/NekoClick/main/update/version.json` |
| 4 | GitHub API | `https://api.github.com/repos/Shikaraw/NekoClick/releases/latest` |
| 5 | GitHub Raw | `https://raw.githubusercontent.com/Shikaraw/NekoClick/main/update/version.json` |

- `official` 模式：仅 4、5；
- `mirror` 模式：仅 1、2、3。

**选择策略**：所有成功响应的源中，取 `version` 最大者；预发布版本默认忽略。
全部源失败时明确提示失败，不会误报「已是最新」。

## 3. GitHub Releases API 格式（节选）

```json
{
  "tag_name": "v0.1.0",
  "body": "更新说明（Markdown）",
  "html_url": "https://github.com/Shikaraw/NekoClick/releases/tag/v0.1.0",
  "assets": [
    {
      "name": "NekoClick-Setup-0.1.0.exe",
      "browser_download_url": "https://github.com/.../NekoClick-Setup-0.1.0.exe",
      "size": 16988710,
      "digest": "sha256:…"
    }
  ]
}
```

识别规则：

- 以 `NekoClick-Setup-` 开头且以 `.exe` 结尾 → `windows`
- 以 `NekoClick-` 开头且以 `.apk` 结尾 → `android`
- `digest` 字段（`sha256:` 前缀）作为校验值；缺失时不强制校验

## 4. 静态清单格式

`update/version.json` 由 `scripts/write_manifest.py` 生成：

```json
{
  "schema": 1,
  "version": "0.1.0",
  "channel": "stable",
  "published_at": "2026-12-03T11:00:00Z",
  "page_url": "https://github.com/Shikaraw/NekoClick/releases/tag/v0.1.0",
  "notes": "首个公开版本……",
  "assets": {
    "windows": {
      "name": "NekoClick-Setup-0.1.0.exe",
      "url": "https://github.com/Shikaraw/NekoClick/releases/download/v0.1.0/NekoClick-Setup-0.1.0.exe",
      "size": 16988710,
      "sha256": "…"
    },
    "android": {
      "name": "NekoClick-0.1.0-android.apk",
      "url": "https://github.com/…/NekoClick-0.1.0-android.apk",
      "size": 11000000,
      "sha256": "…"
    }
  }
}
```

- `size` / `sha256` 可缺省；缺省时不校验对应项；
- 清单放在 `main` 分支，jsDelivr 与 Raw 镜像即可读取；
- 发布流程在构建完成后用真实产物重新生成并提交清单，因此清单中的哈希始终与资产一致。

## 5. 下载与校验

候选下载地址：资产原始 URL → `gh-proxy.com` → `ghfast.top`（Raw 清单还会尝试 jsDelivr）。

每个候选地址：

1. 流式下载到同目录临时文件（`.part`）；
2. 按 `Content-Length` / `size` 校验长度；
3. 若已知 SHA-256，计算并比对；
4. 全部通过后原子重命名；任一步失败则删除临时文件并尝试下一个镜像。

## 6. 版本比较

遵循 SemVer：`主.次.修订[-预发布]`，支持 `v` 前缀与 `+build` 后缀。

- `1.0.0 > 1.0.0-rc.1 > 1.0.0-beta.2 > 1.0.0-beta.1`
- 数字标识符小于字母标识符（`1.0.0-1 < 1.0.0-alpha`）
- 预发布默认不提示更新，避免误升级

## 7. 客户端行为

### 桌面端

- 启动后延迟 1 秒检查；开启自动检查时每 24 小时最多一次；
- 发现更新：标题栏显示「新版本 vX」徽标 + 状态栏提示，不弹窗打断；
- 手动检查：弹出说明窗口，可下载并安装；
- 安装：`NekoClick-Setup-*.exe /SILENT /SUPPRESSMSGBOXES /CLOSEAPPLICATIONS /NORESTART`，随后退出进程；
- 仅安装版支持自动安装；源码运行时只提示并打开发布页。

### 安卓端

- 启动时按设置自动检查（默认开启，24 小时一次）；
- 下载到 `cacheDir`，校验后通过 `FileProvider` + `ACTION_VIEW` 调起系统安装器；
- 需要用户授予「安装未知应用」权限，应用内提供跳转引导。

## 8. 发布新版本

1. 修改 `nekoclick/version.py` 与 `android/app/build.gradle.kts` 的版本号（`versionCode` 递增）；
2. 更新 `CHANGELOG.md`，新增 `docs/release-notes-v<version>.md`；
3. 提交并打 tag：`git tag v<version> && git push origin main --tags`；
4. GitHub Actions 自动完成：构建安装程序与 APK → 生成 `SHA256SUMS.txt` → 重新生成 `update/version.json` →
   创建 Release → 将清单提交回 `main`。

> 注意：安卓端升级安装要求 APK 签名一致。签名材料只保存在 GitHub Actions Secrets 与本地安全目录，
> 不得提交到仓库。v0.1.0 使用的密钥已泄露作废，v0.1.1 起使用新密钥；从 v0.1.0 升级必须先卸载旧版。
