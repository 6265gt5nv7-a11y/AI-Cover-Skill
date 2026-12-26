# 模型手动导入指南

本目录 `assets/` 是模型权重的落位点（**不随包分发**）。目录结构：

```
models/assets/
├─ msst/
│  ├─ vocals/MelBandRoformer.ckpt                       # 871 MB  人声/伴奏分离
│  └─ karaoke/bs_roformer_karaoke_frazer_becruily.ckpt  # 195 MB  主唱/和声分离
├─ applio/
│  ├─ embedders/contentvec/{pytorch_model.bin, config.json}  # 361 MB + 1.4 KB
│  └─ predictors/rmvpe.pt                               # 173 MB
└─ voices/
   ├─ feiyu/{FeiyuVoice-RVC-v1.pth, FeiyuVoice-RVC-v1.index}      # 大肥鱼
   └─ mutsumi/{mutsumi.pth, added_IVF345_Flat_nprobe_1_mutsumi_v2.index}  # 若叶睦
```

## 方式 A：联网自动下载

```bash
# 国内网络优先走镜像
python scripts/install.py models --prefer-mirror
# 指定只下某几项
python scripts/install.py models --ids voice-feiyu,applio-rmvpe,applio-contentvec --prefer-mirror
```

## 方式 B：无法访问 GitHub / Hugging Face 时

1. 在**任意能联网的机器**上（可以是手机/另一台电脑）打开下表链接下载；
2. 按上面对应路径放进 `models/assets/`；
3. 回到本机执行 `python scripts/doctor.py` 复核（校验大小与 SHA-256）。

| 文件 | 下载地址（二选一即可） |
|---|---|
| MelBandRoformer.ckpt | https://huggingface.co/KimberleyJSN/melbandroformer/resolve/main/MelBandRoformer.ckpt · https://hf-mirror.com/…（同路径） |
| bs_roformer_karaoke_frazer_becruily.ckpt | https://huggingface.co/becruily/bs-roformer-karaoke/resolve/main/bs_roformer_karaoke_frazer_becruily.ckpt · https://hf-mirror.com/… |
| contentvec pytorch_model.bin / config.json | https://huggingface.co/IAHispano/Applio → Files → Resources/embedders/contentvec/ · https://hf-mirror.com/… |
| rmvpe.pt | https://huggingface.co/IAHispano/Applio → Files → Resources/predictors/rmvpe.pt · https://hf-mirror.com/… |
| 大肥鱼 | https://modelscope.cn/models/Esmerubphire/FeiyuVoice-RVC（国内直连）或 https://huggingface.co/Esmerubphire/FeiyuVoice-RVC |
| 若叶睦 | https://huggingface.co/TogetsuDo/mutsumi-rvc · https://hf-mirror.com/TogetsuDo/mutsumi-rvc |

> huggingface.co 打不开时，把 URL 中的 `huggingface.co` 替换为 `hf-mirror.com`，路径不变。
> 详细来源、期望大小与 SHA-256 以 `models/manifest.json` 为准。

## 方式 C：整目录搬运

在能联网的机器上装好本技能并跑完 `install.py models` 后，把整个 `models/assets/`
目录拷贝到目标机器同位置即可（也可在 `config.json` 里用 `models_dir` 指向任意位置）。
