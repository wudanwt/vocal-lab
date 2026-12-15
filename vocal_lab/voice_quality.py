"""Praat-backed acoustic measurements. No physiological or medical inference."""
import numpy as np
import parselmouth

def quality(x, rate, frames, clipping):
    out={"status":"unavailable","hnr_db":None,"cpp_db":None,"limitations":[
        "HNR 受音高、元音、环境和算法影响，不等于漏气程度。",
        "CPP 为 Praat power cepstrogram 峰值显著度估计，非平滑 CPPS；不能单独判定声带闭合或紧张。"]}
    if clipping>.001 or len(x)<rate*.3:return out
    # Measure contiguous reliable intervals; do not concatenate discontinuities.
    runs=[]; run=[]
    for p in frames:
        if p["hz"] is not None and p["periodicity"]>=.75:
            if run and p["t"]-run[-1]["t"]>.031:runs.append(run);run=[]
            run.append(p)
        elif run:runs.append(run);run=[]
    if run:runs.append(run)
    runs=[r for r in runs if len(r)>=15]
    if not runs:return out
    hnrs=[];cpps=[]
    for r in runs:
        a=max(0,int((r[0]["t"]-.01)*rate));b=min(len(x),int((r[-1]["t"]+.01)*rate))
        try:
            snd=parselmouth.Sound(x[a:b],sampling_frequency=rate)
            h=snd.to_harmonicity_cc(time_step=.01,minimum_pitch=65,silence_threshold=.1,periods_per_window=4.5)
            valid=h.values.ravel();valid=valid[np.isfinite(valid)&(valid>-100)]
            hnrs.extend(valid.tolist())
            # Slice individual power cepstra; no CPPS claim.
            pc=parselmouth.praat.call(snd,"To PowerCepstrogram",60,.01,5000,50)
            for t in np.linspace(snd.xmin+.1,snd.xmax-.1,min(10,max(1,len(r)//10))):
                cep=parselmouth.praat.call(pc,"To PowerCepstrum (slice)",float(t))
                val=parselmouth.praat.call(cep,"Get peak prominence",65,600,"Parabolic",.001,.05,"Straight","Robust")
                if np.isfinite(val):cpps.append(float(val))
        except (parselmouth.PraatError,ValueError):
            continue
    if hnrs:out["hnr_db"]=round(float(np.median(hnrs)),2)
    if cpps:out["cpp_db"]=round(float(np.median(cpps)),2)
    if hnrs or cpps:out["status"]="experimental"
    return out
