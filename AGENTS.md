# 项目协作规则

- 先读 SKILL.md，确认输入音频和音色已获授权。默认用 tools/make_test_song.py 生成测试素材。
- 保留原始音频，输出使用新目录。安装依赖、下载模型前说明体积和位置。
- 提交前检查暂存区，排除密钥、个人路径、聊天日志、模型及用户音频。
- 修改流程后运行 python tests/test_pipeline_dryrun.py 和 python tests/test_docs.py。分别记录模拟测试、真实推理和人工试听结果。
