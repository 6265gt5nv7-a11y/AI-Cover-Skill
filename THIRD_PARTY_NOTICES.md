# 第三方组件与授权说明（THIRD-PARTY NOTICES）

本技能包的代码采用 MIT 许可（见 LICENSE）。以下第三方组件随包分发，各依其许可：

## 随包分发的代码

| 组件 | 位置 | 许可 | 上游 |
|---|---|---|---|
| Music-Source-Separation-Training（MSST）推理代码 | `third_party/msst/` | MIT | https://github.com/ZFTurbo/Music-Source-Separation-Training （Copyright (c) 2024 Roman Solovyev (ZFTurbo)） |
| Applio（RVC 推理代码子集） | `third_party/applio/` | MIT | https://github.com/IAHispano/Applio （Copyright (c) 2026 AI Hispano） |
| mix_master.py / verify_mix.py / shift.py | `scripts/` | MIT | https://github.com/InariNGT-Ofiicial/dsh-cover-pipeline |

> 说明：第三方代码已按本技能接口做最小适配（去除写死的机器路径、统一入口），
> 各自 LICENSE 原文保留在对应目录内。

## 不随包分发的模型权重

本包**不包含任何模型权重**。以下权重需用户自行下载（下载源、体积与 SHA-256 见
`models/manifest.json`），并按各自许可使用：

| 权重 | 来源 | 许可要点 |
|---|---|---|
| MelBandRoformer.ckpt (kim) | huggingface.co/KimberleyJSN/melbandroformer | 以模型页许可说明为准；仅限个人使用 |
| bs_roformer_karaoke_frazer_becruily.ckpt | huggingface.co/becruily/bs-roformer-karaoke | 以模型页许可说明为准 |
| ContentVec 768（pytorch_model.bin / config.json） | huggingface.co/IAHispano/Applio（原项目 auspicious3000/contentvec） | MIT（ContentVec 项目） |
| RMVPE（rmvpe.pt） | huggingface.co/IAHispano/Applio（原项目 yxlllc/RMVPE） | MIT（RMVPE 项目） |
| FeiyuVoice-RVC（大肥鱼） | modelscope.cn / huggingface.co（Esmerubphire） | 作者声明：自用随意、不可商用 |
| Wakaba Mutsumi RVC（若叶睦） | huggingface.co/TogetsuDo/mutsumi-rvc | 非官方社区模型，与角色/版权方无关；仅限个人使用 |

## 运行期依赖库

numpy / scipy / soundfile / pyloudnorm / pedalboard / soxr / librosa / torch /
torchaudio / faiss-cpu / transformers / torchcrepe / torchfcpe / omegaconf /
ml_collections / beartype / rotary_embedding_torch / demucs（MIT，Meta，Lite 模式，
htdemucs 权重自动下载自 dl.fbaipublicfiles.com）/ noisereduce（MIT）等，
由用户经 pip 安装，各依其许可。

## 责任声明

- 本包不提供、不引导获取任何受版权保护的歌曲音频。
- 使用任何音色权重生成的音频仅限个人学习与自用；公开发布需自行取得词曲著作权人
  与音色模型作者的授权。
- 本包维护者不对使用者违反上述许可的行为承担责任。
