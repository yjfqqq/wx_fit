# -*- coding: utf-8 -*-
"""每日评分：只按「当天行为完成度」打分，与体重涨跌无关。

单日体重上涨受水分、饮食、生理周期影响很大，不能代表减肥失败，
所以这里**不出现任何体重涨跌相关的加减分**。

评分维度与权重：
    记录体重 20 + 饮食记录 30 + 热量达标 30 + 步数达标 20 = 100
未授权微信步数时，步数维度整体不可用，权重重新分配：
    记录体重 25 + 饮食记录 35 + 热量达标 40 = 100
运动不参与评分（用户不必每天运动），只作为当天的状态展示。

这个模块是纯函数，不依赖数据库，方便单测，也保证
/summary/calendar 与 /summary/day 用的是同一套算法。
"""

from __future__ import annotations

# ------------------------------------------------------------------ 常量
# 热量达标区间：目标热量的 80% ~ 110%。
# 只吃 500 kcal 不能算达标（过低），暴吃到 2 倍更不能算达标。
CALORIE_TARGET_LOW = 0.8
CALORIE_TARGET_HIGH = 1.1

# 饮食记录达标：早/午/晚三个主餐里至少记了 2 个。
# 只记一条零食不算「完成当天饮食记录」。
MAIN_MEAL_TYPES = (1, 2, 3)
MAIN_MEAL_MIN = 2

# 每日步数目标（项目统一基线，周报用的是同一个值）
STEP_GOAL = 8000

# 权重表：步数可用 / 步数不可用
SCORE_WEIGHTS_WITH_STEPS = {"weight": 20, "food": 30, "calorie": 30, "steps": 20}
SCORE_WEIGHTS_NO_STEPS = {"weight": 25, "food": 35, "calorie": 40}

LEVEL_EXCELLENT = "excellent"
LEVEL_GOOD = "good"
LEVEL_NORMAL = "normal"
LEVEL_EMPTY = "empty"


def is_calorie_target_met(intake, target) -> bool:
    """热量是否达标：target*0.8 <= intake <= target*1.1。

    目标缺失（没填资料算不出预算）时无法判定，一律返回 False，
    前端会提示「未设置热量目标」而不是给用户送分。
    """
    if intake is None or target is None:
        return False
    try:
        intake = float(intake)
        target = float(target)
    except (TypeError, ValueError):
        return False
    if target <= 0 or intake <= 0:
        return False
    return target * CALORIE_TARGET_LOW <= intake <= target * CALORIE_TARGET_HIGH


def is_food_recorded(meal_types) -> bool:
    """当天是否完成饮食记录：早/午/晚中至少记了 2 个主餐次。

    meal_types 为当天出现过的 meal_type 集合（1 早餐 / 2 午餐 / 3 晚餐 / 4 加餐）。
    """
    if not meal_types:
        return False
    main = {int(t) for t in meal_types if int(t) in MAIN_MEAL_TYPES}
    return len(main) >= MAIN_MEAL_MIN


def is_steps_target_met(steps, target: int = STEP_GOAL) -> bool:
    """步数是否达标。steps 为 None（没同步）视为未达标"""
    if steps is None:
        return False
    try:
        return int(steps) >= int(target)
    except (TypeError, ValueError):
        return False


def score_level(score: int) -> str:
    """分数 -> 等级：80+ excellent / 60+ good / 30+ normal / 其余 empty"""
    score = int(score)
    if score >= 80:
        return LEVEL_EXCELLENT
    if score >= 60:
        return LEVEL_GOOD
    if score >= 30:
        return LEVEL_NORMAL
    return LEVEL_EMPTY


def calculate_daily_score(
    weight_recorded: bool,
    food_recorded: bool,
    calorie_target_met: bool,
    steps_available: bool,
    steps_target_met: bool,
) -> dict:
    """计算当天得分与等级。

    steps_available=False（未授权微信运动）时改用三维度权重，
    保证这部分用户同样能拿到 100 分。
    """
    weights = SCORE_WEIGHTS_WITH_STEPS if steps_available else SCORE_WEIGHTS_NO_STEPS

    score = 0
    if weight_recorded:
        score += weights["weight"]
    if food_recorded:
        score += weights["food"]
    if calorie_target_met:
        score += weights["calorie"]
    if steps_available and steps_target_met:
        score += weights["steps"]

    score = max(0, min(100, int(round(score))))
    return {"score": score, "level": score_level(score)}
