# 允许直接 python app/main.py 运行(把项目根加入 sys.path,解决 from app.xxx import)
# 也兼容 uvicorn app.main:app 模块方式启动(不影响)
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.responses import Response
from starlette.types import Scope

from app.api.v1.router import api_router
from app.core.config import settings, validate_production_settings

logger = logging.getLogger("uvicorn.error")


class FoodImageFiles(StaticFiles):
    """食物缩略图按版本目录发布，更新已有图片时使用新地址。"""

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code in (200, 206, 304):
            response.headers["Cache-Control"] = "public, max-age=604800"
        return response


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


def _ensure_meal_source_column(engine) -> None:
    """老库 meal_records 补 food_source 列（create_all 不会给已有表加列）。

    没有它就无法区分 food_id 指的系统食物还是自定义食物，常吃统计与一键记录都会串。
    """
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    if "meal_records" not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns("meal_records")}
    if "food_source" in cols:
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE meal_records ADD COLUMN food_source VARCHAR(8) NOT NULL DEFAULT 'system'"))
    logger.info("已补充 meal_records.food_source 列")


def _ensure_remind_columns(engine) -> None:
    """老库 remind_settings 补「手机系统每日提醒」两列（create_all 不会给已有表加列）。

    只增加、不动现有列；仅存用户设置状态，后端不操作手机日历。
    与 scripts/init_db.py 的一次性迁移 add_remind_system_columns 互为兜底（两边都幂等）。
    """
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    if "remind_settings" not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns("remind_settings")}
    stmts = []
    if "system_reminder_enabled" not in cols:
        stmts.append(
            "ALTER TABLE remind_settings ADD COLUMN system_reminder_enabled SMALLINT NOT NULL DEFAULT 0"
        )
    if "system_reminder_time" not in cols:
        stmts.append(
            "ALTER TABLE remind_settings ADD COLUMN system_reminder_time VARCHAR(5) NOT NULL DEFAULT '22:00'"
        )
    if not stmts:
        return
    with engine.begin() as conn:
        for s in stmts:
            conn.execute(text(s))
    logger.info(f"已补充系统提醒字段：{len(stmts)} 列")


def _clear_dead_avatar_urls(engine) -> None:
    """清掉指向已丢失文件的旧头像地址（幂等，每次启动跑一遍）。

    背景：云托管容器无状态，历史上只写磁盘的头像随容器重建丢失；
    这些用户 avatar_data 为空、avatar_url 却还挂着 /uploads/avatars/xxx，
    前端回退访问必然 404。清空后前端回落首字占位图，重新上传即持久化入库。
    """
    from sqlalchemy import text

    with engine.begin() as conn:
        res = conn.execute(
            text(
                "UPDATE users SET avatar_url = '' "
                "WHERE (avatar_data IS NULL OR avatar_data = '') AND avatar_url <> ''"
            )
        )
        if res.rowcount:
            logger.info(f"已清理 {res.rowcount} 条失效头像地址")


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
    try:
        _ensure_meal_source_column(engine)
    except Exception as e:
        logger.warning(f"meal_records.food_source 迁移失败：{e}")
    try:
        _ensure_remind_columns(engine)
    except Exception as e:
        logger.warning(f"remind_settings 系统提醒字段迁移失败：{e}")
    try:
        _clear_dead_avatar_urls(engine)
    except Exception as e:  # 清理失败不影响启动
        logger.warning(f"失效头像地址清理失败：{e}")

    # 打卡提醒默认暂停，仅显式启用且配置模板时启动定时任务。
    # 注意：微信云托管没有平台级定时任务，容器需保持最小实例 ≥1，否则调度器不运行。
    # CRON_TOKEN 仅保护手动排查入口，不再影响内置调度器，旧云函数已移除。
    if settings.CHECKIN_REMINDERS_ENABLED and settings.WX_TEMPLATE_ID:
        from app.services.scheduler import start_scheduler

        start_scheduler()
    yield
    try:
        from app.services.scheduler import stop_scheduler

        stop_scheduler()
    except Exception:  # noqa: S110
        pass


def create_app() -> FastAPI:
    # 放在最前面：带危险默认值（弱 JWT 密钥、mock 登录等）时直接拒绝启动，
    # 宁可起不来，也不要带着「任何人可登录任意账号」的配置上线
    validate_production_settings()

    origins = settings.cors_origins
    # 留空 = 不挂 CORS 中间件：小程序走 callContainer 不经过浏览器，
    # 没有跨域需求；不下发任何跨域头也是最安全的默认。
    # CORS 规范禁止 `*` 与 credentials 同时出现（浏览器会直接拒绝响应），
    # 所以仅当显式配置了具体域名时才挂载中间件。
    if origins:
        allow_creds = "*" not in origins
        if not allow_creds:
            logger.warning(
                "CORS_ORIGINS=*，已自动关闭 allow_credentials；"
                "生产请显式列出域名以获得正确行为"
            )

    app = FastAPI(
        title=settings.APP_NAME,
        description="减肥记录小程序后端 API",
        version="1.0.0",
        # 交互式文档默认关闭：它会把全部接口清单与参数结构暴露到公网
        docs_url="/docs" if (settings.DEBUG or settings.ENABLE_DOCS) else None,
        redoc_url=None,
        lifespan=lifespan,
    )

    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials="*" not in origins,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.include_router(api_router)

    # 只提供随版本发布的食物缩略图，独立于用户上传目录。
    app.mount(
        f"{api_router.prefix}/food-images",
        FoodImageFiles(directory=Path(__file__).resolve().parent / "static" / "food-images"),
        name="food-images",
    )

    # 用户上传文件静态访问（头像等），目录不存在时自动创建
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

    @app.get("/health", tags=["系统"])
    def health():
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "mock_login": settings.WX_MOCK_LOGIN,
            "remind_configured": bool(settings.CHECKIN_REMINDERS_ENABLED and settings.WX_TEMPLATE_ID),
            "remind_mode": (
                "disabled" if not (settings.CHECKIN_REMINDERS_ENABLED and settings.WX_TEMPLATE_ID)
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
