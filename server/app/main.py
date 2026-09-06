# 允许直接 python app/main.py 运行(把项目根加入 sys.path,解决 from app.xxx import)
# 也兼容 uvicorn app.main:app 模块方式启动(不影响)
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import settings

logger = logging.getLogger("uvicorn.error")


def _ensure_avatar_columns(engine) -> None:
    """老库 users 表补 avatar_data / avatar_mime 两列（create_all 不会给已有表加列）。"""
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    if "users" not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns("users")}
    binary_type = "MEDIUMBLOB" if engine.dialect.name == "mysql" else "BLOB"
    stmts = []
    if "avatar_data" not in cols:
        stmts.append(f"ALTER TABLE users ADD COLUMN avatar_data {binary_type} NULL")
    if "avatar_mime" not in cols:
        stmts.append("ALTER TABLE users ADD COLUMN avatar_mime VARCHAR(32) NOT NULL DEFAULT ''")
    if not stmts:
        return
    with engine.begin() as conn:
        for s in stmts:
            conn.execute(text(s))
    logger.info(f"已补充头像字段：{len(stmts)} 列")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时增量建表（幂等，只补缺的表，不动已有数据），如 remind_logs
    import app.models  # noqa: F401 确保全部模型已注册
    from app.core.database import Base, engine

    Base.metadata.create_all(bind=engine)
    try:
        _ensure_avatar_columns(engine)
    except Exception as e:  # 迁移失败不能阻断启动，最多头像存不下来
        logger.warning(f"头像字段迁移失败：{e}")

    # 配置了订阅消息模板 ID 才启动打卡提醒定时任务（容器内 APScheduler）；
    # 注意：微信云托管没有平台级定时任务，容器需保持最小实例 ≥1，否则调度器不运行。
    # 配了 CRON_TOKEN 说明触发来源已外部化（如云函数定时触发器），不再起进程内调度。
    if settings.WX_TEMPLATE_ID and not settings.CRON_TOKEN:
        from app.services.scheduler import start_scheduler

        start_scheduler()
    yield
    try:
        from app.services.scheduler import stop_scheduler

        stop_scheduler()
    except Exception:  # noqa: S110
        pass


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        description="减肥记录小程序后端 API",
        version="1.0.0",
        docs_url="/docs",
        redoc_url=None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)

    # 用户上传文件静态访问（头像等），目录不存在时自动创建
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

    @app.get("/health", tags=["系统"])
    def health():
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "mock_login": settings.WX_MOCK_LOGIN,
            "remind_configured": bool(settings.WX_TEMPLATE_ID),
            "remind_mode": (
                "disabled" if not settings.WX_TEMPLATE_ID
                else "cron" if settings.CRON_TOKEN
                else "in-process"
            ),
        }

    return app


app = create_app()


# 支持直接 python app/main.py 启动（或 IDE 直接 Run 本文件）
# 生产/日常推荐:uvicorn app.main:app --reload --port 8000
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
