from fastapi import APIRouter

from app.api.v1 import auth, export, foods, records, stats, subscribe, summary, weekly
from app.api.v1 import food_photo, food_text
from app.api.v1 import ai_chat

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(records.router)
api_router.include_router(foods.router)
api_router.include_router(food_photo.router)
api_router.include_router(food_text.router)
api_router.include_router(ai_chat.router)
api_router.include_router(summary.router)
api_router.include_router(stats.router)
api_router.include_router(weekly.router)
api_router.include_router(export.router)
api_router.include_router(subscribe.router)
