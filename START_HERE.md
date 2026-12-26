# START_HERE（给没参与开发的同学，1 分钟上手）

## 1. 怎么解压

右键 `AI-Cover-Skill-v2.2-Final.zip` → 全部解压。得到一个 `AI-Cover-Skill` 文件夹，里面就是整个技能包。
**不要**在网盘/聊天窗口里直接"预览"，先解压到本地磁盘。

## 2. 怎么在 Agent 里打开

- **VS Code**：文件 → 打开文件夹 → 选 `AI-Cover-Skill`；在 Copilot/Agent 面板里对话即可。
- **WorkBuddy**：新建会话 → 添加/选择本地文件夹 `AI-Cover-Skill`。
- 打开后 Agent 会自动（或按你要求）阅读 `SKILL.md`，那是给 Agent 看的操作手册。

## 3. 第一条发给 Agent 的指令

> 阅读 SKILL.md，先运行 `python scripts/doctor.py --json doctor_report.json` 自检，
> 然后告诉我：我的电脑建议用哪个模式、缺哪些依赖和模型、预计要下载多少。先不要安装任何东西，等我说开始。

（记得把"先不要安装"改成你想要的，默认规则是：**安装依赖和下载模型前必须经你确认**。）

## 4. 普通电脑选什么模式

| 你的电脑 | 模式 | 说明 |
|---|---|---|
| 没有独立显卡（大部分笔记本/办公机） | **Lite** | CPU 跑，建议翻唱片段 ≤90 秒 |
| 有 NVIDIA 显卡（GTX 16 系及以上） | Standard | 整曲，质量最好 |
| 拿不准 | 先跑 doctor | doctor 用 `--scope` 指定任务范围（core/separation/rvc/lite/all）；各执行脚本默认 `--mode auto` 自动选 |

## 5. 大约要下载多少

| 模式 | 总量（约） |
|---|---|
| Lite | **≈1.1 GB**（torch CPU 0.2 GB + 依赖 0.15 GB + 模型 0.53 GB + demucs 权重 0.08 GB + 音色 ~0.1 GB） |
| Standard | **≈4.4 GB**（torch cu128 2.6 GB + 模型 1.7 GB + 音色 ~0.1 GB） |

## 6. 下载不了怎么办

1. 依赖（pip）下不动：`install.py deps` 已默认走阿里云镜像，仍不行换清华镜像
   （见 QUICKSTART_CN.md）。
2. 模型下不动：`install.py models --prefer-mirror` 走 hf-mirror 国内镜像（demucs 权重也已改用 hf-mirror 国内源）；还不行就
   按 `models/README.md` 的"方式 B"在手机/别的电脑上下载后**手动放进** `models/assets/`。
3. 想完全离线：在有网的机器上执行 `python scripts/install.py wheels --mode lite --platform win_amd64 --python-version 311 --out wheels` 打依赖 wheel 包（lite 模式自动打包 CPU 版 torch），
   连同 `models/assets/` 一起拷到目标机，再执行 `python scripts/install.py offline-install --wheels wheels --mode lite`。
   （注意：本 ZIP 本身不含模型与依赖，**不是完全离线包**。）

## 其他

- 没有歌曲素材：`python tools/make_test_song.py --out test_song.wav`（合成测试歌，CC0）。
- 模型文件说明、许可与 SHA-256：`models/manifest.json`；第三方许可：`THIRD_PARTY_NOTICES.md`。
- 不需要任何 API Key；生成物仅供个人学习自用。

