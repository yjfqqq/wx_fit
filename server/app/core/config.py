from functools import lru_cache
import os
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict

# 历史默认密钥，以及 .env.example 里的占位符样式。匹配到就说明忘了改配置，
# 此时放任启动等于把「任意账号登录」的门敞开。用子串匹配而非精确相等，
# 这样 `change-me-xxxxx` 之类的变体也拦得住。
_WEAK_SECRET_MARKERS = (
    "please-change",
    "please_change",
    "changeme",
    "change-me",
    "change_me",
    "your-secret",
    "your_secret",
    "your-jwt",
    "replace",
    "占位",
    "xxx",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    APP_NAME: str = "Fit API"
    # 生产必须为 False。它是连锁开关：开启会同时暴露 /auth/test-login 等后门、
    # 让 SQLAlchemy echo=True 把含用户数据的 SQL 全量落日志，并启用 uvicorn reload
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # mysql（正式）或 sqlite（本机没装 MySQL 时用它先跑起来）
    DB_ENGINE: str = "mysql"
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "fit_app"
    SQLITE_PATH: str = "./fit_app.db"

    # 必须由环境变量显式配置，不允许有默认值。生成方式：
    #   python -c "import secrets;print(secrets.token_urlsafe(48))"
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_DAYS: int = 30

    WX_APPID: str = ""
    WX_SECRET: str = ""
    # 默认关闭。开启会把所有人登到 MOCK_OPENID 这一个账号（即便已配好 AppID/Secret），
    # 只在本地没 AppID 时需要；而 wechat.py 在缺 AppID/Secret 时本就会自动走 mock，
    # 所以这里保持 False 既安全又不影响本地开发体验
    WX_MOCK_LOGIN: bool = False
    MOCK_OPENID: str = "mock_openid_0001"
    # 是否信任反向代理网关注入的 x-wx-openid 请求头。
    # 仅在「请求必定经过微信云托管/CallContainer 网关」时才能开启——网关会用真实 openid
    # 覆盖客户端伪造的同名头。任何公网直连部署（Docker Compose + Caddy/Nginx）都必须
    # 保持 False，否则 curl -H "x-wx-openid: 他人openid" 即可登录任意账号。
    TRUST_OPENID_HEADER: bool = False
    # 微信开放接口地址。云托管容器默认没有公网出口，可设为 http://api.weixin.qq.com
    # 走云托管内网直连（需在云托管控制台「设置→云调用」开启「开放接口服务」，
    # 且不受小程序后台 IP 白名单限制）；本地调试保持默认 https 即可。
    WX_API_BASE: str = "https://api.weixin.qq.com"

    # 每日打卡提醒（订阅消息）：WX_TEMPLATE_ID 填入小程序后台申领的模板 ID 后启用，
    # 每天 WX_REMIND_HOUR 点给「已开启提醒且当天没记体重」的用户推送
    WX_TEMPLATE_ID: str = ""
    WX_REMIND_HOUR: int = 22
    # 可选：POST /api/v1/subscribe/remind-cron 的令牌（请求头 X-Cron-Token）。
    # 微信云托管没有平台级定时任务，提醒由容器内 APScheduler 触发（需最小实例 ≥1）；
    # 该接口留作外部手动/兜底触发入口（如云开发云函数定时触发器）。留空 = 禁用该入口。
    # 配了它之后：容器内 APScheduler 会关闭（默认认为触发来源已外部化）。
    CRON_TOKEN: str = ""
    # 订阅消息模板字段映射（按用户当前模板）：
    #   thing1 = 上次记录重量   thing 类型，值形如 "40.8Kg"
    #   date2  = 上次记录时间   date 类型，值形如 "YYYY-MM-DD HH:mm"
    #   thing3 = 记录提醒       thing 类型，值 ≤20 字
    # 每个模板字段 ID 不一样，去小程序后台「订阅消息 → 我的模板 → 详情」改对应变量。
    # 留空 = 不下发该字段，避免微信 40037「字段类型不匹配」
    WX_REMIND_TEXT_FIELD:   str = "thing3"
    WX_REMIND_WEIGHT_FIELD: str = "thing1"
    WX_REMIND_DATE_FIELD:   str = "date2"
    WX_REMIND_TEXT:         str = "今日还未称重，请点击称重"

    # 留空 = 不挂 CORS 中间件（小程序经云托管 callContainer 调用不经过浏览器，
    # 根本没有跨域需求，这是最安全的默认）。
    # 只有当网页前端跨域调用本服务时才需要配置，且必须列出具体域名，
    # 如 https://your-domain.com。显式配 `*` 会被生产自检拒绝。
    CORS_ORIGINS: str = ""

    # 交互式文档开关。生产关掉，避免把全部接口清单与参数结构暴露到公网
    ENABLE_DOCS: bool = False

    # AI 一键分析（OpenAI 兼容接口，DeepSeek/智谱/Kimi 等均可）。
    # AI_API_KEY 留空 = 不调 AI，直接用本地规则分析。
    # 快速记录的「AI 估算热量」也复用这一组配置（AI_API_BASE / AI_API_KEY / AI_MODEL），
    # 配了 KEY 就自动可用，没配则接口返回 503、前端隐藏入口。
    # 注意：云托管容器默认无公网出口，调用外部 AI 接口需在云托管控制台开启「公网出口」，
    # 否则自动回退本地规则（接口不会报错）。
    AI_API_BASE: str = "https://api.deepseek.com/v1"
    AI_API_KEY: str = ""
    AI_MODEL: str = "deepseek-chat"
    # 秒。小程序端请求超时 20s（miniapp/src/api/request.js），这里要留出余量
    AI_TIMEOUT: int = 10

    # 拍照识别复用 AI_API_BASE / AI_API_KEY（DeepSeek），只单独选择视觉模型。
    FOOD_VISION_MODEL: str = "deepseek-v4-flash-vision-exp"
    FOOD_VISION_TIMEOUT: int = 12

    # 头像等用户上传文件的本地存储
    UPLOAD_DIR: str = "./uploads"
    AVATAR_URL_PREFIX: str = "/uploads/avatars"

    @property
    def database_url(self) -> str:
        if self.DB_ENGINE.lower() == "sqlite":
            return f"sqlite:///{self.SQLITE_PATH}"
        pwd = quote_plus(self.DB_PASSWORD)
        return (
            f"mysql+pymysql://{self.DB_USER}:{pwd}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )

    @property
    def cors_origins(self) -> list[str]:
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [i.strip() for i in self.CORS_ORIGINS.split(",") if i.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()


def validate_production_settings() -> None:
    """生产启动自检：带危险默认值直接拒绝启动，而不是悄悄带病上线。

    DEBUG=True 时全部跳过——本地开发本来就该开后门、看日志。
    """
    if settings.DEBUG:
        return

    problems: list[str] = []

    secret = settings.JWT_SECRET.strip()
    if not secret:
        problems.append(
            "JWT_SECRET 未配置，攻击者可用空密钥或任意密钥尝试签名。"
            " 生成：python -c \"import secrets;print(secrets.token_urlsafe(48))\""
        )
    elif len(secret) < 32:
        problems.append("JWT_SECRET 长度不足 32 位，请改用 secrets.token_urlsafe(48) 的输出")
    elif any(m in secret.lower() for m in _WEAK_SECRET_MARKERS):
        problems.append(
            "JWT_SECRET 疑似仍是示例占位值，请换成 secrets.token_urlsafe(48) 的随机输出"
        )

    if not (settings.WX_APPID and settings.WX_SECRET):
        problems.append(
            "WX_APPID / WX_SECRET 未配置，登录会退回 mock 模式（所有人共用同一账号）"
        )
    if settings.WX_MOCK_LOGIN:
        problems.append("WX_MOCK_LOGIN=True 会让所有用户登录到同一个 mock 账号")

    if settings.CORS_ORIGINS.strip() == "*":
        problems.append(
            "CORS_ORIGINS=* 与 allow_credentials 组合在浏览器中非法。"
            " 请显式列出域名，如 https://your-domain.com"
        )

    if settings.TRUST_OPENID_HEADER:
        # 微信云托管容器会注入 CBR_ENV_ID：请求只能经 callContainer 网关进入，
        # 网关会用真实 openid 覆盖伪造的同名头，此时信任该头是安全的，放行。
        # 其余部署形态（Docker Compose + Caddy/Nginx 公网直连等）没有这层保护，
        # curl -H "x-wx-openid: 他人openid" 就能登录任意账号，必须拒绝启动。
        if not os.environ.get("CBR_ENV_ID"):
            problems.append(
                "TRUST_OPENID_HEADER=True 表示信任请求头里的 openid，"
                " 仅当服务只能通过微信云托管网关访问时才允许"
                " （容器内应能读到平台注入的 CBR_ENV_ID）。"
                " 若走 Docker Compose + Caddy/Nginx 公网直连，必须关闭"
            )

    if problems:
        raise RuntimeError(
            "生产配置自检未通过，已拒绝启动（修好后重试）：\n  - "
            + "\n  - ".join(problems)
        )
