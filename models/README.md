# 模型手动导入指南

本目录 `assets/` 是模型权重的落位点（**不随包分发**）。目录结构：

```
models/assets/
├─ msst/
│  ├─ vocals/MelBandRoformer.ckpt                       # 871 MB  人声/伴奏分离（Standard）
│  └─ karaoke/bs_roformer_karaoke_frazer_becruily.ckpt  # 195 MB  主唱/和声分离（Standard）
├─ demucs/
│  └─ 955717e8-8726e21a.th                              # 80.2 MB Lite 模式分离权重
├─ applio/
│  ├─ embedders/contentvec/{pytorch_model.bin, config.json}  # 361 MB + 1.4 KB
│  └─ predictors/rmvpe.pt                               # 173 MB
└─ voices/
   ├─ feiyu/{FeiyuVoice-RVC-v1.pth, FeiyuVoice-RVC-v1.index}      # 大肥鱼
   └─ mutsumi/{mutsumi.pth, added_IVF345_Flat_nprobe_1_mutsumi_v2.index}  # 若叶睦
```

## 方式 A：联网自动下载（只下当前模式需要的）

```bash
python scripts/install.py models --mode auto --voice feiyu --prefer-mirror
# 指定只下某几项
python scripts/install.py models --ids voice-feiyu,applio-rmvpe,applio-contentvec,demucs-htdemucs --prefer-mirror
```

所有文件下载后都会做 SHA-256 校验；已有文件校验不过会被删除重下。

## 方式 B：无法访问 GitHub / Hugging Face 时（手动导入）

1. 在**任意能联网的设备**（手机也可）打开下表链接下载；
2. 按对应路径放进 `models/assets/`；
3. 回到本机执行 `python scripts/doctor.py --scope <你的任务> --hash` 复核。

| 文件 | 下载地址（二选一即可） |
|---|---|
| MelBandRoformer.ckpt | https://huggingface.co/KimberleyJSN/melbandroformer/resolve/main/MelBandRoformer.ckpt · https://hf-mirror.com/…（同路径） |
| bs_roformer_karaoke_frazer_becruily.ckpt | https://huggingface.co/becruily/bs-roformer-karaoke/resolve/main/bs_roformer_karaoke_frazer_becruily.ckpt · https://hf-mirror.com/… |
| contentvec pytorch_model.bin / config.json | https://huggingface.co/IAHispano/Applio → Files → Resources/embedders/contentvec/ · https://hf-mirror.com/… |
| rmvpe.pt | https://huggingface.co/IAHispano/Applio → Files → Resources/predictors/rmvpe.pt · https://hf-mirror.com/… |
| **demucs 955717e8-8726e21a.th**（Lite 用） | https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th （唯一官方源，境外站点；无编造的国内镜像。若下载慢可让同学/手机帮忙下，放进 `models/assets/demucs/` 即可） |
| 大肥鱼 | https://modelscope.cn/models/Esmerubphire/FeiyuVoice-RVC（国内直连）或 https://huggingface.co/Esmerubphire/FeiyuVoice-RVC |
| 若叶睦 | https://huggingface.co/TogetsuDo/mutsumi-rvc · https://hf-mirror.com/TogetsuDo/mutsumi-rvc |

> huggingface.co 打不开时，把 URL 中的 `huggingface.co` 替换为 `hf-mirror.com`，路径不变。
> 精确大小与 SHA-256 以 `models/manifest.json` 为准。

## 方式 C：整目录搬运

在能联网的机器上跑完 `install.py models --mode <模式> --voice <音色>` 后，把整个
`models/assets/` 目录拷贝到目标机同位置即可（或在 `config.json` 里用 `models_dir` 指向任意位置）。

## 说明

- **本 ZIP 不含任何模型**，"完全离线"需要另行准备依赖 wheels 与 `models/assets/`。
- demucs 权重在 `separate_lite.py` 中按以下顺序查找：torch hub 缓存 →
  `models/assets/demucs/` → 报错并给出手动导入指引（不会静默去境外站点下载）。
