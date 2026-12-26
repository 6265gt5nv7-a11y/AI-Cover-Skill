# 变更记录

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
