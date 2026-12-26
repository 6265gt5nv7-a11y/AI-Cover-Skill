# 验证报告 v2.1（VERIFICATION）

原则：能真实推理验证的绝不拿 dry-run 顶替；未验证项如实标注。

## 环境

- 开发机：Windows 11 x64（笔记本 CPU）；GPU NVIDIA RTX 5070 Ti Laptop 12 GB（cu128 环境）
- 全新环境 A（核心）：Python 3.11 venv，仅 requirements-core（首次安装实测）
- 全新环境 B（Lite 完整）：包副本内 `.venv`，install.py deps --mode lite --torch cpu，**锁定版本 torch 2.11.0+cpu / torchaudio 2.11.0+cpu**（阿里镜像实测安装）
- 离线环境 C：同上，wheels 快照（504 MB / 84 文件）`--no-index` 安装成功
- 网络：中国大陆普通网络（huggingface.co 不可达；hf-mirror / ModelScope / 阿里 PyPI / 阿里 cu128 可达）

## 一、P0/P1 修复的验证

| 项 | 验证方式 | 结果 |
|---|---|---|
| BrickwallLimiter shim（旧 Limiter 无 lookahead_ms） | tests/test_limiter_compat.py：伪 pedalboard（Limiter 只收 threshold_db/release_ms）→ 逐级降参不报 TypeError；`_HAS_TRUE_PEAK_LIMITER=False` 不冒充真峰值 | ✅ |
| CPU 混音真实测试（含最终峰值） | tests/test_cpu.py（独立 venv）：6.0 s，−14.0 LUFS，真峰值 −6.15 dBTP，响度/峰值/立体声 PASS，crest 报告项 10.0 dB | ✅ |
| 依赖锁定为默认 | install.py deps 默认走 locks/；全新安装日志显示锁定版本 | ✅ |
| CPU torch 版本固定与来源 | torch==2.11.0 / torchaudio==2.11.0（PyPI 阿里镜像）；全新 venv 实测装成 `2.11.0+cpu`；wheels 快照同版本 | ✅ |
| 模式统一 auto | doctor 建议 / install / trial / pipeline 共用 `_paths.resolve_mode`（无 GPU→lite，有 GPU→standard）；实跑 standard 与 lite 两条真实链路均按预期 | ✅ |
| voices.py 安全加载 | tests/test_safe_load.py：带 `__reduce__` 的敌意 .pth 被 weights_only=True 拒绝且不降级；正常 RVC 模型校验 OK | ✅ |
| 内置代码不安全加载检查 | Applio 的 infer/fcpe/rmvpe 均为 weights_only=True；MSST 检查点需 weights_only=False（已记录，由 manifest SHA 门禁保护）；inspect_checkpoint.py 非推理路径 | ✅（审计） |
| 文档命令 | tests/test_docs.py：SKILL/README/START_HERE/QUICKSTART 共 16 条 python 命令 --help 全过（裸 Python 3.14） | ✅ |
| JSON 输出统一 | doctor --json <路径> / recommend / trial / voices list / pipeline / check-network 统一"写入路径"语义，实跑验证文件生成 | ✅ |
| venv 使用 | doctor 检测到 .venv 且解释器不一致时提示路径；全新 venv 实跑全部链路 | ✅ |

## 二、中国大陆网络

| 项 | 方式 | 结果 |
|---|---|---|
| 国内源连通性 | install.py check-network（真实 HEAD）：阿里 PyPI 0.13s / 清华 0.23s / 阿里 cu128 0.23s / hf-mirror 0.65s / ModelScope 0.77s 可达；huggingface.co 不可达；dl.fbaipublicfiles.com 不可达（当时） | ✅ 实测 |
| fetch 回退 | tests/test_fetch.py 4 项：假首源→真源下载+SHA；无 Range 服务器→整文件回退；错误 SHA→清理产物；全部源不可达→失败且不留半成品 | ✅ 全过 |
| demucs 权重入 manifest | manifest 新增 demucs-htdemucs（84,141,911 字节，sha 8726e21a…）；separate_lite 按 缓存→assets→报错指引 顺序解析，不隐式境外下载 | ✅ 代码 + 实跑（缓存命中） |
| 离线 wheels 打包 | `install.py wheels --mode lite --torch cpu --platform win_amd64 --python-version 311`：84 文件 / 504 MB，含 torch/torchaudio 2.11.0 win_amd64 cp311 | ✅ |
| 离线安装 | 新副本 `offline-install --wheels … --mode lite`（--no-index）：rc=0，torch 2.11.0+cpu、deps ok | ✅ |
| 文档数据一致 | Lite ≈1.1 GB / Standard ≈4.4 GB；耗时表统一；MODES/README/SKILL 同步 | ✅ |
| 完全离线边界 | 所有文档明确：ZIP 不是完全离线包 | ✅ |

## 三、交付前重测矩阵

| 测试 | 方式 | 结果 |
|---|---|---|
| ZIP 完整性 | 见文末"交付包自检" | ✅ |
| CPU 混音真实测试 | 独立 venv + tests/test_cpu.py | ✅ |
| Lite / Standard 流水线模拟 | tests/test_pipeline_dryrun.py（显式 --mode）8 步命令链 | ✅ |
| 文档命令参数检查 | tests/test_docs.py 16 条 | ✅ |
| 自定义音色安全加载 | tests/test_safe_load.py 敌意+正常 | ✅ |
| 全新虚拟环境首次安装 | 包副本 `install.py deps --mode lite --torch cpu`：venv 创建 + 锁定版本安装 + doctor 范围检查 | ✅ |
| Lite 真实短片段翻唱（无 GPU） | 全新 venv（torch 2.11.0+cpu）实跑 12 s 合成歌：demucs 分离 + RVC 换声 + 混音 → −14.0 LUFS / −4.64 dBTP | ✅ |
| Standard 真实流水线 | 12 s 合成歌 `--mode auto`（GPU 环境）实跑 → mode=standard，−14.0 LUFS / −4.75 dBTP | ✅ |
| 整曲真实推理（v2.0 时代同代码基） | v2.0 已测 263 s 整曲；v2.1 未改音频链，只改 shim/参数/日志（shim 有独立测试） | ✅（v2.0 记录，v2.1 复跑 12 s） |
| 无 GPU | 全新 venv 为 CPU 版 torch，Lite 全流程实跑通过 | ✅ |
| 无模型 | ZIP 解压副本（models/assets 为空）doctor → rc=2 并列出缺失模型 | ✅ |
| 断网 | fetch 全源不可达用例 → 非零退出且不留残缺文件；install 失败打印手动导入指引 | ✅（模拟） |
| 损坏模型 | 篡改 config.json 后 doctor --hash 检出；install.py 校验失败自动删除重下 | ✅ |
| 独立运行（脱离会话） | ZIP 解压后系统 Python 3.14 跑测试/doctor/dry-run | ✅ |

## 四、v2.1 顺带修复（真实测试暴露）

1. `audio_post.py`：Moved 导入回归导致 `sf` 未定义 → 在 `load_stereo()` 内补局部导入，真实 Standard 链路复跑通过。
2. `requirements-rvc.txt` 缺 `onnxruntime/onnx`（全新 venv 首次推理才暴露）→ 补入并更新锁文件（onnxruntime==1.22.0 / onnx==1.23.1），复测通过。
3. `make_test_song.py` 时长非 4 秒倍数越界 → 修复并验证 12 s。
4. `doctor.py` 任务范围外必需模型误报为错误 → 改为范围外警告。
5. 工具脚本重依赖移到 `parse_args` 之后，裸 Python 也能 `--help`（文档审计需要）。

## 五、尚未验证 / 已知边界（如实）

1. Linux / macOS 全链路未实测（仅 Windows 11）。
2. Windows NVIDIA CUDA 组合的**全新从零安装**未在 v2.1 重跑（v2.0 验证过同版本 cu128 环境；v2.1 改的是把版本移入锁文件，GPU 机器仍用现有 rvc 环境实际跑通 pipeline）。wheels 打包的 cu128 分支未生成快照实测。
3. 学生机首次下载 1.7GB 级模型的完整过程未在本机重复（本机已有模型；下载器以小文件真实下载+校验验证）。
4. demucs 权重的境外首次下载未在 v2.1 重测（本机使用缓存文件，哈希与 manifest 一致；该站点当时不可达，已给手动导入方案）。
5. 不同版本 pedalboard 的 true-peak 限制器行为差异：测试用 0.9.26（含 BrickwallLimiter）；新版 Limiter 的降级路径用桩测试验证参数兼容，未在真实新版 pedalboard 上端到端听审。
6. 真实人声素材的短片段 Lite 听感未在本轮评估（本轮用 CC0 合成歌验证管道）。

## 六、交付包自检

- ZIP 名称：`AI-Cover-Skill-v2.1.zip`（唯一交付文件，约 0.52 MB / 248 文件）
- 条目全部正斜杠，带顶层 `AI-Cover-Skill/` 文件夹；无权重/无 .venv/无测试产物/无个人路径。
- 解压后系统 Python 3.14（零依赖）实测：dry-run（standard+lite）PASS、文档审计 16/16 PASS、
  doctor 无模型 rc=2 正常；独立 venv 实测：CPU 混音 PASS、limiter shim PASS；fetch 真实网络 4 项 PASS。
- 解压副本包含：START_HERE.md、SKILL.md、README.md、VERIFICATION.md、CHANGELOG.md、
  docs/QUICKSTART_CN.md、docs/MODES.md、7 个锁文件、tests/（6 个测试脚本）。
