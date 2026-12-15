# Vocal Lab · 声域

AI 声乐训练实验室：测量 → 解释 → 针对性训练 → 复测。首版为本地浏览器工作室，后续封装 Tauri 桌面端。

## 快速启动
需要 Python 3.11 或 3.12。
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn vocal_lab.api:app --host 127.0.0.1 --port 8765
```
打开 http://127.0.0.1:8765 。允许麦克风权限；关闭混响、自动增益、音高校正，使用耳机播放示范。可录制或上传 PCM WAV（16-bit，最多 30 秒），无需云端密钥。训练历史的分析摘要保存在当前浏览器，可清除；原始录音仅在页面内和分析请求中使用。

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
- 舒适音区限制的音阶计划、音阶试听，暂不做逐音评分。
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
- VocalSense 接口预留；未部署权重时明确返回 unavailable，不生成伪造概率。
- 不做医疗诊断，不根据录音声学指标判断声带结构或肌肉动作。

## 测试
```bash
pip install -r requirements-training.txt
python -m pytest -q
node tests/test_live.mjs
```

见 [设计](docs/architecture.md) 和 [TODO](TODO.md)。本仓库公开，请勿提交个人录音、账号密钥或未经授权的数据。
