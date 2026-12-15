# AGENTS.md — Vocal Lab 本地开发与联调

本项目为 V0.11 联调基线。首读 README.md、TODO.md、docs/LOCAL_AGENT_HANDOFF.md、docs/integration_acceptance.md。按交接手册 P0→P1 执行，默认优先 macOS 浏览器工作室；在 main 最新版本上创建独立分支。不要重复已经存在的模块。先复现再修复并增加回归测试。

- Python 3.11/3.12，Node 22；安装 requirements-training.txt，启动 python -m tools.launch_studio，默认 127.0.0.1:8765。
- 测试 python -m pytest -q，以及 tests/test_*.mjs。深度学习另装 requirements-deep.txt；浏览器 smoke 需 Playwright Chromium，并确保 8765 空闲。
- 实际数据和 checkpoint 仅保存在私有挂载目录；确认授权、校验、歌手隔离，禁止泄漏测试集。没有权重或验证失败时不输出伪造预测。
- 录音只反映声学表现；不把技巧标签或频谱直接当作生理/医学诊断或错误识别。舒适度优先，疼痛停止，不自动升高音域。
- 禁止把用户数据、账号、密钥、原始音频、私有模型和未授权数据提交到公开 GitHub。保持本地绑定；不绕过用户许可或授权。真实二狗运行时须独立受限、服务端密钥、显式同意。
- 不强制重置工作树、覆盖用户改动或删除数据。若本机环境不可用，明确记录未执行原因而非伪造通过。测试完成后同步 TODO 与联调报告，注明真实证据和剩余阻塞。
