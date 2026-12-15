"""Extract only WAV members from the pinned verified VocalSet ZIP; reject traversal."""
import argparse
from pathlib import Path, PurePosixPath
import shutil
import zipfile
from tools.fetch_dataset import checksum

MD5="0c09396242f946e7111ad7d8fc649b81"

def extract(archive,dest):
    if checksum(archive)!=MD5:raise ValueError("archive checksum mismatch")
    dest=dest.resolve()
    if dest.exists():raise ValueError("destination must not exist")
    with zipfile.ZipFile(archive) as z:
        members=[i for i in z.infolist() if not i.is_dir() and i.filename.lower().endswith(".wav") and not i.filename.startswith("__MACOSX/")]
        if not members or sum(i.file_size for i in members)>12*1024**3:raise ValueError("unexpected archive contents")
        targets=set()
        for i in members:
            p=PurePosixPath(i.filename)
            if p.is_absolute() or ".." in p.parts or "\\" in i.filename or i.file_size>64*1024**2 or p in targets:
                raise ValueError("unsafe archive member")
            targets.add(p)
        dest.mkdir(parents=True)
        for i in members:
            target=dest.joinpath(*PurePosixPath(i.filename).parts)
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(i) as src,target.open("xb") as out:shutil.copyfileobj(src,out)
    return len(members)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();print(extract(a.archive,a.output))
if __name__=="__main__":main()
