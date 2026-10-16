from datetime import datetime

from sqlalchemy import BigInteger, Date, DateTime, ForeignKey, SmallInteger, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin, pk_type


class RemindSetting(Base, TimestampMixin):
    """每日打卡提醒设置（每用户一行）。

    两条相互独立的提醒通道：
    - enabled=1：微信智能提醒 —— 当天没记录体重时由 APScheduler 发一次性订阅消息；
    - system_reminder_enabled=1：手机系统每日提醒 —— 日历事件由小程序端写入手机系统，
      后端只保存用户设置状态（微信没有删除/修改手机日历的 API，后端无法远程操作手机日历）。
    """

    __tablename__ = "remind_settings"

    id: Mapped[int] = mapped_column(pk_type(), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True
    )
    # 1 开启 / 0 关闭 —— 微信智能提醒通道
    enabled: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    # 手机系统每日提醒：仅记录用户设置状态，1 开启 / 0 关闭
    system_reminder_enabled: Mapped[int] = mapped_column(
        SmallInteger, default=0, server_default="0"
    )
    # 系统提醒时间 "HH:MM"（与微信通道的全局提醒时间相互独立）
    system_reminder_time: Mapped[str] = mapped_column(
        String(5), default="22:00", server_default="22:00"
    )


class SubscribeGrant(Base, TimestampMixin):
    """一次性订阅消息授权记录。

    用户每次在小程序里同意订阅弹窗，就产生一条授权；推送成功消耗一条（used_at 置值）。
    想持续收到提醒，需要定期再次弹窗收集授权。
    """

    __tablename__ = "subscribe_grants"

    id: Mapped[int] = mapped_column(pk_type(), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    openid: Mapped[str] = mapped_column(String(64), index=True)
    # NULL = 未使用；发送成功后记录时间
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class RemindLog(Base, TimestampMixin):
    """每日提醒发送去重记录：每用户每天最多一条。

    容器常驻 APScheduler 触发时，若扩到多实例，每个实例的调度器都会同时跑，
    靠本表的 (user_id, send_date) 唯一约束保证只发一条，谁先插入成功谁发。
    """

    __tablename__ = "remind_logs"

    id: Mapped[int] = mapped_column(pk_type(), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE")
    )
    send_date: Mapped[datetime.date] = mapped_column(Date)
    # ok=已发送 / no_grant=无授权 / failed=发送失败（失败不写此表，下轮可重试）
    status: Mapped[str] = mapped_column(String(16), default="ok")

    __table_args__ = (UniqueConstraint("user_id", "send_date", name="uk_remind_user_date"),)
