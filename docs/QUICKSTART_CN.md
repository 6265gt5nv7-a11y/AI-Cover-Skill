# 首次使用教程（中文）

面向大学 Agent 课程：用 WorkBuddy / VS Code Agent 在**自己的电脑**上复用本技能。
目标环境：中国大陆普通网络，不保证能访问 GitHub/Hugging Face，不保证有独立显卡。

## 第 0 步：解压并放进技能目录

```
AI-Cover-Skill/
├─ SKILL.md        ← 先让 Agent 读这个
├─ README.md
├─ scripts/        ← 所有执行代码
├─ models/         ← manifest.json + assets/（权重落位，解压后为空）
├─ third_party/    ← 随包的 MSST / Applio 推理代码（MIT）
├─ docs/           ← MODES.md（模式说明）等
└─ tools/          ← make_test_song.py 合成测试素材
```

## 第 1 步：自检（只读，安全）

```bash
python scripts/doctor.py --json doctor_report.json
```

它会告诉你：操作系统、Python 版本、有没有 NVIDIA 显卡、缺哪些依赖、缺哪些模型、
以及建议用哪种模式。**各脚本默认 `--mode auto`：推理时按当前解释器 CUDA 是否可用选模式；安装时按物理显卡选 CPU/cu128 依赖。**

## 第 2 步：安装（会联网下载，请先征得用户同意）

```bash
python scripts/install.py deps --mode auto     # 按显卡自动选 lite/standard，装到包内 .venv
```

依赖默认使用 `locks/` 里的锁定版本（实测组合），pip 默认走阿里云镜像；
网络差可加 `--pip-mirror https://pypi.tuna.tsinghua.edu.cn/simple/`。
装完后一律用包内解释器执行，例如（Windows）：

```bash
.venv\Scripts\python.exe scripts\doctor.py --json doctor_report.json
```

## 第 3 步：下模型（只下当前模式需要的）

```bash
python scripts/install.py models --mode auto --voice feiyu --prefer-mirror
```

- 只下当前模式必要模型（Lite 含 demucs 权重；Standard 含 kim/karaoke），音色必须显式 `--voice`。
- `--prefer-mirror`：hf-mirror.com 国内镜像优先，官方源兜底。
- 完全离线：见 `models/README.md`，把文件手动放进 `models/assets/` 对应路径。

## 第 4 步：选音色与音高

```bash
python scripts/recommend.py --requirements '{"gender":"female","style":"dark"}' --json rec.json
# 把歌的人声喂进去，得到 pitch 建议（按整段音域分布计算，不只中位音高）
python scripts/recommend.py --source 人声.wav --json rec.json
```

自己手上的合法 RVC 模型也可以导入（先下载到本地文件，再导入，绝不直接执行远程内容）：

```bash
python scripts/voices.py import --pth 某音色.pth --index 某音色.index \
    --name 我的音色 --gender female --lang zh --style 温柔 --license 自用
```

## 第 5 步：先试听 20 秒，再出整曲

```bash
# 一个音色做一段 20 秒试听（15-30 秒）
python scripts/trial.py --input 歌.wav --start 60 --duration 20 \
    --voices feiyu --pitch 7 --out-dir trials/run1 --json trials/run1/trial.json

# 满意后出整曲（--mode auto 自动按显卡选模式）
python scripts/pipeline.py --input 歌.wav --out-dir out/song1 \
    --voice feiyu --pitch 7 --mode auto --json out/song1/report.json
```

成果在 `out/song1/master.wav`，五门验收与模型 SHA 溯源在 `report.json`。

## 没有歌曲素材？

用自带的合成测试歌（CC0）：

```bash
python tools/make_test_song.py --out test_song.wav
```

> 注意：合成素材只能验证管道通不通，听不出音色好坏。

## 常见问题

| 问题 | 答案 |
|---|---|
| 装了依赖但脚本报缺模块 | 用 `.venv` 里的 python 跑：`.venv\Scripts\python.exe scripts\doctor.py`（Windows） |
| 下载到一半断了 | 再跑一遍会自动续传；损坏文件会被 SHA-256 校验拦下并重下 |
| 没有 GPU 能整曲吗 | 能但很慢；Lite 模式建议片段 ≤90 秒 |
| 50 系显卡 CUDA 报错 | 必须 cu128 轮子；`install.py deps --mode standard` 已默认走阿里 cu128 镜像 |
| 模型哪里来的 | 见 `models/manifest.json`：来源/版本/大小/SHA-256；不随包分发，各自许可见 THIRD_PARTY_NOTICES.md |

## 授权提示

词曲版权归原作者；音色权重按各自许可（大肥鱼自用不可商用等）。生成物仅供学习自用。

