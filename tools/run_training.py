"""Explicit one-command training on mounted private storage. Never uploads to GitHub."""
import argparse,json,subprocess,sys,tempfile,shutil,datetime
from pathlib import Path
from collections import Counter
from tools.fetch_dataset import REGISTRY,download
from tools.extract_vocalset import extract
from tools.build_manifest import build

def run(root,scratch,deep=False,device="auto",epochs=10,prepare_only=False):
    root=root.resolve();scratch=scratch.resolve()
    if not root.is_dir() or not scratch.is_dir():raise ValueError("Mount Drive and create local scratch first")
    if shutil.disk_usage(scratch).free<13*1024**3:raise ValueError("At least 13 GiB free scratch recommended")
    entry=next(x for x in json.loads(REGISTRY.read_text())["datasets"] if x["id"]=="vocalset11")
    archive=download(root,entry)
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    processed=root/"02_Processed"/stamp;processed.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="vocalset-",dir=scratch) as d:
        data=Path(d)/"audio";extract(archive,data)
        rows=build(data);m=processed/"manifest.jsonl"
        m.write_text("".join(json.dumps(r)+"\n" for r in rows),encoding="utf-8")
        audit={"clips":len(rows),"singers":len({r["singer"] for r in rows}),"by_split":dict(Counter(r["split"] for r in rows)),
               "by_singer":dict(Counter(r["singer"] for r in rows)),"by_technique":dict(Counter(r["technique"] for r in rows)),
               "archive":entry["archive"],"license":entry["license"]}
        (processed/"audit.json").write_text(json.dumps(audit,indent=2))
        print(json.dumps(audit,indent=2),flush=True)
        if prepare_only:return processed
        if audit["singers"]!=20:raise ValueError("Unexpected singer count; inspect layout and manifest before training")
        target=root/"04_Checkpoints"/stamp
        subprocess.run([sys.executable,"-m","tools.train_vocalsense","--root",str(data),"--manifest",str(m),"--output",str(target/"baseline")],check=True)
        if deep:
            subprocess.run([sys.executable,"-m","tools.train_deep","--root",str(data),"--manifest",str(m),"--output",str(target/"deep"),"--epochs",str(epochs),"--device",device],check=True)
        return target

def main():
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--scratch",type=Path,required=True)
    p.add_argument("--deep",action="store_true");p.add_argument("--device",choices=["auto","cpu","cuda","mps"],default="auto")
    p.add_argument("--epochs",type=int,default=10);p.add_argument("--prepare-only",action="store_true")
    a=p.parse_args();print(run(a.root,a.scratch,a.deep,a.device,a.epochs,a.prepare_only))
if __name__=="__main__":main()
