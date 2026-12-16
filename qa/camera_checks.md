# ZL1 相机能力核验

`pm list features` 列出系统声明，`ICameraService.supportsCameraApi` 查询各 ID 的原生接口，`CameraCharacteristics` 列出框架实际返回的元数据。HAL1 也可由 Android 的 LEGACY 层提供基础 Camera2 调用。

在 sheng-flash 的 /srv/zl1 运行 `bash qa/build_caps.sh`。把 qa/caps.jar 传到目标机临时目录并核对哈希。用授权 ADB 连接指定设备，设置 CLASSPATH 指向该文件，分别执行 `app_process /system/bin FeatureProbe` 与 `app_process /system/bin CameraCaps`。测试结束后删除临时 JAR。探针不发出拍照或录像请求。核对两颗摄像头的设备版本和是否仍有活动客户端。

| 检查 | dex60.img | HAL3 |
|---|---|---|
| 前后摄设备版本 | 0x100 | 0x303 |
| API 1 / API 2 返回值 | 0 / -95 | 0 / 0 |
| 两颗相机硬件级别 | 2（LEGACY） | 1（FULL） |
| 后摄 RAW_SENSOR | 无 | 4656×3496 |
| 前摄 RAW_SENSOR | 无 | 3264×2448 |

原生锁屏相机的 SecureCameraActivity 使用 android.media.action.STILL_IMAGE_CAMERA_SECURE，前摄需要额外指定字符串 face=forward。本机只传 CAMERA_FACING=1 时实际打开后摄。以相机服务的活动 ID 及 Is Preview Running 为准。退出后再次确认没有活动客户端。预览状态与元数据不能验证成片、RAW 保存、对焦精度、录像音画同步或第三方应用兼容性。
