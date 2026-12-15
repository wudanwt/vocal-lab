"""Train a recording-level baseline on licensed, singer-isolated source technique labels."""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import softmax, logsumexp
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, confusion_matrix, accuracy_score
from vocal_lab.sense_features import features, VERSION

SPLITS=("train","validation","test")
def read_manifest(path):
    rows=[json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()]
    groups={};hashes=set()
    for r in rows:
        if r["dataset"]!="vocalset11" or r["license"]!="CC-BY-4.0":raise ValueError("unapproved data provenance")
        if r["split"] not in SPLITS:raise ValueError("invalid split")
        if r["singer"] in groups and groups[r["singer"]]!=r["split"]:raise ValueError("singer leakage")
        groups[r["singer"]]=r["split"]
        if r["sha256"] in hashes:raise ValueError("duplicate recording hash")
        hashes.add(r["sha256"])
    if set(groups.values())!=set(SPLITS):raise ValueError("missing split")
    return rows

def extract(root,rows):
    root=root.resolve(); data=[]; rejected=Counter()
    for r in rows:
        p=(root/r["path"]).resolve()
        if not p.is_relative_to(root):raise ValueError("path escapes dataset root")
        if p.stat().st_size>64*1024*1024:raise ValueError("unexpected archive member size")
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=r["sha256"]:raise ValueError("audio checksum mismatch: "+r["path"])
        try:x=features(raw)
        except (ValueError,OSError,EOFError):
            rejected[r["split"]]+=1;continue
        data.append((r,x))
    return data,dict(rejected)

def threshold_for(probs,y,min_accuracy=.80,min_coverage=.20):
    scores=probs.max(axis=1);pred=probs.argmax(axis=1)
    for t in np.r_[np.arange(.40,1,.05),1.0]:
        mask=scores>=t
        if mask.sum()>=10 and mask.mean()>=min_coverage and np.mean(pred[mask]==y[mask])>=min_accuracy:
            return float(t)
    return 1.01

def evaluate(probs,y,labels,threshold):
    pred=probs.argmax(axis=1);mask=probs.max(axis=1)>=threshold
    return {"n":len(y),"accuracy":float(accuracy_score(y,pred)),"macro_f1":float(f1_score(y,pred,labels=list(range(len(labels))),average="macro",zero_division=0)),
            "coverage":float(mask.mean()),"selective_accuracy":float(np.mean(pred[mask]==y[mask])) if mask.any() else None,
            "confusion_matrix":confusion_matrix(y,pred,labels=list(range(len(labels)))).tolist(),
            "support":dict(zip(labels,np.bincount(y,minlength=len(labels)).tolist()))}

def fit(data):
    parts={s:[(r,x) for r,x in data if r["split"]==s] for s in SPLITS}
    counts={s:Counter(r["technique"] for r,x in parts[s]) for s in SPLITS}
    # Pick labels from training only; require independent validation and test coverage.
    labels=sorted(k for k,v in counts["train"].items() if v>=10)
    if len(labels)<2:raise ValueError("need at least two adequately represented training labels")
    if any(any(counts[s][k]<1 for k in labels) for s in ("validation","test")):
        raise ValueError("held-out split lacks class support; revise prespecified split before training")
    arrays={}
    for s in SPLITS:
        selected=[(r,x) for r,x in parts[s] if r["technique"] in labels]
        arrays[s]=(np.stack([x for r,x in selected]),np.array([labels.index(r["technique"]) for r,x in selected]))
    x,y=arrays["train"]; scaler=StandardScaler().fit(x)
    clf=LogisticRegression(max_iter=1500,class_weight="balanced",random_state=42).fit(scaler.transform(x),y)
    coef=clf.coef_;bias=clf.intercept_
    if len(labels)==2:coef=np.vstack([np.zeros_like(coef[0]),coef[0]]);bias=np.r_[0.,bias]
    def logits(z):return scaler.transform(z)@coef.T+bias
    xv,yv=arrays["validation"];lv=logits(xv)
    def nll(t):
        z=lv/t
        return float(np.mean(logsumexp(z,axis=1)-z[np.arange(len(yv)),yv]))
    temp=float(minimize_scalar(nll,bounds=(.1,10),method="bounded").x)
    pv=softmax(lv/temp,axis=1);threshold=threshold_for(pv,yv)
    xt,yt=arrays["test"];pt=softmax(logits(xt)/temp,axis=1)
    report={"task":"source_technique","labels":labels,"train_n":len(y),"validation":evaluate(pv,yv,labels,threshold),"test":evaluate(pt,yt,labels,threshold),
            "excluded_labels":{s:sorted(set(counts[s])-set(labels)) for s in SPLITS},
            "threshold":threshold,"temperature":temp,"limitations":["Source labels only; no error diagnosis.","Held-out professional singers; no learner or device-domain validation.","Validation temperature scaling and abstention do not establish out-of-distribution safety."]}
    model={"schema_version":1,"feature_version":VERSION,"task":"source_technique","dataset":"vocalset11","license":"CC-BY-4.0","model_version":"baseline-dsp-v1",
           "labels":labels,"mean":scaler.mean_.tolist(),"scale":scaler.scale_.tolist(),"coef":coef.tolist(),"bias":bias.tolist(),"temperature":temp,"threshold":threshold}
    return model,report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    rows=read_manifest(a.manifest);data,rejected=extract(a.root,rows)
    model,report=fit(data);report["rejected_audio"]=rejected
    report["manifest_sha256"]=hashlib.sha256(a.manifest.read_bytes()).hexdigest()
    a.output.mkdir(parents=True,exist_ok=False)
    for name,obj in (("model.json",model),("evaluation.json",report)):
        (a.output/name).write_text(json.dumps(obj,indent=2,allow_nan=False),encoding="utf-8")
    print(json.dumps(report,indent=2,allow_nan=False))
if __name__=="__main__":main()
