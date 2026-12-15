"""Bounded exercises: target notes are never a prescription for vocal range."""
from .training import BY_ID
PATTERNS={"steady":[0],"five":[0,2,4,5,7,5,4,2,0],"third":[0,2,4,2,0],"octave":[0,4,7,12,7,4,0]}

def plan(exercise_id, low_midi, high_midi, root_midi, pattern):
    if exercise_id not in BY_ID or pattern not in PATTERNS:raise ValueError("未知课程或音阶")
    if not 36<=low_midi<=root_midi<=high_midi<=84:raise ValueError("请选择已知舒适音区内的起音")
    offsets=PATTERNS[pattern]
    if root_midi+max(offsets)>high_midi:raise ValueError("音阶超出舒适音区，请降低起音或选择短音阶")
    notes=[{"midi":root_midi+i,"hz":round(440*2**((root_midi+i-69)/12),3),"duration_s":1.0 if pattern!="steady" else 3.0} for i in offsets]
    return {"exercise_id":exercise_id,"notes":notes,"cue":BY_ID[exercise_id]["cue"],"rest_s":20,
            "warning":"仅在舒适音区练习；感觉疼痛、明显疲劳或紧张时停止。音阶示范不是声区诊断。"}
