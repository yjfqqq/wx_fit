import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.notify import RemindSetting, SubscribeGrant
from app.models.user import User
from app.services.remind import send_pending_reminds

def _require_reminders_enabled():
    if not settings.CHECKIN_REMINDERS_ENABLED:
        raise HTTPException(status.HTTP_410_GONE, "打卡提醒功能已暂停")


# 同时阻止旧版客户端登记授权、开启提醒及外部定时/调试发送。
router = APIRouter(
    prefix="/subscribe", tags=["订阅提醒"],
    dependencies=[Depends(_require_reminders_enabled)],
)

# 系统提醒时间 "HH:MM"（00–23 时、00–59 分）
_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _cron_token_ok(provided: str | None, expected: str) -> bool:
    """常量时间比较：普通 `!=` 会在第一个不同字符处提前返回，可被计时攻击利用。

    compare_digest 只接受 ASCII str，所以统一编码成 bytes 再比。
    """
    if not expected:
        return False
    try:
        return secrets.compare_digest((provided or "").encode(), expected.encode())
    except (UnicodeEncodeError, AttributeError):
        return False


def _status(db: Session, user: User) -> dict:
    unused = db.scalar(
        select(func.count())
        .select_from(SubscribeGrant)
        .where(SubscribeGrant.user_id == user.id, SubscribeGrant.used_at.is_(None))
    )
    setting = db.scalar(select(RemindSetting).where(RemindSetting.user_id == user.id))
    wechat_enabled = bool(setting and setting.enabled == 1)
    return {
        # ---- 手机系统每日提醒（日历事件由小程序端写入手机系统，这里只存设置状态）----
        "system_reminder_enabled": bool(setting and setting.system_reminder_enabled == 1),
        "system_reminder_time": (
            (setting.system_reminder_time if setting else None) or "22:00"
        ),
        # ---- 微信智能提醒（当天没记录时才发）----
        "wechat_reminder_enabled": wechat_enabled,
        "available_subscribe_count": int(unused or 0),
        "remind_time": f"{settings.WX_REMIND_HOUR:02d}:05",
        "template_configured": bool(settings.WX_TEMPLATE_ID),
        # ---- 兼容字段（旧版小程序仍在读）----
        "enabled": wechat_enabled,
        "unused_grants": int(unused or 0),
    }


@router.get("/config", summary="提醒功能配置（模板是否已配置、提醒时间）")
def get_config():
    # 模板 ID 会随小程序端发布（requestSubscribeMessage 需要用），本身不是敏感信息
    return {
        "template_configured": bool(settings.WX_TEMPLATE_ID),
        "template_id": settings.WX_TEMPLATE_ID,
        "remind_time": f"{settings.WX_REMIND_HOUR:02d}:05",
    }


@router.get("/status", summary="当前用户的提醒状态")
def get_status(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _status(db, user)


@router.post("/grant", summary="上报用户同意订阅弹窗（存一条一次性授权）")
def grant(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.add(SubscribeGrant(user_id=user.id, openid=user.openid))
    db.commit()
    return {"granted": True, **_status(db, user)}


@router.post("/remind-cron", summary="[CRON] 外部定时任务触发每日提醒（兜底入口）")
@router.get("/remind-cron", summary="[CRON] 外部定时任务触发每日提醒（GET 兜底）")
def remind_cron(request: Request, force: bool = False):
    """外部触发器兜底入口（默认由容器内 APScheduler 触发，无需调用）。

    - 请求头需带 X-Cron-Token，值等于环境变量 CRON_TOKEN
    - force=true 时忽略小时检查（用于控制台手动验证），默认按 WX_REMIND_HOUR 校验
    """
    if not settings.CRON_TOKEN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "CRON_TOKEN 未配置，已禁用该入口")
    if not _cron_token_ok(request.headers.get("X-Cron-Token"), settings.CRON_TOKEN):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "token 无效")
    return send_pending_reminds(force=force)


class ToggleIn(BaseModel):
    enabled: bool


@router.post("/toggle", summary="开启/关闭微信智能提醒")
def toggle(
    body: ToggleIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    setting = db.scalar(select(RemindSetting).where(RemindSetting.user_id == user.id))
    if setting is None:
        setting = RemindSetting(user_id=user.id)
        db.add(setting)
    setting.enabled = 1 if body.enabled else 0
    db.commit()
    return _status(db, user)


class SystemReminderIn(BaseModel):
    """手机系统每日提醒设置状态。

    微信没有删除/修改手机日历事件的 API，日历事件完全由手机系统管理；
    后端只同步保存用户的设置状态（enabled / time 至少提供一个）。
    """

    enabled: bool | None = None
    time: str | None = None


@router.post("/system-reminder", summary="同步手机系统每日提醒设置状态")
def set_system_reminder(
    body: SystemReminderIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.enabled is None and body.time is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "enabled / time 至少要提供一个")
    if body.time is not None and not _TIME_RE.match(body.time):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "时间格式应为 HH:MM")

    setting = db.scalar(select(RemindSetting).where(RemindSetting.user_id == user.id))
    if setting is None:
        setting = RemindSetting(user_id=user.id)
        db.add(setting)
    if body.time is not None:
        setting.system_reminder_time = body.time
    if body.enabled is not None:
        setting.system_reminder_enabled = 1 if body.enabled else 0
    db.commit()
    return _status(db, user)


@router.post("/test-send", summary="[DEBUG] 手动给当前用户发一条提醒（联调用）")
def test_send(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not settings.DEBUG:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "仅 DEBUG 模式可用")
    result = send_pending_reminds(force=True, user_id=user.id)
    return result
