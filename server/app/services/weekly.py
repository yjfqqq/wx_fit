# -*- coding: utf-8 -*-
"""周报：自然周（周一 ~ 周日）数据聚合 + 规则化点评。

周报是「实时算」而不是「定时落库」：云托管容器无状态，落库要额外建表，
而周报的输入本来就是 daily_summaries / 各类记录表，实时聚合成本可忽略。
默认展示当前自然周（周一到周日），尚未发生的日期自然没有记录；
用户可以通过 offset 查看更早的完整自然周。

对外只暴露 build_weekly_report()，返回可直接序列化的 dict。
"""

from __future__ import annotations

import math
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.record import DailySummary, ExerciseRecord, StepRecord, WaterRecord
from app.models.user import Goal, UserProfile
from app.services.calc import (
    calc_age,
    calc_body_fat_level,
    calc_bmr,
    calc_daily_budget,
    calc_tdee,
    calc_waist_level,
)
from app.services.summary import get_body_series, get_weight_series
from app.core.time import today_cn

# ------------------------------------------------------------------ 目标基线
STEP_GOAL = 8000          # 每日步数目标
EXERCISE_GOAL = 3         # 每周运动次数目标
PROTEIN_PER_KG = 1.2      # 每 kg 体重的蛋白质目标（g）
WEEKLY_LOSS_GOAL = 0.5    # 每周减重目标（kg）


def week_start_of(d: date) -> date:
    """所在自然周的周一"""
    return d - timedelta(days=d.weekday())


def last_completed_week(
    today: date | None = None, offset: int = 0
) -> tuple[date, date]:
    """当前自然周（周一 ~ 周日）；offset=1 再往前推一周。"""
    today = today or today_cn()
    start = week_start_of(today) - timedelta(days=7 * offset)
    return start, start + timedelta(days=6)


def _range_text(start: date, end: date) -> str:
    """8月31日 - 9月6日（跨年时补上年份，避免歧义）"""
    if start.year != end.year:
        return f"{start.year}年{start.month}月{start.day}日 - {end.year}年{end.month}月{end.day}日"
    return f"{start.month}月{start.day}日 - {end.month}月{end.day}日"


def _f(v) -> float:
    return float(v) if v is not None else 0.0


def _budget_of(
    profile: UserProfile | None, goal: Goal | None, weight: float | None
) -> float | None:
    """按当前体重算每日热量预算，缺资料时返回 None"""
    if not (profile and profile.height_cm and weight and profile.birthday):
        return None
    age = calc_age(profile.birthday)
    if age is None:
        return None
    bmr = calc_bmr(profile.gender, weight, float(profile.height_cm), age)
    tdee = calc_tdee(bmr, profile.activity_level)
    return calc_daily_budget(
        tdee, goal.daily_deficit if goal else 500, profile.gender, bmr
    )


def _max_streak(days: list[date]) -> int:
    """给定已记录的日期集合（升序去重），返回最长连续天数"""
    if not days:
        return 0
    best = cur = 1
    for i in range(1, len(days)):
        cur = cur + 1 if (days[i] - days[i - 1]).days == 1 else 1
        best = max(best, cur)
    return best


def build_weekly_report(
    db: Session, user_id: int, offset: int = 0, today: date | None = None
) -> dict:
    start, end = last_completed_week(today, offset)

    summaries = db.scalars(
        select(DailySummary)
        .where(
            DailySummary.user_id == user_id,
            DailySummary.summary_date >= start,
            DailySummary.summary_date <= end,
        )
        .order_by(DailySummary.summary_date)
    ).all()
    prev_start = start - timedelta(days=7)
    prev_end = start - timedelta(days=1)
    prev_summaries = db.scalars(
        select(DailySummary)
        .where(
            DailySummary.user_id == user_id,
            DailySummary.summary_date >= prev_start,
            DailySummary.summary_date <= prev_end,
        )
        .order_by(DailySummary.summary_date)
    ).all()
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    goal = db.scalar(select(Goal).where(Goal.user_id == user_id))

    # ---------------------------------------------------------- 体重
    pairs = get_weight_series(db, user_id, start, end)
    # 周内只称了一次时，用周一之前最近的一次体重当「周初」，变化才有意义
    before = get_weight_series(
        db, user_id, start - timedelta(days=28), start - timedelta(days=1)
    )
    prev_weight = before[-1][1] if before else None

    if len(pairs) >= 2:
        start_weight, end_weight = pairs[0][1], pairs[-1][1]
    elif len(pairs) == 1:
        # 只称了一次：拿周一之前最近的一次当周初，否则没法算变化
        start_weight, end_weight = prev_weight, pairs[0][1]
    else:
        start_weight, end_weight = prev_weight, prev_weight

    change = None
    if start_weight is not None and end_weight is not None:
        change = round(end_weight - start_weight, 1)

    # ---------------------------------------------------------- 体型（体脂 / 腰围）
    gender = profile.gender if profile else 0
    body_week = get_body_series(db, user_id, start, end)
    # 周内没量时往前找 28 天，让最近值和级别徽章仍有据可依（与体重「周初兜底」同理）
    body_before = get_body_series(
        db, user_id, start - timedelta(days=28), start - timedelta(days=1)
    )

    def _body_latest_change(key: str) -> tuple[float | None, float | None]:
        """最近一次取值 + 本周变化。

        周内 ≥2 次：变化 = 末次 - 首次；只 1 次：拿上周最近一次兜底；
        周内完全没量：展示 28 天内最近一次（徽章仍可显示），但变化记 None。
        """
        wk = [float(r[key]) for r in body_week if r[key] is not None]
        prev = [float(r[key]) for r in body_before if r[key] is not None]
        latest = wk[-1] if wk else (prev[-1] if prev else None)
        if latest is None:
            return None, None
        base = wk[0] if len(wk) >= 2 else (prev[-1] if prev else None)
        change = round(latest - base, 1) if (wk and base is not None) else None
        return round(latest, 1), change

    body_fat, body_fat_change = _body_latest_change("body_fat")
    waist_cm, waist_change = _body_latest_change("waist_cm")
    body_fat_level, body_fat_tone = calc_body_fat_level(body_fat, gender)
    waist_level, waist_tone = calc_waist_level(waist_cm, gender)

    # ---------------------------------------------------------- 打卡 / 连续
    active = [
        s
        for s in summaries
        if (s.meal_count or s.exercise_count or s.weight_kg is not None)
    ]
    active_days = [s.summary_date for s in active]
    record_days = len(active_days)
    streak_days = _max_streak(active_days)

    # ---------------------------------------------------------- 饮食
    meal_days = [s for s in summaries if s.meal_count]
    avg_intake = round(sum(_f(s.intake_kcal) for s in meal_days) / len(meal_days)) if meal_days else 0
    avg_protein = round(sum(_f(s.protein) for s in meal_days) / len(meal_days)) if meal_days else 0
    prev_meal_days = [s for s in prev_summaries if s.meal_count]
    prev_avg_intake = round(sum(_f(s.intake_kcal) for s in prev_meal_days) / len(prev_meal_days)) if prev_meal_days else 0

    # ---------------------------------------------------------- 步数 / 运动 / 饮水
    def _avg_steps_between(range_start: date, range_end: date) -> int:
        return int(
            db.scalar(
                select(func.coalesce(func.avg(StepRecord.steps), 0)).where(
                    StepRecord.user_id == user_id,
                    StepRecord.record_date >= range_start,
                    StepRecord.record_date <= range_end,
                )
            )
            or 0
        )

    def _exercise_between(range_start: date, range_end: date) -> tuple[int, int]:
        count = int(
            db.scalar(
                select(func.count()).select_from(ExerciseRecord).where(
                    ExerciseRecord.user_id == user_id,
                    ExerciseRecord.record_date >= range_start,
                    ExerciseRecord.record_date <= range_end,
                )
            )
            or 0
        )
        minutes = int(
            db.scalar(
                select(func.coalesce(func.sum(ExerciseRecord.duration_min), 0)).where(
                    ExerciseRecord.user_id == user_id,
                    ExerciseRecord.record_date >= range_start,
                    ExerciseRecord.record_date <= range_end,
                )
            )
            or 0
        )
        return count, minutes

    def _avg_water_between(range_start: date, range_end: date) -> int:
        return int(
            db.scalar(
                select(func.coalesce(func.avg(WaterRecord.amount_ml), 0)).where(
                    WaterRecord.user_id == user_id,
                    WaterRecord.record_date >= range_start,
                    WaterRecord.record_date <= range_end,
                    WaterRecord.amount_ml > 0,
                )
            )
            or 0
        )

    avg_steps = _avg_steps_between(start, end)
    prev_avg_steps = _avg_steps_between(prev_start, prev_end)
    exercise_count, exercise_min = _exercise_between(start, end)
    prev_exercise_count, prev_exercise_min = _exercise_between(prev_start, prev_end)
    avg_water_ml = _avg_water_between(start, end)
    prev_avg_water_ml = _avg_water_between(prev_start, prev_end)

    def _week_delta(current: int, previous: int, has_current: bool, has_previous: bool) -> int | None:
        return current - previous if has_current and has_previous else None

    avg_intake_change = _week_delta(avg_intake, prev_avg_intake, bool(meal_days), bool(prev_meal_days))
    avg_steps_change = _week_delta(avg_steps, prev_avg_steps, avg_steps > 0, prev_avg_steps > 0)
    exercise_min_change = _week_delta(
        exercise_min, prev_exercise_min, exercise_count > 0, prev_exercise_count > 0
    )
    avg_water_change = _week_delta(
        avg_water_ml, prev_avg_water_ml, avg_water_ml > 0, prev_avg_water_ml > 0
    )

    # ---------------------------------------------------------- 热量预算达成
    budget = _budget_of(profile, goal, end_weight)
    hit_days = over_days = 0
    if budget:
        for s in meal_days:
            intake = _f(s.intake_kcal)
            if not intake:
                continue
            if abs(intake - budget) / budget <= 0.1:
                hit_days += 1
            elif intake > budget * 1.1:
                over_days += 1

    has_data = bool(record_days or pairs or exercise_count or avg_steps or avg_water_ml)

    metrics = {
        "start_weight": start_weight,
        "end_weight": end_weight,
        "change": change,
        "record_days": record_days,
        "streak_days": streak_days,
        "avg_intake": avg_intake,
        "avg_intake_change": avg_intake_change,
        "avg_steps": avg_steps,
        "avg_steps_change": avg_steps_change,
        "avg_water_ml": avg_water_ml,
        "avg_water_change": avg_water_change,
        "exercise_count": exercise_count,
        "exercise_min": exercise_min,
        "exercise_min_change": exercise_min_change,
        "avg_protein": avg_protein,
        "budget_kcal": round(budget) if budget else None,
        "budget_hit_days": hit_days,
        "over_budget_days": over_days,
        "body_fat": body_fat,
        "body_fat_change": body_fat_change,
        "body_fat_level": body_fat_level,
        "body_fat_tone": body_fat_tone,
        "waist_cm": waist_cm,
        "waist_change": waist_change,
        "waist_level": waist_level,
        "waist_tone": waist_tone,
    }

    highlights = _highlights(metrics)
    improvements = _improvements(metrics)
    next_goals = _next_goals(metrics, goal)

    return {
        "has_data": has_data,
        "start_date": start,
        "end_date": end,
        "date_range_text": _range_text(start, end),
        "metrics": metrics,
        # 周内真实每日体重（升序），供前端画走势曲线；x 轴按星期几落位
        "weight_points": [{"date": d, "kg": w} for d, w in pairs],
        "highlights": highlights,
        "improvements": improvements,
        "next_goals": next_goals,
    }


# ------------------------------------------------------------------ 点评规则
def _highlights(m: dict) -> list[str]:
    """本周做得最好：按含金量排序，最多 2 条。没有亮点时给鼓励语。"""
    out: list[str] = []

    change = m.get("change")
    if change is not None and change <= -0.2:
        out.append(f"本周减了 {abs(change)} kg，稳步往下走")

    if m["budget_hit_days"] >= 3:
        out.append(f"热量预算达标 {m['budget_hit_days']} 天")
    elif m["budget_hit_days"] and m["budget_kcal"]:
        out.append(f"热量预算达标 {m['budget_hit_days']} 天")

    if m["streak_days"] >= 5:
        out.append(f"连续记录 {m['streak_days']} 天，节奏很稳")

    bfc = m.get("body_fat_change")
    if bfc is not None and bfc <= -0.5:
        out.append(f"体脂率降了 {abs(bfc)}%，掉的是实打实的脂肪")

    wc = m.get("waist_change")
    if wc is not None and wc <= -1.0:
        out.append(f"腰围小了 {abs(wc)} cm，内脏脂肪在退")

    if m["exercise_count"] >= EXERCISE_GOAL:
        out.append(f"运动 {m['exercise_count']} 次，达到每周目标")

    if m["avg_steps"] >= STEP_GOAL:
        out.append(f"日均 {m['avg_steps']} 步，超过 {STEP_GOAL} 步目标")

    if m["avg_protein"] and m["end_weight"]:
        need = round(m["end_weight"] * PROTEIN_PER_KG)
        if m["avg_protein"] >= need:
            out.append(f"蛋白质日均 {m['avg_protein']}g，吃够了")

    if not out:
        if m["record_days"] >= 3:
            out.append(f"本周记录了 {m['record_days']} 天，保持住就是进步")
        else:
            out.append("新的一周，从记录第一天开始")
    return out[:2]


def _improvements(m: dict) -> list[str]:
    """可以改进：只挑最值得改的，最多 2 条"""
    out: list[str] = []

    if m["end_weight"] and m["avg_protein"]:
        need = round(m["end_weight"] * PROTEIN_PER_KG)
        if m["avg_protein"] < need * 0.9:
            out.append(f"蛋白质平均只有 {m['avg_protein']}g，建议提到 {need}g")

    if m["over_budget_days"] >= 2:
        out.append(f"{m['over_budget_days']} 天超出热量预算，晚餐可以再收一点")

    if m.get("waist_cm") is not None and m.get("waist_tone") in ("warn", "bad"):
        out.append(
            f"腰围 {m['waist_cm']}cm 属于{m['waist_level']}，"
            "每天快走 20 分钟比只盯体重更管用"
        )

    if m.get("body_fat") is not None and m.get("body_fat_tone") == "bad":
        out.append(f"体脂率 {m['body_fat']}% 到了肥胖区间，力量练习和蛋白质别落下")

    if m["exercise_count"] < EXERCISE_GOAL:
        out.append(
            f"运动只有 {m['exercise_count']} 次，离每周 {EXERCISE_GOAL} 次还差 "
            f"{EXERCISE_GOAL - m['exercise_count']} 次"
        )

    if 0 < m["avg_steps"] < STEP_GOAL:
        out.append(f"日均步数 {m['avg_steps']}，离 {STEP_GOAL} 步还差 {STEP_GOAL - m['avg_steps']} 步")

    change = m.get("change")
    if change is not None and change >= 0.2:
        out.append(f"体重比上周上升 {change} kg，先看看是不是盐分和水分")

    if m["record_days"] and m["record_days"] < 5:
        out.append(f"本周只记录了 {m['record_days']} 天，数据越全建议越准")

    return out[:2]


def _next_goals(m: dict, goal: Goal | None) -> list[str]:
    """下周目标：步数 / 运动 / 体重，各一条，都是「够得着」的增量"""
    out: list[str] = []

    # 步数：没达到基线就先够到基线；已达标则在本周均值上抬一点，取整到 500 的倍数
    if m["avg_steps"] < STEP_GOAL:
        step_goal = STEP_GOAL
    else:
        step_goal = int(math.ceil(m["avg_steps"] * 1.05 / 500.0)) * 500
        step_goal = max(step_goal, m["avg_steps"] + 500)
    out.append(f"每天 {step_goal} 步")

    # 运动：未达标给「够得着」的下一档；已达标就守住每周 3 次，不无限加码
    ex_goal = (
        EXERCISE_GOAL
        if m["exercise_count"] >= EXERCISE_GOAL
        else max(EXERCISE_GOAL, m["exercise_count"] + 1)
    )
    out.append(f"完成 {ex_goal} 次运动")

    end_w = m.get("end_weight")
    target_w = float(goal.target_weight) if goal and goal.target_weight else None
    if end_w is not None:
        want = round(end_w - WEEKLY_LOSS_GOAL, 1)
        if target_w is not None and want < target_w:
            want = round(target_w, 1)
        out.append(f"体重目标 {want} kg")

    if m["end_weight"] and m["avg_protein"]:
        need = round(m["end_weight"] * PROTEIN_PER_KG)
        if m["avg_protein"] < need * 0.9:
            out.append(f"蛋白质每天 {need}g")

    return out[:3]
