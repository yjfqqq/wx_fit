"""三类记录的增删改查。所有写操作都会触发当日汇总重算。"""

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.time import TZ_CN, today_cn
from app.models.food import CustomFood, ExerciseItem, FavoriteFood, FoodItem
from app.models.food_photo import PhotoMealSubmission
from app.models.record import (
    DailySummary,
    ExerciseRecord,
    MealRecord,
    StepRecord,
    WeightRecord,
    WaterRecord,
)
from app.models.user import Goal, User
from app.schemas.record import (
    CopyMealIn,
    ExerciseIn,
    ExerciseOut,
    LastMealOut,
    MealBatchIn,
    MealIn,
    MealOut,
    StepsSyncIn,
    StepOut,
    WeightIn,
    WeightOut,
    WaterDailyIn,
    WaterDailyOut,
)
from app.services.calc import estimate_exercise_calories
from app.services.food_match import match_food_by_title
from app.services.summary import recalc_daily_summary
from app.services.wechat import WeChatLoginError, code2session_ex
from app.services.werun import decrypt_werun

router = APIRouter(prefix="/records", tags=["记录"])


def _weight_kg_for_calc(db: Session, user_id: int) -> float:
    """算运动消耗需要一个体重值：优先当天，其次最近一次，最后兜底 60kg"""
    row = db.scalar(
        select(WeightRecord.weight_kg)
        .where(WeightRecord.user_id == user_id)
        .order_by(WeightRecord.record_date.desc(), WeightRecord.id.desc())
        .limit(1)
    )
    return float(row) if row else 60.0


def _delete_record(db: Session, model, record_id: int, user_id: int) -> None:
    """删除一条归属当前用户的记录，删除后重算当日汇总"""
    rec = db.get(model, record_id)
    if rec is None or rec.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    day = rec.record_date
    db.delete(rec)
    db.commit()
    recalc_daily_summary(db, user_id, day)
    db.commit()


def _bump_favorite(db: Session, user_id: int, source: str, ref_id: int) -> None:
    """一键记录过的食物自动计入「常吃」，收藏项顺带累计使用次数"""
    fav = db.scalar(
        select(FavoriteFood).where(
            FavoriteFood.user_id == user_id,
            FavoriteFood.source == source,
            FavoriteFood.ref_id == ref_id,
        )
    )
    if fav is not None:
        fav.use_count = (fav.use_count or 0) + 1


@router.delete("/all", summary="清除当前用户的全部记录与减重目标")
def delete_all_records(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """清除当前登录用户的业务记录与减重目标，保留账号、个人资料和自定义食物。

    目标（goals 行）一起删掉：体重记录没了，起始体重/进度本身就失去意义，
    回到「未设置」状态重新引导设定比留一个半残的目标更合理。
    """
    models = (
        PhotoMealSubmission,
        MealRecord,
        ExerciseRecord,
        WeightRecord,
        StepRecord,
        DailySummary,
        Goal,
    )
    counts: dict[str, int] = {}

    try:
        for model in models:
            result = db.execute(delete(model).where(model.user_id == user.id))
            counts[model.__tablename__] = max(int(result.rowcount or 0), 0)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "ok": True,
        "deleted": sum(counts.values()),
        "counts": counts,
    }


# ------------------------------ 体重 ------------------------------


@router.post("/weight", response_model=WeightOut, summary="记录体重")
def add_weight(
    body: WeightIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # 同一天只保留一条，重复记录视为覆盖
    rec = db.scalar(
        select(WeightRecord).where(
            WeightRecord.user_id == user.id,
            WeightRecord.record_date == body.record_date,
        )
    )
    if rec is None:
        rec = WeightRecord(user_id=user.id, record_date=body.record_date)
        db.add(rec)
    rec.record_date = body.record_date
    rec.weight_kg = body.weight_kg
    rec.body_fat = body.body_fat
    rec.waist_cm = body.waist_cm
    rec.note = body.note
    db.commit()
    recalc_daily_summary(db, user.id, body.record_date)
    db.commit()
    db.refresh(rec)
    return WeightOut.model_validate(rec)


@router.get("/weight", response_model=list[WeightOut], summary="体重列表")
def list_weight(
    start: date = Query(default=None),
    end: date = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    end = end or today_cn()
    start = start or (end - timedelta(days=89))
    rows = db.scalars(
        select(WeightRecord)
        .where(
            WeightRecord.user_id == user.id,
            WeightRecord.record_date >= start,
            WeightRecord.record_date <= end,
        )
        .order_by(WeightRecord.record_date)
    ).all()
    return [WeightOut.model_validate(r) for r in rows]


@router.delete("/weight/{record_id}", summary="删除体重记录")
def delete_weight(
    record_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _delete_record(db, WeightRecord, record_id, user.id)
    return {"ok": True}


# ------------------------------ 饮水 ------------------------------


@router.put("/water", response_model=WaterDailyOut, summary="保存某日饮水总量")
def upsert_water(
    body: WaterDailyIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.scalar(
        select(WaterRecord).where(
            WaterRecord.user_id == user.id,
            WaterRecord.record_date == body.record_date,
        )
    )
    if body.amount_ml == 0:
        if rec is not None:
            db.delete(rec)
            db.commit()
        return WaterDailyOut(record_date=body.record_date, amount_ml=0)
    if rec is None:
        rec = WaterRecord(user_id=user.id, record_date=body.record_date)
        db.add(rec)
    rec.amount_ml = body.amount_ml
    db.commit()
    db.refresh(rec)
    return WaterDailyOut.model_validate(rec)


@router.get("/water", response_model=list[WaterDailyOut], summary="饮水日汇总列表")
def list_water(
    start: date = Query(default=None),
    end: date = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    end = end or today_cn()
    start = start or (end - timedelta(days=89))
    rows = db.scalars(
        select(WaterRecord)
        .where(
            WaterRecord.user_id == user.id,
            WaterRecord.record_date >= start,
            WaterRecord.record_date <= end,
        )
        .order_by(WaterRecord.record_date)
    ).all()
    return [WaterDailyOut.model_validate(row) for row in rows]


# ------------------------------ 饮食 ------------------------------
@router.post("/meal", response_model=MealOut, summary="记录饮食")
def add_meal(
    body: MealIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = MealRecord(
        user_id=user.id,
        record_date=body.record_date,
        meal_type=body.meal_type,
        title=body.title,
        food_source=body.food_source,
        note=body.note,
    )

    if body.food_id and body.amount_g:
        # 系统食物和自定义食物是两张表，id 各自独立，按 source 查
        model = CustomFood if body.food_source == "custom" else FoodItem
        food = db.get(model, body.food_id)
        if food is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "食物不存在")
        rec.food_id = food.id
        rec.amount_g = body.amount_g
        if not rec.title:
            rec.title = food.name
        ratio = body.amount_g / 100.0
        rec.calories = round(float(food.calories_per_100g) * ratio, 1)
        rec.protein = round(float(food.protein) * ratio, 1)
        rec.fat = round(float(food.fat) * ratio, 1)
        rec.carbs = round(float(food.carbs) * ratio, 1)

        # 一键记录过的食物自动计入「常吃」，收藏项也顺带累计使用次数
        _bump_favorite(db, user.id, body.food_source, body.food_id)
    elif body.calories is not None:
        # 快速记录：热量来自 AI 估算或用户手填，营养素来自 AI 估算（可能缺省）
        rec.calories = round(body.calories, 1)
        if body.protein is not None:
            rec.protein = round(body.protein, 1)
        if body.fat is not None:
            rec.fat = round(body.fat, 1)
        if body.carbs is not None:
            rec.carbs = round(body.carbs, 1)
        if body.amount_g:
            rec.amount_g = round(body.amount_g, 1)
        # AI 没给出营养素时：按标题精确匹配食物库，按克数回填
        if rec.protein is None and rec.carbs is None and rec.fat is None and body.amount_g:
            food = match_food_by_title(db, user.id, body.title)
            if food is not None:
                ratio = float(body.amount_g) / 100.0
                rec.protein = round(float(food.protein) * ratio, 1)
                rec.fat = round(float(food.fat) * ratio, 1)
                rec.carbs = round(float(food.carbs) * ratio, 1)

    db.add(rec)
    db.commit()
    recalc_daily_summary(db, user.id, body.record_date)
    db.commit()
    db.refresh(rec)
    return MealOut.model_validate(rec)


@router.post("/meal/batch", summary="一次记录多个食物到同一餐")
def add_meal_batch(
    body: MealBatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """「选择食物」页多选后一次性提交。

    整批校验通过才落库：任一食物不存在 / 份量非法就整批失败，
    不会出现「米饭记上了、鸡胸肉没记上」的半截结果。
    """
    rows: list[MealRecord] = []
    for item in body.items:
        model = CustomFood if item.food_source == "custom" else FoodItem
        food = db.get(model, item.food_id)
        if food is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "食物不存在")

        rec = MealRecord(
            user_id=user.id,
            record_date=body.record_date,
            meal_type=body.meal_type,
            food_source=item.food_source,
            title=item.title or food.name,
            food_id=food.id,
            amount_g=item.amount_g,
        )
        ratio = float(item.amount_g) / 100.0
        rec.calories = round(float(food.calories_per_100g) * ratio, 1)
        rec.protein = round(float(food.protein) * ratio, 1)
        rec.fat = round(float(food.fat) * ratio, 1)
        rec.carbs = round(float(food.carbs) * ratio, 1)
        rows.append(rec)

        # 与单条记录一致：记过的收藏食物累计使用次数，常吃排序靠它
        _bump_favorite(db, user.id, item.food_source, food.id)

    db.add_all(rows)
    db.commit()
    recalc_daily_summary(db, user.id, body.record_date)
    db.commit()
    return {
        "added": len(rows),
        "calories": round(sum(float(r.calories or 0) for r in rows)),
    }


@router.get("/meal/last", response_model=LastMealOut, summary="上一次同餐次吃了什么")
def last_meal(
    meal_type: int = Query(ge=1, le=4),
    before: date | None = Query(default=None, description="不含该日期，默认今天"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """用于「复制 9月6日 午餐」这类按钮文案。没有历史时 count 为 0。"""
    day = before or today_cn()
    from_date = db.scalar(
        select(MealRecord.record_date)
        .where(
            MealRecord.user_id == user.id,
            MealRecord.meal_type == meal_type,
            MealRecord.record_date < day,
        )
        .order_by(MealRecord.record_date.desc())
        .limit(1)
    )
    if from_date is None:
        return LastMealOut()

    rows = db.scalars(
        select(MealRecord).where(
            MealRecord.user_id == user.id,
            MealRecord.meal_type == meal_type,
            MealRecord.record_date == from_date,
        )
    ).all()
    return LastMealOut(
        from_date=from_date,
        count=len(rows),
        titles=[r.title for r in rows],
        calories=round(sum(float(r.calories or 0) for r in rows)),
    )


@router.post("/meal/copy-last", summary="复制上一次同餐次到目标日期")
def copy_last_meal(
    body: CopyMealIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """把最近一次同餐次（日期早于 to_date）的整批记录复制到 to_date。

    逐条原样复制（含食物、份量、热量、备注），复制后重算目标日汇总。
    """
    from_date = db.scalar(
        select(MealRecord.record_date)
        .where(
            MealRecord.user_id == user.id,
            MealRecord.meal_type == body.meal_type,
            MealRecord.record_date < body.to_date,
        )
        .order_by(MealRecord.record_date.desc())
        .limit(1)
    )
    if from_date is None:
        return {"copied": 0, "from_date": None}

    rows = db.scalars(
        select(MealRecord).where(
            MealRecord.user_id == user.id,
            MealRecord.meal_type == body.meal_type,
            MealRecord.record_date == from_date,
        )
    ).all()

    # 营养素回填：AI 识别 / 一句话记录的条目只存了热量（无 protein/carbs/fat），
    # 复制时按标题回食物库匹配同名食物，按份量补算三大营养素；匹配不到的保持为空。
    missing = [r for r in rows if r.protein is None and r.carbs is None and r.fat is None]
    if missing:
        titles = {r.title.strip() for r in missing if r.title and r.title.strip()}
        lib: dict[str, object] = {}
        if titles:
            for f in db.scalars(select(FoodItem).where(FoodItem.name.in_(titles))).all():
                lib.setdefault(f.name, f)  # 同名时系统表优先
            for f in db.scalars(
                select(CustomFood).where(
                    CustomFood.user_id == user.id, CustomFood.name.in_(titles)
                )
            ).all():
                lib.setdefault(f.name, f)
        for r in missing:
            food = lib.get((r.title or "").strip())
            if food is not None and r.amount_g:
                ratio = float(r.amount_g) / 100.0
                r.protein = round(float(food.protein) * ratio, 1)
                r.fat = round(float(food.fat) * ratio, 1)
                r.carbs = round(float(food.carbs) * ratio, 1)

    for r in rows:
        db.add(
            MealRecord(
                user_id=user.id,
                record_date=body.to_date,
                meal_type=r.meal_type,
                food_id=r.food_id,
                food_source=r.food_source,
                title=r.title,
                amount_g=r.amount_g,
                calories=r.calories,
                protein=r.protein,
                fat=r.fat,
                carbs=r.carbs,
                note=r.note,
            )
        )
    db.commit()
    recalc_daily_summary(db, user.id, body.to_date)
    db.commit()
    return {"copied": len(rows), "from_date": from_date}


@router.get("/meal", response_model=list[MealOut], summary="某日饮食列表")
def list_meal(
    date_: date = Query(default=None, alias="date"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    day = date_ or today_cn()
    rows = db.scalars(
        select(MealRecord)
        .where(MealRecord.user_id == user.id, MealRecord.record_date == day)
        .order_by(MealRecord.meal_type, MealRecord.id)
    ).all()
    return [MealOut.model_validate(r) for r in rows]


@router.delete("/meal/{record_id}", summary="删除饮食记录")
def delete_meal(
    record_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _delete_record(db, MealRecord, record_id, user.id)
    return {"ok": True}


# ------------------------------ 步数 ------------------------------


@router.post(
    "/steps/sync",
    response_model=list[StepOut],
    summary="同步微信运动步数（wx.getWeRunData，最近 31 天）",
)
async def sync_steps(
    body: StepsSyncIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """用前端传来的 code 换 session_key 解密步数，按天入库（重复同步覆盖）。"""
    try:
        _, session_key = await code2session_ex(body.code)
        step_list = decrypt_werun(session_key, body.encrypted_data, body.iv)
    except WeChatLoginError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))

    out: list[StepRecord] = []
    for item in step_list:
        ts = item.get("timestamp")
        steps = item.get("step")
        if ts is None or steps is None:
            continue
        day = datetime.fromtimestamp(int(ts), tz=TZ_CN).date()
        rec = db.scalar(
            select(StepRecord).where(
                StepRecord.user_id == user.id, StepRecord.record_date == day
            )
        )
        if rec is None:
            rec = StepRecord(user_id=user.id, record_date=day)
            db.add(rec)
        rec.steps = int(steps)
        out.append(rec)

    db.commit()
    for rec in out:
        db.refresh(rec)
    return [StepOut.model_validate(r) for r in sorted(out, key=lambda r: r.record_date)]


@router.get("/steps", response_model=list[StepOut], summary="最近 N 天步数")
def list_steps(
    days: int = Query(default=7, ge=1, le=31),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    start = today_cn() - timedelta(days=days - 1)
    rows = db.scalars(
        select(StepRecord)
        .where(StepRecord.user_id == user.id, StepRecord.record_date >= start)
        .order_by(StepRecord.record_date)
    ).all()
    return [StepOut.model_validate(r) for r in rows]


# ------------------------------ 运动 ------------------------------


@router.post("/exercise", response_model=ExerciseOut, summary="记录运动")
def add_exercise(
    body: ExerciseIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = ExerciseRecord(
        user_id=user.id,
        record_date=body.record_date,
        item_id=body.item_id,
        name=body.name,
        duration_min=body.duration_min,
        intensity=body.intensity,
        steps=body.steps,
        note=body.note,
    )

    given_kcal = body.calories if body.calories is not None and body.calories > 0 else None

    met = None
    if body.item_id:
        item = db.get(ExerciseItem, body.item_id)
        if item is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "运动项不存在")
        met = float(item.met_value)
        if not rec.name:
            rec.name = item.name

    if given_kcal is not None:
        rec.calories = float(given_kcal)  # 手填优先
    elif met and body.duration_min:
        weight = _weight_kg_for_calc(db, user.id)
        rec.calories = estimate_exercise_calories(met, weight, body.duration_min)

    db.add(rec)
    db.commit()
    recalc_daily_summary(db, user.id, body.record_date)
    db.commit()
    db.refresh(rec)
    return ExerciseOut.model_validate(rec)


@router.get("/exercise", response_model=list[ExerciseOut], summary="某日运动列表")
def list_exercise(
    date_: date = Query(default=None, alias="date"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    day = date_ or today_cn()
    rows = db.scalars(
        select(ExerciseRecord)
        .where(ExerciseRecord.user_id == user.id, ExerciseRecord.record_date == day)
        .order_by(ExerciseRecord.id)
    ).all()
    return [ExerciseOut.model_validate(r) for r in rows]


@router.delete("/exercise/{record_id}", summary="删除运动记录")
def delete_exercise(
    record_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _delete_record(db, ExerciseRecord, record_id, user.id)
    return {"ok": True}
