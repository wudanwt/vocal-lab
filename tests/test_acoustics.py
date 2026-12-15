import io
import wave
import numpy as np
import pytest
from fastapi.testclient import TestClient
from vocal_lab.acoustics import analyze
from vocal_lab.api import app

def wav(hz=220,amp=.3,seconds=1,rate=16000):
    t=np.arange(int(seconds*rate))/rate
    x=(amp*np.sin(2*np.pi*hz*t)*32767).astype("<i2")
    b=io.BytesIO()
    with wave.open(b,"wb") as f:
        f.setparams((1,2,rate,0,"NONE","not compressed"))
        f.writeframes(x.tobytes())
    return b.getvalue()

@pytest.mark.parametrize("hz",[110,220,440,880])
def test_pitch(hz):
    r=analyze(wav(hz),hz)
    assert abs(r["median_hz"]-hz)<2
    assert r["voiced_fraction"]>.95
    assert abs(r["median_target_error_cents"])<15

def test_silence():
    r=analyze(wav(amp=0),220)
    assert r["median_hz"] is None
    assert r["warnings"]

def test_bad_wav():
    with pytest.raises(ValueError):
        analyze(b"garbage")

def test_resampling():
    assert abs(analyze(wav(rate=48000),220)["median_hz"]-220)<2

def test_api():
    client=TestClient(app)
    assert client.get("/api/health").status_code==200
    assert client.get("/").status_code==200
    r=client.post("/api/analyze?exercise_id=glide",content=wav())
    assert r.status_code==200
    assert r.json()["target_hz"] is None
    assert r.json()["vocal_sense"]["status"]=="unavailable"
    assert client.post("/api/analyze",content=b"invalid").status_code==422
    assert client.post("/api/analyze?exercise_id=bad",content=wav()).status_code==400
    assert client.post("/api/analyze?target_hz=0",content=wav()).status_code==422
