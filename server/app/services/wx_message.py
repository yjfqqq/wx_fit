"""微信订阅消息发送：stable_token 获取 + subscribe/send 推送。"""

from __future__ import annotations

import logging
import threading
import time
from datetime import date, datetime

import httpx

from app.core.config import settings
from app.core.time import now_cn_naive

logger = logging.getLogger("uvicorn.error")

_token_lock = threading.Lock()
_token_cache: dict = {"token": "", "expires_at": 0.0}


def _wx_api(path: str) -> str:
    """微信开放接口地址（WX_API_BASE 可切 http://api.weixin.qq.com 走云托管内网）。"""
    return settings.WX_API_BASE.rstrip("/") + path


def get_access_token() -> str:
    """获取 access_token（stable_token 接口，不挤掉旧 token，缓存到过期前 5 分钟）。"""
    with _token_lock:
        if _token_cache["token"] and time.time() < _token_cache["expires_at"]:
            return _token_cache["token"]

        try:
            # trust_env=False：忽略容器可能注入的代理变量，直连微信接口
            with httpx.Client(timeout=10, trust_env=False) as client:
                resp = client.post(
                    _wx_api("/cgi-bin/stable_token"),
                    json={
                        "grant_type": "client_credential",
                        "appid": settings.WX_APPID,
                        "secret": settings.WX_SECRET,
                    },
                )
            data = resp.json()
        except httpx.HTTPError as e:
            raise RuntimeError(
                f"无法连接微信服务器（{e.__class__.__name__}），请检查部署环境的"
                "公网出口，或在云托管改用 WX_API_BASE=http://api.weixin.qq.com 内网直连"
            )
        if data.get("access_token"):
            _token_cache["token"] = data["access_token"]
            _token_cache["expires_at"] = time.time() + int(data.get("expires_in", 7200)) - 300
            return _token_cache["token"]
        raise RuntimeError(f"获取 access_token 失败: {data}")


def build_remind_data(
    last_weight_kg: float | None = None,
    last_record_date: date | None = None,
    now: datetime | None = None,
) -> dict:
    """订阅消息模板字段。

    字段 ID（thing1 / date2 / thing3 ...）由微信按模板里关键词的「类型 + 顺序」分配，
    每个模板都不一样，所以不在代码里写死，改为读 server/.env：
        WX_REMIND_TEXT_FIELD    提醒文案（thing，≤20 字，必填）
        WX_REMIND_WEIGHT_FIELD  上次记录重量（thing，可选）
        WX_REMIND_DATE_FIELD    上次记录时间（date，可选）
    哪个字段留空就不下发——多发一个模板里没有的字段会被微信拒收（errcode 40037）。
    """
    # 兜底日期也是业务日期，必须按北京时间取（否则凌晨发的提醒日期会差一天）
    now = now or now_cn_naive()
    data: dict[str, dict] = {}

    if settings.WX_REMIND_TEXT_FIELD:
        data[settings.WX_REMIND_TEXT_FIELD] = {"value": settings.WX_REMIND_TEXT[:20]}
    if settings.WX_REMIND_WEIGHT_FIELD:
        # thing1 是模板必填关键词：从没记录过体重也必须发，留空微信会整条拒收（47003）
        data[settings.WX_REMIND_WEIGHT_FIELD] = {
            "value": f"{last_weight_kg}Kg" if last_weight_kg is not None else "暂无记录"
        }
    if settings.WX_REMIND_DATE_FIELD:
        # 体重表只有日期没有时分，给 date 类型合法的 "YYYY-MM-DD"，别拼假的 00:00；
        # 从没记录过时兜底发当天日期，避免必填关键词缺失被拒
        data[settings.WX_REMIND_DATE_FIELD] = {
            "value": (
                last_record_date.strftime("%Y-%m-%d")
                if last_record_date
                else now.strftime("%Y-%m-%d")
            )
        }

    return data


def send_remind(
    openid: str,
    last_weight_kg: float | None = None,
    last_record_date: date | None = None,
) -> tuple[bool, str]:
    """发一条订阅消息。返回 (是否成功, 说明)。常见失败：43101 用户拒收。"""
    payload_data = build_remind_data(
        last_weight_kg=last_weight_kg,
        last_record_date=last_record_date,
    )
    try:
        token = get_access_token()
        resp = httpx.post(
            _wx_api("/cgi-bin/message/subscribe/send"),
            params={"access_token": token},
            json={
                "touser": openid,
                "template_id": settings.WX_TEMPLATE_ID,
                "page": "pages/index/index",
                "data": payload_data,
            },
            timeout=10,
        )
        data = resp.json()
        if data.get("errcode") == 0:
            return True, "ok"
        # 打全 errcode/errmsg，便于定位「字段类型不匹配 / 模板 ID 错 / 用户拒收」
        logger.warning(
            "订阅消息推送失败 openid=%s errcode=%s errmsg=%s data=%s",
            openid,
            data.get("errcode"),
            data.get("errmsg"),
            payload_data,
        )
        return False, f"{data.get('errmsg')} (errcode={data.get('errcode')})"
    except Exception as e:  # noqa: BLE001
        logger.warning("订阅消息推送异常 openid=%s err=%s", openid, e)
        return False, str(e)
