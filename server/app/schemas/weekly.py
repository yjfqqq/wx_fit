from datetime import date

from pydantic import BaseModel


class WeeklyMetrics(BaseModel):
    """周报的量化指标。没有数据的项统一为 0 / None，前端按空态处理"""

    start_weight: float | None = None
    end_weight: float | None = None
    change: float | None = None
    record_days: int = 0
    streak_days: int = 0
    avg_intake: int = 0
    avg_steps: int = 0
    exercise_count: int = 0
    exercise_min: int = 0
    avg_protein: int = 0
    budget_kcal: int | None = None
    budget_hit_days: int = 0
    over_budget_days: int = 0


class WeeklyReportOut(BaseModel):
    has_data: bool
    start_date: date
    end_date: date
    date_range_text: str
    metrics: WeeklyMetrics
    highlights: list[str] = []
    improvements: list[str] = []
    next_goals: list[str] = []
    nickname: str = ""
