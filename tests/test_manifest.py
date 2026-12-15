import wave
import numpy as np
from tools.build_manifest import build
import pytest

def test_speaker_split(tmp_path):
    for i in range(6):
        p=tmp_path/f"male{i+1}"/"scales"/"straight"/"a.wav"
        p.parent.mkdir(parents=True)
        with wave.open(str(p),"wb") as w:
            w.setparams((1,2,16000,0,"NONE","not compressed"))
            w.writeframes(np.full(1600,i,dtype="<i2").tobytes())
    rows=build(tmp_path)
    assert len(rows)==6
    assert {r["split"] for r in rows}=={"train","validation","test"}
    assert len({r["singer"] for r in rows})==6
    assert build(tmp_path)==rows
