# 换声破音的定位与参数调整实测（v3.0.2，feiyu_v2，20 秒片段）

实测环境：Windows x64 / Python 3.13 / 无可用 GPU，Lite 模式（全 CPU）。

## 一、现象

试听 20 秒试听成品（大肥鱼 feiyu_v2、pitch +3）时，能听出人声有破音。
对比分离出来的 `vocals.wav` 是干净的 —— 也就是说**破音不在分离，而在换声（RVC）环节**。

素材：`.studio/9f8ddc383270460bb707885f82191ca4/output/work/clip.wav`
（原曲《海屿你.mp3》65.3 s 起的 20 秒片段，44.1 kHz 立体声）。

## 二、方法

- 同一 clip（20 秒）、同一音色 **feiyu_v2**、同一 pitch（+3）、**lite** 模式。
- **一次只改一个参数**，每次输出到新目录（`D:\AICoverTest-v302-fresh\ab-*\`）。
- 每次量两个指标：
  1. **低音区平坦度**：逐帧 STFT（n_fft=2048 / hop=512），spectral flatness
     `exp(mean(log P)) / mean(P)`；只取**低音区帧**（主导频率 < 240 Hz），
     算均值与「逐帧对齐到 0.02 s 网格后的均值 / 最差 10% 帧」。**越低越干净**。
  2. **verify_mix 五档验收**：目标响度 / 真峰值 / 动态保留(crest) / 动态范围(LRA) / 立体声宽度。
  3. 另外记录 **vocal_guard** 报出的断音等事件数。
- 基准：`protect 0.33 / index 0.3`（默认值），pitch +3。
- 每次只改一个：① 换声前 denoise 0.4 ② protect 0.5 + index 0.75 ③ pitch → +7。

## 三、四版结果

| 版本 | rvc 低音帧 | 逐帧均值 | 最差 10% 帧 | vocal_guard | verify |
|---|---|---|---|---|---|
| 基准 p+3 | 342 | 0.02510 | 0.1701 | 0 事件 | 5 PASS |
| + denoise 0.4 | 349 | 0.02728 | 0.1760 | 0 事件 | 5 PASS |
| + protect .5 / index .75 | 362 | 0.02877 | 0.1686 | 1 断音 | 5 PASS |
| **pitch +7** | **11** | **0.02417** | **0.1586** | **0 事件** | **5 PASS** |

（逐帧均值 / 最差 10% 帧 = 换声输出 `rvc_native.wav` 按时间轴对齐到 0.02 s 网格后的低音区平坦度；
数值越低越干净。五档验收在最终 `preview.wav` 上跑 `verify_mix.py --target-lufs -14`。）

各版另外的数字：

| 版本 | LUFS | 真峰值 dBTP | crest dB | LRA dB | 立体声相关 | 频谱质心 Hz | bass 60-250 % |
|---|---|---|---|---|---|---|---|
| 基准 p+3 | -14.00 | -1.66 | 14.93 | 1.15 | 0.863 | 746.3 | 30.33 |
| + denoise 0.4 | -14.00 | -1.99 | 14.59 | 0.98 | 0.862 | 737.9 | 31.46 |
| + protect .5 / index .75 | -14.00 | -1.46 | 15.12 | 0.83 | 0.862 | 729.6 | 31.78 |
| **pitch +7** | -14.00 | -1.93 | 14.95 | 1.44 | 0.875 | **880.7** | **19.16** |

耗时（每版，Lite / CPU）：
- rvc_convert 约 32–38 s；后处理（audio_post / vocal_guard / shift / finish k）+ mix_master 2 s + verify 1 s
  → 每版合计约 **1 分钟**（denoise 0.4 那版另加 5.8 s）。
- 打包 noisereduce 约 20 s（只为做 denoise 对照组）。

## 四、结论

- **denoise 0.4 单独用：没改善**（逐帧均值 −3.2%，噪声级；中位 +6.2%），验收数字几乎不变。
- **protect 0.5 + index 0.75：没改善**（逐帧均值 +14.6% 反而更差），并且**多出 1 个 vocal_guard 断音事件**
  （4.35–5.15 s 的 abrupt_gap）。
- **pitch +7 是唯一变好的一版**：最差 10% 帧 −6.8%、逐帧均值 −3.7%（最低），
  且 vocal_guard 0 事件、5 项验收全 PASS。
- **pitch +7 后低音区帧从 342 → 11**（几乎消失）——与「把音高整体抬离模型不擅长的低区」的思路一致；
  同期成品 bass 60-250 Hz 能量占比 30.33% → 19.16%，sub 20-60 Hz 3.32% → 0.15%，
  频谱质心 +134 Hz。也正因此，p+7 上「低音区平坦度」本身已样本极少（11 帧），只看相对趋势。
- **听感确认**：+7 后「破音好了一点」。

## 五、与既有记录的关系

何广浩 11 月的《宿敌》实测最终用的就是 **pitch +7**：
先用 +12 时出现低音破音，退到 +7 才舒服；并且记录过「**+7 之后低于 200 Hz 的帧几乎消失**」
（原唱 5490 帧 → 只剩 13 帧），与本次 «342 → 11 帧» 的现象一致。

> 该次《宿敌》还试过 denoise + protect 0.5 + index 0.75 一起的组合（在另一首歌、+7 的 15–45 s 段上），
> 本次在同一素材上**分开单改**时这三项都没有单独带来改善；如需完全复刻，可三者同改再测一次。

## 六、复现命令

```bash
# 基准（pitch +3 / protect 0.33 / index 0.3）
python scripts/rvc_convert.py --input clip.wav --voice feiyu_v2 --output-dir out/base/rvc --pitch 3 --protect 0.33 --index-rate 0.3
# 变体（只改 pitch）
python scripts/rvc_convert.py --input clip.wav --voice feiyu_v2 --output-dir out/p7/rvc --pitch 7 --protect 0.33 --index-rate 0.3
# （其余变体：加 --protect 0.5 --index-rate 0.75；或先 denoise.py --strength 0.4 再送 rvc_convert）
```
