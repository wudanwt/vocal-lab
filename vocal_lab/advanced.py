"""Experimental acoustic observables, not a register or physiology classifier."""
import numpy as np
from scipy.linalg import solve_toeplitz
from scipy.signal import correlate, detrend, periodogram, find_peaks, resample_poly

def median(values):
    return round(float(np.median(values)), 2) if values else None

def formants(frame, rate, f0):
    # Sparse high-F0 harmonics make this simple LPC estimator unreliable.
    if not 65 <= f0 <= 300:
        return None
    # Downsample to 10 kHz for a 12th-order vocal-tract approximation.
    from math import gcd
    g = gcd(rate, 10000)
    x = resample_poly(frame, 10000//g, rate//g)
    x = np.diff(x, prepend=x[0]) + .03*np.r_[0., x[:-1]]
    x *= np.hamming(len(x))
    r = correlate(x,x,mode="full")[len(x)-1:len(x)+12]
    if r[0] < 1e-8:
        return None
    r[0] *= 1.001
    try:
        a = np.r_[1., solve_toeplitz(r[:12], -r[1:13])]
        roots = np.roots(a)
    except (ValueError, np.linalg.LinAlgError):
        return None
    roots = roots[np.imag(roots)>0]
    freq = np.angle(roots)*10000/(2*np.pi)
    bw = -10000/np.pi*np.log(np.maximum(np.abs(roots),1e-12))
    valid = sorted(float(f) for f,b in zip(freq,bw) if 180<f<4500 and 40<b<500)
    return valid[:3] if len(valid)>=3 else None

def spectrum(frame,rate,f0):
    x=(frame-np.mean(frame))*np.hanning(len(frame))
    nfft=4096
    amp=np.abs(np.fft.rfft(x,nfft))
    freq=np.fft.rfftfreq(nfft,1/rate)
    power=amp**2
    total=float(power.sum())
    if total<1e-10:return None
    def harmonic(k):
        sel=np.abs(freq-k*f0)<=max(12,rate/len(x))
        return float(amp[sel].max()) if np.any(sel) else 0.
    h1,h2=harmonic(1),harmonic(2)
    # Suppress H1-H2 where either harmonic is below the observable floor.
    h12=20*np.log10(h1/h2) if min(h1,h2)>max(amp)*.01 else None
    return {"centroid_hz":float(np.sum(freq*power)/total),
            "high_band_ratio":float(power[freq>=2000].sum()/total),
            "h1_h2_raw_db":float(h12) if h12 is not None else None}

def contiguous(frames):
    runs=[]; run=[]
    for p in frames:
        if p["hz"] is None or (run and p["t"]-run[-1]["t"]>.031):
            if run:runs.append(run)
            run=[]
        if p["hz"] is not None:run.append(p)
    if run:runs.append(run)
    return runs

def vibrato(frames):
    candidates=[]
    for run in contiguous(frames):
        if len(run)<100:continue
        t=np.array([p["t"] for p in run])
        z=1200*np.log2([p["hz"] for p in run])
        # Stable notes only; never label glissandi as vibrato.
        if abs(np.polyfit(t,z,1)[0])>60:continue
        residual=detrend(z)
        fs=1/np.median(np.diff(t))
        f,p=periodogram(residual,fs=fs,window="hann")
        band=(f>=3.5)&(f<=9)
        if not np.any(band) or p.sum()<1e-8:continue
        indices=np.flatnonzero(band)
        k=indices[np.argmax(p[band])]
        if p[band].sum()/p.sum()<.65:continue
        if f[k]<=0:continue
        # Robust half peak-to-peak, not a clinical measurement.
        extent=(np.percentile(residual,95)-np.percentile(residual,5))/2
        if not 8<=extent<=180:continue
        candidates.append({"start_s":run[0]["t"],"end_s":run[-1]["t"],"rate_hz":round(float(f[k]),2),"half_extent_cents":round(float(extent),1)})
    return candidates

def transitions(frames):
    events=[]
    for a,b in zip(frames,frames[1:]):
        if a["hz"] is None or b["hz"] is None:continue
        if b["t"]-a["t"]>.031:continue
        jump=1200*np.log2(b["hz"]/a["hz"])
        if abs(jump)>=250:
            if events and b["t"]-events[-1]["t"]<.12:continue
            events.append({"t":b["t"],"type":"pitch_jump","delta_cents":round(float(jump),1)})
    for a,b in zip(contiguous(frames),contiguous(frames)[1:]):
        gap=b[0]["t"]-a[-1]["t"]
        if len(a)>=5 and len(b)>=5 and .06<=gap<=.35:
            events.append({"t":a[-1]["t"],"type":"periodicity_gap","duration_s":round(gap,3)})
    return sorted(events,key=lambda e:e["t"])[:100]

def advanced(x,rate,frames,clipping):
    result={"status":"experimental","formant_frames":[],"spectral_frames":[],"vibrato_candidates":[],"events":[],
            "summary":{},"limitations":["LPC 共振峰为低音区实验估计，不能识别实际共鸣腔体。","原始 H1-H2 未校正共振峰；不能直接判定气声或闭合。","音高突变可能来自换音、滑音、噪声或倍频错误，不等于破音。"]}
    if clipping>.001:
        result["status"]="quality_rejected"
        return result
    for p in frames[::5]:
        if p["hz"] is None or p["periodicity"]<.75:continue
        center=round(p["t"]*rate)
        frame=x[max(0,center-512):center+512]
        if len(frame)!=1024:continue
        f=formants(frame,rate,p["hz"])
        if f:result["formant_frames"].append({"t":p["t"],"f1_hz":round(f[0],1),"f2_hz":round(f[1],1),"f3_hz":round(f[2],1)})
        s=spectrum(frame,rate,p["hz"])
        if s:result["spectral_frames"].append({"t":p["t"],**{k:round(v,4) if v is not None else None for k,v in s.items()}})
    for key in ("f1_hz","f2_hz","f3_hz"):
        result["summary"][key]=median([p[key] for p in result["formant_frames"]])
    for key in ("centroid_hz","high_band_ratio","h1_h2_raw_db"):
        result["summary"][key]=median([p[key] for p in result["spectral_frames"] if p[key] is not None])
    result["vibrato_candidates"]=vibrato(frames)
    result["events"]=transitions(frames)
    return result
