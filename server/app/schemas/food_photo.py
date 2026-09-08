from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PhotoIn(BaseModel):
    # 小于 callContainer 的 100KiB 文本请求体限制，含 JSON 包装仍有余量。
    image_base64: str = Field(min_length=16, max_length=90 * 1024)


class PhotoFood(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=64)
    amount_g: float = Field(ge=1, le=5000)
    calories_per_100g: float = Field(ge=0, le=1000)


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
