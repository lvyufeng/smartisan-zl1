# ZL1 长期维护版实机体检 · 2026-12-16
框架 HAL3 后续复测见 [相机核验](camera_checks.md)。本文保留修改前的审计结果。

基线为本地 53987c4，X720 DVT1，Smartisan OS 6.1.3。检查时运行约 34 至 37 分钟，USB 供电、熄屏、两卡槽无卡。核验了 qa/maintenance.sha256 的 12 项文件，全部一致。未覆盖整个分区，也未重启、擦除、开启相机、采集音视频或读取位置。探针在构建机编译，临时 JAR 已从手机删除。

## 发布前优先处理

1. 相机能力声明。系统同时发布 FULL、RAW、手动传感器与手动后处理四项能力。两颗摄像头均报告 HAL 0x100。FeatureProbe 实测 ICameraService.supportsCameraApi 对 ID 0 和 1 均返回 API 1 为 0、API 2 为 -95。当前原生服务不能支撑这些高级声明，可能误导第三方应用。原厂 026S 也包含 full 和 raw 声明文件。应优先核对应用侧 CameraCharacteristics，再决定缩减声明或单独验证 HAL3。保留前摄、闪光灯和基础拍摄声明。Camera2 兼容层的基础调用仍需独立测试。
2. 清空数据后功能缺失。com.uei.quicksetsdk.letv 1.0.008 和 com.letv.android.remotecontrol 3.3-170103 均为 /data/app 下的非系统应用。须在完整安装流程中恢复依赖、签名与安装顺序。hasIrEmitter=true 只证明接口响应。项目记录的通用 HAL 是演示实现，发射效果仍需家电验证。
3. 首次设置。LocalSetup 位于 /system/priv-app，具备 WRITE_SECURE_SETTINGS。当前两个初始化标志均为 1，入口已按设计停用。代码在启动桌面前停用自身，两个设置写入分开执行。首次启动、桌面缺失或失败后的恢复路径尚未覆盖。Doze 已启用，15+10 分钟等待值属于 /data 中的全局设置。安装或重置时只应在原值为空时写入，保留用户自定义项。
4. 真实待机。屏幕关闭、Android 唤醒锁为 0、无强制 Doze。USB 控制器累计活跃约 2107/2111 秒，内核挂起成功和失败均为 0。仍需物理拔线后同一启动周期采样。不能推断拔线后也不休眠。

## 其他观察

- 型号 Le Pro3、设备 le_zl1、平台 msm8996。品牌 SMARTISAN、制造商 smartisan、产品名和 build.product 仍为 surabaya。保留兼容性基线，先盘点依赖，不批量替换属性。
- SELinux Enforcing、ADB 认证开启、ro.debuggable=0，USB 为 charge_only,adb。安全补丁日期 2018-04-05，数据未加密。可见拒绝记录中有媒体服务读取临时测试文件以及高通启动脚本访问 autorefresh 和 btnvtool 相关项。须结合对应服务失败复核，不能直接放宽策略。可见事件中 1 条 am_crash 的 PID 为 4598，与早期 PlayCheck 探针对应，未发现本轮 system_server 重启证据。日志会滚动。
- /system 只读，剩余 1.5 GiB，/data 剩余 22.8 GiB，/cache 剩余约 232 MiB。可读 ext4 错误计数均为 0，/data 已启用 discard，存储服务记录最近维护为 00:40:21。未执行手动 TRIM 或离线全盘检查。
- 可用内存约 1.76 GiB，512 MiB ZRAM 本次未使用。温控、媒体、指纹、相机服务运行。屏幕为 1080×1920、约 60 Hz、480 dpi，硬件校色 ready，自动亮度开启。音频主混音器累计 overrun 1、underrun 0、写入错误 0。
- 六项定位服务记录存在，当前可见绑定错误、XTRA 拒绝、充电预测错误与调度错误均为 0。Izat 被动回调首轮可见 39 条，随后日志窗口滚动，不能当作累计数。位置精度及实际地理围栏未测。

## 复核

在构建机用 Android 23 的 android.jar 编译 qa/FeatureProbe.java，用 dx 转成单独的 JAR。指定本机授权设备后以 CLASSPATH 指向临时 JAR，运行 app_process /system/bin FeatureProbe。该探针仅查询接口，异常时报告异常类名。其余复核入口为 qa/framework.py、qa/idle.sh、qa/maintenance.sha256。长期项目见 [维护版验收清单](maintenance-6.1.3.md)。
