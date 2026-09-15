"""统一的时间入口：业务日期一律按北京时间（UTC+8）计算。

背景（2026-09-15 全项目检查发现）：项目里时区处理原本是分裂的——
`remind.py` / `calendar_service.py` / `werun.py` / `scheduler.py` 显式写了 UTC+8，
但 records / stats / export / calc / weekly / ai_analysis 等十余处直接用 `date.today()`，
依赖运行容器的本地时区。当时没出问题，只是因为 Dockerfile 里设了 `ENV TZ=Asia/Shanghai`；
一旦换镜像、或走云托管自己的构建链路而丢掉这个 ENV，凌晨 0–8 点的记录就会串到前一天，
而且数据已经入库，事后几乎无法修正。

约定：**业务代码不要再用 `date.today()` / `datetime.now()`，统一用这里的 `today_cn()` / `now_cn()`**。
这样无论容器时区是 UTC 还是别的，业务日期都稳定是北京时间。
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

TZ_CN = timezone(timedelta(hours=8), name="UTC+8")


def today_cn() -> date:
    """北京时间的「今天」。替代 `date.today()`"""
    return datetime.now(TZ_CN).date()


def now_cn() -> datetime:
    """带 UTC+8 时区的「此刻」。替代 `datetime.now()` / `datetime.utcnow()`"""
    return datetime.now(TZ_CN)


def now_cn_naive() -> datetime:
    """不带时区信息的北京时间，用于写入 DateTime 列或拼时间戳字符串。

    数据库列没有时区标记，混用 tz-aware 与 naive 会引出一类很难查的偏移 bug，
    所以落库统一用这一个。
    """
    return datetime.now(TZ_CN).replace(tzinfo=None)


def days_ago_cn(days: int) -> date:
    """北京时间往前推 n 天"""
    return today_cn() - timedelta(days=days)
