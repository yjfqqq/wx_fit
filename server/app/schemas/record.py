from datetime import date, datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class WeightIn(BaseModel):
    weight_kg: float = Field(gt=0, le=400)
    record_date: date
    body_fat: float | None = Field(default=None, ge=0, le=100)
    waist_cm: float | None = Field(default=None, gt=0, le=300)
    note: str = ""


class WeightOut(ORMModel):
    id: int
    record_date: date
    weight_kg: float
    body_fat: float | None
    waist_cm: float | None
    note: str
    # 记录时刻（精确到时分展示在首页）；TimestampMixin 自带，ORM 读取直接带出
    created_at: datetime


class MealIn(BaseModel):
    """快速记录：只传 meal_type + title（可另带 calories，为 AI 估算或手填值）
    查库记录：传 food_id + amount_g + food_source，后端自动算热量与营养素"""

    record_date: date
    meal_type: int = Field(default=1, ge=1, le=4)
    title: str = ""
    food_id: int | None = None
    # system / custom：两张食物表 id 各自独立，必须指明查哪张
    food_source: str = Field(default="system", pattern="^(system|custom)$")
    amount_g: float | None = Field(default=None, gt=0, le=5000)
    # 快速记录的热量：没有 food_id 时直接采用；有 food_id 时以后端算出的为准
    calories: float | None = Field(default=None, ge=0, le=20000)
    # 快速记录（AI 估算）可携带的单份营养素（克）；无 food_id 时直接采用
    protein: float | None = Field(default=None, ge=0, le=500)
    fat: float | None = Field(default=None, ge=0, le=500)
    carbs: float | None = Field(default=None, ge=0, le=500)
    note: str = ""


class MealBatchItem(BaseModel):
    """批量记一餐里的单个食物（food_id + source 定位到具体那张食物表）"""

    food_id: int
    food_source: str = Field(default="system", pattern="^(system|custom)$")
    amount_g: float = Field(gt=0, le=5000)
    title: str = ""


class MealBatchIn(BaseModel):
    """一次把多个食物记进同一餐。

    「选择食物」页支持多选，逐个 POST /records/meal 会出现多次 toast、
    多次重算汇总，所以整批提交、一次提交一次重算。
    """

    record_date: date
    meal_type: int = Field(default=1, ge=1, le=4)
    items: list[MealBatchItem] = Field(min_length=1, max_length=30)


class CopyMealIn(BaseModel):
    """复制上一餐：把最近一次同餐次的记录整批复制到目标日期"""

    to_date: date
    meal_type: int = Field(ge=1, le=4)


class LastMealOut(BaseModel):
    """上一次同餐次的摘要，用于「复制 9月6日 午餐」这类文案"""

    from_date: date | None = None
    count: int = 0
    titles: list[str] = []
    calories: int = 0


class MealOut(ORMModel):
    id: int
    record_date: date
    meal_type: int
    food_id: int | None
    title: str
    amount_g: float | None
    calories: float | None
    protein: float | None
    fat: float | None
    carbs: float | None
    note: str


class WaterDailyIn(BaseModel):
    record_date: date
    amount_ml: int = Field(ge=0, le=20000)


class WaterDailyOut(ORMModel):
    record_date: date
    amount_ml: int


class StepsSyncIn(BaseModel):
    """微信步数同步：wx.login 的 code + wx.getWeRunData 的加密数据，由后端解密"""

    code: str
    encrypted_data: str
    iv: str


class StepOut(ORMModel):
    record_date: date
    steps: int


class ExerciseIn(BaseModel):
    record_date: date
    item_id: int | None = None
    name: str = ""
    duration_min: int = Field(default=0, ge=0, le=1440)
    intensity: int = Field(default=2, ge=1, le=3)
    steps: int | None = Field(default=None, ge=0)
    # 用户手填的消耗千卡（来自记录页「预计消耗」可改输入框）；
    # 给了就用它，不给才按 MET × 体重 × 时长估算
    calories: float | None = Field(default=None, ge=0, le=10000)
    note: str = ""


class ExerciseOut(ORMModel):
    id: int
    record_date: date
    item_id: int | None
    name: str
    duration_min: int
    intensity: int
    steps: int | None
    calories: float | None
    note: str


class SummaryOut(BaseModel):
    """某日总览"""

    date: date
    intake_kcal: float
    burn_kcal: float
    net_kcal: float
    budget_kcal: float | None
    remaining_kcal: float | None
    weight_kg: float | None
    protein: float
    fat: float
    carbs: float
    meal_count: int
    exercise_count: int
    # 有记录但没热量的条数，用于提示用户
    unknown_calorie_count: int


class CalendarDayOut(BaseModel):
    """减肥日历 · 单日。

    score/level 只由当天行为完成度决定，与体重涨跌无关。
    is_future 的日期不参与评分，前端也不渲染失败态。
    """

    date: date
    score: int = 0
    level: str = "empty"  # excellent / good / normal / empty

    weight: float | None = None
    weight_recorded: bool = False
    has_meal: bool = False          # 当天有没有任何一条饮食记录
    food_recorded: bool = False     # 早/午/晚中是否至少记了 2 个主餐
    calorie_target_met: bool = False
    calorie_target: float | None = None
    intake_kcal: float = 0

    steps_available: bool = False   # 未授权微信步数时为 False，第三个状态点不显示
    steps_target_met: bool = False
    steps: int | None = None

    exercise: bool = False          # 运动不参与评分，只作为状态展示
    # 当天做过的运动名（最多 3 个），日历按名字显示对应图标
    exercise_names: list[str] = []

    is_future: bool = False
    is_today: bool = False


class CalendarSummaryOut(BaseModel):
    """减肥日历 · 月度统计。没有数据的项返回 None，前端直接隐藏"""

    record_days: int = 0
    excellent_days: int = 0
    calorie_target_days: int = 0
    exercise_days: int = 0
    avg_steps: int | None = None
    weight_change: float | None = None
    waist_change: float | None = None
    streak_days: int = 0
    max_streak_days: int = 0
    steps_available: bool = False
    step_goal: int = 8000


class CalendarOut(BaseModel):
    year: int
    month: int
    summary: CalendarSummaryOut
    days: list[CalendarDayOut]


class DayWeightOut(BaseModel):
    value: float | None = None
    change: float | None = None
    waist: float | None = None


class DayCalorieOut(BaseModel):
    intake: float = 0
    target: float | None = None


class DayNutritionOut(BaseModel):
    protein: float = 0
    fat: float = 0
    carbs: float = 0


class DayStepsOut(BaseModel):
    available: bool = False
    value: int | None = None
    target: int = 8000


class DayExerciseItemOut(BaseModel):
    name: str = ""
    minutes: int = 0


class DayExerciseOut(BaseModel):
    has_exercise: bool = False
    minutes: int = 0
    calories: float = 0
    items: list[DayExerciseItemOut] = []


class DayStatusOut(BaseModel):
    weight_recorded: bool = False
    food_recorded: bool = False
    calorie_target_met: bool = False
    steps_target_met: bool = False


class DayDetailOut(BaseModel):
    """减肥日历 · 每日详情（底部弹层）"""

    date: date
    score: int = 0
    level: str = "empty"
    is_future: bool = False
    weight: DayWeightOut
    calorie: DayCalorieOut
    nutrition: DayNutritionOut
    steps: DayStepsOut
    exercise: DayExerciseOut
    status: DayStatusOut


class WeightPoint(BaseModel):
    date: date
    weight: float
    avg7: float | None


class WeightStatsOut(BaseModel):
    points: list[WeightPoint]
    total_change: float | None
    weekly_rate: float | None


class BodyPoint(BaseModel):
    """体型趋势单个点：value 为所选指标值，avg7 为 7 日移动平均"""

    date: date
    value: float
    avg7: float | None


class BodyMetricOut(BaseModel):
    """一条体型指标（体重 / BMI / 体脂率 / 腰围）"""

    key: str  # weight / bmi / body_fat / waist
    label: str
    unit: str
    decimals: int  # 前端展示保留几位
    points: list[BodyPoint]
    latest: float | None
    change: float | None  # 区间变化（末值 - 首值）
    level: str  # BMI 分级 / 体脂分级 / 腰围分级，体重为空串
    tone: str  # good / warn / bad，前端上色用
    has_data: bool


class BodyStatsOut(BaseModel):
    days: int
    height_cm: float | None
    gender: int
    metrics: list[BodyMetricOut]


class CaloriePoint(BaseModel):
    date: date
    intake: float
    burn: float


class OverviewOut(BaseModel):
    start_weight: float | None
    current_weight: float | None
    target_weight: float | None
    total_lost: float | None
    weekly_rate: float | None
    streak_days: int
    recorded_days: int
