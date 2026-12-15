# Integration and acceptance checklist

See [中文本地 Agent 联调交接手册](LOCAL_AGENT_HANDOFF.md) for prioritized tasks, evidence requirements, and actual verification status. CI #24 on 56de49e passed; native compilation and real hardware/model/runtime verification remain open.

## 1. Local studio
```bash
pip install -r requirements-training.txt
python -m tools.launch_studio
```
Use browser microphone permission, select dry input, verify no clipping, keep hardware monitor/headphones separate. Verify recording, upload, reference playback, profile opt-in, task retest, curriculum links, song comparison, Web MIDI, camera start/stop, teacher packet exchange and export/delete. Local browser app, no native binary or monitoring driver. A Tauri 2 development shell is available in desktop/README.md; the Python service must run separately. Native compilation/installer and hardware verification remain open. Never expose unauthenticated local service to LAN.

## 2. Private training data
Mount Google Drive in Colab or via local sync and use actual mounted path:
```bash
pip install -r requirements-training.txt
python -m tools.run_training --root "/content/drive/MyDrive/Vocal Lab" --scratch /content --prepare-only
```
Archive is pinned VocalSet11.zip (2.1 GB, CC BY 4.0; DOI 10.5281/zenodo.1442513). Inspect 20-singer manifest, class/split distributions, source layout and duplicates. Full run repeats verified archive reuse, extracts into temporary scratch, writes timestamped manifest and checkpoint folders:
```bash
python -m tools.run_training --root "/content/drive/MyDrive/Vocal Lab" --scratch /content
pip install -r requirements-deep.txt
python -m tools.run_training --root "/content/drive/MyDrive/Vocal Lab" --scratch /content --deep --device cuda
```
No GTSinger commercial training. Do not treat technique labels as learner errors. No actual data downloaded by this commit. Scratch extracted audio is removed at exit; archive, manifest, weights and report remain private.

## 3. Pretrained comparison
Install requirements-encoder.txt. A candidate is facebook/wav2vec2-base-960h, Apache 2.0 model card (https://huggingface.co/facebook/wav2vec2-base-960h). Operator reviews exact revision, source and license and downloads trusted safetensors/config/preprocessor to local directory. Re-extract verified archive to scratch and use manifest from the same version:
```bash
python -m tools.pretrained_experiment --root /path/to/audio --manifest /path/to/manifest.jsonl --encoder /path/to/local-model --output /private/experiments/encoder1 --device cuda
```
Speech-pretrained encoder may not generalize to singing. Report matched-record DSP baseline, holdout metrics and coverage. Experimental head not deployable via existing API.

## 4. Song prep
Use only audio you have permission to process. Install Demucs in a separate compatible environment from its official project (https://github.com/facebookresearch/demucs); initial weight download may be needed. The optional CLI runs locally:
```bash
python -m tools.song_prepare separate --source /path/song.wav --output /path/stems --device cpu
python -m tools.song_prepare clip --source /path/stems/htdemucs/song/vocals.wav --output /path/clip.wav --start 0 --seconds 20
```
Requires FFmpeg for clip conversion. For optional transcription install requirements-song.txt and trusted local CTranslate2 Whisper model:
```bash
python -m tools.song_prepare transcribe --source /path/clip.wav --output /path/candidates.json --model-dir /path/local-whisper --language zh
```
Transcription is unverified candidate text/timestamps, not forced alignment; manually review, enter into VocalSong or prepare LRC. Separated vocals are estimated stems, not true dry vocals; don't use for physiological inference or compare against dry teacher data without validation.

## 5. Agent runtime
Configure isolated local runtime on a different port with restricted tools and no shell/file access. Register descriptors from tools.export_coach_tools, install skill, configure server-side model. Set VOCAL_AGENT_URL and VOCAL_AGENT_KEY in environment, never commit credentials. Test synthetic evidence before any personal summary. The request may be stored by agent and forwarded to model provider; UI requires explicit consent. Rule output remains authoritative; model text not validated automatically.

## 6. Release gate
CI synthetic and API tests are necessary but insufficient. Validate real audio pitch/formants against references, holdout technique model accuracy and coverage, independent learners and teachers, MIDI/camera/browser device compatibility, no accidental mic/camera persistence, privacy and authorization, real runtime calls, installer builds on each platform. No claim of tested native packaging, live voice coach, actual automatic anatomical identification, or validated learning outcomes.
