"""Local frozen Wav2Vec2 representation comparison; no downloadable or deployed model."""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path
import numpy as np
from vocal_lab.sense_features import features,read_audio
from tools.train_vocalsense import read_manifest,fit

def experiment(root,manifest,out,encoder,device="cpu"):
    import torch
    from transformers import Wav2Vec2FeatureExtractor,Wav2Vec2Model
    if not encoder.is_dir():raise ValueError("Provide a trusted local encoder directory with safetensors")
    weights=sorted(encoder.glob("*.safetensors"))
    if not weights:raise ValueError("Safetensors required")
    extractor=Wav2Vec2FeatureExtractor.from_pretrained(str(encoder),local_files_only=True)
    if extractor.sampling_rate!=16000:raise ValueError("Expected 16 kHz model")
    net=Wav2Vec2Model.from_pretrained(str(encoder),local_files_only=True,use_safetensors=True,trust_remote_code=False).eval().to(device)
    rows=read_manifest(manifest);data=[];rejected=Counter();root=root.resolve()
    for row in rows:
        p=(root/row["path"]).resolve()
        if not p.is_relative_to(root) or p.stat().st_size>64*1024**2:raise ValueError("bad audio path or size")
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=row["sha256"]:raise ValueError("checksum mismatch")
        try:
            dsp=features(raw);x=read_audio(raw)
        except (ValueError,OSError,EOFError):
            rejected[row["split"]]+=1;continue
        # Single recording, no padding, central at most eight seconds.
        start=max(0,(len(x)-128000)//2);x=x[start:start+128000]
        a=extractor(x,sampling_rate=16000,return_tensors="pt").input_values.to(device)
        with torch.inference_mode():z=net(a).last_hidden_state[0].cpu().numpy()
        v=np.r_[dsp,z.mean(0),z.std(0)]
        if not np.isfinite(v).all():raise ValueError("nonfinite features")
        data.append((row,v))
    model,report=fit(data)
    # Same accepted recordings for fair DSP comparison. Artifacts are experimental and not loadable by current runtime.
    _,baseline=fit([(r,v[:48]) for r,v in data])
    model["feature_version"]="wav2vec2-dsp-experiment-v1";model["model_version"]="frozen-encoder-experiment-v1"
    report.update({"baseline_same_records":baseline,"rejected":dict(rejected),"manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),
                   "encoder_files":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in weights},
                   "deployment":"not_supported","encoder_license":"operator must verify exact local revision and license; no production approval"})
    out.mkdir(parents=True,exist_ok=False)
    (out/"experimental-head.json").write_text(json.dumps(model,allow_nan=False))
    (out/"evaluation.json").write_text(json.dumps(report,allow_nan=False,indent=2))
    return report

def main():
    p=argparse.ArgumentParser()
    for a in ("root","manifest","output","encoder"):p.add_argument("--"+a,type=Path,required=True)
    p.add_argument("--device",choices=["cpu","cuda","mps"],default="cpu")
    a=p.parse_args();print(json.dumps(experiment(a.root,a.manifest,a.output,a.encoder,a.device),indent=2))
if __name__=="__main__":main()
