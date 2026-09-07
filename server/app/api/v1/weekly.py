"""周报：自然周（周一 ~ 周日）回顾 + 下周目标 + 分享图数据"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.weekly import WeeklyReportOut
from app.services.weekly import build_weekly_report

router = APIRouter(prefix="/weekly", tags=["周报"])


@router.get("/report", response_model=WeeklyReportOut, summary="周报（默认最近一个完整自然周）")
def weekly_report(
    offset: int = Query(default=0, ge=0, le=11, description="往前翻几周，0=最近一个完整周"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """实时聚合某一周的体重 / 饮食 / 运动 / 步数，并给出亮点、改进与下周目标。

    周区间规则见 app.services.weekly.last_completed_week：周日当天本周即算完整，
    其余日子展示上一周，所以「每周日自动生成」不需要额外的落库与定时任务。
    """
    data = build_weekly_report(db, user.id, offset=offset)
    data["nickname"] = user.nickname or ""
    return data
