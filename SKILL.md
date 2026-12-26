---
name: ai-cover-skill
description: >-
  本地 AI 翻唱与音色推荐（v2）：分离→换声(RVC)→移调→混音母带→五门验收的 CLI 流水线，
  支持 Lite/Standard/Pro 三种硬件模式、音色库管理、多音色试听对比、音域分布推荐。
  当用户要求"用某音色翻唱某首歌""AI 翻唱/人声换声""推荐音色""试听比较多个音色"或搭建
  本地翻唱环境时使用。目标环境默认中国大陆普通网络、可能没有独立显卡。纯本地运行，
  不需要任何云 API Key。宿主只需文件读写与终端执行权限。
---

# AI-Cover-Skill v2

本地 AI 翻唱与音色推荐技能。**代码随包分发；模型权重一律不随包**——由技能给出国内可达的
下载源、体积与 SHA-256，联网自动下载，离线机器按 `models/README.md` 手动导入。

## 1. 触发条件

- 翻唱：用户提供歌曲文件 + 指定音色（如"用大肥鱼的声音唱《XX》"）。
- 音色推荐：用户描述想要的声音（性别/风格/情绪/语言/音域），或问"什么音色适合这首歌"。
- 试听比较：用户想先听 15–30 秒再决定。
- 环境搭建：用户要求装好本地翻唱工具链。

**不适用**：云端 TTS、训练新音色、视频制作、公开发布、SVS 照谱重唱。

## 2. 能力与工具

| 脚本 | 作用 | 依赖组 |
|---|---|---|
| `doctor.py` | 自检：OS/Python/GPU/依赖/模型（--hash 全量校验） | 无 |
| `install.py` | 建独立 venv、装依赖（三模式）、按需下模型、离线 wheels、连通检测、手动导入指南 | 无 |
| `recommend.py` | 音色推荐（结构化需求 + 音域分布 pitch 建议） | core |
| `voices.py` | 本地音色库：list/import/info/remove（只接受本地文件） | 无 |
| `trial.py` | 多音色 15–30 秒试听对比，输出 JSON 报告 | 全部 |
| `pipeline.py` | 一键整曲：分离→换声→移调→混音→验收（--json 报告） | 全部 |
| `separate.py` / `separate_lite.py` | Standard 两级分离 / Lite demucs 分离 | separation / lite |
| `rvc_convert.py` | RVC v1/v2 换声（任意 .pth/.index，SHA-256 溯源） | rvc |
| `mix_master.py` / `verify_mix.py` / `shift.py` | 混音母带 / 五门验收 / 移调 | core |

## 3. 三种模式（按硬件选择）

| 模式 | 适用 | 分离 | 下载量 | 实测耗时（参考） |
|---|---|---|---|---|
| **Lite** | 无独显、笔记本、片段 ≤90 s | demucs（CPU，自动下 ~80 MB 权重） | ~0.65 GB + 音色 | demucs CPU 30 s ≈ **62 s**（见 docs/MODES.md） |
| **Standard** | 有 NVIDIA GPU、整曲 | kim + karaoke | ~1.7 GB + 音色 | kim 24 s + karaoke 60 s + 换声 14 s（266 s 歌曲，RTX 5070 Ti） |
| **Pro** | Standard + 追求咬字/音质 | 同 Standard | 同 Standard | 额外 denoise 一次 ~1 分钟 |

选型规则：`doctor.py` 检测到 NVIDIA GPU → 建议 Standard；否则建议 Lite。
换声在 CPU 上可跑但慢（约实时 0.1–0.3 倍速），片段越短越好。

## 4. Agent 执行决策规则（重要）

1. **先只读自检**：第一步永远跑 `python scripts/doctor.py --json`，不做任何写操作。
2. **重大操作前必须征求用户同意**：安装依赖、下载大模型（>100 MB）、生成整曲、删除文件。
   小操作（doctor、dry-run、recommend、voices list）无需确认。
3. **先试听后整曲**：任何新音色/新参数组合，先跑 `trial.py`（15–30 秒），用户满意后再
   `pipeline.py` 整曲；禁止跳过试听直接渲染整曲。
4. **失败重试有限次**：pipeline/trial 的 `--retries`（默认 2）是唯一的重试机制；
   重试耗尽仍失败就停下报告，禁止自行无限循环。
5. **自然语言转结构化参数**：把用户的描述解析成 `recommend.py --requirements` 的 JSON
   （gender/style/mood/lang/f0 范围），再执行；不要在命令行里堆砌模糊关键词。
6. **音色安全**：只用 `models/assets/voices/` 里已有或用户手动导入（`voices.py import`）
   的本地文件；**绝不**代用户从第三方链接自动下载音色权重并执行；外部搜索仅当宿主
   确有联网搜索能力时进行，且只把链接呈现给用户确认。
7. **结果必须 JSON 化**：`doctor/install/recommend/trial/pipeline/voices` 均支持
   `--json`，把关键字段读进报告，不要只贴日志。

## 5. 标准工作流

```
① doctor.py --json                # 只读自检 → 决定模式
② install.py deps --mode <模式>    # 建 .venv 并装依赖（征求同意）
③ install.py models --mode <模式> --voice <id> --prefer-mirror   # 按需下模型（征求同意）
④ recommend.py --requirements '{...}' --source 人声.wav --json   # 音色与 pitch 建议
⑤ trial.py --input 歌.wav --start 60 --duration 20 --voices a,b --pitch 7 --json
⑥ 用户试听 → 调整音色/pitch/参数 → 回到 ⑤
⑦ pipeline.py --input 歌.wav --voice a --pitch 7 --mode <模式> --json report.json
⑧ 交付 master.wav + report.json（五门验收 + SHA 溯源）
```

`.venv` 说明：`install.py deps` 默认创建包内 `.venv`，不污染系统 Python；
后续命令加 `--python .venv/Scripts/python.exe`（Windows）或
`.venv/bin/python`（Linux/macOS），或直接用 `.venv` 里的解释器执行脚本。

## 6. 异常处理

| 现象 | 处理 |
|---|---|
| doctor 报依赖组 missing | `install.py deps --mode ...`；pip 慢则已默认走阿里镜像，可再换 `--pip-mirror https://pypi.tuna.tsinghua.edu.cn/simple/` |
| 模型下载失败 | fetch.py 自动多源回退+断点续传；`--prefer-mirror` 让 hf-mirror 优先；仍失败 → `install.py guide` 手动导入 |
| 服务器不支持 Range | fetch.py 自动退回整文件流式下载 |
| 已有模型校验不过 | install.py 会先 SHA-256 校验，损坏文件自动删除重下 |
| torch CUDA 不可用 | 50 系等新卡必须 cu128 轮子（install 默认阿里 cu128 镜像）；无 GPU 用 `--mode lite` |
| demucs 权重缺失 | 首次运行联网自动下（~80 MB）；离线机器手动放 `~/.cache/torch/hub/checkpoints/955717e8-8726e21a.th` |
| 换声低音破音 | 提高 pitch（+7→+9/+12），或 `pipeline --mode pro`（默认 denoise 0.4） |
| 咬字糊 | ① 音源用原版录音；② denoise ≤0.4；③ 混音 `--no-deesser` + `--p lead.presence_db=3.5` |
| 非八度 pitch 成品打架 | pipeline 会自动同步移伴奏；手工操作时不要漏 shift.py |
| 阶段失败 | 内置 --retries=2 自动重试，耗尽后退出并报告，不无限循环 |
| transformers 5.x 报 LlamaConfig 位置参数 | 降级 `transformers==4.42.4`（见 locks） |

## 7. 边界与授权（必须告知用户）

- 本包不含模型权重、歌曲音频、API Key。权重下载见 `models/manifest.json`（版本、来源、SHA-256）。
- 音色许可不一：大肥鱼"自用不可商用"；若叶睦为非官方社区模型；用户导入的音色由用户自行确认授权。
- 词曲著作权属原作者；生成作品仅限个人学习自用，发布需自行取得授权。
- 本技能不提供 DRM 解密、音源抓取、模型训练。

## 8. 验证状态

见 `VERIFICATION.md`（v2 实测矩阵：ZIP 完整性、全新 venv 安装、下载回退、CPU 混音、
音色导入、短片段与整曲真实推理、异常场景；未验证项逐条标注，不以 dry-run 冒充推理测试）。
