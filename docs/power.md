# 温控、内存与待机

[返回首页](../README.md) · 以下记录来自不同阶段的测试，命令以仓库根目录为起点。历史镜像名称仅用于追溯。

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

## 512 MiB ZRAM

在构建机项目根目录运行 `PYTHONPATH=. python3 repair/zram.py`，输入是已核验的 lux60.img，输出 zram512.img。只为 /dev/block/zram0 增加 swap 条目，开机通过 swapon_all 启用。保留内核默认 LZO 和 swappiness 60，设置两个压缩流及 page-cluster 0。容量表示可换出的逻辑页上限，压缩数据按需占用 RAM。没有增加闪存交换文件，没有更改低内存回收阈值。恢复 lux60.img 并重启即可回退。

旧系统即使 ro.config.zram 为 true，/proc/swaps 也可能为空。通过 `qa/memory.sh` 在设备上只读检查实际配置。比较同次启动前后 pswpin、pswpout 和错误计数。交换区大小以 KiB 为单位，sysfs 中的容量以字节为单位。交换头自身占用一页，不能把空载压缩比当作应用数据的压缩比。

临时启动后依次打开计算器、时钟、设置两轮，三个进程均保留。可用内存约 2.1 GiB，未发生换页。该测试仅验证轻负载下的后台切换，无法证明内存紧张时的保活收益或 CPU 开销。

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

## Doze 进入等待时间

在启用原生 Doze 的 ZL1 上执行 `adb -s "$ANDROID_SERIAL" shell sh -s apply < repair/power/doze.sh`。两段等待从各 30 分钟改为 15 和 10 分钟，之后系统仍须完成静止检测和定位判断。移动、充电、闹钟等都可能改变进程。更早进入空闲可能延迟部分后台通知和同步。未改变维护窗口、白名单或唤醒源。全局设置保存在 /data，恢复出厂后需重新应用。将 apply 改为 restore 可从本版值回退到未设置状态。遇到其他自定义值会退出。

实机模拟断电、临时将两段等待各缩至 20 秒，观察到 INACTIVE → IDLE_PENDING → SENSING → LOCATING → IDLE，未强制进入。亮屏后恢复 ACTIVE。应用正式配置后复测首段倒计时为 14 分 58 秒，第二段配置读回 10 分钟。模拟已解除，USB 主机电源策略恢复。USB 连线时内核仍未挂起，不能据此推算实际续航。qa/idle.sh 增加电池驱动和 USB、无线收包、系统唤醒锁计数，缺失的电池电荷计数不作估算。

使用 `python3 -B qa/wake_delta.py before.txt after.txt` 对照同一启动周期内两次 idle.sh 快照。held_ms 为累计活跃时间的增量，多个唤醒源可能重叠，不能相加当作耗电量。event 和 wakeup 分别表示内核事件和唤醒计数。不同连接条件应分组比较。

USB 充电熄屏对照中，普通模式 124.356 秒内，USB 活跃 124.337 秒，Wi-Fi 收包锁活跃 6.553 秒，Android 唤醒锁累计 100 毫秒。强制 Doze 的 123.767 秒内，三者分别为 123.727 秒、6.572 秒、57 毫秒。两组系统挂起次数均为 0。已退出强制模式，保留 15 分钟和 10 分钟的正常等待配置。此对照只测量接线状态，不能推算电池待机收益。
