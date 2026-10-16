from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.ai_chat import AiChatIn, AiChatOut
from app.services.ai_chat import (
    build_chat_messages,
    chat_configured,
    chat_with_user,
    stream_chat_with_user,
)

router = APIRouter(tags=["AI 助手"])


@router.get("/ai/chat/config")
def chat_config(user: User = Depends(get_current_user)):
    """前端据此决定 AI 能力是否可用（未配 KEY 时引导用手动记录）。"""
    return {"enabled": chat_configured()}


@router.post("/ai/chat", response_model=AiChatOut)
async def chat(body: AiChatIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await chat_with_user(db, user.id, body.message, body.history)


@router.post("/ai/chat/stream", summary="AI 助手对话（流式，NDJSON 事件）")
async def chat_stream(
    body: AiChatIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """每行一个 JSON 事件：{"type":"delta","text":...} → ... → {"type":"done",...}。

    异常路线（未开通）在开流前用 HTTP 状态码返回；开流后的错误都走 error 事件。
    数据上下文在这里（开流前）读库组装，生成器本身不碰数据库连接。
    """
    if not chat_configured():
        raise HTTPException(503, "AI 助手暂未开通，可先在记录页手动记录")
    messages = build_chat_messages(db, user.id, body.message, body.history)
    return StreamingResponse(
        stream_chat_with_user(messages),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            # nginx 等反代下禁用响应缓冲，保证增量逐段到达客户端
            "X-Accel-Buffering": "no",
        },
    )
