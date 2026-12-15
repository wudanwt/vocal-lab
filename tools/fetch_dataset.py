"""Download a pinned archive to a mounted Drive or local storage. No credentials in repo."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

REGISTRY=Path(__file__).resolve().parents[1]/"training_data"/"registry.json"

def checksum(path):
    h=hashlib.md5(usedforsecurity=False)
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def download(root,entry):
    if entry["usage"]!="commercial_candidate" or not entry.get("md5"):
        raise ValueError("Dataset is not approved for this download path")
    folder=root/entry["folder"]/entry["id"]
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/entry["archive"]
    part=dest.with_suffix(dest.suffix+".partial")
    if dest.exists():
        if checksum(dest)!=entry["md5"]:raise ValueError("Existing archive checksum mismatch; inspect manually")
    else:
        # Restart partial downloads rather than append without server range validation.
        req=Request(entry["url"],headers={"User-Agent":"VocalLabDataset/0.3"})
        with urlopen(req,timeout=120) as source,part.open("wb") as output:
            for block in iter(lambda:source.read(1024*1024),b""):output.write(block)
        if checksum(part)!=entry["md5"]:raise ValueError("Downloaded archive checksum mismatch")
        part.replace(dest)
    receipt={**entry,"status":"verified","bytes":dest.stat().st_size}
    (folder/"receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf-8")
    return dest

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--dataset",default="vocalset11")
    a=p.parse_args()
    if not a.root.is_dir():p.error("Root must already exist; mount Drive first")
    registry=json.loads(REGISTRY.read_text())
    entry=next((d for d in registry["datasets"] if d["id"]==a.dataset),None)
    if not entry:p.error("Unknown dataset")
    print(download(a.root,entry))
if __name__=="__main__":main()
