"""OpenAI 兼容接口的最小封装。

拍照识别（food_photo）、文字估算（food_text）与 AI 助手共用这条链路：
构造请求 → 调 chat/completions → 取回 JSON 对象（或流式文本增量）。
各处只差异在 Prompt、模型、超时与面向用户的错误文案。
"""

import asyncio
import json
import logging
from collections.abc import AsyncIterator

import httpx
from fastapi import HTTPException

from app.core.config import settings

logger = logging.getLogger("uvicorn.error")


def _endpoint() -> str:
    return settings.AI_API_BASE.strip().rstrip("/") + "/chat/completions"


def strip_markdown_fence(content: str) -> str:
    """兼容部分模型把 JSON 包在 ```json ... ``` 里"""
    if content.strip().startswith("```"):
        return "\n".join(content.strip().splitlines()[1:-1])
    return content


class AIStreamError(Exception):
    """流式调用失败（detail 是面向用户的文案）。

    与 chat_json 不同：流式响应一旦开始就无法再改 HTTP 状态码，
    所以这里抛业务异常，由上层按「已产出多少」决定降级（报错或保留已生成内容）。
    """

    def __init__(self, detail: str, code: int = 502):
        super().__init__(detail)
        self.detail = detail
        self.code = code


def _sse_delta(line: str) -> str:
    """从一行 SSE 里取出 content 增量；非数据行/[DONE]/解析失败都返回空串。"""
    line = line.strip()
    if not line.startswith("data:"):
        return ""
    payload = line[5:].strip()
    if not payload or payload == "[DONE]":
        return ""
    try:
        data = json.loads(payload)
    except ValueError:
        return ""
    choices = data.get("choices") or []
    if not choices:
        return ""
    delta = choices[0].get("delta") or {}
    content = delta.get("content")
    return content if isinstance(content, str) else ""


async def stream_completion(
    messages: list[dict],
    model: str,
    timeout: int,
    *,
    timeout_msg: str,
    unavailable_msg: str,
) -> AsyncIterator[str]:
    """流式调用 chat/completions，逐段产出模型输出的文本片段（原始内容，未经解析）。

    - 整体最多 timeout 秒；相邻数据超过 15 秒无到达也会中断（防挂死）
    - 失败统一抛 AIStreamError（带用户文案），上层按已产出内容决定降级
    """
    try:
        async with asyncio.timeout(timeout):
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=6, read=15, write=10, pool=6)
            ) as client:
                async with client.stream(
                    "POST",
                    _endpoint(),
                    headers={"Authorization": f"Bearer {settings.AI_API_KEY.strip()}"},
                    json={
                        "model": model.strip(),
                        "thinking": {"type": "disabled"},
                        "response_format": {"type": "json_object"},
                        "messages": messages,
                        "max_tokens": 1000,
                        "stream": True,
                    },
                ) as response:
                    if response.status_code >= 400:
                        body = (await response.aread())[:200].decode("utf-8", "replace")
                        logger.warning(
                            "AI 流式接口返回 HTTP %s：%s", response.status_code, body
                        )
                        raise AIStreamError(unavailable_msg, 502)
                    async for line in response.aiter_lines():
                        if line.strip() in ("data: [DONE]", "data:[DONE]"):
                            break
                        text = _sse_delta(line)
                        if text:
                            yield text
    except (TimeoutError, httpx.TimeoutException):
        raise AIStreamError(timeout_msg, 504) from None
    except httpx.HTTPError:
        raise AIStreamError(unavailable_msg, 502) from None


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
        return json.loads(strip_markdown_fence(content))
    except ValueError:
        # 模型输出不是合法 JSON：对调用方而言等同于「返回结构异常」
        raise HTTPException(502, malformed_msg) from None
