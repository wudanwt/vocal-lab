import numpy as np
from vocal_lab.advanced import formants, vibrato, transitions, advanced, spectrum
from vocal_lab.acoustics import analyze
from test_acoustics import wav

def test_vibrato_synthetic():
    t=np.arange(150)*.02
    f=220*2**(40*np.sin(2*np.pi*5*t)/1200)
    frames=[{"t":float(a),"hz":float(b)} for a,b in zip(t,f)]
    v=vibrato(frames)
    assert len(v)==1
    assert abs(v[0]["rate_hz"]-5)<.4
    assert 30<v[0]["half_extent_cents"]<45

def test_no_vibrato_constant_or_glide():
    for f in (np.ones(150)*220,220*2**(np.arange(150)*.02*200/1200)):
        assert not vibrato([{"t":i*.02,"hz":float(h)} for i,h in enumerate(f)])

def test_pitch_jump():
    assert transitions([{"t":0.,"hz":220},{"t":.02,"hz":440}])[0]["delta_cents"]==1200

def test_high_f0_formant_abstain():
    assert formants(np.ones(1024),16000,500) is None

def test_clipping_abstain():
    assert advanced(np.zeros(1024),16000,[],.01)["status"]=="quality_rejected"

def test_spectral_and_json():
    r=analyze(wav(220),220)["advanced"]
    assert r["status"]=="experimental"
    assert abs(r["summary"]["centroid_hz"]-220)<10
    assert r["summary"]["h1_h2_raw_db"] is None
    assert not r["vibrato_candidates"]

def test_harmonic_ratio():
    t=np.arange(1024)/16000
    x=np.sin(2*np.pi*200*t)+.5*np.sin(2*np.pi*400*t)
    s=spectrum(x,16000,200)
    assert abs(s["h1_h2_raw_db"]-6.02)<1
