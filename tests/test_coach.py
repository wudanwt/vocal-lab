from fastapi.testclient import TestClient
from vocal_lab.api import app
from vocal_lab.coach import Evidence,LessonRequest,decision,lesson
from tools.export_coach_tools import descriptors
import pytest

def evidence(**kw):
    return Evidence(**({"exercise":"sustain","target_hz":220,"quality":True,"comfort":"none","error_cents":80,"iqr_cents":20,"voiced_fraction":.9}|kw))

def test_priority_and_refs():
    assert decision(evidence(comfort="pain",quality=False))["action"]=="stop"
    assert decision(evidence(quality=False))["action"]=="recheck"
    assert decision(evidence(voiced_fraction=.1))["action"]=="recheck"
    d=decision(evidence())
    assert d["metric"]=="abs_error" and d["references"]==["E3"]
    assert decision(evidence(error_cents=0,iqr_cents=90))["metric"]=="iqr"
    assert decision(evidence(exercise="hum",error_cents=0,iqr_cents=90))["action"]=="observe"
    with pytest.raises(ValueError):evidence(prior_count=1,prior_iqr=10)

def test_lesson():
    d=LessonRequest(goal="transition_explore",low_midi=48,high_midi=60,root_midi=48,confirmed=True,comfort="none")
    r=lesson(d);assert r["status"]=="ready"
    assert [s["kind"] for s in r["steps"]]==["listen","record","rest","practice","rest","record"]
    assert r["steps"][1]["target_hz"] is None
    assert lesson(d.model_copy(update={"comfort":"pain"}))["status"]=="blocked"
    assert lesson(d.model_copy(update={"root_midi":59}))["status"]=="blocked"

def test_api_and_descriptor():
    c=TestClient(app);r=c.post("/api/coach/decision",json=evidence().model_dump())
    assert r.status_code==200 and r.json()["action"]=="retest"
    assert c.post("/api/coach/decision",json={"exercise":"unknown"}).status_code==422
    ds=descriptors("http://127.0.0.1:8765")
    assert len(ds)==2 and ds[0]["input_schema"]["additionalProperties"] is False
    with pytest.raises(ValueError):descriptors("https://external.example")
