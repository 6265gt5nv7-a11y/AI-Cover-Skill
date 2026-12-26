# 验证报告 v2.0（VERIFICATION）

本文件记录 AI-Cover-Skill v2.0 交付时的实测状态。测试原则：能用真实推理验证的
绝不用 dry-run 代替；无法在本机完成的测试明确标注「未验证」并说明原因。

## 测试环境

- 开发机：Windows 11（x64），CPU Intel（笔记本），GPU NVIDIA RTX 5070 Ti Laptop 12 GB（CUDA 12.8 轮子 torch 2.11.0+cu128）
- 干净环境：Python 3.11 venv（uv 创建，仅装 requirements-core.txt）；Python 3.11 venv（install.py 自动创建，Lite CPU 全量安装）
- 网络：中国大陆普通网络（实测 huggingface.co 不可达，hf-mirror.com / ModelScope / 阿里云 PyPI 可达）

## P0 工程问题修复验证

| # | 项 | 方式 | 结果 |
|---|---|---|---|
| 1 | torch/torchaudio 独立 pip 参数 | 代码审查 + Lite 安装实跑 | ✅ |
| 2 | fetch HEAD 失败回退 | 测试 1（首 URL 不可解析→第二源成功+sha 校验） | ✅ |
| 3 | prefer-mirror 顺序调整 | 代码审查（mirror 在前、原始在后，去重） | ✅ |
| 4 | 无 Range 回退 | 本地无 Range http.server 实测整文件下载 | ✅ |
| 5 | 已有模型 SHA 门禁+损坏清理 | 测试 3（错误 sha → 文件与 .chunks 均被清理）；install.py 代码审查 | ✅ |
| 6 | 依赖锁定文件 | locks/ 由实测环境自动提取（core 来自全新 venv，其余来自运行环境） | ✅ |
| 7 | BrickwallLimiter 兼容 | 兼容 shim 代码 + CPU 混音测试在 pedalboard 0.9.26 实跑 | ✅ |
| 8 | 缺依赖清单补充 | requirements-lite.txt / requirements-optional.txt 新增 | ✅ |
| 9 | doctor 范围/退出码 | --scope core/sep/rvc/lite/all 实跑（lite+--hash 全绿 rc=0；空环境 rc=2） | ✅ |
| 10 | 独立 venv | install.py 自动创建 .venv 并在其中安装（Lite 实跑验证） | ✅ |
| 11 | TLS 默认开启 | 代码审查（无 --trusted-host 默认；--insecure 显式开启） | ✅ |
| 12 | ZIP 正斜杠 | Python zipfile 打包 + 解压校验 | ✅ |

## P1 中国大陆环境验证

| # | 项 | 方式 | 结果 |
|---|---|---|---|
| 1 | 国内源优先 | install.py check-network 实测：阿里 PyPI 0.13s、清华 0.23s、阿里 cu128 0.23s、hf-mirror 0.65s、ModelScope 0.77s 全 OK；huggingface.co 不可达 | ✅ |
| 2 | 模型来源/版本/SHA/手动导入 | manifest.json 全部字段 + install.py guide 输出 | ✅ |
| 3 | 连通性检测 | install.py check-network 实测（见上） | ✅ |
| 4 | 离线 wheels（含 torch） | `install.py wheels --torch cu128 --platform win_amd64 --python-version 311` 真实下载打包成功；offline-install 命令链代码审查 | ✅（离线安装本机未复跑：见未验证项） |
| 5 | 三模式推荐 | doctor 按 GPU 推荐 standard；无 GPU 建议 lite | ✅ |
| 6 | Lite 轻量分离 | demucs CPU 实测 30 s 素材 13.9 s（权重已缓存）；首次权重下载来自境外站点，国内可用性见未验证项 | ✅ |
| 7 | 按需下载 | install.py models 默认只下当前模式必要模型，音色需显式 --voice | ✅ |
| 8 | 模式耗时/体积表 | docs/MODES.md（含本机实测数字） | ✅ |

## P2 Agent 音色能力验证

| # | 项 | 方式 | 结果 |
|---|---|---|---|
| 1 | 音色目录不限于两个 | voices_catalog.json + 本地导入任意 RVC 模型 | ✅ |
| 2 | 自然语言需求解析 | 结构化 JSON/key:value 需求（自然语言→结构化由宿主 Agent 完成，SKILL.md 规则） | ✅ |
| 3 | 搜索/导入/管理 | voices.py list/import(含 --verify torch 结构检查)/info/remove 实跑 | ✅ |
| 4 | 本地优先 | recommend.py 本地导入音色排在前，实跑验证 | ✅ |
| 5 | 不自动下载执行未知模型 | 代码审查：import 仅接受本地文件；下载仅限 manifest 白名单 | ✅ |
| 6 | 手动导入+标签 | voices.py import 中文名/标签/音域/许可实测 | ✅ |
| 7 | 音域分布推荐 | 实跑：p10/p50/p90 + 覆盖度计算（实测给出 −6 半音建议、覆盖 76%） | ✅ |
| 8 | 15-30s 试听对比 | trial.py 双音色×pitch 真实 GPU 推理（真实歌曲 20 s） | ✅ |
| 9 | 反馈调整 | trial 参数可调（pitch/protect/index-rate），流程由 SKILL.md 规定 | ✅（流程级） |
| 10 | 有限重试 | pipeline/trial --retries（默认 2）+ fetch 内置重试 | ✅ |
| 11 | JSON 输出 | doctor/install/recommend/trial/pipeline/voices 均支持 --json | ✅ |

## P4 交付前重测矩阵

| 测试 | 方式 | 结果 |
|---|---|---|
| ZIP 解压与完整性 | v2 zip 解压到全新目录，文件数校验 | ✅ |
| 独立执行（脱离开发会话） | 解压副本：dry-run、doctor、CPU 混音、fetch 测试用系统 Python 3.14 | ✅ |
| Python 依赖首次安装 | 包副本中 install.py deps --mode lite --torch cpu 全量真实安装 + doctor 复查 | ✅ |
| 国内模型源下载与回退 | fetch 测试 1（真实 hf-mirror 下载 + SHA）；--prefer-mirror 顺序审查 | ✅ |
| CPU 混音 | 全新 venv（仅 core 依赖）合成三轨 → mix → verify | ✅ |
| 音色导入与推荐 | voices.py / recommend.py 实测 | ✅ |
| 短片段翻唱（Lite，CPU 真实推理） | 合成 30 s 歌：demucs CPU 分离 + RVC CPU 换声 + 混音（禁用 CUDA） | ✅ |
| 完整歌曲翻唱（Standard，GPU 真实推理） | 真实 263 s 歌曲 pipeline.py 全流程 + 五门验收 | ✅ |
| 缺 GPU | CUDA_VISIBLE_DEVICES= 下 lite 真实推理（CPU 路径） | ✅ |
| 缺模型 | 空 models/assets 环境 doctor → rc=2 且提示明确 | ✅ |
| 断网 | fetch 首源不可达→回退/失败提示（测试 1）；plain 模式失败重试后报错并给出 guide | ✅ |
| 损坏模型 | 篡改 config.json 后 doctor --hash 检出；install.py 自动删除重下路径 | ✅ |
| 多音色 trial | 真实 GPU 双音色 20 s | ✅ |

## 未验证项（如实标注）

1. **Linux / macOS 全链路**：未实测（开发机为 Windows）。脚本按跨平台编写（路径/venv 均已区分系统）。
2. **全新机器从零安装到出成品**：本机模型为本地已有文件；学生机器上的完整"首次下载所有模型"流程未在本机重复执行（已尽量以真实网络下载小文件验证源可用性）。
3. **demucs 权重的国内首次下载**：dl.fbaipublicfiles.com 为境外站点，本机此前已缓存；学生机首次下载的可用性未验证。已提供手动导入方案（separate_lite.py 头部说明）。
4. **离线 wheels 的异地安装**：本机生成了 wheel 快照，但未在断网机器上重装（无第二台机器）。
5. **非 NVIDIA GPU**（AMD/Intel）与 macOS MPS 加速未验证。
6. **install.py models 对 1.7 GB 模型的全量下载**：未重复下载（SHA 已在 v1 会话实测匹配）；下载器行为已用小文件真实验证。
