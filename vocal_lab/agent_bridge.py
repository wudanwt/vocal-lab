"""Opt-in loopback agent bridge, structured evidence only; no client-supplied URL or key."""
import os,json
from urllib.parse import urlsplit
import httpx
from pydantic import BaseModel, ConfigDict
from .coach import Evidence,decision

class ExplainRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    evidence: Evidence
    consent: bool

def config():
    url=os.getenv("VOCAL_AGENT_URL","").rstrip("/")
    key=os.getenv("VOCAL_AGENT_KEY","")
    if not url or not key:return None
    u=urlsplit(url)
    if u.scheme!="http" or u.hostname not in ("127.0.0.1","localhost","::1") or u.path or u.query or u.fragment or u.username or u.password:raise ValueError("Agent URL must be local loopback")
    return url,key

def explain(req: ExplainRequest,transport=None):
    result=decision(req.evidence)
    if not req.consent:return {"status":"blocked","decision":result,"answer":None,"reason":"用户未同意发送声学摘要"}
    if result["action"] in ("stop","recheck"):return {"status":"local_only","decision":result,"answer":None,"reason":"舒适度或质量门控优先"}
    c=config()
    if c is None:return {"status":"unavailable","decision":result,"answer":None,"reason":"未配置本地智能体"}
    url,key=c
    payload={"tenant_id":os.getenv("VOCAL_AGENT_TENANT","default"),"project_id":os.getenv("VOCAL_AGENT_PROJECT","default"),"user_id":"vocal-local",
             "task":"请只用下列本地规则教练的结构化结果，向学员简洁解释。引用证据编号；不推断声区、腔体或诊断，不修改训练动作，不调用其他工具，不保存个人资料。"+json.dumps(result,ensure_ascii=False)}
    try:
        with httpx.Client(timeout=25,follow_redirects=False,trust_env=False,transport=transport) as client:
            r=client.post(url+"/v1/runs",json=payload,headers={"Authorization":"Bearer "+key})
            r.raise_for_status()
            data=r.json()
            answer=data.get("answer") or (data.get("run") or {}).get("answer")
            if not isinstance(answer,str) or not answer.strip():raise ValueError("missing answer")
        return {"status":"experimental","decision":result,"answer":answer[:4000],"reason":"语言解释未自动核验；以规则决定和证据为准。"}
    except (httpx.HTTPError,ValueError,TypeError,AttributeError):
        return {"status":"unavailable","decision":result,"answer":None,"reason":"本地智能体未返回有效结果"}
