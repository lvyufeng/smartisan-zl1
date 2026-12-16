# ZL1 Smartisan OS 6.1.3 RC1 私有整包

仅适用于已完成本项目底层适配的 X720 DVT1、S6D6FA1 屏和 TWRP 3.7.0_9-0。依赖现有底层固件和分区布局。包内包含专有软件，仅在授权构建主机私有保存。仓库只保存工具。整包未签名，使用前须通过独立可信渠道核对整个 ZIP 的 SHA-256。包内清单只能检查损坏。

## 构建

在隔离的 Linux 构建机上准备私有空目录，使用 Python 3.11+、e2fsprogs、OverlayFS 和 loop 设备。将本目录三个脚本、qa/maintenance.sha256、同签名的 LocalSetup.apk、已验证的 36597760 字节 boot.img 和同一基线的完整 rollback/system.img 放入目录。先核对分区备份与来源哈希。仅处理可信镜像。

```sh
set -e
umask 077
unshare -m --propagation private bash system.sh
python3 -B pack.py build ZL1-Smartisan-6.1.3-RC1.zip
sha256sum ZL1-Smartisan-6.1.3-RC1.zip >ZL1-Smartisan-6.1.3-RC1.zip.sha256
```

system.sh 在只读源之上用临时覆盖层排除历史备份，重建 ext4，更新本机初始化组件，再比对目录、文件、链接、权限、属主和扩展属性。构建失败后使用新工作目录。pack.py 将 System 分成四个 1 GiB 部分，构建后流式回读。可用 verify 子命令在原目录复查。

## 验收边界

在 TWRP 中挂载可写的 /data，存放 ZIP 后还需超过 4500000 KiB 可用空间，电量至少 40%。使用可信脚本运行 `sh /tmp/zl1-rc1-check verify 1 /data/ZL1-Smartisan-6.1.3-RC1.zip`。校验模式会在 /data 临时展开镜像、核对摘要、只读检查 ext4 并清理临时文件。它不会测试 TWRP 安装调用、真实分区写入或首次启动。

正式安装经 TWRP 执行，依次写入并回读 System、Boot，无法原子回滚。保留外部回退镜像，禁止中途断电。安装脚本不清空用户数据、更新 Recovery 或刷写基带。首次启动需另验离线桌面、原生功能、Doze 默认值和二次重启。保留数据升级时，已停用的初始化组件可能不会再次运行。
