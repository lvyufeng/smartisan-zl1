# Smartisan OS 6.1.3 · LeEco Le Pro3 (zl1)

将锤子 M1（surabaya）的 Android 6.0.1 系统移植到乐视 Le Pro3。硬件适配基于 X720 EUI 026S，实机为骁龙 821、4 GB + 32 GB、ZL1-DVT1，面板型号 S6D6FA1。

本仓库收录移植脚本、硬件适配代码和测试工具。尚未提供可直接刷入的完整 ROM。旧版 Android 的安全补丁已过时，建议仅用于实验。

## 实机进展

| 模块 | 已验证 | 待验证或修复 |
| --- | --- | --- |
| 显示 | 1080p 60 Hz、触控、硬件色温调节及重启恢复、背光映射 | 合成负载、自动亮度长期稳定性 |
| 相机 | 前后摄 HAL 3.3、Camera2 FULL 元数据和原生预览 | RAW 成片、实际录像、DCI 档位和第三方调用 |
| 交互 | 亮屏和熄屏指纹解锁、大爆炸 | 应用内指纹认证 |
| 传感器 | 加速度、陀螺仪、光感、距离，以及重启后的磁力计与旋转矢量 | 实际航向、精度和长时间稳定性 |
| 红外 | 乐视遥控器与 QuickSet 系统预装、服务绑定、MAXQ616 初始化 | 家电响应、Android 通用红外接口 |
| 通信 | Wi-Fi 连接 | 双卡通话、蓝牙音频、GPS、NFC 标签 |

## 代码导航

- `stage.py`、`donor.py`、`system.py`、`boot.py` 用于固件分析、文件提取及镜像构建。
- `lights.c`、`graphics.py`、`tune.py` 和 `repair/` 包含显示、调度、相机和传感器适配。
- `boom/`、`offline/` 包含触控面积适配与本地初始化组件。锤子账号及云端激活不在本地初始化范围内。
- [红外和色温适配记录](repair/ir/README.md) 说明了乐视遥控器移植和屏幕颜色矩阵的实现。
- `qa/sensors.c` 用于统计传感器事件，不保存传感器读数。

## 构建范围

脚本来自分阶段移植实验，部分依赖外部 Android 源码树、固件提取目录、历史中间产物和特定工具链路径。仓库未包含厂商固件、应用安装包、签名密钥、设备备份及实机原始日志。尚未验证仅从仓库全新构建的流程。

调试启动镜像可能嵌入构建机的 ADB 公钥。请勿分发调试镜像。实机写入前应核对目标型号、分区布局和回退镜像。其他乐视机型及面板未经验证。

## 显示硬件校色实验

最新实验采用 MSM8996 的 PCC 硬件校色。此前的 SurfaceFlinger 颜色矩阵仍作为软件回退。适配仅针对本项目 64 位 Settings 和 X720 026S 内核，其他机型不能直接复用 ioctl 布局。

- `repair/display/build.sh` 在构建机编译滑块适配库和校色程序，同时运行参数边界与结构布局测试。依赖原项目外部 Android 头文件、库和工具链。
- `repair/display/image.py` 以经过哈希检查的 ir60stock.img 为基线生成 pcc60.img，添加独立的按需显示服务及文件标签。保留原有 SELinux 策略。运行时需要将 slider.so 部署到 /system/lib64/libcalibration_jni.so，将 zl1-pcc 部署到 /system/bin/zl1-pcc，后者使用 0755、root:shell 和 mm-pp-daemon_exec 标签。
- 硬件路径处理 29000–32768 范围的红蓝增益，绿色保持 32768。开机读取 persist.sys.zl1.rgb，调整期间读取 sys.zl1.rgb，停止约 560 毫秒后仅保存变化的值并退出。sys.zl1.pcc 表示硬件初始化结果。若初始化失败，滑块仍可调用原软件路径。
- 回退需配套恢复 ir60stock.img 与此前的 repair/ir/color.so，移除新增的 zl1-pcc。回退前应确认旧镜像和库均可用。

## 指南针重启复测

使用 repair/rediscover.py 的输出作为输入，运行 repair/mag_probe.py 生成 repair/probe.conf，对应 /system/etc/sensors/sensor_def_qcomdev.conf。文件 SHA-256 为 a28ec0b424740eaaae3ef0beb04cf0bf650d8ce0b36f9ceb41f398305c5523f2。配置有意让探测项 1900 的版本高于文件版本，仅在本机旧版高通服务上测试过。未直接改写 sns.reg。旧的延时试验没有解决问题。

从 Fastboot 启动和随后普通重启均识别 AK09911。两次启动后的首轮 4 秒采样分别有 80/81 和 79/80 个非零有限磁场向量。各自复采均为 80/80，其中 77 次读数变化，时间戳递增，标准旋转矢量均有 100 个事件。未验证相对真实北向的误差。

## ZL1 温控核验

X720 026S 的 thermal-engine.conf 中 SS-SKIN、SS-GPU-SKIN、相机和背光策略都使用 xo_therm_buf。实机这个节点是 thermal_zone28，与锤子 thermalzone.xml 的 Skin 一致。它是机身温度的参考信号，不是外壳表面实测温度。电池节点为 thermal_zone29。EUI 的温控程序和配置与移植清单中的 SHA-256 相同。锤子框架记录的 sensor config file error: Sensors 来自对外层 XML 标签的检查，解析器仍会读取内部 Skin 标签。

在授权的 ADB 主机上指定设备后运行只读采样，不修改温控参数。手机端脚本默认采集 6 次，间隔约 2 秒。Android 6 的旧 ADB shell 有时会合并标准输出和错误输出，导入 CSV 时应排除 skin= 开头的元数据行。

```sh
adb -s "$ANDROID_SERIAL" push qa/thermal.sh /data/local/tmp/zl1-thermal.sh
adb -s "$ANDROID_SERIAL" shell sh /data/local/tmp/zl1-thermal.sh 6
adb -s "$ANDROID_SERIAL" shell rm -f /data/local/tmp/zl1-thermal.sh
```

温度字段后缀 c、mc、dc 在此内核上分别表示摄氏度、千分之一摄氏度、十分之一摄氏度。末两列为大核频率驻留时间中 307.2 MHz 和至少 1824 MHz 的千分比，首行无前次样本。频率驻留不等于 CPU 利用率。采样本身会产生负载，尤其是密集读取 sysfs 时。此工具按节点名称查找传感器，不依赖固定编号。

本次 USB 供电熄屏观察中，间隔 10.01 秒读取两次驻留计数，307.2 MHz 增加 988 个计数，1824 MHz 增加 4 个，2342.4 MHz 增加 0 个。机身参考温度 35°C，电池 34°C。没有调整频率或温控阈值。此结果不代表脱线待机续航或持续高负载表现。

## 自动亮度诊断修复

Smartisan 6.1.3 的 AutoBrightnessController.dump 会在没有光感样本时调用求平均值的方法，导致 dumpsys power 除零并中断。正常调光使用的 add 方法已有空队列判断。repair/display/lux_dump.py 只修改 M1 对应版本 ARM64 services.odex 中的诊断调用点，保留调光算法和亮度曲线。有时间戳时读取缓存的稳定光照值，无时间戳时跳过 current state 一行。缓存值可能滞后，不能当作实时光感读数。

在构建机项目根目录运行 python3 repair/display/lux_dump.py，输入为 work/m1/system/framework/oat/arm64/services.odex。脚本拒绝其他版本及重复处理。输出的 repair/display/services.odex 预期 SHA-256 为 1a5e1025ee569422991075e3b2f24dea3b97ed6320de973b1ffce4f0d8ee0e7e。仅适用于此版本预编译代码，重新生成 ODEX 后需重新核验。

实机在恢复环境校验后替换，原文件保留于 /system/framework/oat/arm64/.zl1-lux-backup。回退时核对原件 SHA-256 与脚本 BASE 一致后，在恢复环境用它还原同目录 services.odex。亮屏、进入休眠和熄屏状态下均能读取 ThermalMonitor 段。

## 九档自动亮度

仅针对本机锤子 6.1.3 的控制器。构建机在项目根目录运行 `bash repair/auto/build.sh` 和 `PYTHONPATH=. python3 repair/auto/image.py`。依赖原 M1 系统、Android 预编译工具和已校验的 pcc60.img。构建产物包含厂商代码，不随仓库分发。

- 新增的 /system/framework/zl1-lux.jar 仅包含这组调光类和 LuxWindow，由 lux60.img 在 system_server 的类路径中优先加载。原 services.jar 和 services.odex 不变。回退至 pcc60.img 后会重新读取旧五档设置。
- 亮度为 18、32、48、72、99、130、166、207、255。基础光照分界为 2、9、26、60、140、320、700、1500 lux。切档后，相邻边界带回差，减少来回切换。单独保存 zl1_auto_lux_v1 和 zl1_auto_values_v1，保留原设置。
- 传感器回调沿用原有亮屏和距离判断。连续变亮确认窗口 800 ms，变暗 2400 ms，方向反转或采样间隔超过 500 ms 时重新计时。取最后三个样本的中位数，仍由原系统执行渐变。确认窗口不包含渐变时间。
- TestLux.java 在构建时用断言检查档位、噪声、短时强光、采样中断和方向反转。模拟 120 ms 采样时，首次达到确认条件的采样点分别为 840 ms 和 2400 ms。

## 512 MiB ZRAM

在构建机项目根目录运行 `PYTHONPATH=. python3 repair/zram.py`，输入是已核验的 lux60.img，输出 zram512.img。只为 /dev/block/zram0 增加 swap 条目，开机通过 swapon_all 启用。保留内核默认 LZO 和 swappiness 60，设置两个压缩流及 page-cluster 0。容量表示可换出的逻辑页上限，压缩数据按需占用 RAM。没有增加闪存交换文件，没有更改低内存回收阈值。恢复 lux60.img 并重启即可回退。

旧系统即使 ro.config.zram 为 true，/proc/swaps 也可能为空。通过 `qa/memory.sh` 在设备上只读检查实际配置。比较同次启动前后 pswpin、pswpout 和错误计数。交换区大小以 KiB 为单位，sysfs 中的容量以字节为单位。交换头自身占用一页，不能把空载压缩比当作应用数据的压缩比。

临时启动后依次打开计算器、时钟、设置两轮，三个进程均保留。可用内存约 2.1 GiB，未发生换页。该测试仅验证轻负载下的后台切换，无法证明内存紧张时的保活收益或 CPU 开销。

## X720 音频适配

在构建机从 EUI 026S 的系统分区提取 MTP 和 MTP/letv 校准表、匹配的 32/64 位 ACDB 加载库和解析库、乐视输出策略、DAP 组件。保留锤子原有通话和录音处理，仅在 vendor/etc/audio_effects.conf 合并原厂 ds 效果声明。未修改音量上限、功放增益或强制开启全局效果。

- 在 /srv/zl1 下运行 `python3 repair/audio/prepare.py`。需要本地的 repair/eui.raw、work/m1/system 和 v4-fp.files。before.tgz 由原始 M1 文件生成，9 项校验值须与目标机一致。after.tgz 有 22 项，含 13 个新增文件。固件和生成的厂商文件只保留在构建机。
- install.sh 只适用于本项目已核验的恢复环境和分区布局。执行前核验目标序列号、分区、备份、库依赖及传输哈希。脚本从恢复环境的 /tmp 读取 after.tgz、before.sha256 和 after.sha256，写入后比对 22 项。回退时先核实当前哈希，按 before.sha256 还原已有文件并保留原权限与标签，仅移除 after.sha256 中新增且哈希仍匹配的文件。
- 运行 `bash repair/audio/build_probes.sh` 编译两个测试工具。Effects 查询效果列表，不启用音效。SilentRoute 仅提交约 3.2 秒的双声道零值 PCM，不使用麦克风。
- 实机加载 7 份 MTP/letv 校准文件。效果从 19 项变为 20 项，新增 Dolby DAX2.2.1.7_r1。静音测试期间 HAL 启用 speaker-stereo 并下发 48 kHz、ACDB ID 15。ADB shell 无法直接读取混音器控制项，未放宽权限。物理双扬声器、实际音效、通话降噪和外接 Type-C 音频仍需验证。

## GPS、蓝牙与 NFC 检查

在构建机执行 `python3 repair/radio/xtra.py`，仅将 M1 和 X720 原厂 gps.conf 中被注释的三个 XTRA2 地址改为启用 HTTPS 的地址。系统会尝试向外部服务器下载卫星辅助数据。未修改定位权限、网络定位服务商、SUPL 或紧急定位设置。此前 XTRA2 阶段的 /system/etc/gps.conf SHA-256 为 6ec0611e6992e0dd0bc3bf2483ee7b510f4648e3e2986d5206c5064612952deb，原件在 /system/etc/.zl1-gps-before。回退时先核对原件与 xtra.py 中的基线哈希一致。

- 手机 curl 在 Wi-Fi 下使用 IPv4 和 HTTPS 从三个地址均得到 200 响应，Java 复测有一次超时。开机未再看到缺少 XTRA 服务器的错误。没有读取坐标，未验证数据注入或室外首定位时间。该阶段的三个代理绑定告警已在后续 026S 适配中解决。
- 蓝牙报告 Qualcomm Rome。10 个 NVM 和 rampatch 固件与 026S 一致。构建机运行 `bash repair/radio/build.sh` 可编译网络和蓝牙探针。BtCheck 需系统授予蓝牙管理权限，只有显式指定 --cycle 且初始关闭时才尝试开关。锤子原厂 shell 不具备所需管理权限。
- NFC 服务开启。锁屏和熄屏时普通读卡掩码为 0。开机有控制器待机唤醒重试，未更改 NFC 固件、安全元件或卡路由配置。需要解锁后用普通 NFC 标签验证。

## 锤子原生 USB 选择框

使用锤子“设置”自带的 UsbModeChooserActivity。连接电脑后解锁，在通知栏点击 USB 连接通知，选择仅充电或媒体设备（MTP）。仅充电关闭媒体存储接口。USB 调试开关单独控制，开启时仍需原有 ADB 授权。没有额外桌面应用。

- 在构建机运行 `PYTHONPATH=. python3 repair/usb/image.py`，从已验证的 zram512.img 构建 usb60.img。仅迁移原工程模式的两种确切组合，保留它们各自的 ADB 开关状态。系统选择 MTP 时仍用原厂 2b0e:610d（调试已开启）。当前构建 SHA-256 为 6e9364fd556a1be29c69c05b8caa3b5640ee2a30515ef49197403783384efa35。
- `python3 repair/usb/chooser.py` 依赖 M1 原版 ARM64 SettingsSmartisan.odex 及 repair/display/lux_dump.py 的输出。生成的 settings.odex 对应 /system/priv-app/SettingsSmartisan/oat/arm64/SettingsSmartisan.odex，services.odex 对应 /system/framework/oat/arm64/services.odex。仅调整是否显示原生“仅充电”行及通知目标，保留系统用户限制和 USB 权限检查。仅适用于指定原件哈希。
- 先前临时面板测试中，主机收到 MTP 设备信息、打开会话、发现 1 个存储区并关闭会话，各操作返回 0x2001。未列举个人文件。切换到原生界面后已确认通知目标、选择窗口创建和仅充电模式下的 ADB 连接。锁屏时未点击文件传输。未测试关闭调试的情况。
- 回退时须同时考虑持久 USB 默认值。旧启动镜像不识别 charge_only，须先在恢复环境恢复原机此前的 persist.sys.usb.config，保持原先的调试授权状态。还原两个文件各自的 .before-usb 备份和 zram512.img。不要用其他设备的属性、密钥或数据分区备份。

## 待机与深度睡眠

在构建机执行 `bash repair/power/build.sh`。Zl1Idle.apk v2 合并 config_enableAutoPowerModes、原有亮度数组与大爆炸触控面积数组。三个独立覆盖包曾在重启时触发 32 位 Zygote 的 AssetManager::ZipSet::getIndex 崩溃。勿同时安装旧包。恢复环境下将三个旧包移到 /system/vendor/.zl1-old-overlays，将合并包安装至 /system/vendor/overlay/Zl1Idle.apk，属主 root:root，权限 0644，标签 system_file。仅在本项目这三项覆盖的设备上移除 /data/resource-cache/overlays.list 和这三项旧 idmap，重建索引后再次重启核验。实机首次启动 Doze 关闭，第二次启用。回退时移除合并包，只恢复旧 Zl1Brightness.apk 和 Zl1TouchArea.apk 并重建索引。

- 重启后 `dumpsys deviceidle enabled` 返回 1。强制进入 IDLE 后电源服务报告 mDeviceIdleMode=true，退出并唤醒后复查为 false，mForceIdle=false。Doze 可能延后后台网络和同步。
- 单独测量内核挂起。主机上执行 `adb -s "$SERIAL" shell sh < qa/idle.sh > before.txt`，拔线熄屏静置后接回，同一启动周期再次运行并输出到 after.txt。执行 `python3 -B qa/idle_delta.py before.txt after.txt`。share 反映整个采样区间内经过时间与运行时间的差值占比，需与内核挂起秒数和次数交叉核对。测量期间不要轮询。
- 接线熄屏时 Android 唤醒锁为零，内核 6a00000.ssusb 仍活跃。临时测试 snps,bus-suspend-enable 未改善挂起，正式版本沿用 usb60.img。主机端口停用与物理拔线的条件不同。
- 正式镜像停用目标 USB 端口 65 秒，电池供电且熄屏 49.913 秒。日志显示自然进入 INACTIVE，恢复供电后返回 ACTIVE。内核成功和失败计数均为 0。尚未测得拔线长时间待机功耗。

## CPU 迁移阈值对照

ZL1 共用设备树的 [LineageOS](https://github.com/LineageOS/android_device_leeco_msm8996-common/blob/7f924f3cba29e914690419cdea9ded8f76dda46f/rootdir/etc/init.qcom.power.rc)、[AICP](https://github.com/AICP/device_leeco_msm8996-common/blob/a9d5438639214d5e95d0c60de07e1f368dce14f5/rootdir/etc/init.qcom.power.rc) 和 [crDroid](https://github.com/crdroidandroid/android_device_leeco_msm8996-common/blob/a16b88346a91b31ec1551521af069d4ec12beeef/rootdir/root/init.qcom.power.rc) 都在开机完成时触发 enable-low-power，写入上迁 95、下迁 90。不同内核、Power HAL 可能改变实际行为。仅用作方向参考。

[LineageOS 温控](https://github.com/LineageOS/android_device_leeco_msm8996-common/blob/7f924f3cba29e914690419cdea9ded8f76dda46f/configs/thermal-engine.conf) 使用片上传感器及 emmc_therm，不能直接与乐视 xo_therm_buf 对比。[crDroid 的 SS-CPU-SKIN](https://github.com/crdroidandroid/android_device_leeco_msm8996-common/blob/a16b88346a91b31ec1551521af069d4ec12beeef/configs/thermal-engine-8996.conf) 使用 xo_therm_buf，目标和解除值为 47000/46000。当前 026S 的 SS-SKIN-CPU 为 42000/40000，保留原值。

实验仅对已应用 balanced 的脚本有效。在 TWRP 挂载可写的 /system 后，执行 `adb -s "$SERIAL" shell sh -s "$SERIAL" apply < repair/power/migrate.sh`，改为 restore 可恢复同机原件。卸载分区并重启后检查 /proc/sys/kernel/sched_upmigrate 和 sched_downmigrate。锁屏熄屏后运行 `adb -s "$SERIAL" shell sh < qa/wake.sh`，四次亮灭屏，输出两簇总计数及至少 1324800 kHz 的计数、SystemUI 累计帧统计、锤子锁屏累计帧统计和两个温度读数。计算前后差值。按键模拟包含启动 input 进程的开销，无法代表手指滑动或实际电量。

合包后连续四次启动完成，后三次 Doze 启用。相同合包下每轮四次亮灭屏，以下为计数增量。高频列为大核频率驻留计数占比，两组测试前读到的频率上限均为 1824000 kHz。

| 上迁/下迁 | 大核高频 | SystemUI 卡顿帧 | 锤子锁屏卡顿帧 | 机身参考温度 °C |
| --- | --- | --- | --- | --- |
| 60/45 第一轮 | 425/1329 | 4/31 | 277/433 | 39→39 |
| 60/45 第二轮 | 451/1324 | 4/32 | 123/428 | 38→38 |
| 50/45 第一轮 | 466/1325 | 5/28 | 274/435 | 38→38 |
| 50/45 第二轮 | 621/1315 | 6/26 | 19/424 | 38→39 |

合包前 50/45 的两轮大核高频占比约 30%，当时机身参考温度 32°C。不同启动的后台工作、测试间隔和温度有差异。合包后 60/45 的大核高频占比较低，锁屏卡顿帧合计占比较高。未证实省电或流畅度改善，已恢复 50/45 并核验原件哈希。

## 熄屏后台采样

在锁屏熄屏后执行 `adb -s "$SERIAL" shell sh -s 40 40 40 < qa/background.sh`。输出指定进程的 PID、启动计数和累计用户态加内核态 CPU 计数。对同一进程及启动计数取差值。此机每秒 100 个计数，单核百分比约为计数增量除以间隔秒数。采样和 USB 连接会影响系统，不能从 CPU 时间推算耗电量。

开机后第 840.51 至 1007.36 秒，USB 供电熄屏。大爆炸从 891 到 891，锤子锁屏从 1039 到 1055，SystemUI 主进程从 636 到 705。各采样点 Android 唤醒锁均为 0。此前亮灭屏测试结束时锁屏和 SystemUI 累计帧数为 941 和 136，到第 1011 秒仍相同。云同步闹钟统计从 2 次增至 3 次，运行时间增加 25 ms。推送进程在第 928.52 至 1007.36 秒内用掉 2 个 CPU 计数。闹钟次数无法证明设备从内核挂起中醒来。

单独亮屏，保持锁屏且不触摸。第 1064.46 至 1072.53 秒，锁屏绘制 480 帧，CPU 时间增加 5.59 秒。另一次约 6 秒线程采样中 RenderThread 增加 2.74 秒，主线程增加 1.20 秒。此前熄屏稳定的 25.15 秒中锁屏仅用 0.02 秒。重点排查亮屏锁屏动画和持续重绘，具体控件待查。

## 锁屏滑动条动画

在指定 M1 6.1.3 ARM64 原件上，SlideBar.zoomOut 与 zoomIn 各持续 1500 ms，后者结束后 SlideBar$6.onAnimationEnd 再次发起延迟缩放。补丁仅移除该重播调用，保留首次往返、触摸动画和下一次亮屏的启动路径。没有调整全局动画倍率。仅针对匹配哈希的预编译 ODEX，重新编译可能使修改失效。

在 TWRP 3.7.0_9-0 中挂载可写 /system，执行 `adb -s "$SERIAL" shell sh -s apply < repair/lock/slide.sh`，成功后卸载并重启。回退时同样操作，将 apply 换为 restore，使用同目录 .KeyguardSmartisan.odex.before-slide 备份。保持原 APK 和备份不变。

锁屏熄屏后执行 `adb -s "$SERIAL" shell sh < qa/slide.sh`。脚本亮屏约 14 秒后熄屏。USB 充电状态下，亮屏时累计帧数从 737 增至 918，第 112.09 至 120.34 秒保持 918，锁屏 CPU 时间增加 0.03 秒。模拟断电时静置约 8 秒增加 1 帧。原版持续绘制时 8.07 秒增加 480 帧。多次亮屏均能再次播放。未在本轮人工确认外观、手势和指纹解锁，未测整机续航。

## 云服务唤醒与流量

设置 ANDROID_SERIAL 后在授权 ADB 主机执行 `bash qa/cloud.sh`。在同一次启动、同一网络下，比较闹钟实际投递前后的统计。脚本仅读取云服务的计数，不输出网络地址或报文。CPU 计数仅在 PID 和启动计数一致时可比较。网络统计按整个 UID 汇总，当前固件该 UID 仅有 com.smartisanos.cloudsync。

实机云服务 v1.2.7，Wi-Fi 联网、USB 充电、锁屏。开机第 876.65 至 1016.06 秒间，推送唤醒型闹钟从 2 次增至 3 次，累计执行时间从 31 增至 57 毫秒。最近一次约在第 961 秒投递，与前一次相隔约 341 秒。该次最早投递时间为第 860.55 秒，允许延迟约 180 秒。下次最早投递时间约为第 1201 秒，实际间隔会变化。

同一窗口接收增加 42 字节，发送增加 82 字节，主进程 CPU 计数不变，推送进程增加 2 个计数。跨投递前后检查已建立连接的套接字编号相同，符合小流量心跳。未检查载荷或账号状态。另有每日一次的 SYNC_MMS_GATEWAY 唤醒计划，本次未观察到投递。内核挂起次数为零，无法从此次测试推断拔线后的真实唤醒次数或电池成本。未禁用任何组件。

## 锤子应用后台检查

授权主机设置 ANDROID_SERIAL 后执行 `python3 -B qa/suite.py > before.json`，保持手机静置一段时间，再保存 after.json。使用 `python3 -B qa/suite.py before.json after.json > suite.csv` 生成差值。两次快照须在同一启动周期内完成，切换网络或更换应用可能使计数无法比较。快照和报告仅保存在本地，勿提交设备数据。

- 范围按安装路径或包名含 Smartisan 以及配套触宝拨号包选取，包含主题、预装合作应用和使用 Android 包名的定制组件。
- 网络列是 xt_qtaguid 的非回环、未分标签总计行。共享 UID 或缺失计数时留空。进程列只对两次均在场且 PID、启动计数一致的同名进程集合计算，留空表示没有可比样本。无法计入两次采样之间短暂运行并退出的进程。
- wakeups_delta 是唤醒型闹钟的投递计数差值。pending_wakeup_alarms 是待执行计划数。多项任务可能合并投递，USB 下内核可能根本没有挂起。各列均无法单独证明耗电量、上传内容或投递成功。

## 养老版收尾

按 [验收清单](qa/maintenance-6.1.3.md) 跟踪实机验证。以下操作仅针对当前 ZL1 DVT1 的指定版本。使用 TWRP 时先确认目标、挂载状态和备份，完成后卸载 system 并只读检查文件系统。禁止套用到新版供体。

### 锁屏充电预测

原版捕捉电池信息后，按电流估算动画步长，再请求 5 秒后复采。满电时非负电流会落入错误分支。本次保留充电类型检测、原有动画收尾及停止预测的条件。电量等于 100 时跳过步长计算，以零值完成原有的电量图更新，再把复查间隔延长到 60 秒。电量下降后，下一次采样恢复 5 秒间隔。低于 100 时沿用原电流符号约定。未改变 healthd、充电限流、温控或快充协议。

- 构建机在 /srv/zl1 执行 `python3 -B repair/charge/build.py`，需要 GNU AArch64 汇编工具。基于原件及已验证的滑动条修改生成 charge.bin。补丁借用了测试文本更新位置，省略该处的调试步长显示。实际动画更新调用保留。运行 `cd repair/charge && python3 test.py` 需要 Unicorn 2，仿真替代 ART 调用，检查电量 0 至 100 与两个预测开关状态。
- 已安装单轮动画补丁后，在恢复环境把本次生成的 charge.bin 放入 /tmp。运行 `adb -s "$ANDROID_SERIAL" shell sh -s apply < repair/charge/install.sh`。恢复时用 restore 替换 apply，依赖 .KeyguardSmartisan.odex.before-charge。若还需撤销单轮动画，应先撤销充电修改。
- 正常系统使用 `adb -s "$ANDROID_SERIAL" shell sh < qa/charge.sh` 读取电池驱动和框架状态。100% 时驱动状态仍可能为 Charging，应区分容量与 Full 状态。当前 USB 连线不能验收墙充快充和拔线放电。

### 编译调度与 ART

- 六次开机 SchedPolicy 错误来自 dex2oat。构建机执行 `PYTHONPATH=. python3 -B repair/schedule/image.py`，只把 dex2oat/tasks 从 0664 恢复至 M1 的 0666。此改动允许更多本地进程尝试向这一低权重任务列表写入，仍受内核和 SELinux 限制。ZL1 使用 CPU controller 的绑定挂载，权重 52，无法复现原 M1 的独立 cpuset 核心掩码。临时启动观察到 5 个线程进入该分组。正式 dex60.img 长 36597760 字节，回读 SHA-256 为 1e86a62795deeccf86db0866036863bfc56f35f93d4810f9a2cdbf7a38b18b07。回退用 usb60.img。
- Android 系统中执行 `adb -s "$ANDROID_SERIAL" shell sh < repair/art/build.sh`，核对输出为 ARM64、PIC 和正确的 JAR 路径。记录本次文件摘要。在挂载 /data 和可写 /system 的恢复环境中运行 `adb -s "$ANDROID_SERIAL" shell sh -s apply "$DIGEST" < repair/art/install.sh`。用本次输出的摘要作为 DIGEST，不复用别的构建的 ODEX。restore 只移除摘要一致的新增文件。此修复仅处理 com.qti.dpmframework.jar 的真实编译失败，保留原缓存权限。其他缓存未命中时仍可能从 /system 预编译目录加载。
- `python3 -B qa/framework.py` 汇总可见启动日志和文件存在性，不证明每个 ODEX 均已被加载。使用 `adb -s "$ANDROID_SERIAL" shell sha256sum -c - < qa/maintenance.sha256` 比对本机当前清单。不同构建的 DPM 文件摘要可能变化。

### 定位与多媒体

高通服务实际绑定 FusedLocationProvider 与 v3.NetworkLocationProvider。框架另外查询 FusedProvider、GeofenceProvider、ActivityRecognitionProvider，包管理器没有列出三种服务。保留告警，未将不同接口强行重定向。室外定位及地理围栏仍须独立验收。

将 qa/CodecCheck.java 置于构建机 /srv/zl1/qa/codec，执行 bash qa/build_codec.sh。把 codec.jar 发送到手机 /data/local/tmp/zl1-codec-check.jar 后运行 `adb -s "$ANDROID_SERIAL" shell 'CLASSPATH=/data/local/tmp/zl1-codec-check.jar app_process /system/bin CodecCheck'`，之后移除测试 JAR。测试仅用内存合成帧，不打开摄像头或录音。两路摄像头均报告 1080p 配置，高通 AVC 编码和解码各返回 30 帧。临时探针在本机尝试创建自身的缓存时出现权限告警，仍可运行。未验证画质、实际帧率和音画同步。

充电连续采样可在主机先写入表头 `printf 'elapsed_s\tstate\tlevel\tcurrent_raw\terrors\n' > charge.tsv`，再按需执行 `adb -s "$ANDROID_SERIAL" shell sh -s --tsv < qa/charge.sh >> charge.tsv`。使用 `python3 -B qa/check_charge.py charge.tsv` 汇总。只合并同次启动的有序样本。errors 统计当前日志缓冲区中匹配的行数，日志轮换后需要重新开始。Full 与电量读数 100 分开统计。

满电收尾修正覆盖了从 99% 到 100% 的另一条路径。第一版在实机 Full、正电流时已消除预测报错，但锁屏动画仍可能沿用之前的底图并持续绘制。当前 build.py 还生成 finish.odex 供构建机校验，运行 `python3 -B repair/charge/verify_finish.py repair/charge/finish.odex`。仅在实际电量为 100 且动画底图尚未满格时直接调用原版更新底图并结束动画的路径。install.sh 的 apply 包含两次修改，已安装第一版时使用 upgrade。恢复仍使用 restore 回到仅有滑动条修改的版本。

## 026S 定位硬件代理

本机保留 Smartisan M1 的高通定位服务、高德网络定位与原始 izat.conf。在 X720 026S 的 /system/priv-app/FusedLocation_Baidu 中找到三个缺失接口。采用原签名 com.baidu.location.fused，SHA-256 见 qa/maintenance.sha256。此组件持有精确定位及硬件定位权限。系统未授予模拟定位和完全跨用户权限。安装前应了解新增提供方及权限，仓库不含 APK。

- 在构建机从本机已核验的 026S 镜像提取 FusedLocation_Baidu.apk。使用 apksigner verify --print-certs 验证原件，签名证书 SHA-256 应为 4d27d399025d227889dda34c3d8854f1c2f8ebc89d063949cf97a723990ff395。执行 bash repair/radio/overlay.sh，将三个硬件服务的包名与原 v2 覆盖内容合并，保持单一资源包。v3 仅改动硬件代理选择，不替换默认融合定位或网络定位服务。
- 在 TWRP 挂载可写 /system，将原件和签名后的 Zl1Idle-v3.apk 放入 /tmp，运行 repair/radio/provider.sh apply。要求 v2 与当前安装原件哈希匹配。重启后在普通 Android 的 ADB shell 运行 repair/radio/precompile.sh，记录输出摘要。在恢复环境挂载 /data 和可写 /system 后，执行 repair/radio/finish.sh odex 加本次摘要。未更改 dalvik-cache 权限。回退先执行 finish.sh undo-odex 加对应摘要，再执行 provider.sh restore。
- 运行 `ANDROID_SERIAL="$SERIAL" python3 -B qa/framework.py` 分别核对应用声明、运行中的服务记录和错误计数。记录存在不能证明地理围栏或活动识别准确度。试用 026S 的 NLP_MODE=1 后仍有被动回调告警，已用 izat_trial.sh restore 还原为 4。
- 编译 repair/radio/build.sh 后，手动运行 assist.jar 中的 AssistCheck 可通过系统服务请求单次 XTRA 刷新。此操作联网，不读取定位结果。accepted=true 只表示接受命令。对比 LocSvc_ApiV02 的 setXtraData 和调制解调器返回值。脚本 finish.sh 中的 pair、xtra3、grc 是互斥对照项，先用对应的 undo- 参数恢复原 XTRA2 文件再切换。

当前采用 finish.sh grc，使用 xtrapath4 至 xtrapath6 的 HTTPS xtra3grc.bin。保留 SUPL、紧急定位与权限设置。原来的 XTRA2 先后在第 60、34 块报 INVALID_PARAMETER，另一组 xtra3grcej.bin 在第 47 块报 GENERAL_FAILURE。当前配置三次主动请求均未再见同类拒绝。网络统计使用系统共享 UID，仅作辅助观察。尚无调制解调器正向回执，未测试室外首次定位时间。熄屏时 Java 探针曾超时，亮屏复测三个 HTTPS 地址均读到二进制数据。第 282 秒复查有 4 次被动监听回调错误，未隐藏这些记录。

## 录像档位与媒体回归

在 sheng-flash 的 /srv/zl1 执行 `python3 -B repair/media/build.py`，使用 M1 原始配置和 X720 026S 的 repair/eui.raw。前摄 high 与 timelapsehigh 使用乐视 1080p30、20 Mbps 参数，原版前摄 timelapsehigh 只有 720p、192 kbps。保留后摄 high 的 1080p30，明确选用 UHD 或 DCI 4K 时采用乐视 42 Mbps，H.264 码率上限同步调整。应用自行指定的参数可能覆盖这些配置。

音频采用 026S 的 audio_policy.conf。raw 和 direct_pcm 增加 OUT_PROXY，压缩直通列表移除 Vorbis，保留原有软件解码器。输入定义与旧版一致。恢复环境下将生成的 zl1-media_profiles.xml 和 zl1-audio_policy.conf 放入 /tmp，在可写 /system 上执行 repair/media/install.sh apply。用 restore 恢复 /system/etc 中的 .media_profiles.xml.before-zl1-media 和 .audio_policy.conf.before-zl1-media。操作后卸载并检查文件系统。

构建机执行 `bash qa/build_media.sh`。在手机上用 app_process 运行 qa/mediaqa.jar 中的 Profiles、AacCheck、SilentRoute，按下表顺序传递临时文件。限用于新建的测试文件。VideoMux 以 -4k.mp4 后缀选择 3840×2160，其余为 1920×1080。测试结束后删除测试 JAR 和自建的临时文件。

| 入口 | 参数 | 实机结果 |
| --- | --- | --- |
| VideoMux | 新视频文件 | 两档 AVC 各 30 帧，时间戳递增 |
| AvMux | 上步文件、新双轨文件 | 48 kHz 静音 AAC 47 个样本，音视频时长差 2666 微秒 |
| PlayCheck | 一个或多个双轨文件 | 各解码 30 帧 AVC、47 块 AAC，未显示或播放 |

SilentRoute 静音回放确认 speaker-stereo 和 ACDB 15。两次回放后主 FastMixer 的累计 writeErrors、underruns、overruns 分别为 0、0、1，第二次未增加。早期命令行探针缺少消息循环导致 MediaMuxer.release 异常，已在探针初始化。另一次 MediaPlayer 实验受临时目录访问限制和应用上下文缺失影响，测试进程退出。最终使用 MediaExtractor 与 MediaCodec 回读，未修改 SELinux。尚未验证相机实拍、实际麦克风、播放器界面、外接设备和长时间同步。

### Doze 进入等待时间

在启用原生 Doze 的 ZL1 上执行 `adb -s "$ANDROID_SERIAL" shell sh -s apply < repair/power/doze.sh`。两段等待从各 30 分钟改为 15 和 10 分钟，之后系统仍须完成静止检测和定位判断。移动、充电、闹钟等都可能改变进程。更早进入空闲可能延迟部分后台通知和同步。未改变维护窗口、白名单或唤醒源。全局设置保存在 /data，恢复出厂后需重新应用。将 apply 改为 restore 可从本版值回退到未设置状态。遇到其他自定义值会退出。

实机模拟断电、临时将两段等待各缩至 20 秒，观察到 INACTIVE → IDLE_PENDING → SENSING → LOCATING → IDLE，未强制进入。亮屏后恢复 ACTIVE。应用正式配置后复测首段倒计时为 14 分 58 秒，第二段配置读回 10 分钟。模拟已解除，USB 主机电源策略恢复。USB 连线时内核仍未挂起，不能据此推算实际续航。qa/idle.sh 增加电池驱动和 USB、无线收包、系统唤醒锁计数，缺失的电池电荷计数不作估算。

使用 `python3 -B qa/wake_delta.py before.txt after.txt` 对照同一启动周期内两次 idle.sh 快照。held_ms 为累计活跃时间的增量，多个唤醒源可能重叠，不能相加当作耗电量。event 和 wakeup 分别表示内核事件和唤醒计数。不同连接条件应分组比较。

USB 充电熄屏对照中，普通模式 124.356 秒内，USB 活跃 124.337 秒，Wi-Fi 收包锁活跃 6.553 秒，Android 唤醒锁累计 100 毫秒。强制 Doze 的 123.767 秒内，三者分别为 123.727 秒、6.572 秒、57 毫秒。两组系统挂起次数均为 0。已退出强制模式，保留 15 分钟和 10 分钟的正常等待配置。此对照只测量接线状态，不能推算电池待机收益。

## HAL3 与 Camera2

X720 DVT1 实测，原厂 camera.msm8996.so 已含 HAL3。构建机在 /srv/zl1 执行 `PYTHONPATH=. python3 -B repair/camera/image.py`，校验基线 dex60.img 后，仅在 ramdisk 的 default.prop 追加 persist.camera.HAL3.enabled=1。实机此前该属性为空，未写 /data 属性，也未替换相机库。已有持久属性的设备须单独验证。回退镜像为 dex60.img。

本机先临时启动 hal3-test.img，再将同一镜像写入 boot 并重启。文件 36597760 字节，SHA-256 为 57aebc6cd3005eec79c26a588cfc3b1f0b31900143f2a96510abacedc8657aec。Fastboot 报告跳过 AVB 尾部复制，写入返回 OKAY。重启后以运行状态确认，随后在红外迁移时读回 boot 前 36597760 字节，SHA-256 与该镜像一致。

前后摄均返回 HAL 3.3 和 FULL，原生相机安全入口分别报告 ID 0 和 1 预览运行。后摄 MediaRecorder 输出列表含 3840×2160，未列出 4096×2160，现有 DCI 档位需另行验证。详见[相机核验](qa/camera_checks.md)。

## 首次应用优化窗口与资源表兼容

ZL1Idle v3 加载时，锤子进度窗口布局的第 6 行通过 TypedArray 取背景。资源查询返回 cookie 2、索引 817，getPooledStringForCookie 却访问到只有 6 个字符串的覆盖包表，真实锤子背景路径出现在下一张表。v4 在自有覆盖包内按原索引保留锤子资源的 1931 个字符串，再追加原有 6 个字符串，调整覆盖包的 8 个字符串引用。没有修改 Android 或锤子的原始资源 APK，也未关闭优化窗口。此方案仅针对本版固件。保留原厂字符串的生成物仅留在构建机。

- 先按前文生成 v3，保留 repair/radio 下的 manifest、资源和已验证的 APK。构建机 /srv/zl1 执行 `bash repair/dialog/build.sh`。必须保留压缩的 AndroidManifest.xml 和未压缩且对齐的 resources.arsc。旧版 idmap 扫描器会忽略未压缩的 manifest。核对新旧签名及输出摘要。
- 恢复环境下将 Zl1Idle-v4.apk 放入 /tmp，在可写 /system 上执行 `sh install.sh apply "$DIGEST"`，其中 install.sh 为 repair/dialog/install.sh。保留同机 v3 备份。回退先执行 `sh install.sh restore "$DIGEST"`，再考虑 v3 以前的回退操作。不要并排安装两份覆盖包。
- 将 qa/BootDialog.java 放入构建机 repair/dialog 后执行 bash qa/build_dialog.sh。正常系统中用 app_process 运行 BootDialog，检查 POOL PASS、Doze、三个定位包名、亮度数组及大爆炸阈值。可选 --dialog 仅作复现，shell 的设置服务上下文受限，不能替代真实开机验收。
- 本机 TWRP 下使用 repair/dialog/recompile_test.sh stage 临时移开两个已核验的红外 ODEX，测试前确认 /data 已挂载且无对应缓存。重启后确认实际生成两份缓存，系统进程 PID 1443 贯穿编译和启动完成，屏幕启用约 33.2 秒，没有复现旧崩溃。回到恢复环境执行 restore 复原两个 ODEX，再移除仅由本次测试生成的两份应用缓存并重启。未清空用户分区，未验证全量首次刷入。
