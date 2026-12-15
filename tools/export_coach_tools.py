"""Generate local HTTP tool descriptors from public Vocal Lab schemas.
Does not register tools, start an agent, or transmit personal information.
"""
import argparse,json
from pathlib import Path
from urllib.parse import urlsplit
from vocal_lab.coach import Evidence,LessonRequest

def descriptors(base_url,tenant="default",project="default"):
    u=urlsplit(base_url)
    if u.scheme!="http" or u.hostname not in ("127.0.0.1","localhost","::1") or u.username or u.password or u.query or u.fragment or u.path not in ("","/"):
        raise ValueError("Only local loopback HTTP is supported by this development adapter")
    return [{"name":name,"description":desc,"kind":"http","endpoint":base_url.rstrip("/")+path,"input_schema":schema.model_json_schema(),
             "output_schema":{"type":"object"},"auth_mode":"none","auth_config":"","timeout_ms":3000,"rate_limit_per_minute":30,
             "enabled":True,"tenant_id":tenant,"project_id":project}
            for name,desc,path,schema in (
                ("vocal_coach_decision","Explain supplied acoustic summary with bounded coaching rules; never infer physiology.","/api/coach/decision",Evidence),
                ("vocal_coach_lesson","Create a short lesson within explicitly confirmed comfortable range; no execution or persistence.","/api/coach/lesson",LessonRequest))]
def main():
    p=argparse.ArgumentParser();p.add_argument("--base-url",default="http://127.0.0.1:8765");p.add_argument("--tenant",default="default");p.add_argument("--project",default="default");p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    for d in descriptors(a.base_url,a.tenant,a.project):
        (a.output/(d["name"]+".json")).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
