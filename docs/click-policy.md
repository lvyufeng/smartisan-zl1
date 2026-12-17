# 点击音效验证简报（RC2）

## RC2 测试版真机验收

- 保数据实刷双架构（ARM/ARM64）。
- 218 份 ODEX、261 份 DEX 校验与 System 和 Boot 回读完成，12 项回归通过。
- 用户确认菜单、导航键、拨号盘有声。保留原拨号应用，拨号音恢复的具体原因尚未确定。
- DPM 服务已运行，但 `dpmapi.jar` 缓存创建失败。此次实刷未包含插线放电时的 15 秒复采优化。

## 离线验证（历史）

### 范围与结论

离线轮只有临时测试进程加载了候选框架，日常系统仍运行 RC2。RC2 设备上，锤子 `AudioManager.querySoundEffectsEnabled(int)` 固定返回 `false`。菜单点击与模拟返回主页时，写入计数 `641` 保持不变。

### 离线处理与构建结果

- `repair/audio/framework_click.py` 输入单个 `AudioManager.smali`，输出新文件。读取当前请求的用户音效开关，开关缺失或读取异常时按关闭处理。
- `repair/audio/navigation.py` 输入 `PhoneWindowManager.smali` 和新输出目录，使用同目录的 `Zl1KeyClick.smali`。只对原虚拟键 `3`、`4`、`82`、`187` 的首次按下异步请求音效。
- RC2 共 22 个 JAR、23 个 DEX、17,169 个类。PVE 隔离编译及手机临时目录 ARM/ARM64 编译通过，ArtSmoke 在两架构反射检查成功。

### 反射与开关检查

直接用 `dalvikvm` 调用 Android 接口时，两个独立测试进程崩溃，另两次缺少原生方法，改用 `app_process` 加内存 MockContentResolver。`ClickSettingCheck` 原版开启时读取 0 次并返回 `false`，新版对 0/1/null 各读取一次，分别返回 `false`/`true`/`false`。

### 验证边界

离线轮未播放声音，未重启设备，未替换系统，临时文件已清理。禁止用单类产物替换 `boot.oat` 或 `services.odex`。离线轮结束时不能认定真机点击音效已恢复，也不能排除框架层其他因素。

### 拨号音对照

拨号原厂音使用 `STREAM_SYSTEM`、`56%`、`150ms`。`qa/LocalTone.java` 的 compare 模式将第二声改为 DTMF，但该对照不足以认定根因。

早先实机对照中只有第一声可闻。当时真实拨号盘连续操作三次均未听到提示音。同期混音器有写入，计数无法证明对应的短音均已送达。保留原厂音频流，未修改拨号应用。该测试仅本地发声，不输入或发送号码。

### 完整 DEX 检查

RC2 产物中，两份 framework DEX 分别包含 6,093 和 2,874 个类，类名清单与 ARM 和 ARM64 的基线分别一致。services 候选含 2,611 个类。相对原始反编译目录，修改 PhoneWindowManager、新增 Zl1KeyClick，并通过 `repair/audio/preserve_chooser.py` 保留已有 USB 通知入口。继续使用独立的 zl1-lux.jar，必须保持它在系统服务类路径的第一位。

旧版 218 份 odex 绑定旧 ART，207 份对应的 APK/JAR 未含 dex。离线轮结束时未完成预编译依赖迁移和真实听感。模拟返回和主页不具备实体键的全部标志。不得将混音器写入计数作为实际出声的证明。
