"""每日打卡提醒：给已开启提醒且今天还没记体重的用户发一条订阅消息。"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.notify import RemindLog, RemindSetting, SubscribeGrant
from app.models.record import WeightRecord
from app.services.wx_message import send_remind


def _now_local() -> datetime:
    """统一用北京时间判断，不依赖容器时区（镜像未设 TZ 时 datetime.now() 是 UTC）。"""
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("Asia/Shanghai")).replace(tzinfo=None)
    except Exception:
        # 没有 tzdata 时直接按 UTC+8 偏移，保证小时校验永远按北京时间算
        return datetime.utcnow() + timedelta(hours=8)


def send_pending_reminds(
    force: bool = False,
    now: datetime | None = None,
    user_id: int | None = None,
) -> dict:
    """扫描已开启提醒的用户，当天还没记体重的发提醒。

    - 定时任务在 WX_REMIND_HOUR 点调用；force=True 手动触发时忽略小时检查
    - user_id 传入时只处理该用户（联调用）
    - 每用户每天最多发一条：先用 remind_logs 表占位（唯一约束），多实例同时触发也只发一条
    - 发送失败释放占位，下次可重试；常见失败 43101 = 用户拒收
    """
    if not settings.WX_TEMPLATE_ID:
        return {"skipped": "WX_TEMPLATE_ID 未配置，提醒功能未启用"}

    now = now or _now_local()
    if not force and now.hour != settings.WX_REMIND_HOUR:
        return {"skipped": f"当前 {now.hour} 点 ≠ 设定 {settings.WX_REMIND_HOUR} 点"}

    today = now.date()
    sent = already_recorded = no_grant = failed = dedup_skipped = 0
    # 逐用户失败原因（联调时从云函数测试结果里直接看，不用去翻日志）
    failures: list[dict] = []

    with SessionLocal() as db:
        q = select(RemindSetting).where(RemindSetting.enabled == 1)
        if user_id:
            q = q.where(RemindSetting.user_id == user_id)
        rows = db.scalars(q).all()

        for row in rows:
            has_weight = db.scalar(
                select(WeightRecord.id).where(
                    WeightRecord.user_id == row.user_id,
                    WeightRecord.record_date == today,
                )
            )
            if has_weight:
                already_recorded += 1
                continue

            # 当日占位：插入成功才有"发送权"，多实例并发时只有一个能插进去
            log = RemindLog(user_id=row.user_id, send_date=today, status="sending")
            db.add(log)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                dedup_skipped += 1
                continue

            # 取最近一次体重记录（用于模板的「上次记录重量 / 上次记录时间」字段）
            last = db.execute(
                select(WeightRecord.weight_kg, WeightRecord.record_date)
                .where(WeightRecord.user_id == row.user_id)
                .order_by(WeightRecord.record_date.desc(), WeightRecord.id.desc())
                .limit(1)
            ).first()
            last_weight_kg = float(last[0]) if last else None
            last_record_date = last[1] if last else None

            grant = db.scalar(
                select(SubscribeGrant)
                .where(
                    SubscribeGrant.user_id == row.user_id,
                    SubscribeGrant.used_at.is_(None),
                )
                .order_by(SubscribeGrant.id)
            )
            if grant is None:
                no_grant += 1
                db.delete(log)  # 释放占位，之后授权了还能再发
                db.commit()
                continue

            ok, msg = send_remind(
                grant.openid,
                last_weight_kg=last_weight_kg,
                last_record_date=last_record_date,
            )
            if ok:
                grant.used_at = now
                log.status = "ok"
                db.commit()
                sent += 1
            else:
                failed += 1
                failures.append(
                    {"user_id": row.user_id, "openid": grant.openid[-6:], "reason": msg}
                )
                db.delete(log)  # 失败释放占位，下轮可重试
                db.commit()

    result = {
        "checked": len(rows),
        "sent": sent,
        "already_recorded": already_recorded,
        "no_grant": no_grant,
        "failed": failed,
        "dedup_skipped": dedup_skipped,
    }
    if failures:
        result["failures"] = failures
    return result
