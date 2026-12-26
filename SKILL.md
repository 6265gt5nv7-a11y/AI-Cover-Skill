---
name: ai-cover-skill
description: >-
  本地 AI 翻唱与音色推荐：把人声分离、音色换声（RVC）、移调、混音母带、技术验收串成一条
  可复现的命令行流水线，并可按偏好推荐音色与 pitch。当用户要求"用 XX 音色翻唱某首歌"、
  "AI 翻唱 / 人声换声 / 音色替换"、"推荐一个适合这首歌的音色"，或需要把以上能力搭到本地
  环境时使用。要求宿主具备文件读写与终端执行权限；不要求任何云 API 或密钥。
---

# AI-Cover-Skill

本地 AI 翻唱与音色推荐技能。**所有代码随包分发（约 2 MB），模型权重一律不随包分发**：
由本技能给出可信下载源与校验值，联网自动下载，离线机器按 `models/manifest.json` 手动导入。

## 1. 何时使用（触发条件）

- 用户想"翻唱"某首歌、换一种音色唱同一首歌。
- 用户给了歌曲文件并指定音色（例如"用大肥鱼的声音唱《宿敌》"）。
- 用户问"有什么音色适合这首歌 / 我的声音"。
- 用户要搭一套本地翻唱环境（分离→换声→混音→验收）。

**不使用**：要求云端 TTS（本技能纯本地）、训练新音色、视频制作、发布作品。

## 2. 能力总览

```
song.wav ──► separate.py vocals  ──► 人声/伴奏（MelBand Roformer, kim）
          ──► separate.py karaoke ──► 主唱/和声（BS-Roformer karaoke）
          ──► (denoise.py 可选) ──► rvc_convert.py ──► 目标音色人声（40 kHz）
          ──► audio_post.py ──► 44.1 kHz 立体声对齐
          ──► shift.py（非八度 pitch 时）──► mix_master.py ──► master.wav
          ──► verify_mix.py ──► 五门验收（响度/真峰值/动态/立体声）
```

| 工具 | 作用 | 依赖组 |
|---|---|---|
| `scripts/doctor.py` | 环境自检：OS/Python/GPU/依赖/模型 | 无 |
| `scripts/install.py` | 装依赖、下模型、离线 wheel 快照、手动导入指南 | 无 |
| `scripts/recommend.py` | 音色推荐 + pitch 建议 | core |
| `scripts/separate.py` | 两级分离 | separation |
| `scripts/rvc_convert.py` | RVC v1/v2 换声（任意 .pth/.index） | rvc |
| `scripts/pipeline.py` | 一键全流程编排 | 全部 |
| `scripts/mix_master.py` / `verify_mix.py` / `shift.py` | 混音母带 / 五门验收 / 移调 | core |

## 3. 环境与硬件要求

- 操作系统：Windows 10/11、Linux（x86_64）、macOS（Apple Silicon，仅 CPU 路线实测可行）。
- Python 3.9+（推荐 3.11）。
- 内存 ≥ 8 GB；**换声与分离推荐 NVIDIA GPU + CUDA 12.8 轮子**（torch 2.11+cu128），
  纯 CPU 也能跑但慢（换声约实时 0.5-1 倍速）。
- 磁盘：模型约 1.6 GB（kim 871 MB + karaoke 195 MB + contentvec 361 MB + rmvpe 173 MB）+ 音色每个约 100 MB。
- 网络：首次安装需访问 PyPI（可配镜像）与模型源（huggingface.co / hf-mirror.com / ModelScope）。

## 4. 快速开始（Agent 执行清单）

```bash
# 1) 自检（只读，先跑它，按报告决定下一步）
python scripts/doctor.py --json doctor_report.json

# 2) 装依赖（按 doctor 结果选择组别；GPU 机器用 cu128，CPU 机器用 cpu）
python scripts/install.py deps --group all --torch cu128 --pip-mirror https://mirrors.aliyun.com/pypi/simple/

# 3) 下模型（国内网络加 --prefer-mirror；失败会打印手动导入步骤）
python scripts/install.py models --prefer-mirror

# 4) 一键翻唱
python scripts/pipeline.py --input 歌曲.wav --out-dir out/song1 --voice feiyu --pitch 7
```

`pipeline.py` 结束时输出 `out/song1/master.wav`（44.1 kHz 立体声，默认 −14 LUFS）与
`master.verify.json`（五门验收）。产物还有 `rvc/cover_result.json`（模型与输入的 SHA-256 溯源）。

### 4.1 音色推荐（可选前置步骤）

```bash
python scripts/recommend.py --gender female --style dark        # 按偏好筛选
python scripts/recommend.py --source 人声.wav --gender female   # 分析音域，给出 pitch 建议
```

## 5. 各阶段细节

### 5.1 分离
```bash
python scripts/separate.py vocals  --input song.wav --out-dir sep_out
python scripts/separate.py karaoke --input sep_out/song/vocals.wav --out-dir kara_out
```
产物：`vocals.wav` + `instrumental.wav`（一级）；`Vocals.wav`（主唱）+ `instrumental.wav`（和声，二级）。
只做两轨翻唱可跳过 karaoke（`pipeline.py --no-karaoke`）。

### 5.2 换声
```bash
python scripts/rvc_convert.py --input lead.wav --voice feiyu --output-dir out/rvc --pitch 7
```
- `--pitch N`：男声源换女声音色常用 +7~+12；同性别音色通常 0。
- `--protect`（0~0.5）越大辅音保留越好；`--index-rate`（0~1）控制音色贴合度。
- 任意 RVC v2 模型：把 `.pth`/`.index` 放进 `models/assets/voices/<名字>/`，
  或直接 `--model x.pth --index x.index`。
- 模型检索参数建议：`--protect 0.5 --index-rate 0.5`。

### 5.3 移调
**非八度 pitch 必须同步移调**：`pitch % 12 != 0` 时 `pipeline.py` 会自动把伴奏与和声
移相同半音数，保持调性一致（八度 0/±12 无需移伴奏）。

### 5.4 混音与验收
`mix_master.py --profile standard`（完整人声链/伴奏链/母带），`verify_mix.py` 检查：
响度 −14 LUFS ±0.5、真峰值 ≤ −1 dBTP、crest ≥ 12 dB、立体声相关 0.20~0.95。
**数值通过 ≠ 好听**，最终必须人工试听。

## 6. 异常处理

| 现象 | 原因与处理 |
|---|---|
| `doctor.py` 报某依赖组 missing | 按提示 `install.py deps --group <组>`；装不上某包就换 `--pip-mirror`（清华/阿里） |
| 模型下载失败 / 网络受限 | 重跑会自动续传；`--prefer-mirror` 走 hf-mirror.com；还不行用 `install.py guide` 手动导入，或找能联网的机器下好整个 `models/assets` 目录拷过来 |
| `torch.cuda.is_available()` 为 False | GPU 是 Blackwell（sm_120）必须 cu128 轮子：`install.py deps --torch cu128`；老卡可用 cpu 模式 |
| 分离报 `checkpoint missing` | 权重不在 `models/assets/`，路径见 doctor 输出 |
| 换声输出有"沙沙/低音破音" | 模型低音区能力有限：提高 pitch（如 +7→+9/+12），或对 lead 加 `--denoise 0.4`（过强会糊辅音） |
| 咬字糊 | ① 音源必须是原版录音（音箱外录/直播源会糊）；② `--denoise ≤ 0.4`；③ 混音 `--no-deesser` + 提 presence（`--p lead.presence_db=3.5`） |
| 非八度 pitch 时成品"打架" | 检查 shift 步骤是否执行（pipeline 自动处理；手工操作时记得移伴奏） |
| `--out-dir` 已存在 | pipeline/rvc_convert 拒绝覆盖，换新目录 |
| 输入是 mp3 读不了 | 升级 libsndfile（soundfile ≥ 0.13 自带 1.2 支持 mp3），或先用 ffmpeg 转 wav |

## 7. 边界与授权（必须告知用户）

- 本包**不包含**任何模型权重、歌曲音频、API Key。权重需按 `models/manifest.json` 的来源与各自许可获取。
- 音色权重许可不一：大肥鱼"自用不可商用"；若叶睦为非官方社区模型。词曲著作权属原作者。
- 生成作品仅限个人学习/自用；发布需自行取得词曲与音色授权。
- 本技能不提供：训练新音色、DRM 解密、音源抓取。

## 8. 验证状态

- ✅ 已验证（开发机，Windows 11 + RTX 5070 Ti，Python 3.11）：doctor 自检、两级分离、
  RVC 换声（大肥鱼/若叶睦）、移调、混音、五门验收、一键 pipeline（dry-run 与实跑）、
  纯 CPU 混音/验收（tests/test_cpu.py，无 GPU、无模型依赖）。
- ⚠️ 未验证：全新机器从零安装（无模型可随包分发，首次安装依赖网络）；Linux/macOS 原生
  CUDA 路径；非 NVIDIA GPU。
