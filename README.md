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

## MVP
- 音高曲线、目标长音偏差（cent）、音高稳定度、相对振幅、发声时长、削波质量提示。
- 胸声、头声、混声、哼鸣、气息、换声和元音训练：课程引导已提供；**尚不具备经过验证的声区或共鸣分类**。
- 个性化舒适目标音高、钢琴式合成参考音、录音回放、同训练条件复测和本地历史。
- VocalSense 接口预留；未部署权重时明确返回 unavailable，不生成伪造概率。
- 不做医疗诊断，不根据录音声学指标判断声带结构或肌肉动作。

## 测试
```bash
python -m pytest -q
```

见 [设计](docs/architecture.md) 和 [TODO](TODO.md)。本仓库公开，请勿提交个人录音、账号密钥或未经授权的数据。
