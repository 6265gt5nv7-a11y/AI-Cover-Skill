---
name: ai-cover-skill
description: >-
  本地 AI 翻唱与音色推荐（v3.3.1）：分离→换声(RVC)→移调→混音母带→五门验收的 CLI 流水线，
  支持 Lite/Standard/Pro 三种硬件模式、音色库管理、多音色试听对比、音域分布推荐。
  当用户要求"用某音色翻唱某首歌""AI 翻唱/人声换声""推荐音色""试听比较多个音色"或搭建
  本地翻唱环境时使用。目标环境默认中国大陆普通网络、可能没有独立显卡。纯本地运行，
  不需要任何云 API Key。宿主只需文件读写与终端执行权限。
---

# AI-Cover-Skill v3.3.1

本地 AI 翻唱与音色推荐技能。**代码随包分发；模型权重一律不随包**——由技能给出国内可达的
下载源、体积与 SHA-256，联网自动下载，离线机器按 `models/README.md` 手动导入。

> 本 ZIP 不是"完全离线包"：依赖安装与模型获取首次都需要网络（见 §3.3 的明确边界）。

## 1. 触发条件

- 只有歌名时，先查用户指定的本地曲库。遇到同名歌曲时列出歌手供确认，不要用其他版本替代。
- 用户没有音频时，建议使用自创自录或已获授权的本地素材。只想验证流程时，可使用 tools/make_test_song.py 生成合成测试信号。见[素材与试听指南](docs/AUDIO_SOURCES.md)。
- 公开演示默认使用界面截图、运行指标和匿名评价。保留测试来源与许可记录。不要将原曲、分轨、翻唱成品、歌词或音频外链加入公开仓库或分享包。不要从外部抓取受保护的音频。

- 翻唱：用户提供歌曲文件 + 指定音色（如"用大肥鱼的声音唱《XX》"）。
- 音色推荐：用户描述想要的声音（性别/风格/情绪/语言/音域）。
- 试听比较：用户想先听 15–30 秒再决定。
- 环境搭建：用户要求装好本地翻唱工具链。

**不适用**：云端 TTS、训练新音色、视频制作、公开发布、SVS 照谱重唱。

## 2. 能力与工具（--json 统一为「写入路径」参数）

| 脚本 | 作用 | JSON 输出 |
|---|---|---|
| `doctor.py --json <路径>` | 自检：OS/Python/GPU/依赖/模型（--hash 全量校验） | 写入文件 |
| `install.py` | 建 venv、装锁定依赖、按需下模型、离线 wheels、连通检测 | `check-network --json <路径>` |
| `recommend.py --json <路径>` | 音色推荐（结构化需求 + 音域分布建议） | 写入文件 |
| `voices.py list --json <路径>` | 本地音色库管理（import/info/remove） | 写入文件 |
| `trial.py --json <路径>` | 多音色 15–30 秒试听对比 | 写入文件 |
| `voice_presets.py` | 按关键词预览音色和参数 | 控制台 |
| `lyric_repair.py` | 提供两版干声和时间标记后按字比较 | alignment.json |
| `vocal_guard.py` | 检查人声，提供可信参考时才局部回退 | guard.json |
| `pipeline.py --json <路径>` | 一键整曲 | 写入文件 |
| `separate.py` / `separate_lite.py` | Standard 两级分离 / Lite demucs 分离 | — |
| `rvc_convert.py` | RVC v1/v2 换声（权重加载 weights_only=True） | 输出目录内 cover_result.json |
| `mix_master.py` / `verify_mix.py` / `shift.py` | 混音母带 / 五门验收 / 移调 | 各自产出 JSON |

## 3. 模式、下载量与耗时（三处文档一致的数据）

| 模式 | 适用 | 分离 | 依赖+模型+音色总下载（约） | 实测耗时（本机） |
|---|---|---|---|---|
| **Lite** | 无独显 / 片段 ≤90 s | demucs（CPU） | **≈1.1 GB**（torch CPU 0.2 + 其余依赖 0.15 + 模型 0.53 + demucs 0.08 + 音色 0.1） | demucs 30s 13.9s；RVC 30s 11.2s（合成素材） |
| **Standard** | NVIDIA GPU / 整曲 | kim + karaoke | **≈4.4 GB**（torch cu128 2.6 + 模型 1.7 + 音色 0.1） | 整曲 266s：分离 24s+60s、换声 14s（RTX 5070 Ti） |
| **Pro** | Standard + 咬字调优 | 同 Standard | 同 Standard | + denoise 约 1 分钟 |

- 明确选择专业模式时，试听和整曲都传 `--mode pro`，默认在换声前对主唱降噪（强度 0.4）。缺少 noisereduce 时请先补齐专业模式依赖。
- `--mode auto`（各脚本默认）：**推理阶段**看当前解释器 CUDA 是否可用（无 CUDA → lite，有 → standard）；**安装阶段**（deps/models/wheels）看物理 NVIDIA GPU 决定装 CPU 还是 cu128。doctor 会打印两种建议。
- 换声在 CPU 上能跑但慢（约实时 0.1–0.3 倍速），片段越短越好。

## 4. Agent 执行决策规则（重要）

1. **先只读自检**：第一步永远跑 `python scripts/doctor.py --json doctor_report.json`，不做任何写操作。
2. **重大操作前征求用户同意**：安装依赖、下载模型（>100 MB）、生成整曲、删除文件。
   小操作（doctor、dry-run、recommend、voices list）无需确认。
3. **先试听后整曲**：新音色/新参数先跑 `trial.py`（15–30 秒），满意后再 `pipeline.py`；
   禁止跳过试听直接整曲。
4. **失败重试有限次**：`--retries`（默认 2）是唯一重试机制；耗尽即停下报告，禁止自行无限循环。
5. **自然语言转结构化参数**：解析成 `recommend.py --requirements`（gender/style/mood/lang/f0 范围），
   支持 JSON 或 shell 友好的 `key:value` 语法；不要把模糊关键词直接塞进命令行。
6. **音色安全**：
   - 只用 `models/assets/voices/` 中已有或用户手动导入（`voices.py import`）的本地文件；
   - `voices.py import` **默认先安全校验（weights_only=True）再导入**：校验失败返回非零、音色库不留任何文件，且绝不降级为 weights_only=False；导入用复制（非硬链接）并复核哈希；
   - 绝不代用户从第三方链接自动下载音色并执行。
7. **音色搜索决策（本地推荐为空时）**：
   - 若宿主 Agent 具有联网搜索能力：按用户需求搜索可信来源（Hugging Face/hf-mirror/ModelScope 等
     明确标注的仓库），返回候选的**来源 URL、授权信息、模型类型（RVC v2/DDSP）、兼容性（采样率/索引）、
     下载方式**；用户确认后再 `voices.py import`（先下载到本地文件，绝不直接执行远程内容）。
   - 若宿主没有搜索能力：明确告知用户"无法联网搜索"，请用户提供 `.pth/.index` 文件再导入。
   - **禁止虚构**音色、搜索结果、授权或下载地址；找不到就如实说找不到。
8. **结果必须 JSON 化**：所有脚本的 `--json <路径>` 语义一致（写文件），把关键字段读进报告。

## 5. 标准工作流

用户希望主唱更近时选 `--mix-profile close`。清亮女声可先用 `--voices narrator --mix-profile bright` 试听。Narrator 为 vstalingrady 的 CC BY-NC-SA 4.0 模型，英文训练，须说明中文效果待试听。大肥鱼新版 ID 为 feiyu_v2。用 `--clarity 0.6` 试补弱辅音，保持同段、同调、近似响度对比。原录音缺字时请用户提供时间点和补唱音频，勿臆造歌词。

```
① python scripts/doctor.py --json doctor_report.json        # 只读自检 → 得到建议模式
② python scripts/install.py deps --mode auto                # 建 .venv 装锁定依赖（征求同意）
③ python scripts/install.py models --mode auto --voice feiyu --prefer-mirror   # 按需下模型（征求同意）
④ python scripts/recommend.py --requirements 'gender:female' --source 人声.wav --json rec.json
⑤ python scripts/trial.py --input 歌.wav --start 60 --duration 20 --voices feiyu --pitch 7 --out-dir trials/run1 --json trials/run1/trial.json
⑥ 用户试听 → 调整音色/pitch → 回到 ⑤
⑦ python scripts/pipeline.py --input 歌.wav --out-dir out/song1 --voice feiyu --pitch 7 --mode auto --json out/song1/report.json
⑧ 交付 out/song1/master.wav + report.json（五门验收 + SHA 溯源）
```

**venv 使用**：install 后一律用包内解释器执行（Windows）：
`.venv\Scripts\python.exe scripts\doctor.py --json ...`（Linux/macOS：`.venv/bin/python`）。
doctor 会在用错解释器时提示正确路径。

## 6. 异常处理

| 现象 | 处理 |
|---|---|
| doctor 报依赖组 missing | `install.py deps --mode auto`（锁定版本，pip 默认阿里镜像，可 `--pip-mirror https://pypi.tuna.tsinghua.edu.cn/simple/`） |
| 模型下载失败 | fetch.py 多源回退+断点续传；`--prefer-mirror` 镜像优先；失败后 `install.py guide` 给出手动导入 |
| 服务器不支持 Range | fetch.py 自动退回整文件流式下载 |
| 已有模型损坏 | install.py 先 SHA-256 校验，损坏自动删除重下 |
| torch CUDA 不可用 | 50 系等新卡须 cu128 锁文件（默认阿里 cu128 镜像）；无 GPU 用 `--mode lite` |
| demucs 权重缺失 | `install.py models --mode lite` 显式下载（已入 manifest，SHA 门禁；**首选 hf-mirror 国内镜像**，实测 38s 可达）；或手动放 `models/assets/demucs/955717e8-8726e21a.th`；**不做隐式下载** |
| 换声低音破音 | 提高 pitch（+7→+9/+12）或 `--mode pro`（默认 denoise 0.4） |
| 咬字糊 | ① 音源用原版录音；② denoise ≤0.4；③ 混音 `--no-deesser` + `--p lead.presence_db=3.5` |
| 非八度 pitch 成品打架 | pipeline 自动同步移伴奏；手工操作不要漏 shift.py |
| 阶段失败 | 内置 --retries=2，耗尽即退出报告 |
| voices.py import 安全校验失败 | 返回非零、不写入音色库；不自动执行；请用户确认模型来源后重试 |
| transformers 报 LlamaConfig 位置参数 | 核对 locks/requirements-lock-rvc.txt 中的版本和实际使用的解释器 |

## 7. 边界与授权（必须告知用户）

- 本 ZIP 不是完全离线包：依赖安装需 PyPI 镜像，模型获取需镜像/手动导入（见 models/README.md）。
- 本包不含模型权重、歌曲音频、API Key。
- 音色许可不一：大肥鱼"自用不可商用"；若叶睦为非官方社区模型；用户导入的音色自行确认授权。
- 词曲著作权属原作者；生成作品仅限个人学习自用。
- 不提供 DRM 解密、音源抓取、模型训练。

## 8. 验证状态

见 `VERIFICATION.md` 的 v3.0.0 记录（另附 v2.2 实测矩阵：ZIP 完整性、全新 venv 首装、下载回退、CPU 混音、
音色安全加载、Lite 真实短片段与 Standard 整曲真实推理、异常场景；未验证项逐条标注）。


非技术用户优先引导双击「启动翻唱.bat」，打开[声屿本地工作室](docs/STUDIO.md)。只监听 127.0.0.1。安装前告知下载量与本地位置，由用户在网页确认。保留命令行与智能体流程。不要发布 .studio 内的原曲、干声、作品、歌词及日志，也不要分发 .studio-python 本机配置。

用户提到 K 版、L 版、伴奏刺耳、转音不连贯、单字突出或尾音泄气时，先读 [乐句处理指南](docs/FINISH.md)。先做 K 试听。L 会保留部分原唱特征，仅在用户接受时使用。按新歌选择乐句，试听改整曲时给所有时间点加上试听起点。不要沿用其他歌曲的时间点或声称自动纠正发音。

[三种新增音色的试听参数与中文歌词辅助纠音](docs/LYRIC_REPAIR.md)
仅提供风格时，试听和完整翻唱均支持 --style 自然女声（Quill）、可爱憨厚（大肥鱼）、少年、磁性或清亮。具体参数见上方说明。

[人声自然度检查与局部回退](docs/VOCAL_GUARD.md) 默认只提示复听。有同调、同步且经过试听确认的干声时，可使用 --safe-lead 启用局部回退。
