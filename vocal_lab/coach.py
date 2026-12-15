"""Deterministic lesson decisions with explicit evidence, not clinical diagnosis."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .courses import plan as scale_plan
from .training import BY_ID

Exercise = Literal["sustain","chest","head","mix","hum","breath","glide","vowel"]
Goal = Literal["pitch","steady","resonance_explore","transition_explore","vowel_explore"]
FIXED={"sustain","chest","head","hum","vowel"}
GOALS={
    "pitch":("sustain","steady","听音与稳定音高"),
    "steady":("sustain","steady","舒适直声长音"),
    "resonance_explore":("hum","steady","轻柔哼鸣体验"),
    "transition_explore":("glide","third","舒适音区滑音探索"),
    "vowel_explore":("vowel","steady","单元音清晰度探索"),
}

class Evidence(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    exercise: Exercise
    target_hz: float | None=Field(default=None,ge=65,le=1100)
    quality: bool
    comfort: Literal["none","unknown","uncomfortable","pain"]
    error_cents: float | None=Field(default=None,ge=-10000,le=10000)
    iqr_cents: float | None=Field(default=None,ge=0,le=10000)
    voiced_fraction: float | None=Field(default=None,ge=0,le=1)
    prior_count: int=Field(default=0,ge=0,le=20)
    prior_abs_error: float | None=Field(default=None,ge=0,le=10000)
    prior_iqr: float | None=Field(default=None,ge=0,le=10000)
    event_count: int | None=Field(default=None,ge=0,le=100)

    @model_validator(mode="after")
    def consistent(self):
        if self.exercise in FIXED and self.target_hz is None:raise ValueError("固定音高练习缺少目标")
        if self.exercise not in FIXED and (self.target_hz is not None or self.error_cents is not None):raise ValueError("自由滑音不提供固定目标误差")
        if self.prior_count<3 and (self.prior_abs_error is not None or self.prior_iqr is not None):raise ValueError("基线至少需要三次有效观测")
        return self

class LessonRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    goal: Goal
    low_midi: int=Field(ge=36,le=84,strict=True)
    high_midi: int=Field(ge=36,le=84,strict=True)
    root_midi: int=Field(ge=36,le=84,strict=True)
    confirmed: bool
    comfort: Literal["none","unknown","uncomfortable","pain"]="unknown"
    @model_validator(mode="after")
    def range_ok(self):
        if not self.low_midi<=self.root_midi<=self.high_midi:raise ValueError("起音不在舒适音区")
        return self

def decision(e: Evidence):
    evidence=[{"id":"E1","metric":"comfort","value":e.comfort},{"id":"E2","metric":"quality","value":e.quality}]
    def result(action,text,refs,metric=None):
        return {"action":action,"message":text,"evidence":evidence,"references":refs,"metric":metric,
                "limits":"来自提交的声学摘要及规则，不是生理状态或发声正误诊断；未验证的教师属性不触发纠正。"}
    if e.comfort!="none":
        return result("stop","先停止本轮练习；未确认舒适感时不继续。疼痛或持续嘶哑请寻求专业指导。",["E1"])
    if not e.quality or e.voiced_fraction is None or e.voiced_fraction<.35:
        return result("recheck","先检查干声、输入增益与环境，舒适时再录制。",["E2"])
    if e.exercise in FIXED:
        if e.error_cents is None or e.iqr_cents is None:return result("recheck","缺少有效音高指标，暂不评价。",["E2"])
        evidence.extend([{"id":"E3","metric":"target_error_cents","value":e.error_cents},{"id":"E4","metric":"pitch_iqr_cents","value":e.iqr_cents}])
        if e.prior_count>=3:
            evidence.append({"id":"E5","metric":"same_condition_baseline","value":{"count":e.prior_count,"abs_error":e.prior_abs_error,"iqr":e.prior_iqr}})
        if abs(e.error_cents)>50:return result("retest","先听目标音，以相同元音及舒适力度短唱；休息后同条件复测。",["E3"],"abs_error")
        if e.exercise=="sustain" and e.iqr_cents>50:return result("retest","若目标是直声长音，缩短练习时长，轻声复唱；不要压制自然颤音。",["E4"],"iqr")
        return result("observe","本次固定音高指标可供观察，不必提高音高或音量；继续积累同条件记录。",["E3","E4"])
    if e.exercise in ("mix","glide") and e.event_count is not None and e.event_count>0:
        evidence.append({"id":"E3","metric":"candidate_events","value":e.event_count})
        return result("listen","回听候选突变，区分有意换音与可能间断；若舒适，可缩小滑音范围。",["E3"])
    return result("observe","回听录音与记录舒适感；目前没有足够证据评价该技巧。",["E1","E2"])

def lesson(r: LessonRequest):
    if not r.confirmed or r.comfort!="none":
        return {"status":"blocked","reason":"需确认已知舒适音域及本次发声舒适感；不适时停止。","steps":[]}
    exercise,pattern,title=GOALS[r.goal]
    # Exploration is not an automatic increase in range.
    if pattern=="third" and r.root_midi+4>r.high_midi:
        return {"status":"blocked","reason":"当前起音无法容纳三度示范，请自行选择舒适起音。","steps":[]}
    notes=scale_plan(exercise,r.low_midi,r.high_midi,r.root_midi,pattern)["notes"]
    target=notes[0]["hz"] if exercise in FIXED else None
    cue=BY_ID[exercise]["cue"]
    if exercise=="vowel":cue="选择一个元音，保持同一舒适音高与力度；本轮不混合元音。"
    steps=[
        {"id":"listen","kind":"listen","title":"听参考音","instruction":"先听示范；不要求模仿音色。","notes":notes},
        {"id":"baseline","kind":"record","title":"记录基线","instruction":cue,"exercise":exercise,"target_hz":target,"max_seconds":10},
        {"id":"rest1","kind":"rest","title":"休息","seconds":20,"instruction":"自然呼吸，出现不适即停止。"},
        {"id":"practice","kind":"practice","title":"专项练习","instruction":cue+" 只做一次舒适尝试，不推高音量或音域。","exercise":exercise,"target_hz":target,"max_seconds":10},
        {"id":"rest2","kind":"rest","title":"休息","seconds":20,"instruction":"确认仍舒适才继续。"},
        {"id":"retest","kind":"record","title":"同条件复测","instruction":"使用相同设备、元音、力度、目标音与任务；回听并保存摘要。","exercise":exercise,"target_hz":target,"max_seconds":10},
    ]
    return {"status":"ready","goal":r.goal,"title":title,"steps":steps,"limits":"短时探索计划；不是声乐教师处方，不自动升级音域。复测不等于疗效或技巧纠正成功。"}
