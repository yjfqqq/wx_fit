"""微信运动步数：解密 wx.getWeRunData 的加密数据。

解密链路（云托管下没有免解密通道，cloudID 是云开发专属）：
    前端 wx.login 拿 code + wx.getWeRunData 拿 encryptedData/iv
    → 后端 jscode2session 用 code 换 session_key
    → AES-128-CBC（PKCS#7）解密 → stepInfoList（最近 31 天）
"""

from __future__ import annotations

import base64
import binascii
import json
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from app.core.config import settings
from app.core.time import TZ_CN
from app.services.wechat import WeChatLoginError

# stepInfoList 的时间戳按中国时区划分自然日，容器默认 UTC，取日期时固定 +8。
# 时区定义已收敛到 app.core.time，这里保留旧名给 records.py 用
_TZ_CN = TZ_CN


def decrypt_werun(session_key: str, encrypted_data: str, iv: str) -> list[dict]:
    """解密 weRunData，返回 stepInfoList：[{timestamp, step}, ...]。

    失败抛 WeChatLoginError（session_key 缺失/数据被篡改/格式非法）。
    """
    if not session_key:
        raise WeChatLoginError("没有 session_key，无法解密步数（mock 登录模式不可用）")

    try:
        key = base64.b64decode(session_key)
        ciphertext = base64.b64decode(encrypted_data)
        iv_bytes = base64.b64decode(iv)
    except (binascii.Error, ValueError):
        raise WeChatLoginError("步数数据格式不正确（base64 解码失败）")

    if len(key) != 16:
        raise WeChatLoginError("session_key 长度异常，请重新登录后重试")

    try:
        decryptor = Cipher(algorithms.AES(key), modes.CBC(iv_bytes)).decryptor()
        plain = decryptor.update(ciphertext) + decryptor.finalize()
    except ValueError:
        raise WeChatLoginError("步数解密失败（密文或初始向量异常）")

    # PKCS#7 去填充
    pad = plain[-1]
    if not 1 <= pad <= 16:
        raise WeChatLoginError("步数数据填充非法，可能已被篡改")
    plain = plain[:-pad]

    try:
        data = json.loads(plain)
    except (ValueError, UnicodeDecodeError):
        raise WeChatLoginError("步数明文解析失败")

    # 官方建议校验水印，确认数据确属本小程序
    watermark = data.get("watermark") or {}
    if settings.WX_APPID and watermark.get("appid") not in (None, settings.WX_APPID):
        raise WeChatLoginError("步数数据来源校验失败（appid 不匹配）")

    return data.get("stepInfoList") or []
