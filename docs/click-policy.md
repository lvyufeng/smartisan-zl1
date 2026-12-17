# 点击音效离线验证简报（RC2）

## 范围与结论

手机尚未加载候选框架。RC2 设备上，锤子 `AudioManager.querySoundEffectsEnabled(int)` 固定返回 `false`。菜单点击与模拟返回主页时，写入计数 `641` 保持不变。

## 单类处理与组装结果

- `repair/audio/framework_click.py` 输入单个 `AudioManager.smali`，输出新文件。读取当前请求的用户音效开关，开关缺失或读取异常时按关闭处理。
- `repair/audio/navigation.py` 输入 `PhoneWindowManager.smali` 和新输出目录，使用同目录的 `Zl1KeyClick.smali`。只对原虚拟键 `3`、`4`、`82`、`187` 的首次按下异步请求音效。
- 两套架构的单类 DEX 组装结果相同，导航类已完成组装。两套产物均通过反汇编后再组装。

## 验证边界

完整 DEX 离线组装已通过。禁止用单类产物替换 `boot.oat` 或 `services.odex`。需先完成匹配 ART 的整套重建，再做临时验证。当前不能据此认定真机点击音效已恢复，也不能排除框架层其他因素。

## 拨号音对照

拨号原厂音使用 `STREAM_SYSTEM`、`56%`、`150ms`。`qa/LocalTone.java` 的 compare 模式将第二声改为 DTMF，但该对照不足以认定根因。

实机对照中只有第一声可闻。真实拨号盘连续操作三次均未听到提示音。同期混音器有写入，计数无法证明对应的短音均已送达。保留原厂音频流，未修改拨号应用。该测试仅本地发声，不输入或发送号码。

## 完整 DEX 检查

两份 framework DEX 分别包含 6,093 和 2,874 个类，类名清单与 ARM 和 ARM64 的基线分别一致。services 候选含 2,611 个类。相对原始反编译目录，修改 PhoneWindowManager、新增 Zl1KeyClick，并通过 `repair/audio/preserve_chooser.py` 保留已有 USB 通知入口。继续使用独立的 zl1-lux.jar，必须保持它在系统服务类路径的第一位。

未完成 ART 启动镜像重建、实际加载、音效开关正反测试和菜单、实体键听感复测。模拟返回和主页不具备实体键的全部标志。不得将混音器写入计数作为实际出声的证明。
