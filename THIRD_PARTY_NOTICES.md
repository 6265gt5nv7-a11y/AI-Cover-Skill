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

## 网页音色的使用范围

以下摘要依据[项目音色目录](scripts/voices_catalog.json)整理。使用前请查看作者当前条款，尤其是对公开演示、商业用途和再分发的限制。

| 音色 | 模型出处 | 项目记录的使用说明 |
| --- | --- | --- |
| 大肥鱼 v2 | [Esmerubphire](https://huggingface.co/Esmerubphire/FeiyuVoice-RVC) | 仅限个人非商业使用 |
| Quill、Boyish | [Haruki-P / Cubialpha](https://huggingface.co/HarukiP/Hitsune_Kumi_RVC) | 遵循 Hitsune Kumi 使用条款 |
| Narrator | [vstalingrady](https://huggingface.co/vstalingrady/rvc-narrator) | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) |
| Juan | [emanuel-juan-rvc](https://huggingface.co/emanuel-juan-rvc/juan-rvc) | 仅供个人评估，未核实一般再分发许可 |

## 运行期依赖库

numpy / scipy / soundfile / pyloudnorm / pedalboard / soxr / librosa / torch /
torchaudio / faiss-cpu / transformers / torchcrepe / torchfcpe / omegaconf /
ml_collections / beartype / rotary_embedding_torch / demucs（MIT，Meta，Lite 模式，
htdemucs 权重自动下载自 dl.fbaipublicfiles.com）/ noisereduce（MIT）等，
由用户经 pip 安装，各依其许可。

## 项目发布范围

仓库不提供歌曲、伴奏、翻唱成品或模型权重。课程测试中的素材信息仅用于记录来源和方法。项目代码许可不授予上述素材的使用权。请按各项许可使用，未确认相应授权前请勿公开传播或商用。
