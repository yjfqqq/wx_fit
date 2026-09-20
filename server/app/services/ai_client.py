"""OpenAI 兼容接口的最小封装。

拍照识别（food_photo）与文字估算（food_text）共用同一条链路：
构造请求 → 调 chat/completions → 取回 JSON 对象。
两处只差异在 Prompt、模型、超时与面向用户的错误文案。
"""

import asyncio
import json

import httpx
from fastapi import HTTPException

from app.core.config import settings


def _endpoint() -> str:
    return settings.AI_API_BASE.strip().rstrip("/") + "/chat/completions"


def _strip_markdown_fence(content: str) -> str:
    """兼容部分模型把 JSON 包在 ```json ... ``` 里"""
    if content.strip().startswith("```"):
        return "\n".join(content.strip().splitlines()[1:-1])
    return content


async def chat_json(
    messages: list[dict],
    model: str,
    timeout: int,
    *,
    timeout_msg: str,
    unavailable_msg: str,
    malformed_msg: str,
) -> dict:
    """调用 chat/completions 并解析出 JSON 对象。

    网络 / 超时 / 返回结构异常时抛 HTTPException（文案由调用方给定，
    前端会原样展示）；模型正常返回 {"items": []} 这类空结果不算错误，
    由调用方按业务语义处理。
    """
    try:
        # 限制整个调用时间，而非仅限制单次网络读取，为云托管响应留出余量。
        async with asyncio.timeout(timeout):
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    _endpoint(),
                    headers={"Authorization": f"Bearer {settings.AI_API_KEY.strip()}"},
                    json={
                        "model": model.strip(),
                        "thinking": {"type": "disabled"},
                        "response_format": {"type": "json_object"},
                        "messages": messages,
                        "max_tokens": 1000,
                    },
                )
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
    except (TimeoutError, httpx.TimeoutException):
        raise HTTPException(504, timeout_msg) from None
    except httpx.HTTPError:
        raise HTTPException(502, unavailable_msg) from None
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise HTTPException(502, malformed_msg) from None

    try:
        return json.loads(_strip_markdown_fence(content))
    except ValueError:
        # 模型输出不是合法 JSON：对调用方而言等同于「返回结构异常」
        raise HTTPException(502, malformed_msg) from None
