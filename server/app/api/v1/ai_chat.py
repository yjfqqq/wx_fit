from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.ai_chat import AiChatIn, AiChatOut
from app.services.ai_chat import chat_configured, chat_with_user

router = APIRouter(tags=["AI 助手"])


@router.get("/ai/chat/config")
def chat_config(user: User = Depends(get_current_user)):
    """前端据此决定 AI 能力是否可用（未配 KEY 时引导用手动记录）。"""
    return {"enabled": chat_configured()}


@router.post("/ai/chat", response_model=AiChatOut)
async def chat(body: AiChatIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await chat_with_user(db, user.id, body.message, body.history)
