# AI-Cover-Skill v3.4.1

**第一次用？** 先看 [请先阅读](请先阅读.txt)。想让智能体调音或增加功能，请看 [智能体使用与二次开发指南](智能体使用与二次开发指南.md)。

**Windows 用户直接双击「启动翻唱.bat」**。声屿工作室会在本机浏览器打开，引导安装、选歌、试听和精修。查看[网页使用指南](docs/STUDIO.md)。

「我的作品」按原文件名归组。点击头像后可以边听边切换页面，点底部播放器的曲名可返回作品。收藏满意的版本后，可以批量选择未收藏的作品移入回收站。

试听和整曲生成前可查看预计用时。生成中可查看步骤、进度和预计剩余时间，刷新页面后可接着查看。详见[进度说明](docs/STUDIO.md#怎样看进度)。

![声屿翻唱工作室](docs/studio-v3.png)

首次使用请从 [解压和 15 秒试听](START_HERE.md) 开始。代码包不含歌曲、模型权重和 Python 环境。建议先用 Python 3.11 和 Lite 模式运行。

新版提供五组风格预设、[中文歌词辅助纠音](docs/LYRIC_REPAIR.md)和[人声异常检查与局部回退](docs/VOCAL_GUARD.md)。默认只标记风险，回退需要用户提供可信的对齐干声。

本地 AI 翻唱与音色推荐技能包：**分离 → 换声(RVC) → 移调 → 混音母带 → 五门验收**。

## 公开展示与素材使用

本项目用于课程学习与技术研究。仓库和发布包仅提供代码、文档、界面截图及测试记录，不附原曲、伴奏、翻唱成品或模型权重。网页里的「试听作品」播放本机已生成的作品。

- **查看效果**　[标准与轻量模式实测](benchmarks/standard-vs-lite-17s/README.md) · [破音排查记录](docs/BREATHY_FIX.md) · [试听评价表](docs/evaluation/试听评价表.md)
- **本地体验**　可用自己创作并录制的歌曲，或使用已获相应用途许可的素材。没有录音时可用 [合成测试工具](tools/make_test_song.py) 检查流程。合成测试无法判断真实歌声的自然度。
- **公开分享**　项目的代码许可不涵盖音乐、录音、演唱或音色模型。公开发布或商用前，请分别核对各项授权及署名要求。授权不明时，请只展示界面、测试数据和文字评价。参阅[素材与试听指南](docs/AUDIO_SOURCES.md)及[第三方许可说明](THIRD_PARTY_NOTICES.md)。

## 本地运行

**已有授权文件？** 可以对智能体说「用大肥鱼音色在本机处理这首歌，先试听 20 秒副歌，保持原调。」

- 代码随包分发（MIT）；模型权重**不随包**，`models/manifest.json` 给出版本、国内可达来源、
  体积与 SHA-256，支持联网自动下载（镜像优先）与离线手动导入。
- 目标环境：**中国大陆普通网络 + 无独显笔记本**。Lite 模式全 CPU 跑短片段；有 NVIDIA
  GPU 用 Standard 模式跑整曲。
- 不依赖任何特定 Agent 框架，也不需要任何 API Key：WorkBuddy、VS Code Agent 或任何能
  读文件 + 执行终端的宿主都能按 `SKILL.md` 运行。

## 先选音色，再调咬字

安装依赖后按需选装音色。大肥鱼 v2（`feiyu_v2`）偏可爱，使用 [W61 权重和 v1 索引](https://huggingface.co/Esmerubphire/FeiyuVoice-RVC)。[Narrator](https://huggingface.co/vstalingrady/rvc-narrator) 是独立女声模型，作者 vstalingrady，许可为 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。其训练素材为英文，中文歌曲建议先试听。模型和歌曲均不随代码发布。

```bash
python scripts/install.py models --mode lite --voice narrator
python scripts/trial.py --input song.wav --start 42 --duration 15 --voices narrator --pitch 3 --mode lite --mix-profile bright --lead-gain 8.7 --clarity 0.85 --index-rate 0.35 --protect 0.28 --out-dir trials/bright01
```

示例适用于超过 57 秒的音频。增益按具体歌曲调整。`--mix-profile close` 让主唱靠前，`bright` 进一步提亮高频。两者都关闭额外混响。`--clarity` 从 0 到 1，默认 0。它从分离人声中提取换声后变弱的高频辅音，可能引入漏音。若齿音明显，降低至 0.4。原唱吞掉的音节需要补唱，程序不会猜词。

## 快速开始

安装依赖后请切换到包内虚拟环境继续运行。Windows 用户可直接复制 [START_HERE.md](START_HERE.md) 的完整命令。

```bash
python scripts/doctor.py --json doctor_report.json              # 只读自检，会建议模式
python scripts/install.py deps --mode auto                      # 装锁定依赖（建包内 .venv）
python scripts/install.py models --mode auto --voice feiyu --prefer-mirror   # 按需下模型
python scripts/recommend.py --source 人声.wav --json rec.json   # 音域分析与 pitch 建议
python scripts/trial.py --input 歌.wav --start 60 --duration 20 --voices feiyu --pitch 7 --out-dir trials/run1 --json trials/run1/trial.json
python scripts/pipeline.py --input 歌.wav --out-dir out/01 --voice feiyu --pitch 7 --mode auto --json out/01/report.json
```

本机实测（Windows x64 / Python 3.13 / 无 NVIDIA GPU，Lite 全 CPU）：

| 步 | 命令 | 本机实测 |
|---|---|---|
| ① 自检 | `doctor.py --json doctor_report.json` | 秒级 |
| ② 装依赖 | `install.py deps --mode lite` | 1061 s，.venv 1.5 GB |
| ③ 下模型 | `install.py models --mode lite --ids demucs-htdemucs --prefer-mirror` | 20 s，80.2 MB |
| ④ 复检 | `doctor.py` | 秒级 |
| ⑤ 分离 | `separate_lite.py --input 歌.wav --out-dir out/test` | 30 s（设 `HF_HUB_OFFLINE=1`）；不设 326 s |
| 内存峰值 | 分离 1.4 GB；换声 4.6–4.9 GB（3 次重复）；整链同换声段 |

无独显 Lite 模式的内存瓶颈在 RVC 换声段（≈4.6 GB）；8 GB 内存以下的机器跑整曲会比较吃力。

v3.0.2 网页版全新环境实测（Windows x64 / Python 3.13 / 无可用 GPU，全新空目录、不复用旧 .venv 与模型；按「请先阅读.txt」A 路线双击「启动翻唱.bat」）：

| 步 | 本机实测 |
|---|---|
| 解压 + 双击「启动翻唱.bat」+ 网页起来 | 约 90 秒（`.venv-web` 32 MB，自动装 fastapi/uvicorn/pydantic） |
| 装轻量依赖（`.venv`） | 约 9 分钟，1.5 GB |
| 装模型 | 设 `SSL_CERT_FILE` 后 3–4 分钟，698 MB（6 个文件，含 demucs 80.2 MB 与音色模型） |
| 试听 20 秒 | 2 分 13 秒，6 项验收全 PASS（-14.00 LUFS / -1.66 dBTP / crest 14.93 / 立体声 0.863） |

> 三个必需的环境设置（详见 [AGENTS.md](AGENTS.md)「本机配置」）：`SSL_CERT_FILE` 指向 Git 的 `ca-bundle.crt`、`HF_HUB_OFFLINE=1`、先试 20 秒再整首（整首 298 秒分离 4–7 分钟，网页会连接超时）。

中文图文教程见 [docs/QUICKSTART_CN.md](docs/QUICKSTART_CN.md)；模式对比与实测耗时见
[docs/MODES.md](docs/MODES.md)；变更见 [CHANGELOG.md](CHANGELOG.md)；测试矩阵见
[VERIFICATION.md](VERIFICATION.md)；给完全没参与开发的同学的入门见 [START_HERE.md](START_HERE.md)。

> **本 ZIP 不是完全离线包**：依赖安装需 PyPI 镜像，模型获取需镜像下载或手动导入
> （离线方案：`python scripts/install.py wheels --mode lite --platform win_amd64 --python-version 311 --out wheels` 打依赖快照 + 手动搬运 `models/assets/`，目标机 `python scripts/install.py offline-install --wheels wheels --mode lite`）。

离线依赖快照（`install.py wheels --mode lite --platform win_amd64 --python-version 313`）：119 s / 403 MB / 83 文件；干净环境 `offline-install`：248 s / rc=0 / 1.5 GB / 86 包。⚠️ 注：wheels 快照按 `requirements-*.txt` 宽约束解析，与 `locks/` 的锁定版本有差异（numpy 2.5.5 vs 2.4.6 等）；要严格一致请走 online 安装。

## 三种模式

| 模式 | 适用 | 分离 | 总下载（约） |
|---|---|---|---|
| Lite | 无独显 / 片段 ≤90 s | demucs（CPU） | ≈1.1 GB（含音色） |
| Standard | NVIDIA GPU / 整曲 | kim + karaoke | ≈4.4 GB（含音色） |
| Pro | Standard + 咬字/降噪微调 | 同 Standard | 同 Standard |

各执行脚本默认 `--mode auto`：推理时按**当前解释器 CUDA 可用性**选 Lite/Standard；安装（deps/models/wheels）按**物理 NVIDIA GPU** 决定装 CPU 还是 cu128。

## 目录结构

```
AI-Cover-Skill/
├─ SKILL.md                # Agent 入口：触发条件/决策规则/流程/异常处理
├─ README.md  CHANGELOG.md VERIFICATION.md  THIRD_PARTY_NOTICES.md  LICENSE
├─ docs/                   # QUICKSTART_CN.md、MODES.md
├─ scripts/                # doctor/install/fetch/separate/separate_lite/rvc_convert/
│                          # shift/mix_master/verify_mix/pipeline/trial/recommend/voices/…
├─ locks/                  # 从实测环境提取的依赖锁定文件
├─ models/                 # manifest.json + assets/（权重落位，不随包）
├─ third_party/            # MSST / Applio 推理代码（MIT）
├─ tools/                  # make_test_song.py（CC0 合成测试素材）
└─ tests/                  # CPU 混音、dry-run、fetch、文档命令、limiter shim、安全加载、GPU 判定
```

## 授权

本包代码 MIT；第三方代码许可见 THIRD_PARTY_NOTICES.md。模型与歌曲一律不含；
词曲著作权归原作者，音色权重按各自许可，生成物仅限个人学习自用。

**伴奏刺耳或转音断开？** 先试 `--finish k` 柔化伴奏，再选一整句用 `--finish l --legato 4:9` 保留原唱的气声与连音。详见[换歌复用和局部调整](docs/FINISH.md)。
## 从仓库开始使用

本项目面向希望用自然语言指令完成本地音色转换的用户。建议在 Windows 和 Python 3.11 环境下先用短片段测试。只使用有权处理的音频与音色。

1. 在仓库根目录执行 `python scripts/doctor.py`。首次检查可能提示缺少依赖或权重。
2. 按上面的快速开始安装依赖与模型。无需 API 密钥，默认配置即可运行。可选环境变量见 [.env.example](.env.example)，脚本不会自动读取该文件。
3. 生成测试样例并输出混音和检测报告。

```powershell
python tools/make_test_song.py --seconds 20 --out test_song.wav
python scripts/pipeline.py --input test_song.wav --out-dir out/demo --voice feiyu --pitch 0 --mode lite --json out/demo/report.json
```

在支持本地脚本的智能体中，可输入「请阅读 SKILL.md，先检查运行环境，再用轻量模式处理 test_song.wav，输出到 out/demo 并解释检测结果」。合成样例仅验证流程。换用授权人声后，请试听歌词清晰度、破音与伴奏平衡。

## 版本与验证范围

archive-v1.0 至 archive-v2.2 为已有 ZIP 的历史快照，按版本顺序集中导入，提交时间为导入时间。导入时移除了依赖清单中的本机路径。原始开发未用 Git 跟踪。验证报告记载的是开发阶段的测试，具体限制见 [未验证事项](VERIFICATION.md)。

混音等脚本的上游许可见 [dsh-cover-pipeline LICENSE](third_party/dsh-cover-pipeline-LICENSE.txt)。模型不随仓库发布，使用前请核对各自授权。

[三种新增音色的试听参数与中文歌词辅助纠音](docs/LYRIC_REPAIR.md)
仅提供风格时，试听和完整翻唱均支持 --style 自然女声（Quill）、可爱憨厚（大肥鱼）、少年、磁性或清亮。具体参数见上方说明。

[人声自然度检查与局部回退](docs/VOCAL_GUARD.md) 默认只提示复听。有同调、同步且经过试听确认的干声时，可使用 --safe-lead 启用局部回退。
