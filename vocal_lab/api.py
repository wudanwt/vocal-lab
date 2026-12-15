from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from .acoustics import analyze, MAX_BYTES
from .training import EXERCISES, BY_ID, feedback
from .models import UnavailableVocalSense

app = FastAPI(title="Vocal Lab", version="0.2.0")
model = UnavailableVocalSense()

@app.get("/api/health")
def health():
    return {"status":"ok","vocal_sense":"unavailable"}

@app.get("/api/exercises")
def exercises():
    return EXERCISES

@app.post("/api/analyze")
async def analyze_audio(request: Request, exercise_id: str = "sustain",
                        target_hz: float = Query(220, ge=65, le=1100)):
    exercise = BY_ID.get(exercise_id)
    if not exercise:
        raise HTTPException(400,"未知训练项目")
    data = bytearray()
    async for chunk in request.stream():
        if len(data)+len(chunk)>MAX_BYTES:
            raise HTTPException(413,"录音过大")
        data.extend(chunk)
    try:
        result = await run_in_threadpool(analyze, bytes(data), target_hz if exercise["target"] else None)
    except ValueError as e:
        raise HTTPException(422,str(e)) from e
    result["feedback"] = feedback(result, exercise)
    result["vocal_sense"] = model.predict(bytes(data),exercise_id)
    return result

app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent/"web",html=True),name="studio")
