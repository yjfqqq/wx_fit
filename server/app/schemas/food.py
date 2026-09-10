from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class FoodSize(BaseModel):
    """一份食物的可选大小档，如 小 40g / 中 50g / 大 60g"""

    label: str
    grams: float


class FoodOut(ORMModel):
    id: int
    name: str
    category: str
    calories_per_100g: float
    protein: float
    fat: float
    carbs: float
    common_unit: str
    unit_weight_g: float
    # 小/中/大三档克重，中恒等于 unit_weight_g。没声明的话接口会静默丢掉这个字段。
    unit_sizes: list[FoodSize] = []
    is_custom: bool = False


class FavoriteIn(BaseModel):
    """收藏一个食物。source 决定 ref_id 查哪张表"""

    source: str = Field(default="system", pattern="^(system|custom)$")
    ref_id: int
    name: str = ""
    amount_g: float = Field(default=100, gt=0, le=5000)
    calories_per_100g: float = Field(default=0, ge=0, le=1000)
    unit_name: str = "克"
    unit_weight_g: float = Field(default=100, gt=0, le=5000)


class FavoriteOut(ORMModel):
    id: int
    source: str
    ref_id: int
    name: str
    amount_g: float
    calories_per_100g: float
    unit_name: str
    unit_weight_g: float
    use_count: int


class QuickFoodOut(BaseModel):
    """常吃 / 收藏的统一结构，一键记录直接用

    source + ref_id 定位食物，amount_g 是要记的克数，calories 是对应热量（展示用）。
    favorite_id 非空表示已收藏（长按可取消）。
    """

    source: str
    ref_id: int
    name: str
    amount_g: int
    calories: int
    times: int = 0
    favorite_id: int | None = None


class CustomFoodIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    calories_per_100g: float = Field(ge=0, le=1000)
    protein: float = Field(default=0, ge=0, le=100)
    fat: float = Field(default=0, ge=0, le=100)
    carbs: float = Field(default=0, ge=0, le=100)
    common_unit: str = "克"
    unit_weight_g: float = Field(default=100, gt=0, le=5000)


class ExerciseItemOut(ORMModel):
    id: int
    name: str
    category: str
    met_value: float
