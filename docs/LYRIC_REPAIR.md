# 多音色试听与中文歌词辅助纠音

从项目根目录运行。用 python scripts/install.py models --mode lite --voice quill 安装指定音色。可将 quill 换成 boyish 或 juan。先用短片段判断音域，再跑全曲。

    python scripts/trial.py --input song.wav --start 42 --duration 15 --voices quill --pitch 0 --protect 0.22 --index-rate 0.23 --mix-profile close --lead-gain -3.42 --mode lite --out-dir trials/quill01

本次试听 Quill 原调，Boyish 降 5 个半音且不使用索引，Juan 降 8 个半音。伴奏同步移调。不同歌曲需要重新试听。

- [Hitsune Kumi Quill 和 Boyish](https://huggingface.co/HarukiP/Hitsune_Kumi_RVC) 声源与角色创作 Cubialpha，模型 Haruki-P。
- [Juan](https://huggingface.co/emanuel-juan-rvc/juan-rvc) 合成声源，作者 emanuel-juan-rvc。发布前请核对授权。
- [中文 Zipformer CTC](https://huggingface.co/csukuangfj/sherpa-onnx-zipformer-ctc-zh-int8-2025-07-03) 将 model.int8.onnx 和 tokens.txt 放在 models/assets/lyrics。使用含 onnxruntime、torch、torchaudio、soxr、numpy、soundfile 和 scipy 的环境。

## 安装可选识别模型

在项目根目录运行 `python scripts/install.py models --ids lyrics-zh`，额外下载约 367 MB。安装器按清单核对模型和词表的 SHA-256。若已配置自定义模型目录，将下方的 models/assets/lyrics 改为该目录下的 lyrics 文件夹。

## 混音前单独执行

准备时间同步的原始干声、常规转换干声和备用转换干声。备用版保持同一音色及音高，可降低索引比例。本次大肥鱼两版均升 3 个半音，备用版 index-rate 0.08、protect 0.18。

lines.json 使用 UTF-8。只填需要检查的歌词，按时间排列，单位为秒，各段不重叠且每段最多 30 秒。示例为虚构文本。

    [{"start":1.2,"end":4.7,"text":"今天一起去看海"}]

    python scripts/lyric_repair.py --source vocals.wav --base lead.wav --alternate alternate.wav --lyrics lines.json --model-dir models/assets/lyrics --out-dir out/review

输出目录应为新目录。对照 alignment.json 试听 lead.wav，确认后再混入伴奏。脚本按字定位，在备用版识别分数明显更高时交叉淡化替换。提高 --margin 可减少替换。可选 --smooth-until 35 对前 35 秒弱声和高频做衰减。识别分数仅供筛选，两版都漏唱的字无法补出。

## 用风格选音色

只给出风格时，先用关键词推荐，再试听。用户明确指定音色时保留其选择。运行前检查本地模型是否已安装。

    python scripts/voice_presets.py --style 自然女声
    python scripts/trial.py --input song.wav --style 自然女声 --start 42 --duration 15 --mode lite --out-dir trials/natural
    python scripts/pipeline.py --input song.wav --style 可爱憨厚 --mode lite --out-dir out/cute

按表从上到下优先匹配。参数取自本次女声样本，换歌后可手动指定 --pitch、--protect、--index-rate 或 --lead-gain。

| 风格 | 模型 | 半音 | 索引比例 | 保护 | 主唱增益 dB |
|---|---|---:|---:|---:|---:|
| 可爱、憨厚 | feiyu_v2 | +3 | 0.30 | 0.33 | +4.5 |
| 少年 | boyish | -5 | 0 | 0.22 | -2.28 |
| 磁性、男声 | juan | -8 | 0.32 | 0.22 | -2.55 |
| 清亮 | narrator | +3 | 0.35 | 0.28 | +11.8 |
| 自然、温柔、抒情 | quill | 0 | 0.23 | 0.22 | -3.42 |

单独指定表中模型也会带入预设。多音色同时试听沿用统一参数。Quill 使用 close 混音，330 Hz 衰减 2.5 dB，齿音阈值 -27 dB。大肥鱼默认沿用 D 的基础参数，D+ 的歌词修补和前段平滑需按歌曲另行执行。F 为实验版，仅将索引比例和保护改成 0.23 和 0.22 后重新运行歌词修补。
