"""按名称在食物库中精确匹配食物（系统表优先，其次用户自定义）。

用于 AI 拍照识别 / 一句话记录 / 复制上一餐时，给没有营养素的条目
按克数回填碳水、蛋白质、脂肪。
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.food import CustomFood, FoodItem


def match_food_by_title(db: Session, user_id: int, title: str | None):
    name = (title or "").strip()
    if not name:
        return None
    food = db.scalar(select(FoodItem).where(FoodItem.name == name).limit(1))
    if food is None:
        food = db.scalar(
            select(CustomFood).where(
                CustomFood.user_id == user_id,
                CustomFood.name == name,
            ).limit(1)
        )
    return food
