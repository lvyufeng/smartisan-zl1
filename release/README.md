# ZL1 Smartisan OS 6.1.3 v1.0.0 整包

仅适用于已完成本项目底层适配的 X720 DVT1、S6D6FA1 屏和 TWRP 3.7.0_9-0。依赖现有底层固件和分区布局。包内包含专有软件，整包由 [v1.0.0 Release](https://github.com/lvyufeng/smartisan-zl1/releases/tag/v1.0.0) 发布（[ZL1-Smartisan-6.1.3-v1.0.0.zip](https://github.com/lvyufeng/smartisan-zl1/releases/download/v1.0.0/ZL1-Smartisan-6.1.3-v1.0.0.zip)）。仓库只保存工具。整包未签名，使用前须通过独立可信渠道核对整个 ZIP 的 SHA-256。包内清单只能检查损坏。

## 构建与核验

使用 Python 3.11 和本次构建环境的 zlib。将本目录的 pack.py、update-binary 和 repair/goodix_timeout.py 复制到私有空目录，加入已验证的 RC3 system.img 和原始 boot-test-adb.img。镜像摘要见[版本说明](../docs/v1.0.0.md)。system.sh 只用于历史 RC1 流程。当前打包工具以已完成适配的镜像为输入，无法仅从公开仓库生成厂商系统。

```sh
set -eu
umask 077
python3 -B goodix_timeout.py boot-test-adb.img boot.img
e2fsck -fn system.img
z=ZL1-Smartisan-6.1.3-v1.0.0.zip
python3 -B pack.py build "$z"
python3 -B pack.py verify "$z"
sha256sum "$z"
```

打包工具将 System 分为四个 1 GiB 分片。压缩库和 ZIP 时间戳可能改变重建摘要，原发布包应与公布的整包摘要完全一致。如 Boot 摘要不符，停止打包并核对输入与环境。

RC3 适配脚本保存在 repair/dpm。它们依赖私有 ART 迁移工作区的 items.json、w12、charge-check 和已挂载的镜像副本，需从迁移工作目录运行。build.py 对应第 218 号 DPM 条目，merge.py 写入工作副本，check.py 带额外参数时比对前后文件树。保留 Python 断言并使用独立的可丢弃副本。

## 验收边界

在 TWRP 中挂载可写的 /data，存放 ZIP 后还需超过 4500000 KiB 可用空间，电量至少 40%。将本版本可信的 update-binary 单独复制到 /tmp/zl1-check，运行 `sh /tmp/zl1-check verify 1 /data/ZL1-Smartisan-6.1.3-v1.0.0.zip`。校验模式会在 /data 临时展开镜像、核对摘要、只读检查 ext4 并清理临时文件。它不会测试 TWRP 安装调用、真实分区写入或首次启动。

正式安装经 TWRP 执行，依次写入并回读 System、Boot，无法原子回滚。保留外部回退镜像，禁止中途断电。安装脚本不清空用户数据、更新 Recovery 或刷写基带。首次启动需另验离线桌面、原生功能、Doze 默认值和二次重启。保留数据升级时，已停用的初始化组件可能不会再次运行。

## 回退

刷入前在 TWRP 备份 Boot、System 和 Data，另存内部存储文件。将备份转移至手机以外并核对可读性。若安装中断或无法启动，回到同一恢复环境，恢复同一时间点的整套备份。仅当 System 仍是相同 RC3 基线且只需撤销指纹改动时，才单独恢复原 RC3 Boot。不要跨机恢复其他设备的分区。
