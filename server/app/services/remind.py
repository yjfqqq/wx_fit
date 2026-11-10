"""微信智能提醒（遗漏补提醒）：给「已开启微信提醒 + 今天还没记体重 + 有未消费授权」的用户发订阅消息。

与「手机系统每日提醒」相互独立：
- 系统提醒由手机日历触发（即使没有微信订阅次数也能提醒）；
- 本模块只负责微信通道，用户没开系统提醒也照常按微信规则发送。

发送规则（每条均可单独测试）：
- 今天已记录体重 → 不发；
- 微信提醒开关关闭 / 无未消费 grant → 不发；
- 发送成功：grant 标记 used_at（消费）+ 写 remind_logs；
- 发送失败：记录微信错误码与信息（落服务端日志），释放当日占位，
  同一天内不会被反复重试（调度器每天只跑一次；手动 force 触发由运维控制）。
"""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.time import now_cn_naive
from app.models.notify import RemindLog, RemindSetting, SubscribeGrant
from app.models.record import WeightRecord
from app.services.wx_message import send_remind

logger = logging.getLogger("uvicorn.error")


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
    if not settings.CHECKIN_REMINDERS_ENABLED:
        return {"skipped": "打卡提醒功能已暂停"}
    if not settings.WX_TEMPLATE_ID:
        return {"skipped": "WX_TEMPLATE_ID 未配置，提醒功能未启用"}

    now = now or now_cn_naive()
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
                # 失败：记录错误码与信息，释放当日占位（grant 不消费，下次仍可复用）
                failed += 1
                logger.warning("微信提醒发送失败 user_id=%s：%s", row.user_id, msg)
                failures.append(
                    {"user_id": row.user_id, "openid": grant.openid[-6:], "reason": msg}
                )
                db.delete(log)  # 失败释放占位；调度器每天只跑一次，不会无限重试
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
