"""趋势页数据与本地规则分析"""

from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.record import DailySummary
from app.models.user import Goal, User, UserProfile
from app.schemas.record import (
    BodyMetricOut,
    BodyPoint,
    BodyStatsOut,
    CaloriePoint,
    OverviewOut,
    WeightPoint,
    WeightStatsOut,
)
from app.services.calc import (
    calc_age,
    calc_bmi,
    calc_bmr,
    calc_body_fat_level,
    calc_daily_budget,
    calc_progress,
    calc_tdee,
    calc_waist_level,
    moving_average,
    predict_goal_date,
    weekly_change_rate,
)
from app.services.ai_analysis import analyze, gather_stats, rule_analysis
from app.services.summary import get_body_series, get_weight_series
from app.schemas.auth import PlanOut
from app.core.time import today_cn

router = APIRouter(prefix="/stats", tags=["统计"])

# 连续记录天数最多往前回溯多少天（够覆盖一整年）
LOOKBACK_DAYS = 400


def _profile_map(db: Session, user_id: int) -> tuple[UserProfile | None, Goal | None]:
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    goal = db.scalar(select(Goal).where(Goal.user_id == user_id))
    return profile, goal


@router.get("/weight", response_model=WeightStatsOut, summary="体重趋势与移动平均")
def weight_stats(
    days: int = Query(default=30, ge=7, le=365),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    end = today_cn()
    start = end - timedelta(days=days - 1)
    pairs = get_weight_series(db, user.id, start, end)
    by_date = dict(pairs)

    # 生成连续日期轴，没有记录的日期 weight 为 None
    axis = [start + timedelta(days=i) for i in range(days)]
    values = [by_date.get(d) for d in axis]
    avgs = moving_average(values, window=7)

    points = []
    for d, v, a in zip(axis, values, avgs):
        if v is None:
            continue
        points.append(WeightPoint(date=d, weight=v, avg7=a))

    total_change = None
    real = [w for _, w in pairs]
    if len(real) >= 2:
        total_change = round(real[-1] - real[0], 2)

    return WeightStatsOut(
        points=points,
        total_change=total_change,
        weekly_rate=weekly_change_rate(pairs),
    )


# key, 展示名, 单位, 小数位
BODY_METRICS = (
    ("weight", "体重", "kg", 1),
    ("bmi", "BMI", "", 1),
    ("body_fat", "体脂率", "%", 1),
    ("waist", "腰围", "cm", 1),
)

_BMI_TONE = {"正常": "good", "偏瘦": "warn", "超重": "warn", "肥胖": "bad"}


@router.get("/body", response_model=BodyStatsOut, summary="体型四维趋势")
def body_stats(
    # 横屏趋势详情的月 / 年视图需要读取长期历史；响应仍只返回实际记录点，
    # 连续日期轴用于计算 7 日均线，不会把数千个空日期传给前端。
    days: int = Query(default=30, ge=7, le=3650),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """体重 / BMI / 体脂率 / 腰围 四条曲线一次取回。

    BMI 由「当日体重 + 身高」现算，没填身高时 BMI 指标整体为空；
    体脂、腰围没填的日子直接断线，不插值，避免假趋势。
    """
    profile, _goal = _profile_map(db, user.id)
    height = float(profile.height_cm) if profile and profile.height_cm else None
    gender = profile.gender if profile else 0

    end = today_cn()
    start = end - timedelta(days=days - 1)
    series = get_body_series(db, user.id, start, end)
    by_date = {s["date"]: s for s in series}
    axis = [start + timedelta(days=i) for i in range(days)]
    # BMI 分级要用「体重」算，不能拿已经算好的 BMI 值再套一次公式
    last_weight = series[-1]["weight"] if series else None

    def raw_of(item: dict, key: str) -> float | None:
        if key == "weight":
            return item["weight"]
        if key == "bmi":
            if not height:
                return None
            bmi, _ = calc_bmi(item["weight"], height)
            return bmi
        if key == "body_fat":
            return item["body_fat"]
        return item["waist_cm"]

    metrics = []
    for key, label, unit, decimals in BODY_METRICS:
        values = [raw_of(by_date[d], key) if d in by_date else None for d in axis]
        avgs = moving_average(values, window=7)
        real = [v for v in values if v is not None]

        points = [
            BodyPoint(date=d, value=v, avg7=a)
            for d, v, a in zip(axis, values, avgs)
            if v is not None
        ]
        latest = real[-1] if real else None
        change = round(real[-1] - real[0], 2) if len(real) >= 2 else None

        level, tone = "", ""
        if key == "bmi" and latest is not None:
            _, level = calc_bmi(last_weight, height) if (height and last_weight) else (None, "")
            level = level or ""
            tone = _BMI_TONE.get(level, "")
        elif key == "body_fat":
            level, tone = calc_body_fat_level(latest, gender)
        elif key == "waist":
            level, tone = calc_waist_level(latest, gender)

        metrics.append(
            BodyMetricOut(
                key=key,
                label=label,
                unit=unit,
                decimals=decimals,
                points=points,
                latest=latest,
                change=change,
                level=level,
                tone=tone,
                has_data=bool(real),
            )
        )

    return BodyStatsOut(days=days, height_cm=height, gender=gender, metrics=metrics)


@router.get("/calories", response_model=list[CaloriePoint], summary="热量收支序列")
def calorie_stats(
    days: int = Query(default=30, ge=7, le=365),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    end = today_cn()
    start = end - timedelta(days=days - 1)
    rows = db.scalars(
        select(DailySummary)
        .where(
            DailySummary.user_id == user.id,
            DailySummary.summary_date >= start,
            DailySummary.summary_date <= end,
        )
        .order_by(DailySummary.summary_date)
    ).all()
    by_date = {r.summary_date: r for r in rows}

    out = []
    for i in range(days):
        d = start + timedelta(days=i)
        s = by_date.get(d)
        out.append(
            CaloriePoint(
                date=d,
                intake=float(s.intake_kcal) if s else 0.0,
                burn=float(s.burn_kcal) if s else 0.0,
            )
        )
    return out


@router.get("/overview", response_model=OverviewOut, summary="总体概览")
def overview(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    profile, goal = _profile_map(db, user.id)
    end = today_cn()
    pairs = get_weight_series(db, user.id, end - timedelta(days=365), end)
    current = pairs[-1][1] if pairs else None

    start_weight = float(goal.start_weight) if goal and goal.start_weight else None
    if start_weight is None and pairs:
        start_weight = pairs[0][1]

    total_lost = None
    if start_weight is not None and current is not None:
        total_lost = round(start_weight - current, 2)

    # 连续记录天数：一次取回近 LOOKBACK 天汇总，再从今天往前数
    streak = 0
    cur = end
    recent = db.scalars(
        select(DailySummary)
        .where(
            DailySummary.user_id == user.id,
            DailySummary.summary_date >= end - timedelta(days=LOOKBACK_DAYS),
        )
        .order_by(DailySummary.summary_date.desc())
    ).all()
    for s in recent:
        if s.summary_date != cur:
            break  # 当天没记录，连续就此断掉
        if s.meal_count or s.exercise_count or s.weight_kg is not None:
            streak += 1
            cur -= timedelta(days=1)
        else:
            break

    recorded_days = (
        db.scalar(
            select(func.count())
            .select_from(DailySummary)
            .where(DailySummary.user_id == user.id)
        )
        or 0
    )

    return OverviewOut(
        start_weight=start_weight,
        current_weight=current,
        target_weight=float(goal.target_weight) if goal and goal.target_weight else None,
        total_lost=total_lost,
        weekly_rate=weekly_change_rate(pairs),
        streak_days=streak,
        recorded_days=recorded_days,
    )


@router.get("/plan", response_model=PlanOut, summary="BMR / TDEE / 热量预算测算")
def plan(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile, goal = _profile_map(db, user.id)
    end = today_cn()
    pairs = get_weight_series(db, user.id, end - timedelta(days=365), end)
    current = pairs[-1][1] if pairs else None
    if current is None and goal and goal.start_weight:
        # 还没有体重记录时用目标的初始体重兜底：刚设完目标就能出预算/进度/预测
        current = float(goal.start_weight)

    bmr = tdee = budget = bmi = None
    bmi_level = None
    if profile and profile.height_cm and current and profile.birthday:
        age = calc_age(profile.birthday)
        bmr = calc_bmr(profile.gender, current, float(profile.height_cm), age)
        tdee = calc_tdee(bmr, profile.activity_level)
        deficit = goal.daily_deficit if goal else 500
        budget = calc_daily_budget(tdee, deficit, profile.gender, bmr)
        bmi, bmi_level = calc_bmi(current, float(profile.height_cm))

    rate = weekly_change_rate(pairs)
    progress = None
    if goal and goal.start_weight and current and goal.target_weight:
        progress = calc_progress(
            float(goal.start_weight), current, float(goal.target_weight)
        )

    predict = None
    if goal and goal.target_weight and current:
        predict = predict_goal_date(current, float(goal.target_weight), rate)

    # 最近体脂 / 腰围（90 天内取最近一次），供首页体重卡直接展示
    body_rows = get_body_series(db, user.id, end - timedelta(days=89), end)
    body_fat = next(
        (float(r["body_fat"]) for r in reversed(body_rows) if r["body_fat"] is not None),
        None,
    )
    waist_cm = next(
        (float(r["waist_cm"]) for r in reversed(body_rows) if r["waist_cm"] is not None),
        None,
    )
    gender = profile.gender if profile else 0
    bf_level, bf_tone = calc_body_fat_level(body_fat, gender)
    w_level, w_tone = calc_waist_level(waist_cm, gender)

    return PlanOut(
        has_goal=bool(goal and goal.target_weight),
        bmr=round(bmr, 1) if bmr else None,
        tdee=round(tdee, 1) if tdee else None,
        daily_budget=budget,
        bmi=bmi,
        bmi_level=bmi_level,
        current_weight=current,
        progress=progress,
        weekly_rate=rate,
        predict_date=predict,
        body_fat=round(body_fat, 1) if body_fat is not None else None,
        body_fat_level=bf_level,
        body_fat_tone=bf_tone,
        waist_cm=round(waist_cm, 1) if waist_cm is not None else None,
        waist_level=w_level,
        waist_tone=w_tone,
    )


@router.get("/analysis", summary="本地规则分析（不依赖 AI）")
def analysis(
    days: int = Query(default=30, ge=7, le=90),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """纯规则引擎输出洞察：评分、阶段判断、风险提醒、下一步建议"""
    return rule_analysis(gather_stats(db, user.id, days))


@router.get("/ai-analysis", summary="AI 一键分析（失败自动回退本地规则）")
def ai_analysis(
    days: int = Query(default=30, ge=7, le=90),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """按所选区间（7/30/90 天）分析体重、饮食、运动数据。

    优先调用 AI 模型输出；未配 KEY、超时、余额不足、接口失败时
    自动回退本地规则分析，source 字段标明实际来源。
    """
    return analyze(db, user.id, days)
