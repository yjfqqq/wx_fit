"""初始化数据库：建库 → 建表 → 导入食物库与运动库种子数据。

用法：
    cd server
    python scripts/init_db.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pymysql  # noqa: E402
from sqlalchemy import inspect, text  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.time import now_cn_naive  # noqa: E402
from app.db.seed_data import (  # noqa: E402
    COMMON_UNITS,
    EXERCISES,
    FOODS,
    POPULAR_EXERCISES,
    POPULAR_FOODS,
)
from app.models import ExerciseItem, FoodItem  # noqa: E402
from app.models.food import CustomFood, FavoriteFood  # noqa: E402


def create_database_if_missing() -> None:
    if settings.DB_ENGINE.lower() != "mysql":
        print(f"[skip] DB_ENGINE={settings.DB_ENGINE}，跳过建库（SQLite 会自动建文件）")
        return

    conn = pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{settings.DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        print(f"[ok] 数据库 `{settings.DB_NAME}` 已就绪")
    finally:
        conn.close()


def create_tables() -> None:
    Base.metadata.create_all(bind=engine)
    names = sorted(inspect(engine).get_table_names())
    print(f"[ok] 已建 {len(names)} 张表：{', '.join(names)}")


def seed_foods(db) -> int:
    """导入/同步食物库。

    没有的插入；**已有的按名字同步份量和营养值**——份量表是逐条维护的，
    只插不更新的话，改完份量重跑脚本也不会生效（库里的 unit_weight_g 永远是旧的）。
    更新按 name 匹配，不动 id，因为 meal_records.food_id 指向它。
    """
    existing = {row.name: row for row in db.query(FoodItem).all()}
    inserted = updated = 0
    missing = []

    for name, pinyin, initial, category, cal, protein, fat, carbs in FOODS:
        unit, weight = COMMON_UNITS.get(name, ("份", 100))
        if name not in COMMON_UNITS:
            missing.append(name)

        row = existing.get(name)
        if row is None:
            db.add(
                FoodItem(
                    name=name,
                    pinyin=pinyin,
                    initial=initial,
                    category=category,
                    calories_per_100g=cal,
                    protein=protein,
                    fat=fat,
                    carbs=carbs,
                    common_unit=unit,
                    unit_weight_g=weight,
                    sort_weight=90 if name in POPULAR_FOODS else 20,
                )
            )
            inserted += 1
            continue

        # 只在真的不一样时才写，避免每次启动都产生一堆无意义的 UPDATE
        changed = (
            row.common_unit != unit
            or float(row.unit_weight_g or 0) != float(weight)
            or float(row.calories_per_100g or 0) != float(cal)
            or float(row.protein or 0) != float(protein)
            or float(row.fat or 0) != float(fat)
            or float(row.carbs or 0) != float(carbs)
            or row.category != category
            or row.pinyin != pinyin
            or row.initial != initial
        )
        if changed:
            row.pinyin = pinyin
            row.initial = initial
            row.category = category
            row.calories_per_100g = cal
            row.protein = protein
            row.fat = fat
            row.carbs = carbs
            row.common_unit = unit
            row.unit_weight_g = weight
            row.sort_weight = 90 if name in POPULAR_FOODS else 20
            updated += 1

    if missing:
        print(f"[warn] {len(missing)} 条食物没有份量定义，已退化为「1份=100g」："
              f"{'、'.join(missing[:10])}{'…' if len(missing) > 10 else ''}")

    if not inserted and not updated:
        print(f"[skip] 食物库已是最新（共 {len(existing)} 条）")
        return 0

    db.commit()
    print(f"[ok] 食物库：新增 {inserted} 条，更新 {updated} 条（现共 {len(existing) + inserted} 条）")
    return inserted + updated


_MIGRATION_TABLE = "schema_migrations"


def _ensure_migration_table(db) -> None:
    db.execute(
        text(
            f"CREATE TABLE IF NOT EXISTS {_MIGRATION_TABLE} ("
            " name VARCHAR(64) NOT NULL PRIMARY KEY,"
            " applied_at DATETIME NOT NULL)"
        )
    )
    db.commit()


def migration_applied(db, name: str) -> bool:
    """一次性迁移是否已执行过。

    Dockerfile 的 CMD 每次容器启动都会跑 init_db.py，所以凡是「改写存量用户数据」
    的动作都必须先过这一关，否则用户每次重启都会发现自己改过的东西被改回去。
    """
    _ensure_migration_table(db)
    return (
        db.execute(
            text(f"SELECT 1 FROM {_MIGRATION_TABLE} WHERE name = :name"), {"name": name}
        ).first()
        is not None
    )


def mark_migration(db, name: str) -> None:
    db.execute(
        text(
            f"INSERT INTO {_MIGRATION_TABLE} (name, applied_at) VALUES (:name, :ts)"
        ),
        {"name": name, "ts": now_cn_naive()},
    )
    db.commit()


def repair_favorite_portions(db) -> int:
    """修复历史收藏的份量。

    旧版前端收藏时把 amount_g 写死成 100，导致「常吃」一键记录只落 100g——
    一碗牛肉面记成 130 千卡而不是 520。这里按食物库现在的份量把收藏项纠正回来。

    只动 amount_g == 100 的条目（那是旧 bug 的唯一签名），其余一律不碰。

    **只执行一次**：100g 本身是合法的用户选择（新版 UI 里手动输入 100g 也会被选中），
    每次启动都跑的话会把用户后来的修改反复覆盖回去。
    """
    mig = "repair_favorite_portions"
    if migration_applied(db, mig):
        print("[skip] 收藏份量修复已执行过，跳过")
        return 0

    favorites = db.query(FavoriteFood).filter(FavoriteFood.amount_g == 100).all()
    if not favorites:
        mark_migration(db, mig)
        print("[skip] 没有需要修复的收藏份量")
        return 0

    system = {f.id: f for f in db.query(FoodItem).all()}
    custom = {f.id: f for f in db.query(CustomFood).all()}

    fixed = 0
    for fav in favorites:
        ref = (custom if fav.source == "custom" else system).get(fav.ref_id)
        if ref is None:
            continue
        serving = float(ref.unit_weight_g or 0)
        if serving <= 0 or serving == 100:
            continue  # 这份食物本来一份就是 100g，没什么好修的
        fav.amount_g = serving
        fav.unit_weight_g = serving
        fav.unit_name = ref.common_unit
        fav.calories_per_100g = ref.calories_per_100g
        fixed += 1

    if fixed:
        db.commit()
    mark_migration(db, mig)
    print(
        f"[ok] 收藏份量：修复 {fixed} 条（旧数据「常吃」一键记录只会记到 100g）；"
        "已标记完成，后续启动不再重复执行"
    )
    return fixed


def widen_weight_precision(db) -> int:
    """体重精度 0.1kg → 0.01kg。

    刻度尺在斤模式下步进 0.1 斤 = 0.05kg，原来 DECIMAL(5,1) 存不下，
    62.15 会被四舍五入成 62.2，保存后回显跳回 124.4 斤——选了 0.1 却存成 0.2。
    这里是纯加宽（5,1 → 5,2），存量数据不会丢精度，回滚也无损。

    **只执行一次**：ALTER TABLE 每次容器启动都跑一遍没必要。
    """
    mig = "weight_kg_precision_2"
    if settings.DB_ENGINE.lower() != "mysql":
        return 0
    if migration_applied(db, mig):
        print("[skip] 体重精度已升级过，跳过")
        return 0

    done = 0
    for table, nullable in (("weight_records", "NOT NULL"), ("daily_summaries", "NULL")):
        try:
            db.execute(
                text(
                    f"ALTER TABLE `{table}` MODIFY COLUMN `weight_kg` "
                    f"DECIMAL(5,2) {nullable}"
                )
            )
            done += 1
        except Exception as e:
            print(f"[warn] {table}.weight_kg 精度升级失败（{e.__class__.__name__}: {e}）")
    db.commit()
    mark_migration(db, mig)
    print(f"[ok] 体重精度升级为 2 位小数（{done} 张表）；已标记完成，后续启动不再重复执行")
    return done


def add_remind_system_columns(db) -> int:
    """remind_settings 补「手机系统每日提醒」两列（一次性 + 幂等）。

    线上库的 remind_settings 早已存在，create_all 不会给已有表补列；
    app/models/notify.py 新增的 system_reminder_enabled / system_reminder_time
    必须在这里用 ALTER 补上，否则 /subscribe 相关接口会因缺列直接 500。

    - 用 inspector 判断列是否存在：缺哪列补哪列，都缺就补两列，已存在直接跳过；
    - 只 ADD COLUMN（新列带默认值），不修改、不删除任何存量提醒数据；
    - 通过 schema_migrations 打标记，Docker 每次启动不会重复 ALTER；
    - 失败时抛出「列名 + SQL + 原始异常」的明确错误（不静默吞掉），且不打标记，
      下次启动会自动重试。

    与 app/main.py 的 _ensure_remind_columns 互为兜底（两边都幂等）。
    """
    mig = "remind_settings_system_columns"
    if migration_applied(db, mig):
        print("[skip] 系统提醒字段迁移已执行过，跳过")
        return 0

    insp = inspect(engine)
    if "remind_settings" not in insp.get_table_names():
        # 极端情况：表不在（正常流程 create_tables 已保证建全表）。打标记避免每次启动重查
        mark_migration(db, mig)
        print("[skip] 未找到 remind_settings 表，跳过（新库由 create_all 直接建全列）")
        return 0

    cols = {c["name"] for c in insp.get_columns("remind_settings")}
    pending: list[tuple[str, str]] = []
    if "system_reminder_enabled" not in cols:
        pending.append(
            (
                "system_reminder_enabled",
                "ALTER TABLE remind_settings ADD COLUMN system_reminder_enabled "
                "SMALLINT NOT NULL DEFAULT 0",
            )
        )
    if "system_reminder_time" not in cols:
        pending.append(
            (
                "system_reminder_time",
                "ALTER TABLE remind_settings ADD COLUMN system_reminder_time "
                "VARCHAR(5) NOT NULL DEFAULT '22:00'",
            )
        )

    if not pending:
        # 列已齐（例如新库 create_all 直接带全列，或补列后标记丢失）：直接标记完成
        mark_migration(db, mig)
        print("[skip] remind_settings 已含系统提醒字段，直接标记完成")
        return 0

    done = 0
    for column, sql in pending:
        try:
            db.execute(text(sql))
        except Exception as e:
            db.rollback()
            # 不静默吞掉：带上列名 / SQL / 原始异常，方便直接定位（权限？锁表？）
            raise RuntimeError(
                f"系统提醒字段迁移失败（migration={mig}）："
                f"remind_settings.`{column}` 添加失败；SQL: {sql}；"
                f"原始错误：{e.__class__.__name__}: {e}"
            ) from e
        done += 1

    db.commit()
    mark_migration(db, mig)
    print(
        f"[ok] remind_settings 已补充系统提醒字段：{done} 列"
        "（system_reminder_enabled / system_reminder_time）；已标记完成，后续启动不再重复 ALTER"
    )
    return done


def seed_exercises(db) -> int:
    exist = db.query(ExerciseItem).count()
    if exist:
        print(f"[skip] 运动库已有 {exist} 条，跳过导入")
        return 0

    rows = []
    for name, pinyin, initial, category, met in EXERCISES:
        rows.append(
            ExerciseItem(
                name=name,
                pinyin=pinyin,
                initial=initial,
                category=category,
                met_value=met,
                sort_weight=90 if name in POPULAR_EXERCISES else 20,
            )
        )
    db.add_all(rows)
    db.commit()
    print(f"[ok] 导入 {len(rows)} 条运动")
    return len(rows)


def main() -> None:
    print(f"目标数据库：{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}")
    create_database_if_missing()
    create_tables()
    db = SessionLocal()
    try:
        seed_foods(db)
        # 迁移要建标记表，只读库账号下会失败；不能让它阻断容器启动
        try:
            repair_favorite_portions(db)
        except Exception as e:
            print(f"[warn] 收藏份量修复跳过（{e.__class__.__name__}: {e}）")
        # 同上：只读库账号下 ALTER 会失败，不能阻断容器启动
        try:
            widen_weight_precision(db)
        except Exception as e:
            print(f"[warn] 体重精度升级跳过（{e.__class__.__name__}: {e}）")
        # 系统提醒字段：失败不阻断启动（沿用上两条约定），但必须打出完整错误，不静默；
        # 未打标记 → 下次启动与 app 启动兜底都会自动重试
        try:
            add_remind_system_columns(db)
        except Exception as e:
            print(f"[error] {e}")
            print("        补救：确认数据库账号有 ALTER 权限后重启容器即可自动重试；")
            print("        或手工执行：ALTER TABLE remind_settings ADD COLUMN system_reminder_enabled SMALLINT NOT NULL DEFAULT 0;")
            print("                    ALTER TABLE remind_settings ADD COLUMN system_reminder_time VARCHAR(5) NOT NULL DEFAULT '22:00';")
        seed_exercises(db)
    finally:
        db.close()
    print("\n初始化完成。接下来运行：uvicorn app.main:app --reload --port 8000")


if __name__ == "__main__":
    main()
