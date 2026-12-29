# 验证报告

## v3.4.1

- 使用本机已提供的 224.263 秒立体声 MP3 复现 SoundFile 整曲解码异常。工作室自动切换到 FFmpeg，成功生成 44.1 kHz、9,890,013 帧的音频。原文件未改动。
- 实际运行专业模式、大肥鱼 v2、升 3 个半音、主唱降噪 0.4、柔和伴奏。整曲用时 184.5 秒。WAV 响度 −14.00 LUFS、真峰值 −1.41 dBTP、峰均差 15.12 dB、LRA 3.21 dB、立体声相关系数 0.936，验收通过。导出的 WAV 与 MP3 解码后帧数均与输入一致。
- 初次检测有 6 处短时音量下降，最终人声复查有 5 处。对照原人声，部分音节之间的停顿在换声后更明显。仅对标记区间和尾奏做了抽听，未自动替换片段。未随项目分发演示音频。
- 使用翻唱环境执行 tests/test_audio_prepare.py，4 项通过。覆盖真实 FFmpeg 备用解码与切片、临时文件清理、缺少解码器、失败和超时、正常 WAV 与选段越界。另测工作室进度、模拟流水线和文档命令。

## v3.4.0

- 使用独立的临时作品目录和 17 秒静音 WAV 做浏览器测试，检查实际媒体时间、曲目编号和暂停状态。连续切换工作室、音色库、设置和作品列表，再搜索、排序和查看收藏，播放时间持续前进，曲目编号保持不变。
- 在精修页拖到 4.2 秒后切换 A/B，两版都从相同时间附近继续。试听 1.1–1.8 秒的选区时，播放器在 1.8 秒附近暂停。测试原曲与作品的播放互斥，验证关闭播放器会释放资源。
- 清理其他测试作品未中断播放，将当前测试作品移入回收站会停止播放。桌面及 390 像素宽的浏览器中检查底部控制与翻唱按钮布局。未更改推理逻辑，未新增音频质量评分。

## v3.3.1

- 在本机从旧的标准作品进入「用这首歌继续翻唱」，保持相同原曲、起点、20 秒时长、Juan 音色、音高 −8 和柔和伴奏设置。网页选择专业后提交的任务为 `pro`。运行日志确认先分离主唱和和声，以 0.4 的强度处理主唱，再将 `lead_prep.wav` 送入换声模型。试听报告与作品列表均为专业模式。点击旧版仍显示标准模式。
- 本次专业试听耗时 46.7 秒，响度 −14.01 LUFS，真峰值 −1.40 dBTP，五项验收通过。原标准试听为 −14.00 LUFS、−1.41 dBTP。响度和峰值不能衡量人声自然度，本轮没有新增人工听感评分。未分发音频。
- 在独立浏览器页面模拟缺少 noisereduce，确认专业试听和整曲按钮均不可用，手动切换标准模式后可继续。验证同标签页刷新保留可用的专业模式。
- 模拟流程覆盖专业试听开启和关闭柔和伴奏、复用分轨、多音高仅降噪一次、降噪失败时停止，以及轻量和标准仍不额外降噪。专业整曲通过流程模拟，未重新制作整首。

## v3.3.0

- 浏览器测试使用隔离的临时目录，内含 5 条样例记录和静音 WAV。验证同名分组、展开、筛选、列表播放、收藏、改名、刷新保留、A/B 切换和窄屏显示。测试只选未收藏时，3 项中选中 2 项，保留了已收藏的一项。
- 先移入回收站再恢复，确认批量操作生效。单独彻底删除精修版所依赖的上一个版本时，页面提示并阻止操作。选中完整依赖组后可清理。未对实际用户作品执行删除。
- 使用网页 Python 运行 `tests/test_studio_library.py`，7 项临时目录测试通过。涵盖旧记录、整理信息、恢复后版本关联、共享分轨、删除确认、上传保护、过期批次及文件被占用。此版未改动音频处理算法，未新增推理或人工听感评分。

## v3.2.0

- 下载源实查：本机查询 CUDA 12.8 版 torch 与 torchaudio 的版本清单，默认镜像均未匹配，PyTorch 官方源均列出 2.11.0+cu128。未从空目录重新下载全套依赖。
- 模拟故障：安装恢复测试 7 项通过。覆盖默认源重试、指定源保持不变、失败后不更新配置、跳过不完整环境、重试目录选择，以及进度反馈。用网页环境执行 `python tests/test_install_recovery.py`。流程模拟、文档命令、设备判断、进度测试和 4 项本地接口测试通过。
- 本机复用：RTX 5070 Ti Laptop GPU、PyTorch 2.11.0+cu128，工作室标准模式安装任务约 6 秒完成组件加载及 7 个本地文件的 SHA-256 校验。轻量模式仍使用原有 CPU 环境。专业模式只检查依赖和模型是否齐全。
- 真实推理：标准模式、Quill、K 版处理、17 秒本地片段，完成分离、换声、混音和复查共 38.4 秒。响度 −14.00 LUFS，真峰值 −1.91 dBTP，五项验收通过。该耗时仅代表本次运行。本轮未新增人工听感评分，也未随包分发音频。

## v3.1.2

在本机浏览器中选择大肥鱼，试听 Quill 的已有作品并暂停，确认大肥鱼仍被选中。点击 Quill 的「使用此音色」后，工作室显示 Quill 已选中。无作品的音色未出现试听按钮。未安装音色的入口通过模拟检查，未下载模型。

## v3.1.1

在已有轻量环境且标准、专业组件缺失的电脑上，浏览器验证了模式状态、缺项提示及安装入口。用已有作品切换到专业模式，查看安装选项后返回，再切到轻量模式，Narrator 音色和第 78 秒的试听起点都保留，试听与整曲按钮恢复可用。未下载新组件。标准模式可用、仅专业模式缺少依赖的情形通过逻辑模拟检查。本次未重新进行音频推理。

## v3.1.0

同一台 Windows 电脑、轻量模式、Narrator 升 3 半音、同一首本地音频的 78–98 秒。此前一次用时约 791 秒，分离模型缓存文件写入跨约 716 秒。启用默认分离子进程离线模式后，以空的 Hugging Face 缓存和已安装的本地权重测试，第一次 35.4 秒，浏览器再次试听 44.3 秒。两次均成功生成，响度均为 −14.00 LUFS，立体声相关系数 0.976 和 0.977，超过项目建议上限 0.95，需复听。以上为单机记录，未验证其他设备或整曲的估时精度。

浏览器复测中换声阶段刷新页面，显示已用 16 秒、估算进度 35%，完成后打开 20 秒成品。未重新安装音色或翻唱依赖。

## v3.0.2

在 Windows 中文路径验证首次启动提示。默认端口已有服务时，检查新实例显示的地址、首页和环境接口。使用环境变量 AI_COVER_TEST_PORT 可指定网页测试端口。本次变更不涉及音频算法。

## v3.0.0

- Windows 浏览器实测双击启动，使用已有本地推理环境和授权输入，未重装全部依赖。页面选歌后从 42 秒开始，轻量模式大肥鱼试听 20 秒，−14.00 LUFS、−1.43 dBTP。
- 同一服务实跑轻量模式 17 秒试听及连音新版本，Quill 整曲 103.71 秒，−14.01 LUFS、−1.40 dBTP。整曲检出两处可能断点，留待人工复听。
- 以两份对齐的 17 秒人声运行异常回退与歌词对齐，均未触发替换。仅验证运行路径，未证明纠音效果。
- 本地服务测试覆盖页面资源、同源检查、环境状态、作品记录和 WAV 范围读取。未验证全新电脑的联网安装或网页 Standard / Pro 真实推理。

## v2.4.0

- 模拟与单元测试通过。Standard、Lite、L 三条流程构建成功，25 条文档命令通过参数解析，精修、音色预设和人声检查共 11 项单元测试通过。
- 本地真实推理复用同一首歌已有的 Standard 分轨，使用 feiyu_v2 升 3 半音。完成 17 秒 L 试听及 103.71 秒整曲换声、移调、单字减弱、整句连音、延音和混音。未重跑分离，未对其他歌曲和音色进行听感验证。
- 整曲响度 −14.01 LUFS，真峰值 −1.40 dBTP，峰均比 15.33 dB，立体声相关系数 0.755。五项母带检查通过。精修后另行检测主唱，有两处音量骤降待听审，未自动回退。
- 人工试听确认的是此前逐句手调的版本。通用版自动估计延音周期，尚未由用户确认与手调版听感一致。

## v2.3.0

### 分享包复测

在新解压目录执行，使用本机已有的 Python 3.11 环境，AI_COVER_MODELS_DIR 指向已有模型目录。无需复制旧代码或运行缓存到 ZIP。依赖版本示例为 torch 2.11.0、transformers 5.27.1、onnxruntime 1.32.0、soxr 1.2.0。此环境与安装器的部分锁定版本不同。

- 真实试听使用本地音频第 42 秒起的 15 秒，Lite 分离、自然女声预设选择 Quill、换声、人声检查和混音成功，产出 preview.wav 和 trial_report.json。
- 运行 test_pipeline_dryrun、test_docs、test_voice_presets、test_vocal_guard、test_cpu、test_limiter_compat、test_gpu_detect 七个测试脚本，全部通过。文档测试检查了 22 条命令的参数。
- 自检核对了五组风格预设对应的音色文件及中文识别模型的 SHA-256。ZIP 不含模型，首次使用须按 START_HERE.md 安装。

### 功能与边界

- 实际运行采用 Windows、Python 3.11 和本机已有的 CPU 环境。短试听使用 Quill，另测了大肥鱼 v2、Boyish、Juan 与 Narrator。中文识别模型用于按字对齐。
- 人工试听中，整段响度与峰值合格的版本仍有局部杂音。以可信干声对照检查后，系统对同一首歌的两个窗口回退了共 1.6 秒，区域外干声逐采样不变。详见[复测记录](docs/VOCAL_GUARD.md)。
- 脚本测试覆盖风格选择、手动覆盖、异常标记和回退。Lite 与 Standard 的 dry-run 只验证流程命令。新版尚未完成同一素材的 Standard 对照、跨曲泛化与全新设备首装验证。
- 下方 v2.2 记录保留原测试环境和范围，不能作为新版的测试成绩。

## 验证报告 v2.2 Final（VERIFICATION）

本报告严格区分四类记录：

- **【真实运行】**：本轮在本机实际执行命令/推理并得到结果
- **【模拟】**：dry-run、测试桩、故障注入等，不代表真实推理
- **【历史记录】**：早期版本实测过、本轮未重复（版本/代码差异处已注明）
- **【未验证】**：本轮未执行，如实列出

## 环境

- 开发机：Windows 11 x64；NVIDIA RTX 5070 Ti Laptop 12 GB（GPU 环境 Python 3.11，torch 2.11.0+cu128）
- 全新 CPU 环境：Python 3.11.18 venv，torch **2.11.0+cpu** / torchaudio **2.11.0+cpu**（锁定版本）
- 独立 core 环境：仅 requirements-core（numpy 2.4.6 / scipy / soundfile / pyloudnorm / pedalboard 0.9.26）
- 网络：中国大陆普通网络；huggingface.co 当时不可达，hf-mirror.com / ModelScope / 阿里 PyPI / 阿里 cu128 可达

## 一、本轮五项修复的验证

### 1. 音色导入安全（voices.py）【真实运行】

- 敌意检查点（含 `__reduce__` 可执行类，填充至通过大小门槛）：`voices.py import` 返回 **退出码 2**，
  **未创建音色目录**、**无 `.import_*` 暂存残留**、**未进入推荐列表**（推荐模块 `all_voices()` 检查）。
- 正常 RVC 检查点：返回 **退出码 0**、目录存在、**进入推荐列表**、文件为**副本而非硬链接**
  （`os.path.samefile` 为 False）、元数据含 `verified=weights_only=True` 与 `model_sha256`。
- 测试脚本：`tests/test_safe_load.py`（断言退出码/目录/暂存/推荐列表/副本属性，而非警告文本）→ PASS。
- 说明：`voices.py` 不再有自动降级 weights_only=False 的路径；校验发生在原文件、入库之前。

### 2. 文档测试（test_docs.py）【真实运行】

- 新机制：保留文档原始参数，设置 `AI_COVER_SELFTEST=1`，各 CLI 完成真实 argparse 解析后打印
  namespace 并以 0 退出（不安装、不下载、不推理）。覆盖 4 份必需文档 + MODES.md 的代码块、行内命令、
  反斜杠续行与多行命令。
- 结果：**13 条唯一命令全部 PASS**（doctor/install deps/models/wheels/offline-install、recommend、
  voices import、trial、pipeline、make_test_song 等）。
- 已修正 START_HERE「doctor 支持 --mode auto」：改为 doctor 使用 `--scope`，执行脚本默认 `--mode auto`。

### 3. GPU 自动判断（_paths.py / doctor.py）【真实运行】

- `physical_nvidia_gpu()` 与 `torch_cuda_available()` 分离；安装阶段（deps/models/wheels）用物理显卡，
  推理阶段（pipeline/trial）用当前解释器 CUDA。
- 场景「存在 NVIDIA GPU、安装的是 CPU 版 PyTorch」：全新 CPU venv 实测
  `physical_nvidia_gpu=True, torch_cuda_available=False`；
  `resolve_mode(auto, infer)=lite`、`resolve_mode(auto, install)=standard`；
  `pipeline --mode auto --dry-run` 实际选择 lite（stages 含 separate_lite.py）→ PASS
  （`tests/test_gpu_detect.py`）。
- doctor 同时打印「物理 NVIDIA GPU / 当前解释器 CUDA 可用」两行以及两种建议。

### 4. 离线安装说明【真实运行】

- 文档原样命令：`python scripts/install.py wheels --mode lite --platform win_amd64 --python-version 311 --out wheels`
  （未写 `--torch`）→ 实测按 lite 自动选 CPU 后端；修复传递依赖额外拉取 torch 2.15 的问题后，
  快照只含 **torch-2.11.0 / torchaudio-2.11.0**（86 文件 / 406 MB）。
- 文档原样命令：`python scripts/install.py offline-install --wheels wheels --mode lite` 在干净副本中 →
  rc=0；离线 venv 实测 `torch 2.11.0+cpu / torchaudio 2.11.0+cpu`，numpy/soundfile/pedalboard/faiss/demucs/onnxruntime 均可导入。
- 同时修复：`uv venv --seed` 会联网从 pypi.org 取 seed 包（国内不可达导致失败，本轮真实遇到）。
  现改为无网络创建 venv + `ensurepip` 离线引导 pip，实测成功。

### 5. Demucs 首次下载【真实运行】

- 新来源经真实测试：`https://hf-mirror.com/anchor-flux/demucs-htdemucs/resolve/main/htdemucs.th`
  ——大小 **84,141,911 字节**，SHA-256 **8726e21a…faa8b4** 与官方一致；仓库标注 **license: mit**；
  本机国内网络下载 38.4 s。
- manifest 中 demucs 来源顺序：hf-mirror → Hugging Face → Meta 官方（dl.fbaipublicfiles.com，当时不可达）。
- 干净目录首次使用实测：空 `models/assets` + `install.py models --mode lite --ids demucs-htdemucs --prefer-mirror`
  → 从 hf-mirror 下载 80.2 MB，30 s，SHA-256 verified，rc=0。
- 随包评估：MIT 许可允许再分发；但权重 84 MB、课程平台大小限制未知，且已经存在可达国内镜像，
  **v2.2 维持不随包**（ZIP 仍不含任何权重与依赖）。

## 二、测试脚本全量结果【真实运行】

| 脚本 | 环境 | 结果 |
|---|---|---|
| tests/test_cpu.py（真实混音+五门验收） | core venv | PASS：−14.0 LUFS，真峰值 −6.15 dBTP，crest 报告项 10.0 dB |
| tests/test_pipeline_dryrun.py | 系统 Python 3.14 | PASS（standard + lite 两种命令链） |
| tests/test_fetch.py | 系统 Python（真实网络） | PASS（HEAD 回退、无 Range 回退、坏 SHA 清理、全断网失败、manifest 镜像断言） |
| tests/test_docs.py | 系统 Python 3.14 | PASS（13 条命令真实 argparse） |
| tests/test_limiter_compat.py | core venv + 伪 pedalboard | PASS（降级 shim 逐级删参数，且不冒充真峰值限制器） |
| tests/test_safe_load.py | 全新 CPU venv（torch） | PASS（敌意拒绝、正常入库、副本非硬链） |
| tests/test_gpu_detect.py | 全新 CPU venv | PASS（物理 GPU + CPU torch → infer=lite / install=standard） |

## 三、真实音频推理【真实运行】

| 素材 | 环境/模式 | 结果 |
|---|---|---|
| CC-BY 4.0 真实人声 20 s 片段（snowflake《Happy Holidays ccMixter!》（ccMixter，Attribution 4.0）；截取 10–30 s） | 全新 CPU venv，`--mode auto`（→lite） | PASS：−14.02 LUFS，真峰值 −1.05 dBTP，五门验收 PASS |
| 12 s CC0 合成歌（`tools/make_test_song.py`） | GPU 环境，`--mode auto`（→standard） | PASS：−14.0 LUFS，真峰值 −4.75 dBTP |
| 同 20 s 真实人声（干净复制目录、空 models 下载、空 torch 缓存） | 全新 CPU venv，lite | 见「四、干净环境首次流程」 |

> 真实人声素材授权：ccMixter 条目 #71571，作者 snowflake，**Attribution 4.0 (CC BY 4.0)**，
> https://ccmixter.org/files/snowflake/71571 ；仅用于本次测试，未随包分发。

## 四、干净目录 / 无模型缓存首次使用流程【真实运行】

在包副本（robocopy 排除 assets 与 .venv）中，使用全新 CPU venv（torch 2.11.0+cpu）与空 `models/assets`：

1. `doctor --scope lite` → rc=2，明确列出 contentvec / rmvpe / demucs 缺失。【真实运行】
2. `install.py models --mode lite --ids demucs-htdemucs --prefer-mirror` → 从 hf-mirror 下载 80.2 MB，
   30 s，SHA-256 verified，rc=0。【真实运行】
3. 复制其余模型后，把 `TORCH_HOME` 指向**空缓存目录**运行 `pipeline --mode auto` 20 s 真实人声 →
   **PASS：−14.05 LUFS，真峰值 −1.03 dBTP**；separate_lite 自动把 assets 里的 demucs 权重复制进空缓存
   （运行后缓存目录出现 955717e8-8726e21a.th），未访问任何境外站点。【真实运行】
4. ZIP 解压副本（无模型）上运行 dry-run / 文档审计 / fetch / CPU 混音 / limiter / GPU 检测 → 见「六」。

## 五、历史记录（本轮未重复）

- v2.1：全新 venv 首次安装（install.py deps --mode lite --torch cpu，阿里镜像，torch 2.11.0+cpu）；
  wheel 快照 84 文件 504 MB 与 offline-install 通过。
- v2.0：263 秒整曲 GPU 全流程（−14.01 LUFS，五门 PASS）；深圳/网络连通性实测（阿里/清华/hf-mirror/ModelScope）。
- v1.0/v2.0：各模型 SHA-256 首次下载校验；Lite 合成 30 s demucs CPU 13.9 s、RVC 30s CPU 11.2 s、12s 合成 Lite 真跑。

## 六、交付包自检

- 名称 `AI-Cover-Skill-v2.2-Final.zip`（0.53 MB / 249 文件）；正斜杠条目、顶层 `AI-Cover-Skill/` 文件夹；
  无权重、无 .venv、无测试产物、无个人路径。
- 解压副本（系统 Python 3.14，零依赖）实测：dry-run（standard+lite）PASS；文档审计 13 条 PASS；
  doctor 无模型 rc=2；GPU 判定（无 torch + 物理 GPU）infer=lite / install=standard、pipeline auto=lite PASS；
  独立 core venv：CPU 混音 PASS、limiter shim PASS；真实网络：fetch 5 项 PASS。【真实运行】
- 测试脚本 7 个全部包含；主要文档：START_HERE.md、SKILL.md、README.md、VERIFICATION.md、CHANGELOG.md、
  docs/QUICKSTART_CN.md、docs/MODES.md；锁文件 7 个（含 torch-lock-cpu / torch-lock-cu128）。
- 解压副本已包含 `tests/` 下 7 个测试脚本与 `tools/make_test_song.py`。

## 七、未验证事项

1. Linux / macOS 全链路（仅 Windows 11 实测）。
2. Windows NVIDIA CUDA 的**全新从零安装**（v2.2 未重复；GPU 侧用已有 cu128 环境实跑 Standard 12 s）。
3. 学生机首次下载 1.7 GB 级 MSST 模型（本机已有；下载器仅以小文件与 demucs 84 MB 验证）。
4. 离线 wheels 的 cu128 分支（仅验证了 CPU/lite 分支）。
5. 真实人声/合成素材的音色听感评估（仅验证管道与五门验收指标）。
6. 在真实 WorkBuddy / VS Code Agent 宿主中的端到端操作（仅验证 CLI 与文档）。
