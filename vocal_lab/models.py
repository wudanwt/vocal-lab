"""VocalSense adapter contract; no validated checkpoint ships in this MVP."""
from typing import Protocol

class VocalSense(Protocol):
    def predict(self, wav: bytes, exercise_id: str) -> dict: ...

class UnavailableVocalSense:
    def predict(self, wav: bytes, exercise_id: str) -> dict:
        return {"status":"unavailable","model_version":None,"predictions":[],
                "reason":"尚未训练及验证声区、共鸣、气声与发声紧张倾向模型"}
