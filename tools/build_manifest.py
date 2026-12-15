"""Build a deduplicated speaker-isolated manifest from a single singer-organized tree.
Labels are source technique tags, never incorrect/correct physiological states.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
import random
import wave

def build(root,seed=42):
    rows=[];seen={}
    for path in sorted(root.rglob("*.wav")):
        rel=path.relative_to(root)
        # Explicitly require singer-organized directory and a source label.
        singer=next((p.lower() for p in rel.parts[:-1] if re.fullmatch(r"(?:male|female)\d+",p.lower())),None)
        if singer is None:continue
        idx=next(i for i,p in enumerate(rel.parts[:-1]) if p.lower()==singer)
        dirs=rel.parts[idx+1:-1]
        if len(dirs)<2:continue
        context,technique=dirs[-2:]
        if not re.fullmatch(r"[A-Za-z0-9_-]+",technique):continue
        try:
            with wave.open(str(path),"rb") as w:
                if not w.getnframes() or not w.getframerate():continue
                duration=w.getnframes()/w.getframerate()
        except (wave.Error,EOFError):continue
        sha=hashlib.sha256(path.read_bytes()).hexdigest()
        if sha in seen:
            prior=seen[sha]
            if (prior["singer"],prior["technique"])!=(singer,technique):
                raise ValueError("Duplicate audio has conflicting source labels")
            continue
        row={"path":rel.as_posix(),"singer":singer,"context":context,"technique":technique.lower(),"duration_s":round(duration,3),"sha256":sha,"dataset":"vocalset11","license":"CC-BY-4.0"}
        rows.append(row);seen[sha]=row
    singers=sorted({r["singer"] for r in rows})
    if len(singers)<5:raise ValueError("Need at least five singers; check source directory structure")
    random.Random(seed).shuffle(singers)
    n=max(1,len(singers)//5)
    groups={s:("test" if i<n else "validation" if i<2*n else "train") for i,s in enumerate(singers)}
    for r in rows:r["split"]=groups[r["singer"]]
    return rows

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--seed",type=int,default=42)
    a=p.parse_args();rows=build(a.root,a.seed);a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
    print(f"{len(rows)} records; {len(set(r['singer'] for r in rows))} singers")
if __name__=="__main__":main()
