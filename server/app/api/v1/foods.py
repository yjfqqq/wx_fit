"""食物库、自定义食物、运动库查询"""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.time import today_cn
from app.models.food import CustomFood, ExerciseItem, FavoriteFood, FoodItem
from app.models.record import MealRecord
from app.models.user import User
from app.db.food_groups import GROUP_BY_NAME, VARIANTS
from app.db.food_portions import sizes_for
from app.db.seed_data import FOOD_SEARCH_ALIASES
from app.schemas.common import Page
from app.schemas.food import (
    CustomFoodIn,
    ExerciseItemOut,
    FavoriteDetailOut,
    FavoriteIn,
    FavoriteOut,
    FoodOut,
    FoodSize,
    QuickFoodOut,
)

router = APIRouter(tags=["数据库"])


def _food_out(food: FoodItem | CustomFood, is_custom: bool = False) -> FoodOut:
    # 自定义食物不传名字：用户自己填的克重不该被同名的系统食物覆盖表带偏
    sizes = sizes_for(
        float(food.unit_weight_g or 100), None if is_custom else food.name
    )
    return FoodOut(
        id=food.id,
        name=food.name,
        category=getattr(food, "category", "自定义"),
        calories_per_100g=food.calories_per_100g,
        protein=food.protein,
        fat=food.fat,
        carbs=food.carbs,
        common_unit=food.common_unit,
        unit_weight_g=food.unit_weight_g,
        unit_sizes=[FoodSize(label=label, grams=grams) for label, grams in sizes],
        is_custom=is_custom,
    )


def _grouped_page(db: Session, stmt, keyword: str, category: str, page: int, size: int) -> Page:
    """先折叠同组命中项再分页，只加载当前页需要的营养值和份量。"""
    start = (page - 1) * size
    names = stmt.with_only_columns(FoodItem.name)
    if keyword:
        # 沿用原有精确命中、别名、拼音排序。搜“小笼包”时应优先显示 25g 的那款。
        hits = {}
        for name in db.scalars(names):
            key = GROUP_BY_NAME.get(name, (name,))[0]
            hits.setdefault(key, name)
        total = len(hits)
        primary = list(hits.values())[start:start + size]
    else:
        # 无搜索词是首页热路径。种子库保证组内同分类，用代表项直接在数据库分页。
        secondary = [n for n, group in GROUP_BY_NAME.items() if group[0] != n]
        names = names.where(FoodItem.name.not_in(secondary))
        total = db.scalar(select(func.count()).select_from(names.order_by(None).subquery()))
        primary = db.scalars(names.offset(start).limit(size)).all()

    wanted = {item for name in primary for item in VARIANTS.get(name, (name,))}
    items = []
    if wanted:
        details = select(FoodItem).where(FoodItem.name.in_(wanted))
        if category:
            details = details.where(FoodItem.category == category)
        rows = {row.name: _food_out(row) for row in db.scalars(details)}
        for name in primary:
            if name not in rows:
                continue
            item = rows[name].model_dump()
            group = VARIANTS.get(name, ())
            others = [rows[n] for n in group if n != name and n in rows]
            if others:
                item["variants"] = [rows[name], *others]
            items.append(item)
    return Page(items=items, total=total, page=page, size=size)


@router.get("/foods", response_model=Page, summary="搜索食物（含自定义）")
def search_foods(
    grouped: bool = Query(default=False, description="日常列表按同类折叠，仅返回系统食物"),
    keyword: str = Query(default="", max_length=32),
    category: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    kw = keyword.strip()

    stmt = select(FoodItem)
    if kw:
        # 系统食物名和检索词不含空格，可输入“三养 火鸡面”或“huo ji mian”。
        kw = "".join(kw.split())
        term = kw.lower()
        aliases = [
            name for name, words in FOOD_SEARCH_ALIASES.items()
            if any(term in word for word in words)
        ]
        exact_aliases = [name for name in aliases if term in FOOD_SEARCH_ALIASES[name]]
        stmt = stmt.where(
            or_(
                FoodItem.name.contains(kw, autoescape=True),
                FoodItem.pinyin.contains(term, autoescape=True),
                FoodItem.initial.contains(term, autoescape=True),
                FoodItem.name.in_(aliases),
                FoodItem.category == kw,
            )
        ).order_by(
            case(
                (FoodItem.name == kw, 0),
                (FoodItem.name.in_(exact_aliases), 1),
                (FoodItem.pinyin == term, 2),
                (FoodItem.initial == term, 3),
                else_=4,
            )
        )
    if category:
        stmt = stmt.where(FoodItem.category == category)

    stmt = stmt.order_by(FoodItem.sort_weight.desc(), FoodItem.id)
    if grouped:
        # “日常”只展示系统食物。常吃、自定义以及旧版客户端仍按原始食物 ID 查询。
        return _grouped_page(db, stmt, kw, category, page, size)

    custom_stmt = select(CustomFood).where(CustomFood.user_id == user.id)
    custom_kw = keyword.strip()
    if custom_kw:
        custom_stmt = custom_stmt.where(
            or_(
                CustomFood.name.contains(custom_kw),
                CustomFood.pinyin.contains(custom_kw.lower()),
                CustomFood.initial.contains(custom_kw.lower()),
            )
        )
    customs = db.scalars(custom_stmt.order_by(CustomFood.id.desc()).limit(10)).all()
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    items = db.scalars(
        stmt
        .offset((page - 1) * size)
        .limit(size)
    ).all()

    merged = [_food_out(c, True) for c in customs] + [_food_out(i) for i in items]
    return Page(items=merged, total=total + len(customs), page=page, size=size)


@router.get("/foods/categories", response_model=list[str], summary="食物分类")
def food_categories(db: Session = Depends(get_db)):
    rows = db.scalars(select(FoodItem.category).distinct().order_by(FoodItem.category)).all()
    return list(rows)


@router.post("/foods/custom", response_model=FoodOut, summary="新增自定义食物")
def add_custom_food(
    body: CustomFoodIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    food = CustomFood(user_id=user.id, **body.model_dump())
    db.add(food)
    db.commit()
    db.refresh(food)
    return _food_out(food, True)


@router.get("/foods/custom", response_model=list[FoodOut], summary="我的自定义食物")
def list_custom_food(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    rows = db.scalars(
        select(CustomFood)
        .where(CustomFood.user_id == user.id)
        .order_by(CustomFood.id.desc())
    ).all()
    return [_food_out(r, True) for r in rows]


@router.delete("/foods/custom/{food_id}", summary="删除自定义食物")
def delete_custom_food(
    food_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    food = db.get(CustomFood, food_id)
    if food is None or food.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    db.delete(food)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- 收藏 / 常吃


@router.get("/foods/favorites", response_model=list[FavoriteOut], summary="我的收藏食物")
def list_favorites(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    rows = db.scalars(
        select(FavoriteFood)
        .where(FavoriteFood.user_id == user.id)
        .order_by(FavoriteFood.use_count.desc(), FavoriteFood.id.desc())
    ).all()
    return [FavoriteOut.model_validate(r) for r in rows]


@router.get(
    "/foods/favorites/detail",
    response_model=list[FavoriteDetailOut],
    summary="常吃详情（收藏行 + 食物当前数据 + 常用份量）",
)
def list_favorite_details(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """「选择食物」页常吃 Tab 用：一次拿齐展示与记一餐需要的字段。

    常吃不是独立的一套数据，它指向 system / custom 两张表的食物，
    所以这里回表取一次当前营养值，收藏行只提供「常用份量」。
    """
    favs = db.scalars(
        select(FavoriteFood)
        .where(FavoriteFood.user_id == user.id)
        .order_by(FavoriteFood.use_count.desc(), FavoriteFood.id.desc())
    ).all()

    out: list[FavoriteDetailOut] = []
    for f in favs:
        is_custom = f.source == "custom"
        model = CustomFood if is_custom else FoodItem
        ref = db.get(model, f.ref_id)
        amount = float(f.amount_g or f.unit_weight_g or 100)

        if ref is None:
            # 原食物已被删除（多数是自定义食物）：用收藏行里存的值兜底展示
            out.append(
                FavoriteDetailOut(
                    favorite_id=f.id,
                    source=f.source,
                    ref_id=f.ref_id,
                    name=f.name or "（已删除）",
                    category="自定义" if is_custom else "其他",
                    is_custom=is_custom,
                    calories_per_100g=float(f.calories_per_100g or 0),
                    common_unit=f.unit_name or "克",
                    unit_weight_g=float(f.unit_weight_g or 100),
                    unit_sizes=[],
                    amount_g=round(amount),
                    unit_name=f.unit_name or "克",
                    unit_weight_fav=float(f.unit_weight_g or 100),
                    use_count=int(f.use_count or 0),
                    kcal=round(float(f.calories_per_100g or 0) * amount / 100),
                    missing=True,
                )
            )
            continue

        sizes = sizes_for(
            float(ref.unit_weight_g or 100), None if is_custom else ref.name
        )
        out.append(
            FavoriteDetailOut(
                favorite_id=f.id,
                source=f.source,
                ref_id=ref.id,
                name=ref.name,
                category=getattr(ref, "category", "自定义"),
                is_custom=is_custom,
                calories_per_100g=float(ref.calories_per_100g),
                protein=float(ref.protein),
                fat=float(ref.fat),
                carbs=float(ref.carbs),
                common_unit=ref.common_unit,
                unit_weight_g=float(ref.unit_weight_g),
                unit_sizes=[FoodSize(label=label, grams=grams) for label, grams in sizes],
                amount_g=round(amount),
                unit_name=f.unit_name or ref.common_unit or "克",
                unit_weight_fav=float(f.unit_weight_g or ref.unit_weight_g or 100),
                use_count=int(f.use_count or 0),
                kcal=round(float(ref.calories_per_100g) * amount / 100),
            )
        )
    return out


@router.post("/foods/favorites", response_model=FavoriteOut, summary="收藏食物（同一个只存一条）")
def add_favorite(
    body: FavoriteIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fav = db.scalar(
        select(FavoriteFood).where(
            FavoriteFood.user_id == user.id,
            FavoriteFood.source == body.source,
            FavoriteFood.ref_id == body.ref_id,
        )
    )
    if fav is None:
        fav = FavoriteFood(user_id=user.id)
        db.add(fav)

    fav.source = body.source
    fav.ref_id = body.ref_id
    fav.amount_g = body.amount_g
    fav.calories_per_100g = body.calories_per_100g
    fav.unit_name = body.unit_name
    fav.unit_weight_g = body.unit_weight_g
    # 名称缺失时回表补一次，列表展示要用
    if not body.name:
        model = CustomFood if body.source == "custom" else FoodItem
        ref = db.get(model, body.ref_id)
        fav.name = ref.name if ref else ""
    else:
        fav.name = body.name
    db.commit()
    db.refresh(fav)
    return FavoriteOut.model_validate(fav)


@router.delete("/foods/favorites/{fav_id}", summary="取消收藏")
def delete_favorite(
    fav_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fav = db.get(FavoriteFood, fav_id)
    if fav is None or fav.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "记录不存在")
    db.delete(fav)
    db.commit()
    return {"ok": True}


@router.get("/foods/quick", response_model=list[QuickFoodOut], summary="常吃食物（收藏 + 近期高频）")
def quick_foods(
    limit: int = Query(default=12, ge=1, le=30),
    days: int = Query(default=30, ge=7, le=90),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """收藏优先，再用近 N 天吃过 ≥2 次的高频食物补齐。

    收藏项带 favorite_id（前端据此显示星标 / 支持取消），高频项 times 为吃过次数。
    """
    out: list[QuickFoodOut] = []
    seen: set[tuple[str, int]] = set()

    favs = db.scalars(
        select(FavoriteFood)
        .where(FavoriteFood.user_id == user.id)
        .order_by(FavoriteFood.use_count.desc(), FavoriteFood.id.desc())
    ).all()
    for f in favs:
        seen.add((f.source, f.ref_id))
        amount = float(f.amount_g or f.unit_weight_g or 100)
        out.append(
            QuickFoodOut(
                source=f.source,
                ref_id=f.ref_id,
                name=f.name,
                amount_g=round(amount),
                calories=round(float(f.calories_per_100g) * amount / 100),
                times=0,
                favorite_id=f.id,
            )
        )

    start = today_cn() - timedelta(days=days - 1)
    rows = db.execute(
        select(
            MealRecord.food_source,
            MealRecord.food_id,
            MealRecord.title,
            func.count(),
            func.avg(MealRecord.amount_g),
            func.avg(MealRecord.calories),
        )
        .where(
            MealRecord.user_id == user.id,
            MealRecord.record_date >= start,
            MealRecord.food_id.isnot(None),
        )
        .group_by(MealRecord.food_source, MealRecord.food_id, MealRecord.title)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()

    for source, food_id, title, cnt, avg_amount, avg_cal in rows:
        key = (source or "system", food_id)
        if key in seen:
            continue
        amount = round(float(avg_amount or 100))
        out.append(
            QuickFoodOut(
                source=source or "system",
                ref_id=food_id,
                name=title or "",
                amount_g=amount,
                calories=round(float(avg_cal or 0)),
                times=int(cnt),
                favorite_id=None,
            )
        )
        seen.add(key)

    return out[:limit]


@router.get("/exercises", response_model=list[ExerciseItemOut], summary="搜索运动项")
def search_exercises(
    keyword: str = Query(default="", max_length=32),
    category: str = Query(default=""),
    db: Session = Depends(get_db),
):
    stmt = select(ExerciseItem)
    kw = keyword.strip()
    if kw:
        stmt = stmt.where(
            or_(
                ExerciseItem.name.contains(kw),
                ExerciseItem.pinyin.contains(kw.lower()),
                ExerciseItem.initial.contains(kw.lower()),
            )
        )
    if category:
        stmt = stmt.where(ExerciseItem.category == category)
    rows = db.scalars(
        stmt.order_by(ExerciseItem.sort_weight.desc(), ExerciseItem.id).limit(100)
    ).all()
    return [ExerciseItemOut.model_validate(r) for r in rows]
