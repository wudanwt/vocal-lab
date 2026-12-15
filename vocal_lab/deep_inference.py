"""Opt-in source technique or perceived teacher attributes, never physiological diagnosis."""
import hashlib,json
from pathlib import Path
import numpy as np
import torch
from safetensors.torch import load_file
from scipy.special import softmax
from .deep_features import inputs,VERSION,AXES,LEVELS
from .deep_network import VocalNet
from .sense_features import N_FEATURES

class DeepVocalSense:
    status="experimental"
    def __init__(self,root):
        root=Path(root);meta=root/"metadata.json";weights=root/"weights.safetensors"
        if meta.stat().st_size>1024**2 or weights.stat().st_size>32*1024**2:raise ValueError("artifact too large")
        m=json.loads(meta.read_text())
        if m["schema_version"]!=1 or m["feature_version"]!=VERSION:raise ValueError("model incompatible")
        self.mode=m["mode"];self.labels=m["labels"];self.version=m["model_version"]
        if not isinstance(self.labels,list) or not all(isinstance(x,str) and 0<len(x)<=80 for x in self.labels) or len(set(self.labels))!=len(self.labels):raise ValueError("bad labels")
        if self.mode=="teacher":
            if self.labels!=list(LEVELS) or (m["dataset"],m["license"])!=("private-teacher","private-consented-training"):raise ValueError("bad teacher provenance")
        elif self.mode=="technique":
            if (m["dataset"],m["license"])!=("vocalset11","CC-BY-4.0"):raise ValueError("bad technique provenance")
        else:raise ValueError("bad model mode")
        self.mean=np.array(m["mean"],dtype=np.float32);self.scale=np.array(m["scale"],dtype=np.float32)
        if self.mean.shape!=(N_FEATURES,) or self.scale.shape!=(N_FEATURES,) or not np.isfinite(self.mean).all() or not np.isfinite(self.scale).all() or np.any(self.scale<=0):raise ValueError("invalid normalization")
        self.cal=m["calibration"]
        axes=("technique",) if self.mode=="technique" else AXES
        if set(self.cal)!=set(axes):raise ValueError("bad calibration")
        for c in self.cal.values():
            if not .05<=c["temperature"]<=20 or not 0<=c["threshold"]<=1.01:raise ValueError("bad threshold")
        if hashlib.sha256(weights.read_bytes()).hexdigest()!=m["weights_sha256"]:raise ValueError("weights checksum mismatch")
        self.net=VocalNet(len(self.labels),self.mode)
        state=load_file(str(weights),device="cpu")
        if any(not torch.isfinite(t).all() for t in state.values()):raise ValueError("nonfinite weights")
        self.net.load_state_dict(state,strict=True);self.net.eval()

    def predict(self,wav,exercise_id):
        result={"status":"abstained","model_version":self.version,"task":"source_technique" if self.mode=="technique" else "teacher_perceived_attributes","predictions":[]}
        try:mel,dsp,mask=inputs(wav)
        except (ValueError,OSError,EOFError):return {**result,"reason":"录音不满足实验模型输入要求"}
        with torch.inference_mode():
            z=self.net(torch.from_numpy(mel[None]),torch.from_numpy(((dsp-self.mean)/self.scale)[None]),torch.from_numpy(mask[None]))[0].numpy()
        if not np.isfinite(z).all():return {**result,"reason":"模型输出不可靠"}
        for i,axis in enumerate(("technique",) if self.mode=="technique" else AXES):
            c=self.cal[axis];p=softmax((z if self.mode=="technique" else z[i])/c["temperature"])
            j=int(p.argmax())
            if p[j]>=c["threshold"]:
                result["predictions"].append({"axis":axis,"label":self.labels[j] if axis=="technique" else axis+":"+self.labels[j],"probability":round(float(p[j]),4)})
        if result["predictions"]:result["status"]="experimental"
        result["reason"]="实验性技巧或教师感知属性预测，未验证为实际发声错误或生理状态；未达阈值的项目不输出。"
        return result
