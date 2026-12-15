"""Deterministic fixed-size log-mel + DSP input; no external weights."""
import numpy as np
from scipy.fft import rfft
from .sense_features import read_audio, features, N_FEATURES

VERSION="logmel-dsp-v1"
N_MELS=64
N_FRAMES=400
RATE=16000
FFT=512
HOP=160
AXES=("perceived_breathiness","perceived_strain","register_transition_discontinuity","vowel_unclear","perceived_nasality")
LEVELS=("not_observed","mild","marked")
# Positive quality labels from v1 are intentionally not silently inverted.

def melbank():
    hz=lambda m:700*(10**(m/2595)-1)
    mel=lambda f:2595*np.log10(1+f/700)
    edges=hz(np.linspace(mel(50),mel(7800),N_MELS+2))
    freqs=np.fft.rfftfreq(FFT,1/RATE)
    return np.stack([np.maximum(0,np.minimum((freqs-a)/(b-a),(c-freqs)/(c-b))) for a,b,c in zip(edges,edges[1:],edges[2:])]).astype(np.float32)
BANK=melbank()

def inputs(raw):
    x=read_audio(raw)
    dsp=features(raw).astype(np.float32)
    if np.sqrt(np.mean(x*x))<.002:raise ValueError("quiet audio")
    # One deterministic central crop. Report this limitation; no segment-level claims.
    n=(N_FRAMES-1)*HOP+FFT
    start=max(0,(len(x)-n)//2)
    x=x[start:start+n]
    valid=min(N_FRAMES,max(0,1+(len(x)-FFT)//HOP))
    if valid<30:raise ValueError("insufficient frames")
    x=np.pad(x,(0,n-len(x)))
    frames=np.lib.stride_tricks.sliding_window_view(x,FFT)[::HOP]
    power=np.abs(rfft(frames*np.hanning(FFT),axis=1))**2
    spec=np.log(np.maximum(power@BANK.T,1e-8))
    # Normalize using only valid frames, preserve padding mask.
    spec=(spec-np.mean(spec[:valid]))/max(float(np.std(spec[:valid])),1e-4)
    spec[valid:]=0
    mask=np.arange(N_FRAMES)<valid
    if not np.isfinite(spec).all():raise ValueError("invalid spectrum")
    return spec.astype(np.float32),dsp,mask
