# 自动化回归

## 私有 RC1 产物

在 Linux 构建主机的私有目录准备原始 RC1 ZIP、system.img 和与该包一致的 update-binary。设置 REPO 指向源码目录。需要 Python 3.11+ 与 e2fsprogs。

```sh
PYTHONPATH="$REPO" python3 -B -m qa.rc1 > archive-report.json
```

校验固定版本的整包摘要，调用 release.pack 回读，再用 e2fsck 和 debugfs 只读检查镜像和 24 个文件。新构建产物需单独建立基线。若前置步骤失败，后续检查不会执行。

## 实机

在已授权的 ADB 主机上，从项目根目录运行。将 ANDROID_SERIAL 和 USB_PORT 分别设置为目标序列号与 adb get-devpath 对应的完整路径。

```sh
python3 -B -m qa.regression --port "$USB_PORT" --wait 86400 > live.jsonl
```

省略 --wait 时只检查一次。等待期间每分钟尝试一次，遇到设备或系统版本不匹配则停止。只读查询启动、初始化标志、Doze 开关、HAL3 属性、温控、Zygote、相机服务、ZRAM、桌面进程和红外预装文件。报告逐行输出 JSON，不写入设备序列号或原始日志。退出码 0 表示全通过，1 表示有明确失败，2 表示未完成或检查工具异常。

MTP 无法提供上述系统状态。桌面进程存在不能证明用户已看到桌面。相机服务与红外文件检查也无法证明成片质量或真实家电响应。不要在测量深度睡眠时同时运行 ADB 等待任务。
