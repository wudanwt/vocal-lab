"""Conservative monophonic acoustic measurements; not physiological inference."""
import io
import wave
import numpy as np
from scipy.signal import correlate, find_peaks, resample_poly
from math import gcd
from .advanced import advanced
from .voice_quality import quality

MAX_BYTES = 12 * 1024 * 1024
MAX_SECONDS = 30
RATE = 16000

def decode_wav(data: bytes):
    if len(data) > MAX_BYTES:
        raise ValueError("文件过大")
    try:
        with wave.open(io.BytesIO(data), "rb") as f:
            rate, channels, width, frames = f.getframerate(), f.getnchannels(), f.getsampwidth(), f.getnframes()
            if not (8000 <= rate <= 96000 and 1 <= channels <= 2 and width == 2):
                raise ValueError("仅支持 8–96 kHz、单/双声道、16-bit PCM WAV")
            if frames < rate * .2 or frames > rate * MAX_SECONDS:
                raise ValueError("录音长度应为 0.2–30 秒")
            raw = f.readframes(frames)
            if len(raw) != frames * channels * width:
                raise ValueError("WAV 数据不完整")
    except (wave.Error, EOFError) as e:
        raise ValueError("无法读取 PCM WAV") from e
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float64).reshape(-1, channels) / 32768
    clipping = float(np.mean(np.abs(samples) >= .99))
    x = samples.mean(axis=1)
    g = gcd(rate, RATE)
    if rate != RATE:
        x = resample_poly(x, RATE // g, rate // g)
    return x, frames / rate, clipping

def pitch(frame, rate=RATE):
    """Normalized autocorrelation peak, with sub-sample lag interpolation."""
    x = frame - np.mean(frame)
    if np.sqrt(np.mean(x*x)) < .003:
        return None, 0.0
    low, high = int(rate / 1100), int(rate / 65)
    ac = correlate(x, x, mode="full", method="fft")[len(x)-1:len(x)+high]
    energy = np.r_[0., np.cumsum(x*x)]
    lag = np.arange(high+1)
    norm = np.sqrt(np.maximum((energy[len(x)-lag]) * (energy[-1]-energy[lag]), 1e-12))
    ac = ac / norm
    peaks, _ = find_peaks(ac)
    peaks = peaks[(peaks >= low) & (peaks < high)]
    if not len(peaks):
        return None, 0.0
    best = float(np.max(ac[peaks]))
    if best < .65:
        return None, max(0., best)
    k = int(peaks[np.flatnonzero(ac[peaks] >= max(.65, best*.92))[0]])
    a,b,c = ac[k-1:k+2]
    denom = a-2*b+c
    offset = float(np.clip(.5*(a-c)/denom, -.5,.5)) if abs(denom)>1e-9 else 0.
    return float(rate/(k+offset)), float(np.clip(b,0,1))

def analyze(data: bytes, target_hz: float | None = None):
    x, duration, clipping = decode_wav(data)
    size, hop = 1024, 320
    points = []
    for start in range(0, len(x)-size+1, hop):
        frame = x[start:start+size]
        rms = float(np.sqrt(np.mean(frame*frame)))
        hz, periodicity = pitch(frame)
        points.append({"t": round((start+size/2)/RATE, 3), "hz": round(hz,2) if hz else None,
                       "periodicity":round(periodicity,3), "dbfs":round(20*np.log10(max(rms,1e-8)),1)})
    f = np.array([p["hz"] for p in points if p["hz"] is not None])
    voiced = len(f)/max(1,len(points))
    warnings = []
    if clipping > .001:
        warnings.append("检测到削波，请降低输入增益后重录。")
    if voiced < .35:
        warnings.append("可靠周期性片段较少；可能包含静音、噪声、非周期发声或伴奏。")
    if len(f) < 5:
        warnings.append("有效音高样本不足，不进行音高评价。")
    med = float(np.median(f)) if len(f)>=5 else None
    cents = 1200*np.log2(f/target_hz) if target_hz and med is not None else None
    spread = 1200*np.log2(f/med) if med is not None else None
    return {"duration_s":round(duration,3), "voiced_fraction":round(voiced,3),
            "periodic_duration_s":round(len(f)*hop/RATE,2), "clipping_fraction":round(clipping,5),
            "median_hz":round(med,2) if med is not None else None,
            "pitch_p10_hz":round(float(np.percentile(f,10)),2) if med is not None else None,
            "pitch_p90_hz":round(float(np.percentile(f,90)),2) if med is not None else None,
            "pitch_iqr_cents":round(float(np.percentile(spread,75)-np.percentile(spread,25)),1) if spread is not None else None,
            "target_hz":target_hz, "median_target_error_cents":round(float(np.median(cents)),1) if cents is not None else None,
            "within_50_cents_fraction":round(float(np.mean(np.abs(cents)<=50)),3) if cents is not None else None,
            "warnings":warnings, "frames":points, "advanced":advanced(x,RATE,points,clipping), "voice_quality":quality(x,RATE,points,clipping)}
