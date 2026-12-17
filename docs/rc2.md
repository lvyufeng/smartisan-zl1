# RC2 记录

## 变更与构建
- 手机保留数据，在临时恢复环境更新初始化组件 1.2 与乐视 026S 调整后点击音。回读及 ext4 检查通过。
- 音效构建使用 `python3 -B repair/audio/tick.py eui.ogg Effect_Tick.ogg`，原始文件来自 026S `/media/audio/ui/Effect_Tick.ogg`。`release/system.sh` 加 `--tick`，其余流程参考[整包指南](../release/README.md)，包名改为 RC2。

## 验证与跟踪
- SoundPool 参照充电音及两次点击听感通过。系统实际点击待测。
- 首次熄屏指纹键缺失时写 1。
- 时间回退仅在首启自动校时开启且早于 2020 年时写构建时间。无损升级不重跑。
- NFC `applyRouting -20` 为固定字符串，不可认定错误。ART 与 Izat 继续跟踪。

## 构建与复测

实机只更新上述两个文件，保留数据。重启后 12 项基础回归通过，初始化组件为 1.2 且保持停用，自动校时开启。设备联网后已在升级前恢复正常日期，首启时间回退和全新录入场景仍需单独验证。

私有整包经主机回读和 SHA-256 校验通过，尚未用整个 ZIP 执行安装。包内文件系统与原始基线比对 5,561 项，另核对 23 项维护文件。

```text
b57a501d958a34e85836bb2acbb3262ad1cdad1c21ae2b7cec44de75def9d613  ZL1-Smartisan-6.1.3-RC2.zip
e6aac54f9694153c5fc03b4dda3edb4b74bdcd22059e380610f4804614400d61  system.img
79f395fe5c160fa2da279a08f9656f72c39d84f63c15571fffd46d7c6180c391  Effect_Tick.ogg
7fcda7293c1e1964efb0fd775343154d1150bb095bb659d4b2cadaa6f78b2ca0  LocalSetup.apk
```

运行 [只读探针](../qa/rc2_health.sh) 时使用已授权的目标设备。日志计数只覆盖当前缓冲区。音频探针编译时需把 ClickProbe 的所有内部类一起交给 dx。无参数运行不播放，reference 和 candidate 会发声。

## 音效测试版实机验收（后续）

以上为前一阶段记录。以下为后续保留数据实刷双架构音效测试版的实机结果。

- 保留数据实刷 ARM/ARM64 双架构测试版，完成 218 份 ODEX、261 份 DEX 校验及 System 和 Boot 回读，12 项回归通过。
- 用户确认菜单、导航键与拨号盘有声。保留原拨号应用，拨号音恢复的具体原因尚未确定。
- DPM 的 `dpmapi.jar` 缓存创建失败，但服务运行。
- 插线未满电且电流非负时，延长至 15 秒复采的补丁仅通过离线验证。
