# 维护版修复记录

[返回首页](../README.md) · 以下记录来自不同阶段的测试，命令以仓库根目录为起点。历史镜像名称仅用于追溯。

## 维护范围

按 [验收清单](../qa/maintenance-6.1.3.md) 跟踪实机验证。以下操作仅针对当前 ZL1 DVT1 的指定版本。使用 TWRP 时先确认目标、挂载状态和备份，完成后卸载 system 并只读检查文件系统。禁止套用到新版供体。

### 锁屏充电预测

原版捕捉电池信息后，按电流估算动画步长，再请求 5 秒后复采。满电时非负电流会落入错误分支。本次保留充电类型检测、原有动画收尾及停止预测的条件。电量等于 100 时跳过步长计算，以零值完成原有的电量图更新，再把复查间隔延长到 60 秒。电量下降后，下一次采样恢复 5 秒间隔。低于 100 时沿用原电流符号约定。未改变 healthd、充电限流、温控或快充协议。

- 构建机在项目根目录执行 `python3 -B repair/charge/build.py`，需要 GNU AArch64 汇编工具。基于原件及已验证的滑动条修改生成 charge.bin。补丁借用了测试文本更新位置，省略该处的调试步长显示。实际动画更新调用保留。运行 `cd repair/charge && python3 test.py` 需要 Unicorn 2，仿真替代 ART 调用，检查电量 0 至 100 与两个预测开关状态。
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

在已配置工具链的构建机项目根目录 执行 `python3 -B repair/media/build.py`，使用 M1 原始配置和 X720 026S 的 repair/eui.raw。前摄 high 与 timelapsehigh 使用乐视 1080p30、20 Mbps 参数，原版前摄 timelapsehigh 只有 720p、192 kbps。保留后摄 high 的 1080p30，明确选用 UHD 或 DCI 4K 时采用乐视 42 Mbps，H.264 码率上限同步调整。应用自行指定的参数可能覆盖这些配置。

音频采用 026S 的 audio_policy.conf。raw 和 direct_pcm 增加 OUT_PROXY，压缩直通列表移除 Vorbis，保留原有软件解码器。输入定义与旧版一致。恢复环境下将生成的 zl1-media_profiles.xml 和 zl1-audio_policy.conf 放入 /tmp，在可写 /system 上执行 repair/media/install.sh apply。用 restore 恢复 /system/etc 中的 .media_profiles.xml.before-zl1-media 和 .audio_policy.conf.before-zl1-media。操作后卸载并检查文件系统。

构建机执行 `bash qa/build_media.sh`。在手机上用 app_process 运行 qa/mediaqa.jar 中的 Profiles、AacCheck、SilentRoute，按下表顺序传递临时文件。限用于新建的测试文件。VideoMux 以 -4k.mp4 后缀选择 3840×2160，其余为 1920×1080。测试结束后删除测试 JAR 和自建的临时文件。

| 入口 | 参数 | 实机结果 |
| --- | --- | --- |
| VideoMux | 新视频文件 | 两档 AVC 各 30 帧，时间戳递增 |
| AvMux | 上步文件、新双轨文件 | 48 kHz 静音 AAC 47 个样本，音视频时长差 2666 微秒 |
| PlayCheck | 一个或多个双轨文件 | 各解码 30 帧 AVC、47 块 AAC，未显示或播放 |

SilentRoute 静音回放确认 speaker-stereo 和 ACDB 15。两次回放后主 FastMixer 的累计 writeErrors、underruns、overruns 分别为 0、0、1，第二次未增加。早期命令行探针缺少消息循环导致 MediaMuxer.release 异常，已在探针初始化。另一次 MediaPlayer 实验受临时目录访问限制和应用上下文缺失影响，测试进程退出。最终使用 MediaExtractor 与 MediaCodec 回读，未修改 SELinux。尚未验证相机实拍、实际麦克风、播放器界面、外接设备和长时间同步。

## HAL3 与 Camera2

X720 DVT1 实测，原厂 camera.msm8996.so 已含 HAL3。构建机在项目根目录执行 `PYTHONPATH=. python3 -B repair/camera/image.py`，校验基线 dex60.img 后，仅在 ramdisk 的 default.prop 追加 persist.camera.HAL3.enabled=1。实机此前该属性为空，未写 /data 属性，也未替换相机库。已有持久属性的设备须单独验证。回退镜像为 dex60.img。

本机先临时启动 hal3-test.img，再将同一镜像写入 boot 并重启。文件 36597760 字节，SHA-256 为 57aebc6cd3005eec79c26a588cfc3b1f0b31900143f2a96510abacedc8657aec。Fastboot 报告跳过 AVB 尾部复制，写入返回 OKAY。重启后以运行状态确认，随后在红外迁移时读回 boot 前 36597760 字节，SHA-256 与该镜像一致。

前后摄均返回 HAL 3.3 和 FULL，原生相机安全入口分别报告 ID 0 和 1 预览运行。后摄 MediaRecorder 输出列表含 3840×2160，未列出 4096×2160，现有 DCI 档位需另行验证。详见[相机核验](../qa/camera_checks.md)。

## 首次应用优化窗口与资源表兼容

ZL1Idle v3 加载时，锤子进度窗口布局的第 6 行通过 TypedArray 取背景。资源查询返回 cookie 2、索引 817，getPooledStringForCookie 却访问到只有 6 个字符串的覆盖包表，真实锤子背景路径出现在下一张表。v4 在自有覆盖包内按原索引保留锤子资源的 1931 个字符串，再追加原有 6 个字符串，调整覆盖包的 8 个字符串引用。没有修改 Android 或锤子的原始资源 APK，也未关闭优化窗口。此方案仅针对本版固件。保留原厂字符串的生成物仅留在构建机。

- 先按前文生成 v3，保留 repair/radio 下的 manifest、资源和已验证的 APK。构建机 /srv/zl1 执行 `bash repair/dialog/build.sh`。必须保留压缩的 AndroidManifest.xml 和未压缩且对齐的 resources.arsc。旧版 idmap 扫描器会忽略未压缩的 manifest。核对新旧签名及输出摘要。
- 恢复环境下将 Zl1Idle-v4.apk 放入 /tmp，在可写 /system 上执行 `sh install.sh apply "$DIGEST"`，其中 install.sh 为 repair/dialog/install.sh。保留同机 v3 备份。回退先执行 `sh install.sh restore "$DIGEST"`，再考虑 v3 以前的回退操作。不要并排安装两份覆盖包。
- 将 qa/BootDialog.java 放入构建机 repair/dialog 后执行 bash qa/build_dialog.sh。正常系统中用 app_process 运行 BootDialog，检查 POOL PASS、Doze、三个定位包名、亮度数组及大爆炸阈值。可选 --dialog 仅作复现，shell 的设置服务上下文受限，不能替代真实开机验收。
- 本机 TWRP 下使用 repair/dialog/recompile_test.sh stage 临时移开两个已核验的红外 ODEX，测试前确认 /data 已挂载且无对应缓存。重启后确认实际生成两份缓存，系统进程 PID 1443 贯穿编译和启动完成，屏幕启用约 33.2 秒，没有复现旧崩溃。回到恢复环境执行 restore 复原两个 ODEX，再移除仅由本次测试生成的两份应用缓存并重启。未清空用户分区，未验证全量首次刷入。
