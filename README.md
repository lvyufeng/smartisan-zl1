# Smartisan OS for LeEco Le Pro3 (zl1)

将锤子 M1（surabaya）的 Smartisan OS 6.1.3 移植到乐视 Le Pro3。**一步、大爆炸、闪念胶囊均可用（X720 DVT1 用户实测）。**项目保留锤子桌面和锁屏，使用乐视 EUI 026S 的内核与硬件组件。

**当前维护版本为 v1.0.0 养老版，实测范围仅限 X720 DVT1，骁龙 821、4 GB + 32 GB、S6D6FA1 屏幕。** 仓库公开适配源码、构建工具和测试记录。完整刷机包包含厂商组件，下载地址为 [ZL1-Smartisan-6.1.3-v1.0.0.zip](https://github.com/lvyufeng/smartisan-zl1/releases/download/v1.0.0/ZL1-Smartisan-6.1.3-v1.0.0.zip)，刷入前请核对 SHA-256 并阅读[整包说明](release/README.md)。Android 6.0.1 已过时，请使用测试设备。

## 实机截图

| 关于手机 | 桌面 | 桌面第二页 |
| --- | --- | --- |
| [![关于手机](docs/screenshots/about.png)](docs/screenshots/about.png) | [![桌面](docs/screenshots/home.png)](docs/screenshots/home.png) | [![桌面第二页](docs/screenshots/desktop.png)](docs/screenshots/desktop.png) |

| 大爆炸 | 计算器 | 锁屏 |
| --- | --- | --- |
| [![大爆炸](docs/screenshots/boom.png)](docs/screenshots/boom.png) | [![计算器](docs/screenshots/calc.png)](docs/screenshots/calc.png) | [![锁屏](docs/screenshots/lock.png)](docs/screenshots/lock.png) |

[打包下载六张 PNG 原图](https://github.com/lvyufeng/smartisan-zl1/releases/download/v1.0.0/ZL1-Smartisan-6.1.3-screenshots.zip)

## 从这里开始

- **查看实机结果**　[v1.0.0 更新记录](docs/v1.0.0.md) · [RC2 更新记录](docs/rc2.md) · [RC1 验收记录](docs/rc1.md) · [长期维护清单](qa/maintenance-6.1.3.md) · [自动化回归](docs/automation.md)
- **参与开发**　[构建环境与输入](docs/development.md) · [贡献指南](CONTRIBUTING.md)
- **查找修复**　[显示与外设](docs/hardware.md) · [温控与功耗](docs/power.md) · [系统与多媒体](docs/maintenance.md)

## 适配状态

下表汇总移植过程中实测过的功能。v1.0.0 沿用已刷入的 RC3 System 和已实测的 3 秒指纹唤醒锁 Boot。最终 ZIP 通过离线校验，尚未以整包重新刷机。此版本冻结功能，仅维护严重缺陷。

| 模块 | 已观察到的结果 | 待验证 |
| --- | --- | --- |
| 显示与触控 | 1080p 60 Hz、硬件色温、背光映射 | 自动亮度长期稳定性 |
| 系统交互 | 亮屏与熄屏指纹解锁、一步、大爆炸、闪念胶囊、锁屏动画 | 应用内指纹认证、重置后初始化 |
| 相机 | 前后摄 HAL 3.3、Camera2 FULL、原生预览 | RAW 成片、实际录像与音画同步 |
| 连接与定位 | Wi-Fi 联网、定位服务绑定、USB 识别 | 室外首次定位、双卡通话、蓝牙音频、NFC 标签 |
| 传感器与红外 | 磁力计重启后有事件、QuickSet 绑定与红外芯片初始化 | 航向精度、真实家电响应 |
| 电源与内存 | 512 MiB ZRAM、Doze 参数、满电锁屏测试 | 拔线过夜待机、完整充电周期 |

## 本地检查

在 Linux 上安装 Git、Python 3.11+ 和 Bash。在仓库根目录执行以下命令，无需连接手机或提供厂商固件。

```sh
git clone https://github.com/lvyufeng/smartisan-zl1.git
cd smartisan-zl1
python3 -B scripts/check.py
```

检查覆盖 Python 和 Shell 语法、XML 解析、Markdown 本地链接以及 QA 单元测试。构建镜像还需要外部工具链和指定版本的私有输入。

## 目录

| 路径 | 用途 |
| --- | --- |
| [port/](port/) | 固件分析、Boot 与 System 组装、原生库和权限声明 |
| [repair/](repair/) | 分模块硬件和系统修复，包含[红外适配](repair/ir/README.md) |
| [boom/](boom/) · [offline/](offline/) | 触控面积适配和本地初始化，锤子账号与云服务仍未激活 |
| [qa/](qa/) | 设备探针、回归测试和验收记录 |
| [release/](release/README.md) | TWRP 整包构建、预检和回读校验 |
| [research/panel/](research/panel/) | 历史内核面板参数调研 |
| [docs/](docs/) · [scripts/](scripts/) | 专题文档和源码检查工具 |

## 许可与来源

本项目有权授权的原创代码采用 [Apache License 2.0](LICENSE)。第三方代码遵循各自的许可。厂商固件、应用、密钥和商标不在本项目的授权范围内。项目由社区独立维护，与乐视、锤子科技无官方关联。
