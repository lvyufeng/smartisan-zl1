# 显示、传感器与外设

[返回首页](../README.md) · 以下记录来自不同阶段的测试，命令以仓库根目录为起点。历史镜像名称仅用于追溯。

## 显示硬件校色实验

最新实验采用 MSM8996 的 PCC 硬件校色。此前的 SurfaceFlinger 颜色矩阵仍作为软件回退。适配仅针对本项目 64 位 Settings 和 X720 026S 内核，其他机型不能直接复用 ioctl 布局。

- `repair/display/build.sh` 在构建机编译滑块适配库和校色程序，同时运行参数边界与结构布局测试。依赖原项目外部 Android 头文件、库和工具链。
- `repair/display/image.py` 以经过哈希检查的 ir60stock.img 为基线生成 pcc60.img，添加独立的按需显示服务及文件标签。保留原有 SELinux 策略。运行时需要将 slider.so 部署到 /system/lib64/libcalibration_jni.so，将 zl1-pcc 部署到 /system/bin/zl1-pcc，后者使用 0755、root:shell 和 mm-pp-daemon_exec 标签。
- 硬件路径处理 29000–32768 范围的红蓝增益，绿色保持 32768。开机读取 persist.sys.zl1.rgb，调整期间读取 sys.zl1.rgb，停止约 560 毫秒后仅保存变化的值并退出。sys.zl1.pcc 表示硬件初始化结果。若初始化失败，滑块仍可调用原软件路径。
- 回退需配套恢复 ir60stock.img 与此前的 repair/ir/color.so，移除新增的 zl1-pcc。回退前应确认旧镜像和库均可用。

## 指南针重启复测

使用 repair/rediscover.py 的输出作为输入，运行 repair/mag_probe.py 生成 repair/probe.conf，对应 /system/etc/sensors/sensor_def_qcomdev.conf。文件 SHA-256 为 a28ec0b424740eaaae3ef0beb04cf0bf650d8ce0b36f9ceb41f398305c5523f2。配置有意让探测项 1900 的版本高于文件版本，仅在本机旧版高通服务上测试过。未直接改写 sns.reg。旧的延时试验没有解决问题。

从 Fastboot 启动和随后普通重启均识别 AK09911。两次启动后的首轮 4 秒采样分别有 80/81 和 79/80 个非零有限磁场向量。各自复采均为 80/80，其中 77 次读数变化，时间戳递增，标准旋转矢量均有 100 个事件。未验证相对真实北向的误差。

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
