# 三种模式：下载量 / 内存 / 显存 / 实测耗时（v2.2）

> 实测环境：Windows 11，CPU 见下，GPU 为 RTX 5070 Ti Laptop（12 GB，torch 2.11+cu128）。
> 换声素材：266 秒整曲或 30 秒片段。耗时是"参考值"，随 CPU 型号与磁盘差异明显。

## 模式总览

| 模式 | 适用人群 | 分离引擎 | 建议片段 | 依赖+模型+音色总下载（约，不含音色则减 0.1 GB） |
|---|---|---|---|---|
| **Lite** | 无独立显卡的笔记本/台式 | demucs htdemucs（CPU） | ≤ 90 s | **≈1.1 GB** |
| **Standard** | NVIDIA GPU（≥6 GB 显存） | MSST kim + karaoke | 整曲 | **≈4.4 GB** |
| **Pro** | Standard + 咬字/毛刺调优 | 同 Standard | 整曲 | 同 Standard |

构成明细：
- Lite = torch CPU 0.2 GB + 其余 pip 依赖 0.15 GB + 模型 0.53 GB（contentvec 361 MB + rmvpe 173 MB）
  + demucs 权重 0.08 GB + 音色 ~0.1 GB。
- Standard = torch cu128 2.6 GB + 模型 1.7 GB（kim 871 MB + karaoke 195 MB + contentvec 361 MB
  + rmvpe 173 MB）+ 音色 ~0.1 GB。

> 本 ZIP 本身不含这些资源：依赖安装需 PyPI 镜像，模型需按 manifest 下载或手动导入。
> `--mode auto`：推理时按当前解释器 CUDA 是否可用（不可用→lite）；安装（deps/models/wheels）按物理 NVIDIA GPU 选择 CPU/cu128 依赖。doctor 会同时打印两行建议。

## 实测耗时（本机）

### Lite（CPU，无 GPU）

| 步骤 | 30 s 片段 | 说明 |
|---|---|---|
| demucs 分离 | **13.9 s（实测，本机 CPU）** | 权重已入 manifest（84,141,911 字节，SHA-256 门禁），`install.py models --mode lite` 显式下载；**不做境外隐式下载**，失败按 models/README.md 手动导入 |
| RVC 换声 | **11.2 s（实测，合成素材）** | 真实密集人声会慢，估计 30–90 s/30s |

> demucs 权重已加入 **hf-mirror 国内镜像**（hf-mirror.com/anchor-flux/demucs-htdemucs，实测下载 38s，SHA-256 与官方一致，仓库声明 MIT）；官方 Meta 源 dl.fbaipublicfiles.com 仅为备用；国内下载慢/失败时
> 用手机等设备下载后手动放入 `models/assets/demucs/955717e8-8726e21a.th`。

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

