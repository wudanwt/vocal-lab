import numpy as np
import pytest
from vocal_lab.courses import plan
from vocal_lab.acoustics import analyze
from vocal_lab.voice_quality import quality
from test_acoustics import wav

def test_plan():
    p=plan("sustain",48,60,48,"octave")
    assert p["notes"][3]["midi"]==60
    assert p["notes"][3]["hz"]==pytest.approx(261.626,abs=.001)

def test_range():
    with pytest.raises(ValueError):plan("mix",48,54,48,"octave")
    with pytest.raises(ValueError):plan("bad",48,60,48,"third")

def test_quality_silence():
    assert quality(np.zeros(16000),16000,[],0)["status"]=="unavailable"

def test_quality_tone():
    q=analyze(wav(220),220)["voice_quality"]
    assert q["status"]=="experimental"
    assert q["hnr_db"] is not None
    assert q["hnr_db"]>10
