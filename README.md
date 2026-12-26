# AI-Cover-Skill v2.2

本地 AI 翻唱与音色推荐技能包：**分离 → 换声(RVC) → 移调 → 混音母带 → 五门验收**。

**没有歌曲文件？** 可以去歌曲宝搜“歌名 + 歌手”，选择明确允许下载和改编的版本。下载后，把 MP3、WAV 或 FLAC 文件发给智能体，或者粘贴本地文件路径。详见[找歌与试听指南](docs/AUDIO_SOURCES.md)。

**已经有文件？** 上传后直接说「用大肥鱼音色翻唱这首歌，先给我听 20 秒副歌，保持原调。」

- 代码随包分发（MIT）；模型权重**不随包**，`models/manifest.json` 给出版本、国内可达来源、
  体积与 SHA-256，支持联网自动下载（镜像优先）与离线手动导入。
- 目标环境：**中国大陆普通网络 + 无独显笔记本**。Lite 模式全 CPU 跑短片段；有 NVIDIA
  GPU 用 Standard 模式跑整曲。
- 不依赖任何特定 Agent 框架，也不需要任何 API Key：WorkBuddy、VS Code Agent 或任何能
  读文件 + 执行终端的宿主都能按 `SKILL.md` 运行。

## 快速开始

```bash
python scripts/doctor.py --json doctor_report.json              # 只读自检，会建议模式
python scripts/install.py deps --mode auto                      # 装锁定依赖（建包内 .venv）
python scripts/install.py models --mode auto --voice feiyu --prefer-mirror   # 按需下模型
python scripts/recommend.py --source 人声.wav --json rec.json   # 音域分析与 pitch 建议
python scripts/trial.py --input 歌.wav --start 60 --duration 20 --voices feiyu --pitch 7 --out-dir trials/run1 --json trials/run1/trial.json
python scripts/pipeline.py --input 歌.wav --out-dir out/01 --voice feiyu --pitch 7 --mode auto --json out/01/report.json
```

中文图文教程见 [docs/QUICKSTART_CN.md](docs/QUICKSTART_CN.md)；模式对比与实测耗时见
[docs/MODES.md](docs/MODES.md)；变更见 [CHANGELOG.md](CHANGELOG.md)；测试矩阵见
[VERIFICATION.md](VERIFICATION.md)；给完全没参与开发的同学的入门见 [START_HERE.md](START_HERE.md)。

> **本 ZIP 不是完全离线包**：依赖安装需 PyPI 镜像，模型获取需镜像下载或手动导入
> （离线方案：`python scripts/install.py wheels --mode lite --platform win_amd64 --python-version 311 --out wheels` 打依赖快照 + 手动搬运 `models/assets/`，目标机 `python scripts/install.py offline-install --wheels wheels --mode lite`）。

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
