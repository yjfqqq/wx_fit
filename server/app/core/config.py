from functools import lru_cache
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    APP_NAME: str = "Fit API"
    DEBUG: bool = True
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

    JWT_SECRET: str = "please-change-this-to-a-random-string"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_DAYS: int = 30

    WX_APPID: str = ""
    WX_SECRET: str = ""
    WX_MOCK_LOGIN: bool = True
    MOCK_OPENID: str = "mock_openid_0001"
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

    CORS_ORIGINS: str = "*"

    # AI 一键分析（OpenAI 兼容接口，DeepSeek/智谱/Kimi 等均可）。
    # AI_API_KEY 留空 = 不调 AI，直接用本地规则分析。
    # 快速记录的「AI 估算热量」也复用这一组配置（AI_API_BASE / AI_API_KEY / AI_MODEL），
    # 配了 KEY 就自动可用，没配则接口返回 503、前端隐藏入口。
    # 注意：云托管容器默认无公网出口，调用外部 AI 接口需在云托管控制台开启「公网出口」，
    # 否则自动回退本地规则（接口不会报错）。
    AI_API_BASE: str = "https://api.deepseek.com/v1"
    AI_API_KEY: str = ""
    AI_MODEL: str = "deepseek-chat"
    # 秒。小程序端 callContainer 超时 15s，这里要留出余量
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
