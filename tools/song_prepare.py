"""Optional local separation / lyric timestamp candidates / short PCM export.
Never sends audio to a remote service. External model weights must be installed by operator.
"""
import argparse,json,subprocess,sys,shutil
from pathlib import Path

def separate(source,out,device):
    if not source.is_file() or out.exists():raise ValueError("Invalid source or output already exists")
    out.mkdir(parents=True)
    # Demucs may fetch public model weights on first run; audio processing is local.
    subprocess.run([sys.executable,"-m","demucs","--two-stems","vocals","-n","htdemucs","-d",device,"-o",str(out),str(source.resolve())],check=True)
    stems=list(out.rglob("vocals.wav"))
    if len(stems)!=1:raise ValueError("Expected one separated vocal stem")
    (out/"provenance.json").write_text(json.dumps({"source":source.name,"kind":"separated_estimate","model":"htdemucs","vocals":str(stems[0].relative_to(out)),"limitations":"Separation can distort F0 and timbre; not original dry voice."},indent=2))
    return stems[0]

def transcribe(source,out,model_dir,language,device):
    from faster_whisper import WhisperModel
    if not source.is_file() or not model_dir.is_dir() or out.exists():raise ValueError("Local source/model required; output must be new")
    model=WhisperModel(str(model_dir),device=device,compute_type="int8" if device=="cpu" else "float16",local_files_only=True)
    segments,info=model.transcribe(str(source),language=language,word_timestamps=True,vad_filter=False,condition_on_previous_text=False)
    rows=[{"start":s.start,"end":s.end,"text":s.text.strip(),"words":[{"start":w.start,"end":w.end,"text":w.word,"probability":w.probability} for w in (s.words or [])]} for s in segments]
    out.write_text(json.dumps({"kind":"unverified_asr_candidates","language":info.language,"segments":rows,"limitations":"Speech ASR on singing; not forced lyric alignment. Review words and timings manually."},ensure_ascii=False,indent=2))

def clip(source,out,start,seconds):
    if not source.is_file() or out.exists() or start<0 or not .2<=seconds<=30 or out.suffix.lower()!=".wav":raise ValueError("Invalid clip")
    if not shutil.which("ffmpeg"):raise ValueError("Install ffmpeg")
    subprocess.run(["ffmpeg","-nostdin","-n","-ss",str(start),"-i",str(source),"-t",str(seconds),"-vn","-ac","1","-ar","16000","-c:a","pcm_s16le",str(out)],check=True)

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
    for name in ("separate","transcribe","clip"):
        q=sub.add_parser(name);q.add_argument("--source",type=Path,required=True);q.add_argument("--output",type=Path,required=True)
        if name in ("separate","transcribe"):q.add_argument("--device",choices=["cpu","cuda"],default="cpu")
        if name=="transcribe":q.add_argument("--model-dir",type=Path,required=True);q.add_argument("--language",default=None)
        if name=="clip":q.add_argument("--start",type=float,required=True);q.add_argument("--seconds",type=float,required=True)
    a=p.parse_args()
    if a.action=="separate":print(separate(a.source,a.output,a.device))
    elif a.action=="transcribe":transcribe(a.source,a.output,a.model_dir,a.language,a.device)
    else:clip(a.source,a.output,a.start,a.seconds)
if __name__=="__main__":main()
