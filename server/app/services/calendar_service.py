# -*- coding: utf-8 -*-
"""减肥日历聚合：月历 + 每日详情。

设计原则：
1. **全部实时聚合**，不新建 calendar_day / daily_score 这类冗余表。
   用户可能随时补记体重 / 饮食 / 运动 / 步数，落库分数必然和明细不同步。
2. 数据直接从 weight / meal / exercise / step 四张记录表聚合，
   不依赖 daily_summaries（历史数据可能没有汇总行）。
3. 评分只调 services.daily_score.calculate_daily_score，
   与 /summary/day 共用同一套算法，不存在两套评分。
4. 区间查询一律「一次查完在内存里分组」，不做逐日查库（N+1）。

时区：容器默认 UTC，用户在中国 / 新加坡（UTC+8），
所有「今天 / 未来日期」判断统一走 today_cn()，避免跨天时日期差一天。
"""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.time import today_cn  # noqa: F401  # 对外 re-export，勿删
from app.models.record import ExerciseRecord, MealRecord, StepRecord, WeightRecord
from app.services.budget import BudgetCalculator
from app.services.daily_score import (
    STEP_GOAL,
    calculate_daily_score,
    is_calorie_target_met,
    is_food_recorded,
    is_steps_target_met,
)

# 连续记录 / 预算回溯最多往前看多少天（够覆盖一整年）
LOOKBACK_DAYS = 400


def month_range(year: int, month: int) -> tuple[date, date]:
    """返回 (当月第一天, 次月第一天)。month 取值 1~12，越界由 date() 抛错。"""
    start = date(int(year), int(month), 1)
    end = date(int(year) + (int(month) == 12), (int(month) % 12) + 1, 1)
    return start, end


def month_days(year: int, month: int) -> list[date]:
    """当月所有日期。用标准 Date 推导，自动处理 28/29/30/31 天与闰年"""
    start, end = month_range(year, month)
    out = []
    cur = start
    while cur < end:
        out.append(cur)
        cur += timedelta(days=1)
    return out


def _f(v) -> float:
    return float(v) if v is not None else 0.0


# ------------------------------------------------------------------ 原始数据
def _body_map(db, user_id: int, start: date, end: date) -> dict[date, tuple]:
    """每日最后一次记录的 (体重, 腰围)，没填的维度为 None。

    end 为开区间。按 (日期, id) 升序取，同日后者覆盖前者 = 取最后一次。
    """
    rows = db.execute(
        select(
            WeightRecord.record_date,
            WeightRecord.weight_kg,
            WeightRecord.waist_cm,
        )
        .where(
            WeightRecord.user_id == user_id,
            WeightRecord.record_date >= start,
            WeightRecord.record_date < end,
        )
        .order_by(WeightRecord.record_date, WeightRecord.id)
    ).all()
    out: dict[date, tuple] = {}
    for record_date, weight, waist in rows:
        out[record_date] = (
            float(weight) if weight is not None else None,
            float(waist) if waist is not None else None,
        )
    return out


def _meal_map(db, user_id: int, start: date, end: date) -> dict[date, dict]:
    """每日饮食：热量合计 + 出现过的餐次集合 + 三大营养素"""
    rows = db.execute(
        select(
            MealRecord.record_date,
            MealRecord.meal_type,
            MealRecord.calories,
            MealRecord.protein,
            MealRecord.fat,
            MealRecord.carbs,
        ).where(
            MealRecord.user_id == user_id,
            MealRecord.record_date >= start,
            MealRecord.record_date < end,
        )
    ).all()
    out: dict[date, dict] = {}
    for record_date, meal_type, calories, protein, fat, carbs in rows:
        item = out.setdefault(
            record_date,
            {"types": set(), "intake": 0.0, "protein": 0.0, "fat": 0.0, "carbs": 0.0},
        )
        item["types"].add(int(meal_type))
        item["intake"] += _f(calories)
        item["protein"] += _f(protein)
        item["fat"] += _f(fat)
        item["carbs"] += _f(carbs)
    return out


def _date_set(db, model, user_id: int, start: date, end: date) -> set[date]:
    """区间内出现过的日期集合（一次查询，用于「有没有记录」判断）"""
    rows = db.execute(
        select(model.record_date)
        .where(
            model.user_id == user_id,
            model.record_date >= start,
            model.record_date < end,
        )
        .distinct()
    ).all()
    return {r[0] for r in rows}


def _exercise_map(db, user_id: int, start: date, end: date) -> dict[date, int]:
    """每日运动条数（同一天多条只算 1 个运动日）"""
    rows = db.execute(
        select(ExerciseRecord.record_date, func.count())
        .where(
            ExerciseRecord.user_id == user_id,
            ExerciseRecord.record_date >= start,
            ExerciseRecord.record_date < end,
        )
        .group_by(ExerciseRecord.record_date)
    ).all()
    return {d: int(c) for d, c in rows}


def _exercise_names_map(
    db, user_id: int, start: date, end: date, limit: int = 3
) -> dict[date, list[str]]:
    """每日做过哪些运动（按 id 升序，去重，最多 limit 个）。

    日历上要按「当天做的运动」显示对应图标，所以得把名字带出去；
    只查 exercise_records——微信步数在 step_records，不算运动。
    """
    rows = db.execute(
        select(ExerciseRecord.record_date, ExerciseRecord.name)
        .where(
            ExerciseRecord.user_id == user_id,
            ExerciseRecord.record_date >= start,
            ExerciseRecord.record_date < end,
        )
        .order_by(ExerciseRecord.record_date, ExerciseRecord.id)
    ).all()
    out: dict[date, list[str]] = {}
    for record_date, name in rows:
        label = (name or "").strip()
        if not label:
            continue  # 没填名称的记录不参与图标判定，但不影响「有运动」状态
        bucket = out.setdefault(record_date, [])
        if label not in bucket and len(bucket) < limit:
            bucket.append(label)
    return out


def _step_map(db, user_id: int, start: date, end: date) -> dict[date, int]:
    """每日步数（只含真实同步过步数的日期，未同步的日期不会出现在这里）"""
    rows = db.execute(
        select(StepRecord.record_date, StepRecord.steps).where(
            StepRecord.user_id == user_id,
            StepRecord.record_date >= start,
            StepRecord.record_date < end,
        )
    ).all()
    return {d: int(s) for d, s in rows}


def _weight_timeline(db, user_id: int, before: date) -> list[tuple[date, float]]:
    """截至 before（含）的体重序列，升序。用于给月初 / 当天找「最近一次体重」"""
    rows = db.execute(
        select(WeightRecord.record_date, WeightRecord.weight_kg)
        .where(WeightRecord.user_id == user_id, WeightRecord.record_date <= before)
        .order_by(WeightRecord.record_date, WeightRecord.id)
    ).all()
    out = {}
    for record_date, weight in rows:
        if weight is not None:
            out[record_date] = float(weight)
    return sorted(out.items())


def _last_weight_before(timeline: list[tuple[date, float]], day: date):
    """时间线里 <= day 的最后一次体重"""
    value = None
    for d, w in timeline:
        if d <= day:
            value = w
        else:
            break
    return value


def _steps_authorized(db, user_id: int, explicit) -> bool:
    """是否可用步数维度。

    前端把 wx.getSetting 的结果传进来；没传时按「历史是否同步过步数」推断，
    保证从未授权微信运动的用户不会永远拿不到 100 分。
    """
    if explicit is not None:
        return bool(explicit)
    count = db.scalar(
        select(func.count()).select_from(StepRecord).where(StepRecord.user_id == user_id)
    )
    return bool(count)


# ------------------------------------------------------------------ 月历
def build_calendar(
    db: Session,
    user_id: int,
    year: int,
    month: int,
    steps_authorized: bool | None = None,
) -> dict:
    """整月数据：每天得分 / 状态点 / 体重，以及月度统计。"""
    start, end = month_range(year, month)
    days = month_days(year, month)
    today = today_cn()

    timeline = _weight_timeline(db, user_id, end - timedelta(days=1))
    body = _body_map(db, user_id, start, end)
    meals = _meal_map(db, user_id, start, end)
    exercises = _exercise_map(db, user_id, start, end)
    exercise_names = _exercise_names_map(db, user_id, start, end)
    steps = _step_map(db, user_id, start, end)
    budget = BudgetCalculator.load(db, user_id)
    authorized = _steps_authorized(db, user_id, steps_authorized)

    day_items = []
    for day in days:
        is_future = day > today
        bw = body.get(day, (None, None))
        weight = bw[0]
        meal = meals.get(day)
        meal_types = meal["types"] if meal else set()
        intake = round(meal["intake"], 1) if meal else 0.0
        step_value = steps.get(day)
        has_exercise = exercises.get(day, 0) > 0

        weight_recorded = weight is not None
        has_meal = bool(meal)
        food_recorded = is_food_recorded(meal_types)
        target = budget.budget_at(_last_weight_before(timeline, day))
        calorie_met = is_calorie_target_met(intake, target)
        steps_met = is_steps_target_met(step_value, STEP_GOAL)

        if is_future:
            # 未来日期不评分、不判失败
            score, level = 0, "empty"
        else:
            scored = calculate_daily_score(
                weight_recorded=weight_recorded,
                food_recorded=food_recorded,
                calorie_target_met=calorie_met,
                steps_available=authorized,
                steps_target_met=steps_met,
            )
            score, level = scored["score"], scored["level"]

        day_items.append(
            {
                "date": day,
                "score": score,
                "level": level,
                "weight": weight,
                "weight_recorded": weight_recorded,
                "has_meal": has_meal,
                "food_recorded": food_recorded,
                "calorie_target_met": calorie_met,
                "calorie_target": target,
                "intake_kcal": intake,
                "steps_available": authorized,
                "steps_target_met": steps_met,
                "steps": step_value,
                "exercise": has_exercise,
                "exercise_names": exercise_names.get(day, []),
                "is_future": is_future,
                "is_today": day == today,
            }
        )

    summary = _build_month_summary(
        db, user_id, days, day_items, body, steps, authorized
    )
    return {"year": int(year), "month": int(month), "summary": summary, "days": day_items}


def _build_month_summary(
    db,
    user_id: int,
    days: list[date],
    day_items: list[dict],
    body: dict[date, tuple],
    steps: dict[date, int],
    authorized: bool,
) -> dict:
    today = today_cn()
    past = [d for d in day_items if not d["is_future"]]

    # 记录天数：体重 / 饮食 / 运动 / 步数任一即可，同一天不重复累计
    record_days = sum(
        1
        for d in day_items
        if d["weight_recorded"] or d["has_meal"] or d["exercise"] or d["steps"] is not None
    )
    excellent_days = sum(1 for d in past if d["level"] == "excellent")
    calorie_target_days = sum(1 for d in past if d["calorie_target_met"])
    exercise_days = sum(1 for d in day_items if d["exercise"])

    # 平均步数只统计有真实步数数据的日期，未同步 / 未授权的日期不按 0 计入
    step_values = list(steps.values())
    avg_steps = int(round(sum(step_values) / len(step_values))) if step_values else None

    # 体重变化：本月最早一条有效体重 -> 本月最后一条有效体重
    weight_points = [(d, body[d][0]) for d in sorted(body) if body[d][0] is not None]
    weight_change = (
        round(weight_points[-1][1] - weight_points[0][1], 1)
        if len(weight_points) >= 2
        else None
    )

    # 腰围变化同理，少于 2 条有效记录就不给
    waist_points = [(d, body[d][1]) for d in sorted(body) if body[d][1] is not None]
    waist_change = (
        round(waist_points[-1][1] - waist_points[0][1], 1)
        if len(waist_points) >= 2
        else None
    )

    # 连续记录：截至今天（历史月份截至月末），与「我的」页同一套定义
    anchor = min(today, days[-1])
    record_dates = _record_date_set(db, user_id, anchor)
    streak_days = _streak_from(record_dates, anchor)
    max_streak = _max_streak(record_dates, days)

    return {
        "record_days": record_days,
        "excellent_days": excellent_days,
        "calorie_target_days": calorie_target_days,
        "exercise_days": exercise_days,
        "avg_steps": avg_steps,
        "weight_change": weight_change,
        "waist_change": waist_change,
        "streak_days": streak_days,
        "max_streak_days": max_streak,
        "steps_available": authorized,
        "step_goal": STEP_GOAL,
    }


def _record_date_set(db, user_id: int, anchor: date) -> set[date]:
    """截至 anchor 的「有记录」日期集合：体重 / 饮食 / 运动 / 步数任一即可"""
    start = anchor - timedelta(days=LOOKBACK_DAYS)
    end = anchor + timedelta(days=1)
    out: set[date] = set()
    out |= _date_set(db, WeightRecord, user_id, start, end)
    out |= _date_set(db, MealRecord, user_id, start, end)
    out |= _date_set(db, ExerciseRecord, user_id, start, end)
    # 步数只有真实同步过（有行）才算，未授权不会污染连续记录
    out |= _date_set(db, StepRecord, user_id, start, end)
    return out


def _streak_from(record_dates: set[date], anchor: date) -> int:
    """从 anchor 往前数连续记录天数"""
    streak = 0
    cur = anchor
    while cur in record_dates:
        streak += 1
        cur -= timedelta(days=1)
    return streak


def _max_streak(record_dates: set[date], days: list[date]) -> int:
    """区间内最长连续记录天数"""
    best = run = 0
    for d in days:
        if d in record_dates:
            run += 1
            best = max(best, run)
        else:
            run = 0
    return best


# ------------------------------------------------------------------ 每日详情
def build_day_detail(
    db: Session,
    user_id: int,
    day: date,
    steps_authorized: bool | None = None,
) -> dict:
    """某一天的完整详情，供底部弹层展示 + 补记入口判断"""
    next_day = day + timedelta(days=1)
    today = today_cn()
    is_future = day > today

    bw = _body_map(db, user_id, day, next_day).get(day, (None, None))
    weight_value, waist_value = bw[0], bw[1]

    meal = _meal_map(db, user_id, day, next_day).get(day)
    meal_types = meal["types"] if meal else set()
    intake = round(meal["intake"], 1) if meal else 0.0
    protein = round(meal["protein"], 1) if meal else 0.0
    fat = round(meal["fat"], 1) if meal else 0.0
    carbs = round(meal["carbs"], 1) if meal else 0.0

    step_value = _step_map(db, user_id, day, next_day).get(day)

    exercises = db.scalars(
        select(ExerciseRecord)
        .where(ExerciseRecord.user_id == user_id, ExerciseRecord.record_date == day)
        .order_by(ExerciseRecord.id)
    ).all()
    ex_minutes = sum(int(e.duration_min or 0) for e in exercises)
    ex_calories = round(sum(_f(e.calories) for e in exercises), 1)
    ex_items = [
        {"name": e.name or "运动", "minutes": int(e.duration_min or 0)} for e in exercises
    ]

    # 体重变化：当天体重 - 之前最近一次体重
    prev_timeline = _weight_timeline(db, user_id, day - timedelta(days=1))
    prev_weight = prev_timeline[-1][1] if prev_timeline else None
    weight_change = None
    if weight_value is not None and prev_weight is not None:
        weight_change = round(weight_value - prev_weight, 1)

    timeline = _weight_timeline(db, user_id, day)
    target = BudgetCalculator.load(db, user_id).budget_at(
        _last_weight_before(timeline, day)
    )

    authorized = _steps_authorized(db, user_id, steps_authorized)
    weight_recorded = weight_value is not None
    food_recorded = is_food_recorded(meal_types)
    calorie_met = is_calorie_target_met(intake, target)
    steps_met = is_steps_target_met(step_value, STEP_GOAL)

    if is_future:
        score, level = 0, "empty"
    else:
        scored = calculate_daily_score(
            weight_recorded=weight_recorded,
            food_recorded=food_recorded,
            calorie_target_met=calorie_met,
            steps_available=authorized,
            steps_target_met=steps_met,
        )
        score, level = scored["score"], scored["level"]

    return {
        "date": day,
        "score": score,
        "level": level,
        "is_future": is_future,
        "weight": {"value": weight_value, "change": weight_change, "waist": waist_value},
        "calorie": {"intake": intake, "target": target},
        "nutrition": {"protein": protein, "fat": fat, "carbs": carbs},
        "steps": {"available": authorized, "value": step_value, "target": STEP_GOAL},
        "exercise": {
            "has_exercise": bool(exercises),
            "minutes": ex_minutes,
            "calories": ex_calories,
            "items": ex_items,
        },
        "status": {
            "weight_recorded": weight_recorded,
            "food_recorded": food_recorded,
            "calorie_target_met": calorie_met,
            "steps_target_met": steps_met,
        },
    }
