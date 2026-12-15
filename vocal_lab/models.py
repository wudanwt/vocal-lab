"""Explicit opt-in experimental inference; numeric JSON, no executable pickle."""
from typing import Protocol
from pathlib import Path
import json
import os
import numpy as np
from scipy.special import softmax
from .sense_features import features, VERSION, N_FEATURES

class VocalSense(Protocol):
    def predict(self, wav: bytes, exercise_id: str) -> dict: ...

class UnavailableVocalSense:
    status="unavailable"
    def predict(self, wav: bytes, exercise_id: str) -> dict:
        return {"status":"unavailable","model_version":None,"predictions":[],
                "reason":"尚未启用经过评估的实验性演唱技巧模型；声区、共鸣及发声问题诊断尚不可用"}

class BaselineVocalSense:
    status="experimental"
    def __init__(self, artifact):
        if artifact.get("schema_version")!=1 or artifact.get("feature_version")!=VERSION or artifact.get("task")!="source_technique":
            raise ValueError("incompatible model")
        self.labels=artifact["labels"]
        if not isinstance(self.labels,list) or not 2<=len(self.labels)<=40 or len(set(self.labels))!=len(self.labels) or not all(isinstance(x,str) and 0<len(x)<=80 for x in self.labels):
            raise ValueError("invalid labels")
        self.mean=np.asarray(artifact["mean"],float)
        self.scale=np.asarray(artifact["scale"],float)
        self.coef=np.asarray(artifact["coef"],float)
        self.bias=np.asarray(artifact["bias"],float)
        self.temperature=float(artifact["temperature"]);self.threshold=float(artifact["threshold"])
        self.version=str(artifact["model_version"])
        if self.mean.shape!=(N_FEATURES,) or self.scale.shape!=(N_FEATURES,) or self.coef.shape!=(len(self.labels),N_FEATURES) or self.bias.shape!=(len(self.labels),):
            raise ValueError("invalid shapes")
        if not all(np.isfinite(a).all() for a in (self.mean,self.scale,self.coef,self.bias)) or np.any(self.scale<=0) or not .05<=self.temperature<=20 or not 0<=self.threshold<=1.01:
            raise ValueError("invalid model parameters")
        if artifact.get("dataset")!="vocalset11" or artifact.get("license")!="CC-BY-4.0":
            raise ValueError("unapproved provenance")

    def probabilities(self,x):
        return softmax((self.coef@((x-self.mean)/self.scale)+self.bias)/self.temperature)

    def predict(self,wav,exercise_id):
        empty={"status":"abstained","model_version":self.version,"predictions":[],"task":"source_technique"}
        try:p=self.probabilities(features(wav))
        except (ValueError, OSError, EOFError):return {**empty,"reason":"录音质量或时长不符合模型输入要求"}
        i=int(np.argmax(p))
        if not np.isfinite(p).all() or p[i]<self.threshold:
            return {**empty,"reason":"技巧分类置信度不足，暂不判断"}
        return {"status":"experimental","model_version":self.version,"task":"source_technique",
                "predictions":[{"label":self.labels[j],"probability":round(float(p[j]),4)} for j in np.argsort(p)[::-1][:3]],
                "reason":"实验性演唱技巧匹配；非发声正误、共鸣腔体或声区诊断，未在初学者上验证"}

def load_model():
    path=os.environ.get("VOCALSENSE_MODEL")
    if not path or os.environ.get("VOCALSENSE_EXPERIMENTAL")!="1":return UnavailableVocalSense()
    p=Path(path)
    if p.is_dir():
        from .deep_inference import DeepVocalSense
        return DeepVocalSense(p)
    if p.stat().st_size>1024*1024:raise ValueError("model JSON too large")
    return BaselineVocalSense(json.loads(p.read_text(encoding="utf-8")))
