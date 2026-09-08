import hashlib
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.food_photo import PhotoMealSubmission
from app.models.record import MealRecord
from app.models.user import User
from app.schemas.food_photo import PhotoIn, PhotoMealIn, PhotoMealOut, RecognitionOut
from app.services.food_photo import recognize_food, vision_configured
from app.services.summary import recalc_daily_summary

router = APIRouter(tags=["拍照记饮食"])


@router.get("/foods/photo/config")
def photo_config(user: User = Depends(get_current_user)):
    return {"enabled": vision_configured()}


@router.post("/foods/photo/recognize", response_model=RecognitionOut)
async def recognize(body: PhotoIn, user: User = Depends(get_current_user)):
    return await recognize_food(body.image_base64)


@router.post("/records/meal/photo", response_model=PhotoMealOut)
def save_photo_meal(
    body: PhotoMealIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.record_date > datetime.now(ZoneInfo("Asia/Shanghai")).date():
        raise HTTPException(422, "不能记录未来日期的饮食")
    key = (user.id, str(body.request_id))
    digest = hashlib.sha256(body.model_dump_json().encode()).hexdigest()

    def replay(receipt):
        if receipt.payload_hash != digest:
            raise HTTPException(409, "这次照片已提交，请重新拍照后再记录")
        return PhotoMealOut.model_validate(receipt.result)

    existing = db.get(PhotoMealSubmission, key)
    if existing:
        return replay(existing)
    try:
        receipt = PhotoMealSubmission(
            user_id=user.id, request_id=key[1], payload_hash=digest, result={}
        )
        db.add(receipt)
        db.flush()  # 唯一键先占位，并发重试只能有一个事务成功。
        rows = [MealRecord(
            user_id=user.id, record_date=body.record_date, meal_type=body.meal_type,
            title=item.name, amount_g=round(item.amount_g, 1), food_source="photo",
            calories=round(item.amount_g * item.calories_per_100g / 100, 1),
            note="拍照识别 · 热量为估算值",
        ) for item in body.items]
        db.add_all(rows)
        db.flush()  # Session 关闭 autoflush，汇总前必须让新增记录可见。
        recalc_daily_summary(db, user.id, body.record_date)
        result = PhotoMealOut(
            record_ids=[row.id for row in rows],
            calories=round(sum(row.calories for row in rows), 1),
        )
        receipt.result = result.model_dump()
        db.commit()
        return result
    except IntegrityError:
        db.rollback()
        existing = db.get(PhotoMealSubmission, key)
        if existing:
            return replay(existing)
        raise
    except Exception:
        db.rollback()
        raise
