from datetime import date

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class LoginIn(BaseModel):
    """code: wx.login 拿到的临时凭证；mock 模式下可传任意值
    nickname / avatar_url 仅首次登录时用于初始化资料"""

    code: str
    nickname: str = ""
    avatar_url: str = ""


class LoginOut(BaseModel):
    token: str
    is_new: bool
    user_id: int


class AvatarBase64In(BaseModel):
    """头像 base64 上传（走 wx.cloud.callContainer 通道，绕开小程序域名白名单）

    data 可以是纯 base64 字符串，也可以是 `data:image/png;base64,xxx` 形式。
    受云托管「文本请求体 ≤ 100KiB」限制，前端需先压缩。
    """

    data: str


class AvatarDataOut(BaseModel):
    """头像数据：直接给 <image> 用的 data URI，无需任何域名白名单"""

    avatar_url: str
    data_uri: str


class ProfileOut(ORMModel):
    """对外资料。不含 openid——它是账号的唯一凭证，一旦拿到即可配合网关漏洞登录他人工号"""

    id: int
    nickname: str
    avatar_url: str
    gender: int
    birthday: date | None
    height_cm: float | None
    activity_level: int


class ProfileIn(BaseModel):
    """不含 avatar_url：头像只能由服务端在 /auth/avatar-base64 上传后生成。

    开放写入的话，客户端可塞进任意 URL（内网 SSRF 探针地址、外部追踪图片等）。
    pydantic 默认忽略未知字段，旧版前端传了也不会报错。
    """

    nickname: str | None = None
    gender: int | None = Field(default=None, ge=0, le=2)
    birthday: date | None = None
    height_cm: float | None = Field(default=None, gt=0, le=250)
    activity_level: int | None = Field(default=None, ge=1, le=5)


class GoalIn(BaseModel):
    start_weight: float | None = Field(default=None, gt=0, le=400)
    target_weight: float | None = Field(default=None, gt=0, le=400)
    target_date: date | None = None
    daily_deficit: int | None = Field(default=None, ge=0, le=1500)


class GoalOut(ORMModel):
    start_weight: float | None
    target_weight: float | None
    target_date: date | None
    daily_deficit: int
    status: int


class PlanOut(BaseModel):
    """目标计划与热量预算测算"""

    has_goal: bool
    bmr: float | None
    tdee: float | None
    daily_budget: float | None
    bmi: float | None
    bmi_level: str | None
    current_weight: float | None
    progress: float | None
    weekly_rate: float | None
    predict_date: date | None
    # 最近体脂 / 腰围（90 天内最近一次 + 性别分级），首页体重卡展示
    body_fat: float | None = None
    body_fat_level: str = ""
    body_fat_tone: str = ""
    waist_cm: float | None = None
    waist_level: str = ""
    waist_tone: str = ""
