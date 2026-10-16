from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PhotoIn(BaseModel):
    # 前端压缩上限 90KiB（见 miniapp/src/utils/food-photo.js），含 JSON 包装仍有余量。
    image_base64: str = Field(min_length=16, max_length=90 * 1024)


class PhotoFood(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=64)
    amount_g: float = Field(ge=1, le=5000)
    calories_per_100g: float = Field(ge=0, le=1000)
    # 每 100 克三大营养素（克），AI 估算；缺失按 0
    carbs: float = Field(default=0, ge=0, le=100)
    protein: float = Field(default=0, ge=0, le=100)
    fat: float = Field(default=0, ge=0, le=100)


class RecognitionOut(BaseModel):
    items: list[PhotoFood] = Field(max_length=12)


class PhotoMealIn(BaseModel):
    request_id: UUID
    record_date: date
    meal_type: int = Field(ge=1, le=4)
    items: list[PhotoFood] = Field(min_length=1, max_length=12)


class PhotoMealOut(BaseModel):
    record_ids: list[int]
    calories: float
