# 变更记录

## v2.0（2026-12）

### P0 工程修复
1. install.py：torch/torchaudio 拆成两个独立 pip 参数（不再拼接成一个字符串）。
2. fetch.py：首个 URL 的 HEAD 失败后自动尝试后续来源；全部失败走纯流式下载。
3. install.py：`--prefer-mirror` 改为调整顺序（镜像优先、官方兜底），不再替换原始 URL。
4. fetch.py：新增 Range 探测；服务器不支持 Range 时回退单连接整文件下载。
5. install.py/fetch.py：已存在模型必须 SHA-256 校验通过才跳过；校验失败自动清理损坏文件与 .chunks 缓存并重下。
6. 新增 `locks/`：从实际运行环境提取的依赖锁定文件（core/separation/rvc/lite/optional + torch 说明）。
7. mix_master.py：pedalboard ≥1.0 移除 `BrickwallLimiter` 时自动回退到 `Limiter`（兼容 shim）。
8. 新增 requirements-lite.txt（demucs）与 requirements-optional.txt（noisereduce）。
9. doctor.py：按任务范围（core/separation/rvc/lite/all）区分必要依赖、可选模型与退出码（0/1/2），新增 --hash 全量校验与模式建议。
10. install.py deps 默认创建包内 `.venv`，不污染系统 Python。
11. 移除 `--trusted-host` 默认行为，TLS 校验默认开启（仅 `--insecure` 显式关闭）。
12. ZIP 改用 Python zipfile 打包，条目统一正斜杠。

### P1 中国大陆环境
- 默认 pip 走阿里镜像（可换清华）、cu128 轮子默认阿里 pytorch-wheels 镜像。
- manifest 增加 version 字段；`install.py check-network` 实测各镜像与模型源连通性。
- `install.py wheels` 支持按平台/设备离线打包（含 torch cu128），`offline-install` 从快照安装。
- 新增 Lite/Standard/Pro 三种模式；doctor 依据 GPU 推荐模式；`install.py models` 只下当前模式必要模型（音色必须显式 `--voice`）。
- 新增 `separate_lite.py`（demucs，CPU 短片段）；docs/MODES.md 记录各模式下载量/内存/显存/实测耗时。

### P2 Agent 音色能力
- 新增 `voices.py`：本地音色库 list/import/info/remove（只接受本地文件，不自动下载执行第三方模型）。
- recommend.py：支持结构化 requirements JSON（自然语言由宿主 Agent 解析）；音域建议改用 p10/p50/p90 分布与覆盖度；本地导入音色优先；--json 输出。
- 新增 `trial.py`：多音色 × 多 pitch 的 15–30 秒试听对比 + trial_report.json。
- pipeline.py：--mode/--retries/--json；报告含五门验收结果、SHA 溯源与各阶段耗时。

### P3 跨平台
- SKILL.md 重写：决策规则、确认机制、试听优先、有限重试、JSON 化输出。
- docs/QUICKSTART_CN.md 中文首次使用教程。
- tools/make_test_song.py：CC0 合成测试素材生成器（随包分发）。

### P4 测试与交付
- 见 VERIFICATION.md（v2 实测矩阵与未验证项）。

## v1.0（2026-12 初版）
分离（kim/karaoke）→ RVC 换声 → 移调 → 混音母带 → 五门验收 + 音色推荐；模型清单与手动导入。
