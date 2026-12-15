# VocalSense data pipeline

## Storage
Mount Google Drive in Colab (drive.mount('/content/drive')) or Google Drive desktop client. Select the private Vocal Lab root, never commit personal folder IDs, recordings, or credentials to this public repository.

```bash
python tools/fetch_dataset.py --root "/content/drive/MyDrive/Vocal Lab"
```

VocalSet 1.1 archive (~2.1 GB) selected instead of 1.2's ~6 GB duplicate organizational variants. Verify published checksum before extraction. Inspect ZIP member names and size; extract only the singer-organized tree to local scratch, never use unsafe paths. Then run:
```bash
python tools/build_manifest.py --root /path/to/singer-organized --output "/content/drive/MyDrive/Vocal Lab/02_Processed/vocalset11.jsonl"
```

Manifest layout is a candidate until verified against actual archive. Inspect counts per technique and split; revise parser if upstream layout differs. Split by singer, not clip; SHA-256 deduplication; reject conflicting identical files. Preserve held-out singers until final evaluation.

## Annotation
Teacher-provided samples must record consent, device, task, target note/vowel, intentional technique, perceived acoustic quality, uncertainty, before/after pairing, annotator identity (pseudonymous), and source/license. Separate technique recognition from coaching-quality assessment. No inference of physical cavity, injury or muscular action from labels.

## Licenses
VocalSet: Wilkins, Seetharaman, Wahl, Pardo, DOI 10.5281/zenodo.1442513, CC BY 4.0. GTSinger: https://huggingface.co/datasets/GTSinger/GTSinger, CC BY-NC-SA 4.0; research-only pending scope and derivative review. Do not mix into commercial model. No data has been downloaded by this commit.
