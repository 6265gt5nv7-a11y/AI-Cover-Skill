# 把 K 和 L 用到另一首歌

先选一段有换气、转音和伴奏的 15–30 秒片段。用已获授权的音频和已安装的音色。下面的秒数仅演示换算，每首歌重新听选。每次输出到新目录。

## 先听 K，再比较 L

```bash
python scripts/trial.py --input song.wav --style 可爱憨厚 --mode standard --start 12 --duration 17 --finish k --out-dir out/k01
python scripts/trial.py --input song.wav --style 可爱憨厚 --mode standard --start 12 --duration 17 --finish l --legato 4:9 --out-dir out/l01
```

K 在 close 混音基础上动态减弱伴奏高频，给主唱留出空间，轻微柔化主唱。K/L 使用专用均衡参数，替代预设均衡。可以换成已安装的 `--style 自然` 等音色重新试听。若原本就偏暗，去掉精修参数作对照。

L 在 K 基础上，取对齐的原唱主声部，按目标调移调，保留连续气声、节奏和转音，按换声音轨匹配频谱包络，再淡入淡出。选区内可能听到原唱音色或串音。若要求只使用转换后的人声，选 K。移调时 L 需要支持 rubberband 的 FFmpeg。原唱咬字不清时可另看[歌词辅助纠音](LYRIC_REPAIR.md)。

## 把试听时间换成整曲时间

试听起点是第 12 秒，试听中 4–9 秒对应整曲 16–21 秒。每个时间点都加 12，包括延音的中间点。不要把分秒写法当成秒数，1 分 05 秒应填 65。

```bash
python scripts/pipeline.py --input song.wav --style 可爱憨厚 --mode standard --finish l --legato 16:21 --soften 23.2:23.7 --sustain 25:25.4:26.1 --out-dir out/full01
```

| 参数 | 怎么选 |
| --- | --- |
| `--legato 起点:终点` | 选 0.5–30 秒的完整乐句，两端留少许过渡。L 至少指定一句。 |
| `--soften 起点:终点` | 选突出或发硬的单字，减弱音量和高频。 |
| `--sustain 起点:稳定段终点:收尾点` | 先选至少 0.15 秒稳定元音，再指定收尾点。总长至多 6 秒。替换选区内的声音，不延长整首歌，避开下一个字。检测不到稳定周期时重新选择。 |

各参数可重复，区间不能重叠，相邻时间点至少间隔 0.08 秒。仅用减弱或延音时可配 K。先用同一音色、同一调和同一分离模式比较。Standard 开启精修时会进一步分离和声，Lite 的主唱可能混入和声。

检查试听候选目录或整曲目录里的 `finish/finish.json`，可查看实际参数。人声异常检查及参考干声回退在精修前执行，L 可能重新改变回退过的选区。整曲验收只测音频指标，仍需试听选区前后是否自然。
