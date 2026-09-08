# -*- coding: utf-8 -*-
"""每日热量预算。

预算 = TDEE - 缺口，并施加安全下限（不低于 BMR / 不低于性别安全下限 / 不超过 TDEE）。
预算**不落库**，每次按当前体重实时算，资料一改立刻生效。

首页 /summary 与减肥日历 /summary/calendar 共用这里的实现，避免两套算法。
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import Goal, UserProfile
from app.services.calc import calc_age, calc_bmr, calc_daily_budget, calc_tdee

# 资料不全时兜底的每日缺口（与 Goal 默认值一致）
DEFAULT_DEFICIT = 500


class BudgetCalculator:
    """带缓存的预算计算器。

    算一个月的日历要对每天都算一次预算，而 profile/goal 是不变的，
    这里只查一次库；预算本身按体重值做小缓存（体重一天内基本不变）。
    """

    def __init__(self, profile: UserProfile | None, goal: Goal | None):
        self.profile = profile
        self.deficit = int(goal.daily_deficit) if goal and goal.daily_deficit else DEFAULT_DEFICIT
        self._cache: dict[float, float | None] = {}

    @classmethod
    def load(cls, db: Session, user_id: int) -> "BudgetCalculator":
        profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
        goal = db.scalar(select(Goal).where(Goal.user_id == user_id))
        return cls(profile, goal)

    def budget_at(self, weight_kg) -> float | None:
        """按给定体重算每日热量预算；资料不全返回 None"""
        if weight_kg is None:
            return None
        weight = float(weight_kg)
        if weight <= 0:
            return None
        if weight in self._cache:
            return self._cache[weight]

        profile = self.profile
        if profile is None or profile.height_cm is None or profile.birthday is None:
            self._cache[weight] = None
            return None

        age = calc_age(profile.birthday)
        if age is None:
            self._cache[weight] = None
            return None

        bmr = calc_bmr(profile.gender, weight, float(profile.height_cm), age)
        tdee = calc_tdee(bmr, profile.activity_level)
        value = calc_daily_budget(tdee, self.deficit, profile.gender, bmr)
        value = float(value) if value is not None else None
        self._cache[weight] = value
        return value


def daily_budget(db: Session, user_id: int, weight_kg) -> float | None:
    """一次性算预算（首页等单日场景用）"""
    return BudgetCalculator.load(db, user_id).budget_at(weight_kg)
