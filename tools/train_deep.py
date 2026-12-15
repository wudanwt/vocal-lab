"""Experimental deep training; held-out singers, safe tensors, independent tasks."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import numpy as np
import torch
from torch.utils.data import Dataset,DataLoader
from safetensors.torch import save_file
from scipy.optimize import minimize_scalar
from scipy.special import softmax,logsumexp
from vocal_lab.deep_features import inputs,VERSION,AXES,LEVELS
from vocal_lab.deep_network import VocalNet,masked_loss
from vocal_lab.annotations import consensus
from tools.train_vocalsense import read_manifest,threshold_for,evaluate

SPLITS=("train","validation","test")

class AudioDataset(Dataset):
    def __init__(self,root,rows,labels,mode):
        self.root=root.resolve();self.rows=rows;self.labels=labels;self.mode=mode
    def __len__(self):return len(self.rows)
    def __getitem__(self,i):
        r=self.rows[i];p=(self.root/r["path"]).resolve()
        if not p.is_relative_to(self.root) or p.stat().st_size>64*1024**2:raise ValueError("invalid audio path/size")
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=r["sha256"]:raise ValueError("checksum mismatch")
        mel,dsp,mask=inputs(raw)
        y=self.labels.index(r["technique"]) if self.mode=="technique" else r["target"]
        return torch.from_numpy(mel),torch.from_numpy(dsp),torch.from_numpy(mask),torch.tensor(y,dtype=torch.long)

def eligible(root,rows):
    # Fail on integrity errors. Only unsupported signal inputs are rejected.
    out=[];rejected=Counter();root=root.resolve()
    for r in rows:
        p=(root/r["path"]).resolve()
        if not p.is_relative_to(root) or p.stat().st_size>64*1024**2:raise ValueError("invalid path or size")
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=r["sha256"]:raise ValueError("checksum mismatch")
        try:inputs(raw)
        except (ValueError,OSError,EOFError):rejected[r["split"]]+=1;continue
        out.append(r)
    return out,dict(rejected)

def collect(model,loader,device,mean,scale):
    model.eval();logits=[];targets=[]
    with torch.no_grad():
        for mel,dsp,mask,y in loader:
            z=model(mel.to(device),((dsp-mean)/scale).to(device),mask.to(device))
            logits.append(z.cpu().numpy());targets.append(y.numpy())
    return np.concatenate(logits),np.concatenate(targets)

def calibrate(z,y,labels):
    if len(y)<10 or set(y)!=set(range(len(labels))):
        return {"temperature":1.,"threshold":1.01,"validation":None}
    def nll(t):
        a=z/t
        return float(np.mean(logsumexp(a,axis=1)-a[np.arange(len(y)),y]))
    t=float(minimize_scalar(nll,bounds=(.1,10),method="bounded").x)
    p=softmax(z/t,axis=1);threshold=threshold_for(p,y)
    return {"temperature":t,"threshold":threshold,"validation":evaluate(p,y,labels,threshold)}

def score(z,y,labels,cal):
    return evaluate(softmax(z/cal["temperature"],axis=1),y,labels,cal["threshold"]) if len(y) else None

def train(root,manifest,out,mode="technique",epochs=10,batch=8,device_name="auto",seed=42):
    if not 1<=epochs<=100 or not 1<=batch<=64:raise ValueError("invalid hyperparameters")
    random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
    device=torch.device(("cuda" if torch.cuda.is_available() else "cpu") if device_name=="auto" else device_name)
    if mode=="technique":rows=read_manifest(manifest)
    else:rows=consensus([json.loads(s) for s in manifest.read_text().splitlines() if s.strip()])
    rows,rejected=eligible(root,rows)
    labels=sorted(k for k,v in Counter(r["technique"] for r in rows if r["split"]=="train").items() if v>=10) if mode=="technique" else list(LEVELS)
    if len(labels)<2:raise ValueError("insufficient train labels")
    parts={s:[r for r in rows if r["split"]==s and (mode!="technique" or r["technique"] in labels)] for s in SPLITS}
    if any(not parts[s] for s in SPLITS):raise ValueError("missing eligible split")
    if mode=="technique" and any(set(r["technique"] for r in parts[s])!=set(labels) for s in SPLITS):
        raise ValueError("class coverage missing")
    if mode=="teacher":
        for axis in range(len(AXES)):
            if not any(r["target"][axis]>=0 for r in parts["train"]):raise ValueError("missing teacher training axis")
    ds={s:AudioDataset(root,parts[s],labels,mode) for s in SPLITS}
    loaders={s:DataLoader(ds[s],batch_size=batch,shuffle=(s=="train"),num_workers=0) for s in SPLITS}
    # Compute DSP normalization using training only.
    feats=torch.stack([d for _,d,_,_ in DataLoader(ds["train"],batch_size=None,num_workers=0)])
    mean=feats.mean(0);scale=feats.std(0,unbiased=False).clamp_min(1e-4)
    net=VocalNet(len(labels),mode).to(device)
    opt=torch.optim.AdamW(net.parameters(),lr=3e-4)
    best=float("inf");state=None;curve=[]
    for ep in range(epochs):
        net.train();total=0.;n=0
        for mel,dsp,mask,y in loaders["train"]:
            y=y.to(device);z=net(mel.to(device),((dsp-mean)/scale).to(device),mask.to(device))
            loss=masked_loss(z,y)
            if loss is None:continue
            opt.zero_grad();loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step()
            total+=loss.item();n+=1
        zv,yv=collect(net,loaders["validation"],device,mean,scale)
        val=masked_loss(torch.from_numpy(zv),torch.from_numpy(yv))
        if val is None:raise ValueError("missing validation labels")
        v=float(val);curve.append({"epoch":ep+1,"train_loss":total/max(n,1),"validation_loss":v})
        if v<best:
            best=v;state={k:x.detach().cpu().clone() for k,x in net.state_dict().items()}
    if state is None:raise ValueError("training failed")
    net.load_state_dict(state)
    zv,yv=collect(net,loaders["validation"],device,mean,scale)
    zt,yt=collect(net,loaders["test"],device,mean,scale)
    calibration={};test={}
    if mode=="technique":
        calibration["technique"]=calibrate(zv,yv,labels);test["technique"]=score(zt,yt,labels,calibration["technique"])
    else:
        for i,axis in enumerate(AXES):
            v=yv[:,i]>=0;t=yt[:,i]>=0
            calibration[axis]=calibrate(zv[v,i],yv[v,i],labels)
            test[axis]=score(zt[t,i],yt[t,i],labels,calibration[axis])
    out.mkdir(parents=True,exist_ok=False)
    weights=out/"weights.safetensors";save_file(state,str(weights))
    meta={"schema_version":1,"feature_version":VERSION,"model_version":"vocalnet-v1","mode":mode,"labels":labels,
          "dataset":"vocalset11" if mode=="technique" else "private-teacher","license":"CC-BY-4.0" if mode=="technique" else "private-consented-training",
          "mean":mean.tolist(),"scale":scale.tolist(),"calibration":calibration,
          "weights_sha256":hashlib.sha256(weights.read_bytes()).hexdigest()}
    report={"mode":mode,"device":str(device),"seed":seed,"epochs":epochs,"batch":batch,"curve":curve,"test":test,"calibration":calibration,
            "rejected":rejected,"split_sizes":{s:len(parts[s]) for s in SPLITS},"manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "limitations":["Central ~4 second log-mel crop plus recording-level DSP; no temporal localization.","Experimental; no independent beginner/device-domain validation.","Teacher labels measure perceived attributes, not anatomy or pathology."]}
    for name,value in (("metadata.json",meta),("evaluation.json",report)):
        (out/name).write_text(json.dumps(value,allow_nan=False,indent=2))
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--mode",choices=["technique","teacher"],default="technique");p.add_argument("--epochs",type=int,default=10);p.add_argument("--batch",type=int,default=8)
    p.add_argument("--device",choices=["auto","cpu","cuda","mps"],default="auto")
    a=p.parse_args();print(json.dumps(train(a.root,a.manifest,a.output,a.mode,a.epochs,a.batch,a.device),indent=2))
if __name__=="__main__":main()
