"""Private teacher annotation validation and strict agreement aggregation."""
from collections import defaultdict
from .deep_features import AXES, LEVELS

ALLOWED=set(LEVELS)|{"uncertain","not_applicable"}

def consensus(rows):
    by_sample=defaultdict(list); identities={}; hashes={}
    required=("sample_id","singer","path","sha256","split","consent_id","annotator_id","task","intended_technique","device","target_note","vowel","license","consent_training")
    for r in rows:
        if any(k not in r or r[k] in ("",None) for k in required):raise ValueError("missing annotation metadata")
        if r["consent_training"] is not True or r["license"]!="private-consented-training":
            raise ValueError("missing training consent or incompatible license")
        if r["split"] not in ("train","validation","test"):raise ValueError("invalid split")
        if r["singer"] in identities and identities[r["singer"]]!=r["split"]:raise ValueError("singer leakage")
        identities[r["singer"]]=r["split"]
        if r["sha256"] in hashes and hashes[r["sha256"]]!=r["sample_id"]:raise ValueError("duplicate audio across sample IDs")
        hashes[r["sha256"]]=r["sample_id"]
        if not isinstance(r.get("ratings"),dict) or set(r["ratings"])!=set(AXES) or any(v not in ALLOWED for v in r["ratings"].values()):
            raise ValueError("invalid ratings")
        by_sample[r["sample_id"]].append(r)
    result=[]
    for sample,group in sorted(by_sample.items()):
        a=group[0]
        if len({r["annotator_id"] for r in group})!=len(group):raise ValueError("duplicate annotator")
        for r in group:
            if any(r[k]!=a[k] for k in required if k!="annotator_id"):raise ValueError("inconsistent sample metadata")
        if len(group)<2:continue
        labels=[]
        for axis in AXES:
            votes={r["ratings"][axis] for r in group}
            labels.append(LEVELS.index(next(iter(votes))) if len(votes)==1 and next(iter(votes)) in LEVELS else -1)
        if max(labels)<0:continue
        result.append({k:a[k] for k in ("sample_id","singer","path","sha256","split","task","license")}|{"target":labels})
    return result
