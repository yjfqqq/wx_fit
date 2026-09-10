from fastapi import APIRouter, Depends

from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.food_photo import RecognitionOut
from app.schemas.food_text import TextEstimateIn
from app.services.food_text import estimate_food_text, text_estimate_configured

router = APIRouter(tags=["文字估算热量"])


@router.get("/foods/text/config")
def text_config(user: User = Depends(get_current_user)):
    """快速记录页据此决定是否展示「AI 估算」入口。"""
    return {"enabled": text_estimate_configured()}


@router.post("/foods/text/estimate", response_model=RecognitionOut)
async def estimate_text(body: TextEstimateIn, user: User = Depends(get_current_user)):
    return await estimate_food_text(body.text)
