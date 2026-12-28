"""Rule-based weak-sound practice. Explainable, offline-friendly, no vectors,
no child identifiers: input is aggregate per-sound counts only."""
from pydantic import BaseModel, Field


class SoundStat(BaseModel):
    sound: str = Field(min_length=1, max_length=8)
    attempts: int = Field(ge=0)
    correct: int = Field(ge=0)
    close: int = Field(ge=0, default=0)


class PracticeItem(BaseModel):
    sound: str
    mastery_score: float
    reason: str


class PracticePlan(BaseModel):
    items: list[PracticeItem]
    note: str = "Rule-based from attempt counts. Encouragement only; never a grade."


def mastery_score(stat: SoundStat) -> float:
    if stat.attempts == 0:
        return 0.0
    return min(1.0, (stat.correct + 0.5 * stat.close) / stat.attempts)


def practice_plan(stats: list[SoundStat], limit: int = 3) -> PracticePlan:
    scored = []
    for stat in stats:
        score = mastery_score(stat)
        if stat.attempts == 0:
            reason = "not practised yet"
        elif score < 0.6:
            reason = "weak sound: short extra practice"
        elif score < 0.85 or stat.attempts < 5:
            reason = "building confidence"
        else:
            continue  # mastered for now; spacing handles review
        scored.append(PracticeItem(sound=stat.sound, mastery_score=round(score, 3), reason=reason))
    scored.sort(key=lambda item: (item.mastery_score, item.sound))
    return PracticePlan(items=scored[: max(1, min(limit, 5))])
