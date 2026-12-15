# Vocal Lab V0.11 · 本地 Agent 联调交接手册

交接日期：2026-12-15。项目：Vocal Lab / 声域，AI 声乐训练实验室。仓库 wudanwt/vocal-lab，交接目标分支 main（同步后核查实际 HEAD）。这是联调基线，不是正式发布或已训练的识别产品。

## 1. 已核实的代码基线

代码提交 56de49e0ae04309a766a57a7be91223276a6c315；PR #1。CI #24（https://github.com/wudanwt/vocal-lab/actions/runs/49491484381）已完成且 success，四个 job 全部通过：test (3.11)、test (3.12)、deep-smoke、browser-smoke。该证据属于上述代码提交；新增交接文档与 Notebook 分支引用更新后需检查最新 CI。原生桌面编译 workflow 未执行。不要把自动化合成测试当成人声准确率、硬件兼容性、实际模型训练或教学效果证据。

## 2. 本地 Agent 工作原则

从 main 拉取并新建联调分支（如 fix/local-integration）；先检查 git status，保留用户已有改动。不强制重置、不清空个人录音或云盘、不提交密钥、录音、权重或受限数据到公开仓库。默认无需 LLM/GPU/云盘即可跑浏览器工作室。依次打通基础环境、真实硬件、真实语料与模型、二狗、可选模型与桌面端。遇到可复现故障先记录再修复，补回归测试。可独立完成的事项继续完成；只有需要设备操作、账号授权、数据使用权或用户判断时才请求配合。

## 3. 首次启动与测试（macOS 优先）

```bash
git switch main
git pull --ff-only origin main
git switch -c fix/local-integration
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-training.txt
python -m pytest -q
node tests/test_live.mjs
node tests/test_profile.mjs
node tests/test_coach_state.mjs
node tests/test_song.mjs
node tests/test_curriculum.mjs
node tests/test_teacher.mjs
python -m tools.launch_studio
```

Python 3.11/3.12，Node 22。Windows 改用 .venv\Scripts\activate（PowerShell: .venv\Scripts\Activate.ps1）。浏览器地址 http://127.0.0.1:8765，健康检查 /api/health，接口 /docs。无模型时 vocal_sense 应为 unavailable。避免端口冲突。终止启动器会终止其后端。浏览器测试需先关闭占用 8765 的服务；安装 Playwright/Chromium 后运行 python tests/browser_smoke.py。Linux CI 使用 --with-deps；macOS 使用 python -m playwright install chromium。深度测试另装 requirements-deep.txt，运行 python -m pytest -q tests/test_deep.py。

## 4. 项目地图

| 模块 | 代码入口 | 验收重点 |
|---|---|---|
| 声学测量 | vocal_lab/acoustics.py、advanced.py、voice_quality.py | F0、覆盖、削波、实验性共振峰与音质 |
| 实时工作室 | web/index.html、app.js、recorder.js、live.mjs | 设备权限、录音、回听、停止释放 |
| 画像与复测 | web/profile.mjs、profile-studio.js、profile.html | 明确保存、同条件基线、不适门控、导出清除 |
| 课程与教练 | vocal_lab/coach.py、web/coach.html、curriculum.html | 证据、舒适区、休息、真实会话关联 |
| 模型 | vocal_lab/models.py、sense_features.py、deep_features.py、deep_network.py、deep_inference.py | 默认不启用、输入限制、校准、弃权、安全权重 |
| 歌曲与钢琴 | web/song.html、song.mjs、piano.html | 干声、手动对齐、逐音时窗、Web MIDI |
| 发声实验室 | web/anatomy.html、vision.mjs | 二维教学、人工四点口型、摄像头不上传 |
| 教师 | web/teacher.html、annotate.html、vocal_lab/annotations.py | 匿名交换、独立标注、授权 |
| 数据与训练 | training_data/、tools/run_training.py、train_vocalsense.py、train_deep.py | 私有归档、校验、歌手隔离、真实评估 |
| 二狗适配 | vocal_lab/agent_bridge.py、tools/export_coach_tools.py、skills/vocal-coach/ | 服务端密钥、受限工具、同意及失败回退 |
| 桌面 | desktop/README.md、desktop/src-tauri/ | 开发壳编译、真实权限、独立服务 |

## 5. 实机验收顺序

先用合成 WAV 验证上传，再使用耳机与真实麦克风录制干声。关闭混响、AGC、音高校正等处理；确认设备及增益，检查单/双声道 16-bit PCM WAV、8–96 kHz、0.2–30 秒、12 MiB 限制。测试 3 秒舒适长音、静音、削波、轻声、滑音、元音和干扰样本。记录参考音高/测量误差、可靠覆盖率、失败与弃权。不要要求用户强推高音或连续长时间训练。个人画像至少 3 个同条件舒适样本才建立基线；不同设备、元音、目标、力度或来源不得混合。删除画像与删除旧工作室历史、长期课程是分别的操作。

随后检查歌曲参考与用户录音（各不超过 30 秒）的手动时间窗/LRC、移调、偏移、循环回放和缺失片段；检查 88 音键盘及 MIDI，录音逐音测量采用固定窗口，不是自由节奏对齐。检查摄像头开关及页面退出、人工四点标记、匿名教师 JSON 作业交换、课程前后记录关联。所有未实测项目保留待办。

## 6. 真实数据训练（独立环境，可在 Colab 或 CUDA Worker）

先确认私有 Google Drive/Vocal Lab 挂载路径、空间及使用权。归档 VocalSet 1.1 约 2.1 GB，CC BY 4.0；使用 registry.json 的固定链接和 MD5；预留至少 13 GiB scratch。GTSinger 为研究用途候选，不纳入商业训练。不得把歌手演唱技巧标签当成学员错误标签。

```bash
pip install -r requirements-training.txt
python -m tools.run_training --root "/content/drive/MyDrive/Vocal Lab" --scratch /content --prepare-only
# 审核 audit.json、归档布局及标签、20 位歌手和 split 后再运行：
python -m tools.run_training --root "/content/drive/MyDrive/Vocal Lab" --scratch /content
# CUDA 环境另装 deep 依赖：
pip install -r requirements-deep.txt
python -m tools.run_training --root "/content/drive/MyDrive/Vocal Lab" --scratch /content --deep --device cuda
```

本地路径按实际挂载修改；scratch 临时解包会在运行结束清理。每次输出独立时间戳目录，保留 manifest、audit、evaluation.json、权重、依赖版本及归档来源。若归档层级与解析器不符或标签覆盖不足，先修正并审计 manifest；不要跳过校验或将测试集用于调参。首版基线 CPU 足够，深度模型使用 CUDA/MPS/CPU。审核 held-out singer 的 macro-F1、混淆矩阵、coverage、selective accuracy、各类别支持；阈值 1.01 表示全部弃权。仅显式设置 VOCALSENSE_EXPERIMENTAL=1 与 VOCALSENSE_MODEL（基线 model.json 或深度模型目录）后实验启用；无可靠结果保持关闭。教师属性训练需要合法授权录音和独立双教师标注，非真实声区/生理诊断。预训练对照与分离、候选转录见 integration_acceptance.md；均未真实运行。

## 7. 二狗真实联调

框架独立运行，不复制私有源码到公开仓库。先阅读 docs/coach_integration.md。用另一 loopback 端口启动实际运行时，配置独立受限项目、模型及服务端 key。导出工具：
```bash
python -m tools.export_coach_tools --base-url http://127.0.0.1:8765 --output ./local-coach-tools
```
通过运行时 Tool Marketplace 注册两个只读工具，安装 skills/vocal-coach/SKILL.md。服务端环境 VOCAL_AGENT_URL（只允许 loopback HTTP）、VOCAL_AGENT_KEY、VOCAL_AGENT_TENANT、VOCAL_AGENT_PROJECT；不把真实密钥粘贴到仓库或浏览器。优先用 tests/test_agent_bridge.py 的合成证据与 mock 契约检查，再真实请求 /api/coach/explain。验证无 consent 不发送、疼痛/质量不足走规则、超时或不可用返回安全回退。真实 LLM 未联调，语言解释不是权威判定。用户同意前不发送其声学摘要；运行时可能记录或转发数据，需明确告知及限制工具权限。

## 8. 桌面与上线边界

desktop/ 是 Tauri 2 开发壳，不包含 Python sidecar、独立安装器或原生音频驱动。先保留浏览器稳定入口，按 desktop/README.md 编译、测试麦克风/摄像头/Web MIDI；macOS 与 Windows 需分别验收。原生检查 workflow_dispatch 可用于编译，未经实际执行不打勾。当前本地单用户应用无在线租户鉴权，不允许公开绑定或部署到公网。

## 9. 交付标准

本地 Agent 更新 TODO.md 并创建联调记录（建议 docs/LOCAL_INTEGRATION_REPORT.md）：记录 Git SHA、操作系统、Python/Node/硬件、安装与运行命令、真实测试结果、故障及修复、训练数据授权/哈希、实验指标及弃权、实机与二狗证据、剩余阻塞及风险。对每一条标明通过/失败/未执行，区分合成与真实结果。不在未完成数据训练、教师和学员验证及安全审核时宣称能够识别胸声/头声/混声、声带闭合、腔体状态或发声错误；不宣称正式 V1.0 发布。
