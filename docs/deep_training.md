# VocalSense deep experiments (v0.5)

Install `requirements-deep.txt` on your GPU machine or Colab. Select CUDA, CPU or MPS explicitly if needed. Data root and manifest come from the verified v0.4 pipeline; keep output on private Drive, not public GitHub.

```bash
pip install -r requirements-deep.txt
python -m tools.train_deep --mode technique --root /content/vocalset11 --manifest "$VOCAL_ROOT/02_Processed/vocalset11.jsonl" --output "$VOCAL_ROOT/04_Checkpoints/deep-technique-v1" --device auto --epochs 10 --batch 8
```

The lightweight Transformer is trained from scratch. Central ~4s log-mel crop plus recording-level DSP; not a segment detector. Training uses only train data for normalization/weights, validation for epoch and temperature/threshold, test for final reporting. Avoid repeated test-based tuning. A threshold of 1.01 always abstains.

## Teacher workflow
Open /annotate.html in local studio. Provide consented audio, pseudonymous IDs and a preassigned singer split. Each teacher independently exports JSONL; combine files in private storage. Metadata hash is checked against audio. At least two independent annotators per sample; exact agreement per axis is retained, all other axes masked. Use v2 schema; no automatic conversion from old positive quality axes. Training consent must be verified outside the UI. For model training:
```bash
python -m tools.train_deep --mode teacher --root /private/teacher_audio --manifest "$VOCAL_ROOT/03_Annotations/teacher-v2.jsonl" --output "$VOCAL_ROOT/04_Checkpoints/deep-teacher-v1" --device auto
```
Teacher axes are perceived breathiness, strain, discontinuity, vowel unclear, and nasality. These may be intentional stylistic choices. No anatomy, correctness, or medical labels. Teacher and source technique models are independent; use distinct output directories.

## Experiment deployment
```bash
VOCALSENSE_EXPERIMENTAL=1 VOCALSENSE_MODEL="$VOCAL_ROOT/04_Checkpoints/deep-technique-v1" python -m uvicorn vocal_lab.api:app --host 127.0.0.1 --port 8765
```
Model directory contains metadata.json, weights.safetensors and evaluation.json. Inference verifies weight checksum; deployment is opt-in, CPU by default. No trained checkpoint is included. Review per-axis coverage, class support, selective accuracy, subgroup performance and teacher agreement before any release. This turn does not download datasets, run real training, or validate on learners.
