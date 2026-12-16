# ZL1 红外和色温

在 sheng-flash 的 /srv/zl1 工作。原始应用与签名文件、构建输出都保存在 VM。X720 026S 的 consumerir.default.so 是 Demo IR HAL，不能用 hasIrEmitter 返回值证明发光。实机内核识别 soc:ir-remote、MAXQ616、ttyHSL1。原厂服务为 EUI 的 /app/UEIQuicksetSDKLeTV/UEIQuicksetSDKLeTV.apk。通过原厂 ISetup 设置 /dev/ttyHSL1 和 230400，IControl 提交按键。红外供电为 /sys/remote/enable，需先上电再连接。未改系统通用 HAL。

- build.sh 构建离线 org.zl1.remote，使用单独本地签名，仅在手动按键时提交。使用 QuickSet 接口的参考实现见 [LineageOS](https://github.com/LineageOS/android_device_leeco_msm8996-common/tree/lineage-18.1/consumerir-transmitter)。LG 键码参考 [LG 电视红外码表](https://gist.github.com/ledoge/ab78723efdaa00e6815e30d1792790fd)。
- stock.sh 从 EUI 的 LetvRemoteControl_preinstall.odex 及 /framework/arm/boot.oat 还原 44 份 DEX。package.sh 保留原 APK 资源和原生库，使用本机应用签名重新打包。与官方签名不同，不能覆盖官方签名版本。
- PYTHONPATH=. python3 repair/ir/image.py 以 panel60.img 为基线，增加限定包名与证书的红外映射。保留原 sepolicy 和系统签名。启动镜像 ir60stock.img 的 SHA-256 为 2bf7a99babc877712253bb1358042be8901f9676645d9d0b5f6db4191a74a29f。对应 /system/etc/security/mac_permissions.xml 由 repair/ir/mac.xml 提供。回退时匹配 panel60.img 和 work/m1/system/etc/security/mac_permissions.xml。
- color.sh 生成 color.so，对应 64 位 Settings 使用的 /system/lib64/libcalibration_jni.so。原文件位于 work/m1/system/lib64。控制器把滑块红、蓝数值传到 SurfaceFlinger 的颜色矩阵，回到中性值取消变换。未增加 framebuffer 访问权限。留意和辅助功能的颜色变换冲突以及非中性设置的合成负载。

实机最终版本使用 com.letv.android.remotecontrol 3.3-170103 和 com.uei.quicksetsdk.letv 1.0.008。原应用没有识别 Smartisan 品牌下的 le_zl1，改动仅在应用内部。运行 stock.sh 后在 repair/ir 下运行一次 python3 zl1.py，重组 smali38 到 dex/classes38.dex，再运行 package.sh。最终 LetvZl1.apk 的 SHA-256 为 78d917d2de673c44e08a754beafd3a5310a08fb1e6f983c33f98b18c12497925，sdk.apk 为 6d63508ba33ff038ff641de9a26c88c7923f4c835d21bcbcedaf4ecc081b26d7。已与实机匹配。日志证实应用走 UEI 方案、供电、616 初始化、品牌列表查询。用户确认进入，未确认实际家电响应。简版 org.zl1.remote 已不在实机。色温测试 417 次调用返回成功，用户确认冷暖可见，未实现开机重放。启动后无崩溃或 ANR 事件，屏幕周期 16666666 ns。

## 系统预装与迁移

本机将现有同签名版本迁移到 /system/app/Zl1QuickSet 和 /system/app/Zl1Remote，保留用户数据、UID、原签名和包名映射。未改成 priv-app。QuickSet 读取自身 assets，遥控器需要 lib/arm 下七个库。普通恢复出厂预期保留 APK，已添加的遥控器、下载的码库和应用偏好仍属于用户数据。尚未执行实际清空测试。

- 存量迁移只适用于脚本中锁定的两个安装路径、版本和设备。TWRP 挂载 /data 和可写 /system 后，用 sh 执行 system.sh apply。它校验源文件及副本，并将两个原代码目录移至 /data/.zl1-ir-before。脚本不修改 /data/user。执行期间不要断电。出现中断须检查四个目录的现状后再恢复。卸载并检查文件系统后重启。
- 首次迁移后优化弹窗在 SmartisanProgressDialog.inflate 发生两次异常，installd 记录 SIGPIPE。Android 进入系统后运行 precompile.sh，记录两个摘要。恢复环境执行 install_oat.sh，按顺序传入 QuickSet ARM64 和遥控器 ARM 的本机 ODEX 摘要。仅移动这两个应用的旧编译缓存。后续两次启动未复现。后续 v4 资源覆盖包已通过这两个应用的重新优化测试，清空数据后的全量首次优化仍需回归。
- 迁移回退仅限保留原代码备份、尚无后续应用更新的同一设备。恢复环境执行 system.sh restore，会将预装目录移至 /system/.zl1-ir-stage 并恢复原安装目录。该暂存目录保留供核对。恢复出厂会清除 /data 中的回退备份。
- 构建机执行 python3 -B repair/ir/stage_system.py，在空的输出路径按清单组装两份 APK 和七个库。完整包还应带上同一系统版本的两份预编译文件、mac_permissions.xml 和匹配启动镜像。目录 0755，普通文件 0644，root:root、system_file。不要打包 /data 的备份目录。
- 用 qa/ir_system.sh 核对实际加载路径、SYSTEM 标志和库文件，再核对 qa/maintenance.sha256。原生 LaunchActivity 启动后应绑定 ISetup 与 IControl，并出现 616 初始化记录。恢复出厂后的首次离线启动及真实家电响应仍待验证。32 和 64 位通用 consumerir.default.so 均与 026S Demo IR HAL 匹配。第三方通用遥控需要另行适配，不能把 hasIrEmitter=true 当作验证通过。
