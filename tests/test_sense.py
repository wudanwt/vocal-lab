import json
import numpy as np
import pytest
from test_acoustics import wav
from vocal_lab.sense_features import features,N_FEATURES
from vocal_lab.models import BaselineVocalSense,load_model
from tools.train_vocalsense import fit,read_manifest

def test_feature_shape():
    x=features(wav(220))
    assert x.shape==(N_FEATURES,)
    assert np.isfinite(x).all()
    with pytest.raises(ValueError):features(wav(amp=0))

def test_synthetic_model():
    rng=np.random.default_rng(42);data=[]
    for s in ("train","validation","test"):
        for i in range(20):
            for label,center in (("a",-2),("b",2)):
                data.append(({"split":s,"technique":label},rng.normal(center,.1,N_FEATURES)))
    m,r=fit(data)
    assert r["test"]["macro_f1"]>.95
    assert r["validation"]["coverage"]>.5
    model=BaselineVocalSense(m)
    assert model.probabilities(np.full(N_FEATURES,2))[1]>.9
    assert model.predict(wav(amp=0),"sustain")["status"]=="abstained"
    m["threshold"]=1.01
    assert BaselineVocalSense(m).predict(wav(),"sustain")["status"]=="abstained"

def test_leakage(tmp_path):
    p=tmp_path/"m.jsonl"
    common={"dataset":"vocalset11","license":"CC-BY-4.0","singer":"s1"}
    p.write_text("\n".join(json.dumps({**common,"sha256":s,"split":s}) for s in ("train","validation","test")))
    with pytest.raises(ValueError,match="leakage"):read_manifest(p)

def test_default_disabled(monkeypatch):
    monkeypatch.delenv("VOCALSENSE_EXPERIMENTAL",raising=False)
    assert load_model().status=="unavailable"
