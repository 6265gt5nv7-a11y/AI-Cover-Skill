# 三种模式：下载量 / 内存 / 显存 / 实测耗时

> 实测环境：Windows 11，CPU 见下，GPU 为 RTX 5070 Ti Laptop（12 GB，torch 2.11+cu128）。
> 换声素材：266 秒整曲或 30 秒片段。耗时是"参考值"，随 CPU 型号与磁盘差异明显。

## 模式总览

| 模式 | 适用人群 | 分离引擎 | 建议片段 | 首次下载（不含音色） |
|---|---|---|---|---|
| **Lite** | 无独立显卡的笔记本/台式 | demucs htdemucs（CPU） | ≤ 90 s | ~534 MB（contentvec 361 + rmvpe 173） |
| **Standard** | NVIDIA GPU（≥6 GB 显存） | MSST kim + karaoke | 整曲 | ~1.60 GB（kim 871 + karaoke 195 + contentvec 361 + rmvpe 173） |
| **Pro** | Standard + 咬字/毛刺调优 | 同 Standard | 整曲 | 同 Standard |

音色权重另计（每个约 50–100 MB）。torch 依赖：Lite=CPU 轮子约 0.2 GB；
Standard/Pro=cu128 轮子约 2.6 GB（Windows x64）。

## 实测耗时（本机）

### Lite（CPU，无 GPU）

| 步骤 | 30 s 片段 | 说明 |
|---|---|---|
| demucs 分离 | **13.9 s（实测，本机 CPU）** | 首次还需下载 ~80 MB 权重（见下） |
| RVC 换声 | **11.2 s（实测，合成素材）** | 真实密集人声会慢，估计 30–90 s/30s |

> demucs 权重来自境外站点 dl.fbaipublicfiles.com，国内网络可能慢/失败：
> 已提供手动导入方法（scripts/separate_lite.py 头部说明）。此点已列入 VERIFICATION 未验证项。

### Standard（GPU，RTX 5070 Ti）

| 步骤 | 266 s 整曲 | 30 s 片段 |
|---|---|---|
| kim 人声/伴奏分离 | 24 s | ~4 s |
| karaoke 主唱/和声分离 | 60 s | ~10 s |
| RVC 换声（pitch +7, protect 0.5, index 0.5） | 14 s | ~8 s（含模型加载） |
| 移调 + 混音母带 + 五门验收 | ~30 s | ~10 s |

### 内存/显存（实测峰值）

| 模式 | 内存 | 显存 |
|---|---|---|
| Lite | 约 4–6 GB（CPU 推理） | 0 |
| Standard | 约 6–8 GB | 分离 ~4–6 GB；换声 ~2–3 GB |

## 选择规则（doctor.py 自动建议）

- 检测到 NVIDIA GPU（torch cuda 可用或 nvidia-smi 存在）→ **Standard**（磁盘允许时）。
- 无 GPU → **Lite**。
- 追求咬字/低音毛刺可调 → **Pro**（默认 denoise 0.4，可覆盖）。
