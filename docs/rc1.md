# Smartisan OS 6.1.3 RC1 验收记录

[返回首页](../README.md) · [整包工具](../release/README.md) · [实机验收清单](../qa/maintenance-6.1.3.md)

2026-12-16，在 X720 DVT1、S6D6FA1 和 TWRP 3.7.0_9-0 上测试。构建工具对应提交 `b34853f`。本次从实机适配后的 System 基线重建文件系统，更新本机初始化组件，配套已验证的 HAL3 启动镜像。尚未验证从原厂固件全新重建同一整包。

| 步骤 | 证据 |
| --- | --- |
| 源镜像 | Boot、System、Recovery 备份分别与分区摘要一致 |
| System 重建 | 5,561 项目录树比对，覆盖内容、链接、权限、属主和扩展属性；[23 项关键文件](../qa/maintenance.sha256)校验通过 |
| 预检 | 主机与设备 ZIP 摘要一致，TWRP 解压、镜像校验和 ext4 只读检查通过 |
| 安装 | System 与 Boot 写入后回读通过，安装器返回 0，耗时 156 秒 |
| 恢复出厂 | TWRP 清理应用数据和缓存，保留内部媒体目录 |
| 首启 | USB 在重启约 69 秒后枚举为 Android MTP。未确认桌面、初始化组件停用和 Doze 默认值 |

私有包 `ZL1-Smartisan-6.1.3-RC1.zip` 共 1,620,634,635 字节。以下 SHA-256 仅标识本次产物，重新创建文件系统或封装 ZIP 后可能变化。

```text
cff07f9939570636785ba1be98d7d1f907b5dddd30478a6d34a7d28f92307c59  ZL1-Smartisan-6.1.3-RC1.zip
b519ef3e981f878f69897065364867098830c2bcc1434c5c088df37be82aa949  system.img
57aebc6cd3005eec79c26a588cfc3b1f0b31900143f2a96510abacedc8657aec  boot.img
```

下一轮需要检查离线进入桌面、普通重启、指纹重新录入、亮度、红外初始化与待机。相机测试请区分[预览和实际成片](../qa/camera_checks.md)。[历史审计](../qa/system-audit-20261216.md)保留部分修复前的数据。
