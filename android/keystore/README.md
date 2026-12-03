# NekoClick 安卓签名密钥

本目录中的 `nekoclick-release.jks` 是 **公开的 CI / 测试签名密钥**，随仓库一起提交，目的是让任何克隆仓库的人（包括 CI）都能直接构建出可安装的 release APK。

- Keystore：`nekoclick-release.jks`（JKS）
- Alias：`nekoclick`
- Store password / Key password：见上一级目录的 `keystore.properties`
- 算法：RSA 2048，有效期 10000 天
- 证书主体：`CN=NekoClick, OU=Release, O=Shikaraw, C=CN`

> **这不是生产密钥。** 它没有保密性，任何拿到仓库的人都能用它签名。正式发布（尤其是上架应用商店）前，请替换为私有密钥：
>
> 1. 用 `keytool` 或 Android Studio 生成新的 keystore；
> 2. 更新 `android/keystore.properties` 中的路径与口令（**不要**把生产口令提交到公开仓库）；
> 3. 在 CI 中通过环境变量 / Secret 注入口令，并让构建脚本从环境变量读取；
> 4. 记录新证书的 SHA-256 指纹，确保后续升级使用同一把密钥。
>
> 更换签名密钥会导致已安装的旧版本无法直接覆盖升级，只能卸载重装。请在首次正式发布前完成替换。

## 为什么把密钥提交到仓库？

这是有意为之的折中：本项目当前没有发布到应用商店的计划，Android 端安装包主要面向自己和测试用户。公开测试密钥可以保证：
- CI 无需额外配置即可产出签名 APK；
- 其他人 clone 后也能复现签名构建。

如果将来需要正式分发，请按上面的步骤替换，并把私钥从仓库中移除。
