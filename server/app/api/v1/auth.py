import base64
import binascii
import logging
import os
import re

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token
from app.core.time import now_cn_naive
from app.models.user import Goal, User, UserProfile
from app.schemas.auth import (
    AvatarBase64In,
    AvatarDataOut,
    GoalIn,
    GoalOut,
    LoginIn,
    LoginOut,
    ProfileIn,
    ProfileOut,
)
from app.services.wechat import WeChatLoginError, code2session

router = APIRouter(prefix="/auth", tags=["认证"])
logger = logging.getLogger(__name__)

# 允许的头像图片类型与文件大小上限（2MB）
_ALLOWED_AVATAR_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
_MAX_AVATAR_BYTES = 2 * 1024 * 1024
# wx.cloud.callContainer 文本请求体上限 100KiB，base64 再留点余量给 JSON 包装
_MAX_AVATAR_B64_CHARS = 96 * 1024
_MIME_BY_EXT = {".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp"}
_SAFE_FILENAME = re.compile(r"[\w.\-]+")


def _sniff_ext(data: bytes) -> str | None:
    """按文件头判断图片类型，避免依赖客户端传的 content-type（常为 octet-stream）"""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def _save_avatar_file(user_id: int, data: bytes, ext: str) -> str:
    """写入 {UPLOAD_DIR}/avatars，返回供前端使用的相对地址"""
    avatars_dir = os.path.join(settings.UPLOAD_DIR, "avatars")
    os.makedirs(avatars_dir, exist_ok=True)
    # 北京时间时间戳：文件名要能对照运维日志看，别落成 UTC
    ts = now_cn_naive().strftime("%Y%m%d%H%M%S")
    filename = f"u{user_id}_{ts}{ext}"
    with open(os.path.join(avatars_dir, filename), "wb") as f:
        f.write(data)
    return f"{settings.AVATAR_URL_PREFIX}/{filename}"


def _avatar_local_path(avatar_url: str) -> str | None:
    """把 avatar_url 映射回本地文件；只接受单层文件名，防目录穿越"""
    if not avatar_url:
        return None
    name = avatar_url.rsplit("/", 1)[-1]
    if not _SAFE_FILENAME.fullmatch(name):
        return None
    return os.path.join(settings.UPLOAD_DIR, "avatars", name)


def _profile_out(user: User, profile: UserProfile | None) -> ProfileOut:
    return ProfileOut(
        id=user.id,
        nickname=user.nickname,
        avatar_url=user.avatar_url,
        gender=profile.gender if profile else 0,
        birthday=profile.birthday if profile else None,
        height_cm=profile.height_cm if profile else None,
        activity_level=profile.activity_level if profile else 1,
    )


def _read_limited(stream, limit: int) -> bytes:
    """边读边判大小，超限立刻停。

    不能用 `stream.read()`：那是先把整个请求体读进内存再判断，
    攻击者发 1GB 请求体就能打满内存。
    """
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = stream.read(64 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise HTTPException(
                status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "头像不能超过 2MB"
            )
        chunks.append(chunk)
    return b"".join(chunks)


@router.post(
    "/test-login",
    response_model=LoginOut,
    summary="[DEBUG] 测试登录：真实微信登录不可用时供冒烟测试使用",
)
def test_login(db: Session = Depends(get_db)):
    """DEBUG 模式专用：用固定 openid 登录，保证业务测试链路不受真实登录影响。"""
    if not settings.DEBUG:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "仅 DEBUG 模式可用")
    openid = "test_openid_smoke"
    user = db.scalar(select(User).where(User.openid == openid))
    if user is None:
        user = User(openid=openid, nickname="冒烟测试用户")
        db.add(user)
        db.flush()
        db.add(UserProfile(user_id=user.id))
        db.add(Goal(user_id=user.id))
        db.commit()
        db.refresh(user)
    return LoginOut(token=create_access_token(user.id), is_new=False, user_id=user.id)


@router.post("/login", response_model=LoginOut, summary="微信小程序静默登录")
async def login(body: LoginIn, request: Request, db: Session = Depends(get_db)):
    # 微信云托管场景：请求经 callContainer 网关进入时，网关会用真实 openid 注入
    # （并覆盖客户端伪造的同名头），此时无需外呼 jscode2session。
    # 但这层安全完全依赖网关存在：公网直连部署下任何人都能伪造该头登录他人账号，
    # 因此必须显式开启 TRUST_OPENID_HEADER，默认关闭。
    wx_openid = (
        request.headers.get("x-wx-openid") if settings.TRUST_OPENID_HEADER else None
    )
    if wx_openid:
        openid = wx_openid
    elif request.headers.get("x-wx-source") or request.headers.get("x-wx-openid"):
        # 请求明显来自云托管网关（callContainer），但开关没开。
        # 这时继续用前端的占位 code 去换 openid 必然 40029，报错里又看不出真正原因，
        # 所以直接把根因说出来，别让人对着「invalid code」查半天。
        logger.warning("云托管登录被拒：收到网关请求头但未开启 TRUST_OPENID_HEADER")
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "服务端未开启 TRUST_OPENID_HEADER，云托管登录被拒绝。"
            "请在服务环境变量中设置 TRUST_OPENID_HEADER=true 后重启实例",
        )
    else:
        try:
            openid = await code2session(body.code)
        except WeChatLoginError as e:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))

    user = db.scalar(select(User).where(User.openid == openid))
    is_new = user is None
    if is_new:
        user = User(openid=openid, nickname=body.nickname or "运动达人")
        db.add(user)
        db.flush()
        db.add(UserProfile(user_id=user.id))
        db.add(Goal(user_id=user.id))
        db.commit()
        db.refresh(user)

    token = create_access_token(user.id)
    return LoginOut(token=token, is_new=is_new, user_id=user.id)


@router.post(
    "/avatar",
    response_model=ProfileOut,
    summary="[本地调试] multipart 上传头像（小程序端请用 /avatar-base64）",
)
def upload_avatar(
    file: UploadFile,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext = _ALLOWED_AVATAR_TYPES.get((file.content_type or "").split(";")[0].strip())
    # 边读边判大小，超限即 413；不能先 read() 再判断，那会把整个请求体读进内存
    data = _read_limited(file.file, _MAX_AVATAR_BYTES)
    # content-type 缺失或不常见时（微信临时文件常为 octet-stream）按文件头兜底
    if ext is None:
        ext = _sniff_ext(data)
    if ext is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "头像仅支持 jpg / png / webp 格式"
        )

    user.avatar_data = data
    user.avatar_mime = _MIME_BY_EXT.get(ext, "image/png")
    try:
        user.avatar_url = _save_avatar_file(user.id, data, ext)
    except OSError:
        pass
    db.commit()

    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    return _profile_out(user, profile)


@router.post(
    "/avatar-base64",
    response_model=ProfileOut,
    summary="上传头像（base64，走 wx.cloud.callContainer，不受域名白名单限制）",
)
def upload_avatar_base64(
    body: AvatarBase64In,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw = (body.data or "").strip()
    if raw.startswith("data:"):
        raw = raw.split(",", 1)[-1]
    raw = re.sub(r"\s+", "", raw)
    if not raw:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "头像数据为空")
    if len(raw) > _MAX_AVATAR_B64_CHARS:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "头像过大，请压缩后重试"
        )

    try:
        data = base64.b64decode(raw, validate=False)
    except (binascii.Error, ValueError):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "头像数据格式不正确")

    ext = _sniff_ext(data)
    if ext is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "头像仅支持 jpg / png / webp 格式"
        )

    # 主存数据库（容器磁盘不可持久化，重启/扩缩容就没了）；本地文件仅作兼容保留
    user.avatar_data = data
    user.avatar_mime = _MIME_BY_EXT.get(ext, "image/png")
    try:
        user.avatar_url = _save_avatar_file(user.id, data, ext)
    except OSError:  # 只读文件系统等情况不影响主流程
        pass
    db.commit()

    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    return _profile_out(user, profile)


@router.get(
    "/avatar-data",
    response_model=AvatarDataOut,
    summary="取当前头像的 data URI（同样走 callContainer，无需域名白名单）",
)
def get_avatar_data(user: User = Depends(get_current_user)):
    # 优先取库存的二进制（持久化，不随容器重建丢失）
    if user.avatar_data:
        mime = user.avatar_mime or "image/png"
        b64 = base64.b64encode(user.avatar_data).decode("ascii")
        return AvatarDataOut(
            avatar_url=user.avatar_url or "", data_uri=f"data:{mime};base64,{b64}"
        )

    # 兼容旧数据：文件还在就用文件
    path = _avatar_local_path(user.avatar_url)
    if not path or not os.path.isfile(path):
        # 都没有则返回空串，前端回退到首字占位图
        return AvatarDataOut(avatar_url=user.avatar_url or "", data_uri="")
    ext = os.path.splitext(path)[1].lower()
    mime = _MIME_BY_EXT.get(ext, "image/png")
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return AvatarDataOut(avatar_url=user.avatar_url, data_uri=f"data:{mime};base64,{b64}")


@router.get("/me", response_model=ProfileOut, summary="当前用户资料")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return _profile_out(user, profile)


@router.put("/profile", response_model=ProfileOut, summary="更新用户资料")
def update_profile(
    body: ProfileIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        db.flush()

    for field in ("gender", "birthday", "height_cm", "activity_level"):
        value = getattr(body, field)
        if value is not None:
            setattr(profile, field, value)
    if body.nickname is not None:
        # avatar_url 不接受客户端写入，改头像走 /auth/avatar-base64
        user.nickname = body.nickname

    db.commit()
    db.refresh(profile)
    return _profile_out(user, profile)


@router.get("/goal", response_model=GoalOut, summary="读取减重目标")
def get_goal(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    goal = db.scalar(select(Goal).where(Goal.user_id == user.id))
    if goal is None:
        return GoalOut(
            start_weight=None,
            target_weight=None,
            target_date=None,
            daily_deficit=500,
            status=1,
        )
    return GoalOut.model_validate(goal)


@router.put("/goal", response_model=GoalOut, summary="设置减重目标")
def set_goal(
    body: GoalIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = db.scalar(select(Goal).where(Goal.user_id == user.id))
    if goal is None:
        goal = Goal(user_id=user.id)
        db.add(goal)

    for field in ("start_weight", "target_weight", "target_date", "daily_deficit"):
        value = getattr(body, field)
        if value is not None:
            setattr(goal, field, value)
    db.commit()
    db.refresh(goal)
    return GoalOut.model_validate(goal)
