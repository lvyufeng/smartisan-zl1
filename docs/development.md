# 开发与构建边界

[返回首页](../README.md) · [贡献指南](../CONTRIBUTING.md)

## 仅检查源码

从仓库根目录运行 `python3 -B scripts/check.py`。检查只针对 Git 已跟踪文件。新增文件后先检查暂存区。单独复测唤醒计数差分可用 `python3 -B -m unittest discover -s qa -p 'test_*.py'`。

## 移植工程

使用独立的 Linux 构建目录。以下为各阶段所需的输入，不能直接串成一键刷机命令。脚本会创建或覆盖中间文件，例如 System 组装会重建 `work/trial`。先保留原始输入和回退镜像。

| 阶段 | 入口与前置条件 |
| --- | --- |
| 分析 | [stage.py](../port/stage.py) 与 [donor.py](../port/donor.py) 使用指定版本的 X720 和 M1 固件，检查脚本中的摘要后再处理 |
| 组装 | [boot.py](../port/boot.py) 和 [system.py](../port/system.py) 依赖本地固件、覆盖包、已提取的系统树及对应阶段的中间产物 |
| 原生组件 | [原生源码](../port/native/) 与 [指纹构建](../port/build_fp6.sh) 依赖匹配的 Android 头文件、库和交叉编译器 |
| 应用与资源 | [本机初始化](../offline/build.sh) 和 [触控适配](../boom/build.sh) 需 Android 构建工具和自行管理的签名材料 |
| 硬件补丁 | [repair](../repair/) 下的补丁通常检查特定基线，不同版本的镜像和预编译文件不可互换 |
| 整包 | 按[整包文档](../release/README.md)在私有主机组装。公开仓库不包含完整输入 |

早期脚本默认以项目根目录为工作目录。原根目录脚本移至 `port/`，例如原先的 `python3 stage.py` 现在写作 `python3 -B port/stage.py`。运行修复脚本时保留 `PYTHONPATH=.`，共享解析函数位于 `port.stage`。部分历史脚本依赖固定的外部工具链路径，运行前检查路径、输入摘要和写入目标。面板调研脚本另需 Python 的 requests 包和网络访问，使用根目录下的 panels.tsv 作为分支调查输入。

## 实机测试

仅在明确匹配的测试设备上操作。用 `adb -s "$ANDROID_SERIAL"` 明确指定已获授权的目标。先核对硬件版本、面板、分区布局和电量，独立保存回退镜像。调试镜像可能含构建机 ADB 公钥，禁止分发。公开报告只保留已脱敏的版本、操作、指标和结果。
