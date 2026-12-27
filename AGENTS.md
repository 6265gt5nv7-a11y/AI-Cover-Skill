# 项目协作规则

- 先读 SKILL.md，确认输入音频和音色已获授权。默认用 tools/make_test_song.py 生成测试素材。
- 保留原始音频，输出使用新目录。安装依赖、下载模型前说明体积和位置。
- 提交前检查暂存区，排除密钥、个人路径、聊天日志、模型及用户音频。
- 修改流程后运行 python tests/test_pipeline_dryrun.py 和 python tests/test_docs.py。分别记录模拟测试、真实推理和人工试听结果。

## 本机配置（实测，Windows x64 / Python 3.13 / 无 NVIDIA GPU）

这台机器跑 Lite 需要先设 5 个环境变量（模型/缓存指向 F 盘；其他机器按自己路径改）：

```
AI_COVER_MODELS_DIR=F:\proma-ai-cover\models\assets
TORCH_HOME=F:\proma项目\AI-Cover-Skill\cache\torch
HF_HOME=F:\proma项目\AI-Cover-Skill\cache\hf
HF_HUB_OFFLINE=1
SSL_CERT_FILE=C:\Program Files\Git\usr\ssl\certs\ca-bundle.crt
```

- `AI_COVER_MODELS_DIR` / `TORCH_HOME` / `HF_HOME`：模型权重、torch hub 缓存、HF 缓存全部落到 F 盘（`separate_lite.py` 会把权重复制到 `TORCH_HOME/hub/checkpoints/`，不指 F 盘会多占 C 盘 80 MB）。
- `HF_HUB_OFFLINE=1`：**实测分离 326 s → 30 s**（省掉 demucs 启动时连 huggingface.co 抓 htdemucs.yaml 的 5 次重试，推理本身两次都是 14 s）。
- `SSL_CERT_FILE`：**不设会 `certificate verify failed: certificate has expired`**（Python 自带的证书库问题），指向 Git 自带的 ca-bundle.crt 即可通过，路径因机器而异；本机 `hf-mirror.com`/`pypi.org` 可用，`huggingface.co` 超时。
- 模型目录必须是纯 ASCII 路径（faiss 的 C++ FileIOReader 读不了中文路径），否则 index 检索会降级（实测：中文路径 index 加载失败 → 移到 ASCII 路径后 ntotal 10132 成功）。
