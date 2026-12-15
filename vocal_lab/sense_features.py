"""Versioned recording-level features for an experimental technique classifier."""
from math import gcd
import io
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
from scipy.fft import dct
from .acoustics import pitch

VERSION="sense-dsp-v1"
RATE=16000
N_FEATURES=48
def read_audio(raw):
    rate,x=wavfile.read(io.BytesIO(raw))
    if not 8000<=rate<=96000 or x.ndim not in (1,2) or (x.ndim==2 and x.shape[1]>2):
        raise ValueError("unsupported audio")
    if not .5<=len(x)/rate<=120:
        raise ValueError("recording must be 0.5–120s")
    if np.issubdtype(x.dtype,np.unsignedinteger):
        half=(np.iinfo(x.dtype).max+1)/2
        x=(x.astype(np.float64)-half)/half
    elif np.issubdtype(x.dtype,np.signedinteger):
        x=x.astype(np.float64)/(-np.iinfo(x.dtype).min)
    else:x=x.astype(np.float64)
    if not np.isfinite(x).all() or np.max(np.abs(x))>1.01:
        raise ValueError("invalid amplitude")
    if np.mean(np.abs(x)>=.99)>.001:raise ValueError("clipping")
    if x.ndim==2:x=x.mean(axis=1)
    if len(x)>30*rate:
        start=(len(x)-30*rate)//2
        x=x[start:start+30*rate]
    g=gcd(rate,RATE)
    if rate!=RATE:x=resample_poly(x,RATE//g,rate//g)
    return x

def features(raw):
    x=read_audio(raw)
    size=1024;hop=320
    frames=np.lib.stride_tricks.sliding_window_view(x,size)[::hop]
    rms=np.sqrt(np.mean(frames**2,axis=1))
    active=rms>max(.002,float(np.percentile(rms,90))*.04)
    if np.count_nonzero(active)<25:raise ValueError("too little active audio")
    frames=frames[active]
    rms=rms[active]
    centered=frames-frames.mean(axis=1,keepdims=True)
    spec=np.abs(np.fft.rfft(centered*np.hanning(size),axis=1))**2
    freqs=np.fft.rfftfreq(size,1/RATE)
    total=np.maximum(spec.sum(axis=1),1e-12)
    edges=np.geomspace(70,7900,25)
    bands=np.stack([spec[:,(freqs>=a)&(freqs<b)].sum(axis=1) for a,b in zip(edges[:-1],edges[1:])],axis=1)
    cep=dct(np.log(np.maximum(bands/total[:,None],1e-9)),type=2,norm="ortho",axis=1)[:,1:13]
    centroid=(spec*freqs).sum(axis=1)/total
    high=spec[:,freqs>=2000].sum(axis=1)/total
    flat=np.exp(np.log(np.maximum(spec,1e-12)).mean(axis=1))/np.maximum(spec.mean(axis=1),1e-12)
    levels=20*np.log10(np.maximum(rms,1e-8));levels-=np.median(levels)
    estimates=[pitch(a) for a in frames[::3]]
    hz=np.array([h for h,p in estimates if h is not None])
    periodic=np.array([p for h,p in estimates])
    logs=1200*np.log2(hz/220) if len(hz) else np.array([0.])
    stats=np.r_[cep.mean(axis=0),cep.std(axis=0)]
    for v in (centroid,high,flat,levels,periodic):
        stats=np.r_[stats,np.percentile(v,[10,50,90]),np.std(v)]
    stats=np.r_[stats,len(hz)/max(1,len(estimates)),np.median(logs),np.percentile(logs,90)-np.percentile(logs,10),active.mean()]
    if stats.shape!=(N_FEATURES,) or not np.isfinite(stats).all():raise ValueError("feature failure")
    return stats
