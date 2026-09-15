"""微信小程序登录：code 换 openid。

没有 AppID/AppSecret 时由 config 里的 WX_MOCK_LOGIN 控制走 mock，
本地开发可以在不配置任何微信参数的情况下跑通全部业务逻辑。
"""

from __future__ import annotations

import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

CODE2SESSION_PATH = "/sns/jscode2session"


def code2session_url() -> str:
    """jscode2session 地址。WX_API_BASE 可切到 http://api.weixin.qq.com 内网直连。"""
    return settings.WX_API_BASE.rstrip("/") + CODE2SESSION_PATH


class WeChatLoginError(Exception):
    pass


async def code2session_ex(code: str) -> tuple[str, str]:
    """返回 (openid, session_key)。mock 模式下 session_key 为空串。

    session_key 用于解密 getWeRunData 等敏感数据，只在本次 code 换取后有效，
    不要持久化，也不要下发给前端。
    """
    if settings.WX_MOCK_LOGIN or not (settings.WX_APPID and settings.WX_SECRET):
        return settings.MOCK_OPENID, ""

    params = {
        "appid": settings.WX_APPID,
        "secret": settings.WX_SECRET,
        "js_code": code,
        "grant_type": "authorization_code",
    }
    try:
        # 云托管环境可能注入 HTTPS 代理并替换证书；忽略代理变量，仍保留 HTTPS 证书校验。
        async with httpx.AsyncClient(timeout=10, trust_env=False) as client:
            resp = await client.get(code2session_url(), params=params)
    except httpx.HTTPError as e:
        # 连接不上微信服务器（DNS/超时/无公网出口等），转成业务错误避免 500
        raise WeChatLoginError(
            f"无法连接微信服务器（{e.__class__.__name__}），请检查部署环境的公网出口配置"
        )

    try:
        data = resp.json()
    except ValueError:
        # 网关错误页 / HTML 提示等会让 .json() 抛 ValueError（不是 httpx.HTTPError），
        # 不接住就会变成 500，用户只看到「服务器错误」
        logger.warning(
            "jscode2session 返回非 JSON（HTTP %s）：%s", resp.status_code, resp.text[:200]
        )
        raise WeChatLoginError("微信登录返回格式异常，请稍后重试")

    errcode = data.get("errcode")
    if errcode:
        raise WeChatLoginError(f"微信登录失败：{data.get('errmsg')} (errcode={errcode})")

    openid = data.get("openid")
    if not openid:
        raise WeChatLoginError("微信返回数据中没有 openid")
    return openid, data.get("session_key", "")


async def code2session(code: str) -> str:
    """返回 openid。mock 模式下直接返回固定 openid。"""
    openid, _ = await code2session_ex(code)
    return openid
