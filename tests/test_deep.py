import numpy as np
import pytest
torch=pytest.importorskip("torch")
pytest.importorskip("safetensors")
from vocal_lab.deep_features import inputs,AXES
from vocal_lab.deep_network import VocalNet,masked_loss
from vocal_lab.annotations import consensus
from test_acoustics import wav

def test_input_and_network():
    mel,dsp,mask=inputs(wav())
    assert mel.shape==(400,64) and dsp.shape==(48,) and mask.dtype==bool
    assert mask.sum()<400 and np.all(mel[~mask]==0)
    args=[torch.from_numpy(a[None]) for a in (mel,dsp,mask)]
    net=VocalNet(3,"technique")
    logits=net(*args)
    assert logits.shape==(1,3)
    masked_loss(logits,torch.tensor([1])).backward()
    teacher=VocalNet(3,"teacher")
    z=teacher(*args)
    assert z.shape==(1,5,3)
    loss=masked_loss(z,torch.tensor([[0,1,-1,2,-1]]))
    assert torch.isfinite(loss)
    loss.backward()
    assert masked_loss(z,torch.full((1,5),-1)) is None

def annotation(annotator):
    return {"sample_id":"s","singer":"p","path":"a.wav","sha256":"x","split":"train","consent_id":"c","annotator_id":annotator,"task":"hum","intended_technique":"hum","device":"d","target_note":"C4","vowel":"m","license":"private-consented-training","consent_training":True,"ratings":{a:"mild" for a in AXES}}

def test_consensus():
    a,b=annotation("a"),annotation("b")
    b["ratings"][AXES[0]]="uncertain"
    assert consensus([a,b])[0]["target"]==[-1,1,1,1,1]
    assert consensus([a])==[]
    with pytest.raises(ValueError):consensus([a,a])
    b["consent_training"]=False
    with pytest.raises(ValueError):consensus([a,b])
