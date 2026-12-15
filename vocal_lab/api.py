from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from .acoustics import analyze, MAX_BYTES
from .training import EXERCISES, BY_ID, feedback
from .models import load_model
from .courses import plan
from .coach import Evidence, LessonRequest, decision, lesson
from .agent_bridge import ExplainRequest, explain

app = FastAPI(title="Vocal Lab", version="0.11.0")
model = load_model()

@app.get("/api/health")
def health():
    return {"status":"ok","vocal_sense":model.status}

@app.get("/api/exercises")
def exercises():
    return EXERCISES

@app.get("/api/course-plan")
def course_plan(exercise_id: str, low_midi: int, high_midi: int, root_midi: int, pattern: str="third"):
    try:
        return plan(exercise_id,low_midi,high_midi,root_midi,pattern)
    except ValueError as e:
        raise HTTPException(422,str(e)) from e

@app.post("/api/coach/decision")
def coach_decision(evidence: Evidence):
    return decision(evidence)

@app.post("/api/coach/lesson")
def coach_lesson(request: LessonRequest):
    return lesson(request)

@app.post("/api/coach/explain")
def coach_explain(request: ExplainRequest):
    try:
        return explain(request)
    except ValueError as e:
        raise HTTPException(503,"本地智能体配置无效") from e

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
    result["vocal_sense"] = await run_in_threadpool(model.predict, bytes(data), exercise_id)
    return result

app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent/"web",html=True),name="studio")
