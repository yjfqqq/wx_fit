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
    avg_intake_change: int | None = None
    avg_steps: int = 0
    avg_steps_change: int | None = None
    avg_water_ml: int = 0
    avg_water_change: int | None = None
    exercise_count: int = 0
    exercise_min: int = 0
    exercise_min_change: int | None = None
    avg_protein: int = 0
    budget_kcal: int | None = None
    budget_hit_days: int = 0
    over_budget_days: int = 0
    # 体型：最近一次值 + 本周变化 + 分级徽章（tone ∈ good/warn/bad 供前端上色）
    body_fat: float | None = None
    body_fat_change: float | None = None
    body_fat_level: str = ""
    body_fat_tone: str = ""
    waist_cm: float | None = None
    waist_change: float | None = None
    waist_level: str = ""
    waist_tone: str = ""


class WeightPointOut(BaseModel):
    """周内某一天的真实体重记录（缺天就是没有，前端按稀疏点画线）"""

    date: date
    kg: float


class WeeklyReportOut(BaseModel):
    has_data: bool
    start_date: date
    end_date: date
    date_range_text: str
    metrics: WeeklyMetrics
    weight_points: list[WeightPointOut] = []
    highlights: list[str] = []
    improvements: list[str] = []
    next_goals: list[str] = []
    nickname: str = ""
