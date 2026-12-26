# 验证报告（VERIFICATION）

本文件记录 AI-Cover-Skill v1.0 交付时的实测状态。

## 已验证功能（实测通过）

| # | 项目 | 环境 | 结果 |
|---|---|---|---|
| 1 | `doctor.py` 环境自检（OS/架构/Python/GPU/三组依赖/模型清单/SHA 门禁） | 系统 Python 3.14（无任何依赖） | ✅ 输出正确，exit code 语义正确（缺模型=2，缺可选=1，全绿=0） |
| 2 | `pipeline.py --dry-run` 编排（8 步命令链 + report.json） | 系统 Python 3.14 | ✅ 全流程命令生成正确 |
| 3 | 纯 CPU 混音链：`mix_master.py` → `verify_mix.py` | **全新 venv（Python 3.11 + requirements-core.txt）**，无 GPU、无模型 | ✅ −14 LUFS / 真峰值 / 立体声宽度通过；crest 为报告项（合成夹具动态有限） |
| 4 | 两级分离（kim 人声/伴奏 + karaoke 主唱/和声，捆绑 MSST 代码） | RTX 5070 Ti Laptop / Python 3.11 / torch 2.11+cu128 | ✅ 30 s 与整曲均通过 |
| 5 | RVC 换声（捆绑 Applio 代码子集 + 运行时资产链接），大肥鱼与若叶睦两套音色 | 同上 | ✅ 输出 40 kHz 单声道；模型/索引/输入 SHA-256 全量记录 |
| 6 | 非八度移调（+7：伴奏+和声同步升 5 度，`shift.py`） | 同上 | ✅ 音高校验：主唱 233 Hz × 1.498 = 349 Hz |
| 7 | 一键端到端 `pipeline.py`（30 s 真实歌曲切片，含 karaoke、移调、混音、验收） | 同上 | ✅ 5 项验收全 PASS（−14.04 LUFS / −1.00 dBTP / crest 16.90 / 立体声 0.696） |
| 8 | `recommend.py` 音色推荐（偏好过滤 + 音域分析 + pitch 建议） | 同上 | ✅ 目录过滤与建议数值正确 |
| 9 | `install.py models` 的清单驱动下载与校验（fetch.py：分块/断点/多源回退/SHA-256） | 开发机网络 | ✅（本机此前以同方案下载全部权重并校验通过；本次未重复下载） |
| 10 | 包内无绝对路径/个人路径扫描 | 全文 grep | ✅ 仅命中第三方上游仓库名 |

## 硬件要求

| 路线 | 最低 | 实测 |
|---|---|---|
| 只混音/验收/移调（core） | 任意 x86_64 CPU，4 GB 内存 | Windows 11 ✅ |
| 分离 + 换声（完整） | NVIDIA GPU ≥ 6 GB 显存（推荐 8 GB+）；CPU 可跑但慢 | RTX 5070 Ti Laptop 12 GB ✅ |
| 磁盘 | 模型 1.6 GB + 每个音色 ~100 MB + 工程缓存 | ✅ |

## 网络要求（仅首次安装）

- PyPI 可达（可配 `--pip-mirror` 镜像：阿里/清华）；
- 模型源四选一：huggingface.co、hf-mirror.com（国内镜像）、ModelScope、手动导入；
- 完全离线机器：用 `install.py wheels` 在联网机打依赖 wheel 包 + 按 `models/README.md` 手动搬运模型。

## 尚未解决的兼容性问题（如实列出）

1. **全新机器从零安装未验证**：模型权重因许可与体积不随包分发，首次安装依赖网络与用户操作；本机测试使用的是本地已有权重。
2. **Linux / macOS 未实测**：所有脚本按跨平台编写，但实测环境仅 Windows 11（PowerShell 与原生 Python）。
3. **非 NVIDIA GPU 未实测**（AMD ROCm / Intel XPU 理论上 torch 支持，未验证）。
4. **RVC 低音区破音**：音色模型（尤其可爱系女声）在低音区输出不稳定，属模型能力边界；缓解手段为提高 pitch 或轻降噪（0.3–0.5），无法根除。
5. **"照谱重唱"不在范围内**：RVC 保留原唱的气息与节奏，只换音色；基于歌词的歌声合成（SVS）需另行引入引擎。
6. **新版 transformers（5.x）与 Applio 兼容性未全验证**：本机 5.13 可用；如遇 `LlamaConfig` 位置参数报错，降级到 4.42.x（见 SKILL.md 异常处理）。
