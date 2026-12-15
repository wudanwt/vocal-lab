"""Exercise catalogue and deterministic, goal-aware educational feedback."""
EXERCISES = [
 {"id":"sustain","name":"稳定长音","cue":"用舒适音量轻唱 Ma，维持同一音高约 3 秒。","target":True},
 {"id":"chest","name":"胸声体验","cue":"在自然说话附近的舒适音区轻唱 Ma，不要刻意压低或加重。","target":True},
 {"id":"head","name":"头声体验","cue":"轻柔唱 Wu，在舒适的较高音区尝试，不强求音量。","target":True},
 {"id":"mix","name":"混声衔接","cue":"轻声 Mum 上下滑音，不强推高音；以自然衔接为目标。","target":False},
 {"id":"hum","name":"哼鸣共鸣","cue":"轻闭嘴哼 M 或 NG，感受振动但不要追求固定位置。","target":True},
 {"id":"breath","name":"气息协调","cue":"短时轻柔唇颤音；感觉吃力时停止，不刻意憋气。","target":False},
 {"id":"glide","name":"换声滑音","cue":"在舒适音域内缓慢 Wu 上下滑音，不必追求最高音。","target":False},
 {"id":"vowel","name":"元音训练","cue":"依次轻唱 A、E、I、O、U，保持舒适音高。","target":True},
]
BY_ID = {e["id"]:e for e in EXERCISES}

def feedback(result, exercise):
    if result["warnings"]:
        return {"status":"review_quality","message":"先检查录音质量，再按相同条件复测。","next":exercise["cue"]}
    if exercise["target"] and result["median_target_error_cents"] is not None:
        error = result["median_target_error_cents"]
        if abs(error)>50:
            return {"status":"practice","message":"有效片段的中位音高偏"+("高" if error>0 else "低")+"；先听参考音，再以舒适力度复唱。","next":exercise["cue"]}
        if result["pitch_iqr_cents"]>50:
            return {"status":"practice","message":"本次长音音高分布较宽。若目标是直声长音，可缩短练习时间，轻声复唱。","next":exercise["cue"]}
        return {"status":"observe","message":"本次有效片段的中位音高接近目标。可同条件复测，观察稳定性变化。","next":exercise["cue"]}
    events = result.get("advanced", {}).get("events", [])
    if exercise["id"] in ("mix","glide") and events:
        first = events[0]["t"]
        return {"status":"practice","message":f"{first:.2f} 秒附近检测到音高突变或周期性间断。先回听该位置；若不是有意换音，可减慢滑音速度并缩小音域复测。","next":exercise["cue"]}
    return {"status":"observe","message":"查看音高曲线与录音回放；当前仅测量声学表现，不判定声区或腔体状态。","next":exercise["cue"]}
