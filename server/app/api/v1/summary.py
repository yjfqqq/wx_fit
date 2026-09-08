"""首页每日汇总 + 减肥日历（月历 / 每日详情）"""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.record import DailySummary, MealRecord, WeightRecord
from app.models.user import User
from app.schemas.record import CalendarOut, DayDetailOut, SummaryOut
from app.services.budget import BudgetCalculator
from app.services.calendar_service import build_calendar, build_day_detail, today_cn
from app.services.summary import recalc_daily_summary

router = APIRouter(prefix="/summary", tags=["汇总"])


def _latest_weight(db: Session, user_id: int, before: date | None = None) -> float | None:
    stmt = select(WeightRecord.weight_kg).where(WeightRecord.user_id == user_id)
    if before:
        stmt = stmt.where(WeightRecord.record_date <= before)
    row = db.scalar(
        stmt.order_by(WeightRecord.record_date.desc(), WeightRecord.id.desc()).limit(1)
    )
    return float(row) if row is not None else None


@router.get("", response_model=SummaryOut, summary="某日总览")
def daily_summary(
    date_: date = Query(default=None, alias="date"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    day = date_ or today_cn()
    summary = db.scalar(
        select(DailySummary).where(
            DailySummary.user_id == user.id, DailySummary.summary_date == day
        )
    )
    if summary is None:
        # 汇总缺失（比如建号后没写过）时现场算一次
        summary = recalc_daily_summary(db, user.id, day)
        db.commit()

    weight = summary.weight_kg or _latest_weight(db, user.id, day)
    # 预算算法与减肥日历共用 services.budget，避免首页一套、日历一套
    budget = BudgetCalculator.load(db, user.id).budget_at(weight)

    unknown_count = (
        db.scalar(
            select(func.count())
            .select_from(MealRecord)
            .where(
                MealRecord.user_id == user.id,
                MealRecord.record_date == day,
                MealRecord.calories.is_(None),
            )
        )
        or 0
    )

    intake = float(summary.intake_kcal)
    burn = float(summary.burn_kcal)
    return SummaryOut(
        date=day,
        intake_kcal=intake,
        burn_kcal=burn,
        net_kcal=round(intake - burn, 1),
        budget_kcal=budget,
        remaining_kcal=round(budget - intake, 1) if budget else None,
        weight_kg=weight,
        protein=float(summary.protein),
        fat=float(summary.fat),
        carbs=float(summary.carbs),
        meal_count=summary.meal_count,
        exercise_count=summary.exercise_count,
        unknown_calorie_count=unknown_count,
    )


@router.get("/calendar", response_model=CalendarOut, summary="减肥日历 · 整月数据")
def calendar(
    year: int = Query(default=None, ge=1970, le=2999),
    month: int = Query(default=None, ge=1, le=12),
    steps_authorized: bool | None = Query(
        default=None, description="是否已授权微信运动；不传则按历史步数数据推断"
    ),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """月历打卡 + 月度统计。

    评分在查询时实时算（calendar_service → daily_score），不落库，
    补记历史数据后立刻反映到日历上，不存在分数与明细不同步的问题。
    """
    if year is None or month is None:
        today = today_cn()
        year, month = today.year, today.month
    try:
        data = build_calendar(db, user.id, year, month, steps_authorized)
    except ValueError:
        raise HTTPException(status_code=400, detail="月份参数不合法")
    return CalendarOut(**data)


@router.get("/day", response_model=DayDetailOut, summary="减肥日历 · 每日详情")
def day_detail(
    date_: date = Query(alias="date"),
    steps_authorized: bool | None = Query(
        default=None, description="是否已授权微信运动；不传则按历史步数数据推断"
    ),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """每日详情：体重 / 饮食 / 步数 / 运动 / 完成度，并给出补记所需的状态"""
    return DayDetailOut(**build_day_detail(db, user.id, date_, steps_authorized))
