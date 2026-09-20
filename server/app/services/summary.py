"""每日汇总重算。

所有记录的增/删/改都必须调用 recalc_daily_summary，
否则首页和趋势页读到的汇总数据会和明细对不上。
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.record import DailySummary, ExerciseRecord, MealRecord, WeightRecord


def _f(v) -> float:
    return float(v) if v is not None else 0.0


def recalc_daily_summary(db: Session, user_id: int, day: date) -> DailySummary:
    meals = db.scalars(
        select(MealRecord).where(
            MealRecord.user_id == user_id, MealRecord.record_date == day
        )
    ).all()
    exercises = db.scalars(
        select(ExerciseRecord).where(
            ExerciseRecord.user_id == user_id, ExerciseRecord.record_date == day
        )
    ).all()

    # 同一天可能记多次体重，取最新一条（id 最大）
    latest_weight = db.scalar(
        select(WeightRecord.weight_kg)
        .where(WeightRecord.user_id == user_id, WeightRecord.record_date == day)
        .order_by(WeightRecord.id.desc())
        .limit(1)
    )

    summary = db.scalar(
        select(DailySummary).where(
            DailySummary.user_id == user_id, DailySummary.summary_date == day
        )
    )
    if summary is None:
        summary = DailySummary(user_id=user_id, summary_date=day)
        db.add(summary)

    summary.intake_kcal = round(sum(_f(m.calories) for m in meals), 1)
    summary.protein = round(sum(_f(m.protein) for m in meals), 1)
    summary.fat = round(sum(_f(m.fat) for m in meals), 1)
    summary.carbs = round(sum(_f(m.carbs) for m in meals), 1)
    summary.meal_count = len(meals)
    summary.burn_kcal = round(sum(_f(e.calories) for e in exercises), 1)
    summary.exercise_count = len(exercises)
    summary.weight_kg = float(latest_weight) if latest_weight is not None else None

    db.flush()
    return summary


def _latest_weight_records(
    db: Session, user_id: int, start: date, end: date
) -> list[WeightRecord]:
    """每日最后一条体重记录（同一天记多次取最后一次），按日期升序。

    一次查询取回全部：先按天 group 出最大 id，再回表 join，
    避免「一天查一次」的 N+1（趋势页最长可查 3650 天）。
    """
    latest = (
        select(WeightRecord.record_date, func.max(WeightRecord.id).label("max_id"))
        .where(
            WeightRecord.user_id == user_id,
            WeightRecord.record_date >= start,
            WeightRecord.record_date <= end,
        )
        .group_by(WeightRecord.record_date)
        .subquery()
    )
    return db.scalars(
        select(WeightRecord)
        .join(latest, WeightRecord.id == latest.c.max_id)
        .order_by(WeightRecord.record_date)
    ).all()


def get_weight_series(
    db: Session, user_id: int, start: date, end: date
) -> list[tuple[date, float]]:
    """返回 (日期, 当日最后一条体重) 序列，按日期升序"""
    return [
        (r.record_date, float(r.weight_kg))
        for r in _latest_weight_records(db, user_id, start, end)
        if r.weight_kg is not None
    ]


def get_body_series(
    db: Session, user_id: int, start: date, end: date
) -> list[dict]:
    """体型四维序列：体重 / 体脂 / 腰围（BMI 由体重+身高现算）。

    只保留当日最后一条记录；某一维当天没填就是 None，前端按点断线。
    """
    return [
        {
            "date": r.record_date,
            "weight": float(r.weight_kg),
            "body_fat": float(r.body_fat) if r.body_fat is not None else None,
            "waist_cm": float(r.waist_cm) if r.waist_cm is not None else None,
        }
        for r in _latest_weight_records(db, user_id, start, end)
        if r.weight_kg is not None
    ]
