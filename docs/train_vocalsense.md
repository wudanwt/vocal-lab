# VocalSense baseline training

Mount the private Drive folder or use a local root. The public repository contains no credentials or private folder IDs. Download is ~2.1 GB; extraction requires local disk space.

```bash
pip install -r requirements-training.txt
export VOCAL_ROOT="/content/drive/MyDrive/Vocal Lab"
python -m tools.fetch_dataset --root "$VOCAL_ROOT"
python -m tools.extract_vocalset --archive "$VOCAL_ROOT/01_Raw_Datasets/Commercial_Candidates/vocalset11/VocalSet11.zip" --output /content/vocalset11
python -m tools.build_manifest --root /content/vocalset11 --output "$VOCAL_ROOT/02_Processed/vocalset11.jsonl"
python -m tools.train_vocalsense --root /content/vocalset11 --manifest "$VOCAL_ROOT/02_Processed/vocalset11.jsonl" --output "$VOCAL_ROOT/04_Checkpoints/baseline-v1"
```

Before training inspect the actual directory hierarchy and per-singer/per-label counts. The build_manifest parser has not been verified against the full archive. Split is deterministic and isolated by singer. Do not select classes or tune thresholds based on held-out test results. Report rejection counts and source coverage; retain evaluation.json with the model. If validation cannot reach target selective accuracy and coverage, threshold 1.01 means always abstain. A baseline uses CPU; GPU is not required.

Run experimental inference only after inspecting validation and test metrics:
```bash
VOCALSENSE_EXPERIMENTAL=1 VOCALSENSE_MODEL="$VOCAL_ROOT/04_Checkpoints/baseline-v1/model.json" python -m uvicorn vocal_lab.api:app --host 127.0.0.1 --port 8765
```
This is a recording-level source technique classifier. Model scores are not estimates of anatomical resonance, actual register, breath support or singing quality. Real novice recordings and teacher labels are required for the next model family. No actual model shipped or trained by this commit. Attribution: Julia Wilkins, Prem Seetharaman, Alison Wahl, Bryan Pardo, VocalSet, https://doi.org/10.5281/zenodo.1442513 (CC BY 4.0).
