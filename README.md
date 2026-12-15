# Vocal Lab · 声域

AI 声乐训练实验室：测量 → 解释 → 针对性训练 → 复测。当前 V0.11 为本地综合联调基线：浏览器工作室已通过自动化测试，Tauri 2 开发壳已提交但尚未完成原生编译及打包。

**本地 Agent 接手入口**：[AGENTS.md](AGENTS.md) · [中文联调交接手册](docs/LOCAL_AGENT_HANDOFF.md) · [TODO](TODO.md)。

代码基线 `56de49e` 的 [CI #24](https://github.com/wudanwt/vocal-lab/actions/runs/49491484381) 四项任务全部通过（Python 3.11/3.12、deep-smoke、Chromium browser-smoke）。真实数据、模型精度、硬件和二狗运行时仍待验证。

## 快速启动
需要 Python 3.11 或 3.12。
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m tools.launch_studio
```
打开 http://127.0.0.1:8765 。允许麦克风权限；关闭混响、自动增益、音高校正，使用耳机播放示范。可录制或上传 PCM WAV（16-bit，最多 30 秒），无需云端密钥。训练历史的分析摘要保存在当前浏览器，可清除；原始录音仅在页面内和分析请求中使用。

## v0.11 综合联调准备
- `python -m tools.launch_studio`：本地后端启动及浏览器工作台；录音输入设备选择（浏览器权限与实机待验）。Tauri 2 开发壳见 [desktop](desktop/README.md)，未打包安装器。
- /teacher.html：匿名训练摘要文件交换、教师手工审核及评语导出；非多用户在线平台。
- `tools.run_training`：挂载 Drive 后下载、校验、解包、分组审计、基线/可选深度模型训练。
- 可选本地预训练 Wav2Vec2 冻结编码器对照实验、Demucs 分离、faster-whisper 时间戳候选、FFmpeg 片段转换。
- 这些外部模型处理脚本尚未用真实数据执行；不宣称自动歌词对齐、分离质量或模型识别准确率。见 [本地联调指南](docs/integration_acceptance.md)。

## v0.10 教学实验室、长期计划与智能体代理
- /anatomy.html：交互式二维声道教学示意，本地摄像头和人工四点口型像素比例观测，无自动识别。
- /curriculum.html：本地四周 12 次课程，关联两个真实同条件画像会话，不自动增加音域。
- /coach.html：显式同意后可将最小声学摘要提交到配置的本地 Agent Runtime，实验解释与规则建议分离。默认未启用；真实运行时尚未联调。
- 设置 VOCAL_AGENT_URL（仅 loopback）和 VOCAL_AGENT_KEY；使用独立受限 runtime 项目，模型配置由 runtime 管理。不要暴露公开服务。

## v0.9 歌曲实战与练声钢琴
- /song.html：用户提供参考和演唱干声（30 秒内 PCM WAV），手动句段/已有 LRC 时间戳，偏移和移调校正、逐句基频比较、片段循环与慢速回听。
- /piano.html：88 音 MIDI 键、合成参考音、可选 Web MIDI、舒适音区限制、固定时窗逐音测量。
- 修复主体 CSS 丢失，增加静态页面 smoke tests；真实麦克风、MIDI、歌词自动对齐、人声分离与时间伸缩仍待验证。
- 真实训练数据/模型权重未生成；当前歌声分析不是自动评分或教学诊断。

## v0.7 VocalCoach 与课程计划
- 本地规则教练：用户主动提交最近保存记录的最小声学摘要，返回证据编号和受限建议。
- 短时六步骤课程，舒适音区约束、参考音试听、休息门控和手动完成/停止。
- /coach.html；只读、无持久化的 HTTP 工具，独立 Agent Runtime 对接描述导出及 VocalCoach Skill。
- 未接通真实智能体服务或 LLM，课程页面不会自动核验录音完成。见 [教练集成](docs/coach_integration.md)。

## v0.6 VocalProfile 与基础纠正闭环
- 本地单人画像：主动保存声学摘要，确认舒适音域、设备/增益、元音及力度条件。
- 同条件最近 20 个有效舒适样本的稳健基线（至少 3 次）；已观测音高范围不是完整或安全音域。
- 根据长音音准/稳定度生成低风险纠正任务、同条件复测及量化变化；不适优先停止，质量不足弃权，不自动提高音域。
- 画像可导出和清除，不保存原始音频。旧版工作室历史独立管理。浏览器单档案，尚无多用户、加密、跨设备同步。
- 访问 /profile.html；详见 [个人训练闭环](docs/profile_training.md)。

## v0.5 VocalSense 深度模型与教师标注
- 64 维 log-mel 时间序列 + 48 维 DSP 特征、轻量 Transformer、独立技巧与五轴教师感知属性模式。
- 掩码损失处理不确定与缺失标签，严格教师一致性、同意记录、歌手隔离；验证校准和独立测试。
- Safetensors 权重与 JSON 元数据，默认关闭推理；教师标注台 /annotate.html 本地导出 JSONL。
- 深度模型从零训练，不含预训练权重；尚未真实数据训练、验证或上线。见 [深度训练](docs/deep_training.md)。

## v0.4 VocalSense 基线训练框架
- 版本化 48 维 DSP 特征、录音级技巧分类、训练集标准化、验证集温度缩放及弃权阈值、独立测试评估。
- 安全 ZIP 解包、数据哈希/歌手泄漏检查、JSON 数值权重（不加载 pickle）。
- 默认关闭模型推理；仅经用户设置 VOCALSENSE_EXPERIMENTAL=1 与 VOCALSENSE_MODEL 路径启用实验分类。
- 尚未下载真实数据或训练真实模型；合成测试不代表识别准确率。见 [训练流程](docs/train_vocalsense.md)。

## v0.3 专业声学与数据准备
- Praat HNR、CPP 实验估计及弃权（不是 CPPS）。
- 舒适音区限制的音阶计划、音阶试听（v0.9 已补充固定时窗逐音测量）。
- VocalSet 固定版本下载、MD5 校验、数据授权登记、歌手隔离 manifest 工具。参见 [数据流程](docs/data_pipeline.md)。
- 大型数据和真实录音存私有 Drive；本提交没有下载数据或训练模型。

## v0.2 声学实验室
- 录音中本地实时音高预览（约 120 ms 刷新；实际延迟未实测）。
- 实验性 LPC F1/F2/F3、频谱重心、高频能量比、未校正 H1-H2；高 F0 或削波时弃权部分/全部指标。
- 颤音候选频率与幅度、音高突变及周期性间断定位，点击回听。
- 相同训练、目标、来源的有效记录数值对比；设备与元音一致性由用户确认。
- 不将上述指标解释为共鸣腔体、声区、气息或声带闭合的直接证据。尚无真实人声验证。

## MVP
- 音高曲线、目标长音偏差（cent）、音高稳定度、相对振幅、发声时长、削波质量提示。
- 胸声、头声、混声、哼鸣、气息、换声和元音训练：课程引导已提供；**尚不具备经过验证的声区或共鸣分类**。
- 个性化舒适目标音高、钢琴式合成参考音、录音回放、同训练条件复测和本地历史。
- VocalSense 基线及深度模型训练/推理框架已实现；未部署真实权重时明确返回 unavailable，不生成伪造概率。
- 不做医疗诊断，不根据录音声学指标判断声带结构或肌肉动作。

## 测试
```bash
pip install -r requirements-training.txt
python -m pytest -q
node tests/test_live.mjs
node tests/test_profile.mjs
node tests/test_coach_state.mjs
node tests/test_song.mjs
node tests/test_curriculum.mjs
node tests/test_teacher.mjs
# Optional deep-model and browser integration checks:
pip install -r requirements-deep.txt
python -m pytest -q tests/test_deep.py
pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

见 [设计](docs/architecture.md) 和 [TODO](TODO.md)。本仓库公开，请勿提交个人录音、账号密钥或未经授权的数据。
