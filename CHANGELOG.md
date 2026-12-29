# 变更记录

## v3.4.1

- 修复部分 MP3 可以试听但读完整首时失败的问题。SoundFile 报解码错误后，自动用本机 FFmpeg 读取临时音频，再沿用原有切片、重采样和混音流程。
- 工作室显示切换解码器的进度。缺少 FFmpeg 或备用解码失败时给出处理建议。后续环节报错时显示实际所处的步骤。

## v3.4.0

- 作品列表、音色库和精修页共用底部播放器。切换页面、搜索、筛选或整理其他作品时保持播放进度。
- 点击播放器曲名可回到对应作品。原曲与翻唱作品交替播放，精修页可拖动进度、比较 A/B 和试听选区。
- 适配窄屏布局，给底部控制和任务进度留出空间。

## v3.3.1

专业模式的 15–30 秒试听与整曲都先分离主唱和和声，再对主唱降噪。关闭「柔和伴奏」也会执行降噪。试听按钮、进度和结果页会显示处理模式，专业组件缺失时可手动切换模式。旧作品保留实际制作时的模式。

## v3.3.0

- 「我的作品」支持同名歌曲分组、搜索、筛选、时间排序、列表试听、收藏和重命名。
- 支持批量管理、只选未收藏、回收站恢复和确认后彻底删除。清理前会检查精修版本的依赖关系，保留上传原曲。

## v3.2.0

- 修复标准模式安装时重复指定下载源的问题。默认镜像失败后自动尝试官方源，网页显示重试阶段。
- 网页按模式选择运行环境，先独立安装并加载依赖，校验模型后再切换。中断或失败时保留原配置，支持返回可用模式或重试。
- 命令行安装和离线包准备共用下载源切换逻辑。显式指定的源保持不变。

## v3.1.2

音色库区分「使用此音色」「试听作品」和「下载音色」，标出当前使用的音色。试听本机作品时显示音色和文件名，支持暂停。

## v3.1.1

模式与音色选择处显示安装状态。缺组件时在工作室内列出缺项，提供已就绪的配置和安装入口，试听、整曲按钮不会自动跳到环境设置。专业模式的预览按实际使用的标准模式检查依赖。

## v3.1.0

- 试听和整曲增加阶段进度、预计耗时、超时提示和刷新恢复。按同机近期成功记录校准用时范围。
- 轻量模式下，默认 HTDemucs 分离子进程使用离线模式，避免为已安装的分离模型重复联网。显式安装仍可下载。
- 网络暂时断开时，页面重试查询进度，不重复提交生成任务。

## v3.0.3

移除第三方歌曲下载引导，补充输入素材、音色许可和公开展示说明。保留历史实测数据、素材出处与试听评价表。翻唱算法未变。

## v3.0.2

- 将中文安装提示移至独立文件，修复部分 Windows 电脑双击启动时窗口闪退的问题。
- 默认端口被占用时，在 7865 至 7875 中选择可用端口。服务就绪后再打开浏览器，启动窗口显示实际地址。

## v3.0.1

新增「请先阅读.txt」和「智能体使用与二次开发指南.md」，将网页启动说明移到前面。本次仅更新文档，翻唱引擎保持 v3.0.0。

## v3.0.0

新增声屿本地网页、Windows 启动器、按需安装、五音色选择、片段试听、整曲生成、作品历史和波形精修。支持 A/B 切换、返回上版、备用干声回退与中文歌词纠音。原有 CLI 保留。

## v2.4.0

新增可选的 K 柔和混音和 L 整句连音，支持局部减弱与延音。试听和整曲共用参数与处理模块。Standard 试听开启 K/L 时单独处理和声。原有用法默认不启用精修。

## v2.3.0

- 新增 Quill、Boyish、Juan、Narrator 与大肥鱼 v2 的音色预设，短试听和完整流程均支持按风格选择。
- 支持复用分轨、控制起点和混音参数，修复 Windows 中文路径下的索引加载。
- 新增按字比较的中文歌词工具、可选模型下载和人声异常报告。用户提供可信干声后可局部回退。
- 更新首次使用指南与回归测试。

## v2.2 Final（2026-12）— 最后一次交付修复

### 1. 音色导入安全（voices.py）
- 导入流程改为「先校验、后入库」：默认用 weights_only=True 安全加载原文件并检查 RVC 字段；
  失败返回退出码 2、不创建音色目录、不留暂存目录；绝不降级 weights_only=False。
- 导入文件一律复制（不再硬链接），复制后复核 SHA-256；暂存目录原子改名落位。
- 元数据记录 model_sha256 与 verified="weights_only=True"。
- tests/test_safe_load.py 重写：断言退出码、音色目录不存在、无暂存残留、未进入推荐列表；
  正常模型断言目录存在、进入推荐、为副本（非硬链接）、元数据已记录校验。

### 2. 文档测试（test_docs.py）
- 改为保留原始参数的真实 argparse 校验：通过 AI_COVER_SELFTEST=1（脚本解析完参数即打印
  namespace 并以 0 退出，无副作用），覆盖代码块、行内代码与反斜杠续行；共检查 13 条唯一命令。
- 修正 START_HERE 中"doctor 支持 --mode auto"的错误描述（doctor 实际用 --scope）。
- 所有 CLI 脚本加入 selftest 早退钩子；重依赖仍保持延迟导入，裸 Python 也可校验 --help。

### 3. GPU 自动判断（_paths.py / doctor.py）
- 拆分为 physical_nvidia_gpu()（硬件）与 torch_cuda_available()（当前解释器）。
- 安装阶段（deps/models/wheels）用物理 GPU 决定 CPU/cu128；推理阶段（pipeline/trial）用
  torch.cuda.is_available() 决定 lite/standard；doctor 同时打印两种建议。
- 新增 tests/test_gpu_detect.py：覆盖"有 NVIDIA GPU 但装的是 CPU 版 PyTorch"的场景。

### 4. 离线安装说明
- `install.py wheels` 默认 `--torch auto`：按模式/硬件解析（lite→cpu，standard/pro→cu128）。
- START_HERE/README 中的离线命令改为实测过的完整命令（含 --platform/--python-version/--out
  与 offline-install --wheels ... --mode lite）。

### 5. Demucs 首次下载
- 新增经实测的国内镜像来源：hf-mirror.com/anchor-flux/demucs-htdemucs/htdemucs.th
  （84,141,911 字节；下载 38.4s；SHA-256 与官方一致；仓库标注 license: mit）。
- manifest 中 demucs 按 hf-mirror → Hugging Face → Meta 官方排序；未编造镜像。
- 随包分发评估：MIT 许可允许，但权重 84 MB 且课程平台大小限制未知，维持不随包；
  ZIP 仍不含任何权重（见 VERIFICATION）。

### 6. 测试与文档
- 全量测试 7 个脚本：test_cpu、test_pipeline_dryrun、test_fetch、test_docs、
  test_limiter_compat、test_safe_load、test_gpu_detect。
- 真实人声短片段：CC-BY 4.0 素材（snowflake《Happy Holidays ccMixter!》（ccMixter，Attribution 4.0））
  20 秒片段在全新 CPU venv 上完成 Lite 翻唱（−14.02 LUFS，−1.05 dBTP）。
- 重新执行打包、解压一致性、干净目录/无缓存首次流程检查；VERIFICATION.md 按
  【真实运行】【模拟】【历史记录】【未验证】四类如实标注。

## v2.1（2026-12）— 最终交付修复

### 一、审查问题修复
1. **mix_master BrickwallLimiter 兼容**：降级 shim 按参数集逐级尝试（lookahead_ms 不存在则只传 threshold_db/release_ms），并新增 _HAS_TRUE_PEAK_LIMITER 标志——降级时明确不是 true-peak 限幅器，不再虚假描述；新增 tests/test_limiter_compat.py 模拟旧版 Limiter 验证；CPU 混音测试复跑通过（真实峰值由 verify_mix 复核）。
2. **依赖锁定为默认**：install.py deps 默认使用 locks/（--no-locks 可关）；Windows CPU 与 Windows NVIDIA CUDA 组合分别在 locks/torch-lock-cpu.txt / torch-lock-cu128.txt 中固定并可追溯来源。
3. **CPU torch 固定版本与来源**：torch==2.11.0、torchaudio==2.11.0（PyPI/阿里镜像；备选官方 cpu 索引）；离线 wheels 与在线安装版本一致。
4. **模式统一**：pipeline/trial/install 默认 --mode auto（无 GPU→lite，有 GPU→standard），与 doctor 的"建议模式"同一套判定（_paths.resolve_mode）。
5. **voices.py 安全加载**：--verify 改用 torch.load(weights_only=True)，失败只告警、绝不回退到 weights_only=False；新增 tests/test_safe_load.py（敌意 pickle 被拒、正常 RVC 通过）。Applio 运行时本身即 weights_only=True；MSST 权重加载需 weights_only=False，但由 manifest SHA-256 门禁。
6. **SKILL.md 命令修正**：doctor --json 补输出路径；trial/pipeline 示例补 --out-dir；所有脚本 --json 统一为"写入路径"。
7. **命令参数审计**：新增 tests/test_docs.py 自动抽取四份文档中的 python 命令并 --help 校验（16 条全过）；工具脚本的 soundfile/soxr 导入移到 parse_args 之后，裸 Python 也能 --help。
8. **venv 一致性**：doctor 检测到包内 .venv 且当前解释器不同时提示正确路径；install 输出复查命令；文档统一用 .venv\Scripts\python.exe。

### 二、中国大陆网络
- **demucs 权重纳入 manifest**（demucs-htdemucs，84,141,911 字节，SHA-256 8726e21a…），install.py models --mode lite 显式下载；separate_lite.py **不再隐式从境外站点下载**，缓存缺失时给出可操作的手动导入说明。
- 未编造任何国内镜像；demucs 仅标注官方源。国内可用源（阿里/清华 PyPI、阿里 cu128、hf-mirror、ModelScope）均经 check-network 实测。
- 明确区分：在线安装包（ZIP+网络）、离线依赖快照（install.py wheels 产出 504 MB / 84 文件，已实测 offline-install）、模型资源（manifest 下载或手动导入）。文档明确 ZIP 不是完全离线包。
- 三处文档（SKILL/README/MODES）下载量数据统一：Lite ≈1.1 GB，Standard ≈4.4 GB；耗时统一引用实测。

### 三、音色搜索决策（写入 SKILL.md §4.7）
本地推荐为空时：有搜索能力的宿主按需求搜索可信来源并给出 来源/授权/模型类型/兼容性/下载方式；无搜索能力则如实告知并请求用户提供本地文件；禁止虚构；用户确认后再导入；先短片段试听再整曲。

### 四、交付体验
- 新增 ZIP 根目录 START_HERE.md（解压/打开/首条指令/模式选择/下载量/下载失败处理）。
- SKILL.md 保留为 Agent 入口，无需 API Key。

### 五、验收与顺带修复
- 全新 venv 首装（锁定版本）实测：torch 2.11.0+cpu 等全部从阿里镜像装成；期间发现并补上 rvc 依赖缺失的 onnxruntime/onnx（已入 requirements-rvc.txt 与锁文件）。
- 修复 audio_post.py 导入位置回归（load_stereo 使用模块级 sf/np/soxr）。
- 修复 make_test_song.py 在时长非 4 秒整数倍时的越界 bug。
- 修复 doctor 对任务范围外必需模型误报错误的问题。
- 详见 VERIFICATION.md。

## v2.0（2026-12）
- P0 工程修复（torch 参数、fetch HEAD/Range/损坏清理、锁文件、shim、doctor 范围、venv、TLS、zip 正斜杠）。
- P1 国内环境（镜像、连通检测、离线 wheels、三模式、按需下载、耗时表）。
- P2 音色能力（voices.py、结构化需求、音域分布推荐、trial 试听、有限重试、JSON）。
- P3 跨平台文档（SKILL 重写、中文教程、合成测试素材）。

## v1.0（2026-12 初版）
分离（kim/karaoke）→ RVC 换声 → 移调 → 混音母带 → 五门验收 + 音色推荐；模型清单与手动导入。
