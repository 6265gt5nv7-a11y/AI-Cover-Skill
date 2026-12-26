# AI-Cover-Skill

本地 AI 翻唱与音色推荐技能包：**分离 → 换声 → 移调 → 混音 → 验收**，一条命令出成品。

- 代码随包分发（约 2 MB，MIT）。
- 模型权重**不随包分发**：`models/manifest.json` 给出可信下载源、体积与 SHA-256，支持
  联网自动下载（含国内镜像）与离线手动导入。
- 不依赖任何特定 Agent 框架：只要宿主能读文件、执行终端命令，就能照 `SKILL.md` 运行。

## 一、导入方式

### 作为 Agent Skill

1. 解压 `AI-Cover-Skill.zip` 到技能目录（例如 `<agent>/skills/ai-cover-skill/`）。
2. 让 Agent 先读 `SKILL.md`（含触发条件、执行流程、异常处理），再按需执行。
3. 首次使用运行 `python scripts/doctor.py` 自检。

### 手动使用（不挂 Agent）

```bash
python scripts/doctor.py                                  # 自检
python scripts/install.py deps --group all --torch cu128   # 装依赖（CPU 机器用 --torch cpu）
python scripts/install.py models --prefer-mirror           # 下模型（国内网络）
python scripts/pipeline.py --input 歌.wav --out-dir out/01 --voice feiyu --pitch 7
```

## 二、硬件与网络要求

| 项 | 要求 |
|---|---|
| 系统 | Windows / Linux（x86_64）；macOS 可跑 CPU 路线 |
| Python | 3.9+，推荐 3.11 |
| GPU | 推荐 NVIDIA + CUDA 12.8（torch 2.11+cu128）；无 GPU 可全 CPU（慢） |
| 内存/磁盘 | ≥8 GB 内存；模型约 1.6 GB + 每个音色约 100 MB |
| 网络 | 首次需访问 PyPI（可用 `--pip-mirror` 镜像）与模型源；离线机器用"手动导入" |

## 三、模型与音色获取（不随包）

| 模型 | 用途 | 大小 | 来源（首选 → 国内镜像） |
|---|---|---|---|
| MelBandRoformer (kim) | 人声/伴奏分离 | 871 MB | huggingface.co/KimberleyJSN/melbandroformer → hf-mirror.com 同路径 |
| BS-Roformer karaoke | 主唱/和声分离 | 195 MB | huggingface.co/becruily/bs-roformer-karaoke → hf-mirror.com |
| ContentVec 768 | 换声特征提取 | 361 MB | huggingface.co/IAHispano/Applio → hf-mirror.com |
| RMVPE | 换声音高提取 | 173 MB | 同上 |
| 大肥鱼（音色） | 换声目标音色 | 88 MB | ModelScope: Esmerubphire/FeiyuVoice-RVC（或 HF） |
| 若叶睦（音色） | 换声目标音色 | 94 MB | huggingface.co/TogetsuDo/mutsumi-rvc → hf-mirror.com |

自动下载：`python scripts/install.py models --prefer-mirror`
手动导入：按 `models/README.md` 把文件放进 `models/assets/` 对应路径，再跑 doctor 复核。

## 四、常用命令速查

```bash
python scripts/recommend.py --gender female --style cute          # 音色推荐
python scripts/recommend.py --source 人声.wav --gender female     # 含 pitch 建议
python scripts/separate.py vocals --input song.wav --out-dir sep  # 分离
python scripts/rvc_convert.py --input vocal.wav --voice feiyu --output-dir out --pitch 7
python scripts/pipeline.py --input song.wav --out-dir out/01 --voice mutsumi --pitch 7 --denoise 0.4
python scripts/pipeline.py --input song.wav --out-dir out/02 --model 自备.pth --index 自备.index --pitch 0
```

## 五、目录结构

```
AI-Cover-Skill/
├─ SKILL.md                # Agent 入口（触发条件/流程/异常处理）
├─ README.md               # 本文档
├─ LICENSE                 # 本包代码 MIT
├─ THIRD_PARTY_NOTICES.md  # 第三方组件许可与模型授权说明
├─ config.example.json     # 可选：覆盖模型目录
├─ requirements-*.txt      # core / separation / rvc 三组依赖
├─ models/
│  ├─ manifest.json        # 模型清单：来源/大小/SHA-256/手动导入
│  ├─ assets/              # 权重落位（不随包）
│  └─ README.md
├─ scripts/                # 全部执行代码（doctor/install/fetch/separate/rvc_convert/
│                          #  shift/mix_master/verify_mix/pipeline/recommend/…）
├─ third_party/
│  ├─ msst/                # ZFTurbo MSST 推理代码（MIT）
│  └─ applio/              # Applio RVC 推理代码子集（MIT）
└─ tests/                  # CPU 自检 + pipeline dry-run
```

## 六、已知限制

- RVC 换声保留原唱的气息与节奏——适合"换音色翻唱"；若要求"照谱重唱"需另行引入 SVS 引擎（本包不含）。
- 音色模型低音区能力有限，破音/毛刺优先通过提高 pitch 或轻降噪缓解。
- 数值验收通过 ≠ 听感通过，最终需人工试听。
- 全新机器从零安装依赖网络；离线机器请先用 `install.py wheels` 打依赖包、手动导入模型。

## 七、授权

- 本包代码：MIT（见 LICENSE）。
- 内嵌第三方代码：MSST（MIT, ZFTurbo）、Applio（MIT, AI Hispano）、混音/验收/移调脚本（MIT, dsh-cover-pipeline 项目）——见 THIRD_PARTY_NOTICES.md。
- 模型权重与歌曲音频均未包含；请按各自许可获取与使用，仅限个人学习自用。
