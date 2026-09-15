"""核心算法单测：BMR / TDEE / 热量预算 / MET / BMI / 体脂 / 腰围 / 趋势。

services/calc.py 的 docstring 写着「纯函数，不依赖数据库，方便单独测试」，
但此前一个用例都没有。这些数字直接决定用户看到的热量建议吃多少，
算错不只是显示问题，是健康风险 —— 所以这里把公式的固定值钉死。
"""

import unittest
from datetime import date

from app.services.calc import (
    calc_age,
    calc_bmi,
    calc_bmr,
    calc_body_fat_level,
    calc_daily_budget,
    calc_progress,
    calc_tdee,
    calc_waist_level,
    estimate_exercise_calories,
    moving_average,
    predict_goal_date,
    weekly_change_rate,
)


class BmrTest(unittest.TestCase):
    """Mifflin-St Jeor：男 +5，女 -161"""

    def test_male(self):
        # 10*80 + 6.25*180 - 5*30 + 5 = 1780
        self.assertEqual(calc_bmr(1, 80, 180, 30), 1780)

    def test_female(self):
        # 1780 - 5 - 161 = 1614
        self.assertEqual(calc_bmr(2, 80, 180, 30), 1614)

    def test_gender_unknown_defaults_to_female_formula(self):
        # gender=0（未知）走 else 分支。这是隐式约定，钉住防止将来改动无人知晓
        self.assertEqual(calc_bmr(0, 80, 180, 30), 1614)

    def test_zero_weight_or_height_returns_none(self):
        # 缺身高时不给数，别返回 0 让用户以为「每天可以吃 0 千卡」
        self.assertIsNone(calc_bmr(1, 0, 180, 30))
        self.assertIsNone(calc_bmr(1, 80, 0, 30))


class TdeeTest(unittest.TestCase):
    def test_activity_factors(self):
        self.assertEqual(calc_tdee(1780, 1), 1780 * 1.2)
        self.assertEqual(calc_tdee(1780, 3), 1780 * 1.55)
        self.assertEqual(calc_tdee(1780, 5), 1780 * 1.9)

    def test_unknown_level_falls_back_to_sedentary(self):
        self.assertEqual(calc_tdee(1780, 99), 1780 * 1.2)

    def test_none_bmr(self):
        self.assertIsNone(calc_tdee(None, 1))


class BudgetTest(unittest.TestCase):
    def test_never_below_bmr(self):
        # TDEE 2136 - 缺口 500 = 1636，但低于 BMR 1780，必须抬回 BMR
        self.assertEqual(calc_daily_budget(2136, 500, 1, 1780), 1780)

    def test_respects_gender_floor(self):
        # 女性下限 1200，即使 BMR 只有 1000 也不能再低
        self.assertEqual(calc_daily_budget(1500, 500, 2, 1000), 1200)

    def test_never_above_tdee(self):
        # 缺口为 0 时预算就等于 TDEE，不能倒挂
        self.assertEqual(calc_daily_budget(2000, 0, 1, 1500), 2000)

    def test_none_tdee(self):
        self.assertIsNone(calc_daily_budget(None, 500, 1, 1780))


class ExerciseTest(unittest.TestCase):
    def test_met_formula(self):
        # MET 8 × 70kg × 0.5h = 280
        self.assertEqual(estimate_exercise_calories(8, 70, 30), 280.0)

    def test_zero_duration_or_weight(self):
        self.assertEqual(estimate_exercise_calories(8, 70, 0), 0.0)
        self.assertEqual(estimate_exercise_calories(8, 0, 30), 0.0)


class BmiTest(unittest.TestCase):
    """中国标准：18.5 / 24 / 28"""

    def test_levels(self):
        cases = [
            (50, 175, 16.3, "偏瘦"),
            (70, 175, 22.9, "正常"),
            (80, 175, 26.1, "超重"),
            (90, 175, 29.4, "肥胖"),
        ]
        for weight, height, expect_bmi, expect_level in cases:
            with self.subTest(weight=weight):
                bmi, level = calc_bmi(weight, height)
                self.assertEqual(bmi, expect_bmi)
                self.assertEqual(level, expect_level)

    def test_missing_height_returns_none(self):
        self.assertEqual(calc_bmi(70, 0), (None, None))


class BodyFatTest(unittest.TestCase):
    def test_male_normal_and_obese(self):
        self.assertEqual(calc_body_fat_level(15, 1), ("正常", "good"))
        self.assertEqual(calc_body_fat_level(26, 1), ("肥胖", "bad"))

    def test_female_normal(self):
        self.assertEqual(calc_body_fat_level(22, 2), ("正常", "good"))

    def test_none(self):
        self.assertEqual(calc_body_fat_level(None, 1), ("", ""))


class WaistTest(unittest.TestCase):
    """中心性肥胖：男 ≥90、女 ≥85 超标"""

    def test_male(self):
        self.assertEqual(calc_waist_level(80, 1), ("正常", "good"))
        self.assertEqual(calc_waist_level(88, 1), ("偏高", "warn"))
        self.assertEqual(calc_waist_level(95, 1), ("超标", "bad"))

    def test_female_stricter(self):
        self.assertEqual(calc_waist_level(82, 2), ("偏高", "warn"))
        self.assertEqual(calc_waist_level(90, 2), ("超标", "bad"))


class AgeTest(unittest.TestCase):
    def test_birthday_reached_and_not(self):
        self.assertEqual(calc_age(date(2000, 5, 10), date(2026, 5, 10)), 26)
        self.assertEqual(calc_age(date(2000, 5, 10), date(2026, 5, 9)), 25)

    def test_none(self):
        self.assertIsNone(calc_age(None))


class ProgressTest(unittest.TestCase):
    def test_halfway(self):
        self.assertEqual(calc_progress(80, 75, 70), 0.5)

    def test_clamped_to_unit_range(self):
        self.assertEqual(calc_progress(80, 60, 70), 1.0)
        self.assertEqual(calc_progress(80, 85, 70), 0.0)

    def test_missing_input(self):
        self.assertIsNone(calc_progress(None, 75, 70))


class TrendTest(unittest.TestCase):
    def test_moving_average_skips_none(self):
        self.assertEqual(moving_average([1, 2, 3], 2), [1, 1.5, 2.5])
        self.assertEqual(moving_average([None, 5], 2), [None, 5.0])

    def test_empty(self):
        self.assertEqual(moving_average([]), [])

    def test_weekly_rate_is_negative_when_losing(self):
        days = [date(2026, 9, 1), date(2026, 9, 2), date(2026, 9, 3)]
        rates = weekly_change_rate(list(zip(days, [80, 79, 78])))
        # 每天 -1kg → 每周 -7kg
        self.assertEqual(rates, -7.0)

    def test_weekly_rate_needs_enough_points(self):
        days = [date(2026, 9, 1), date(2026, 9, 2)]
        self.assertIsNone(weekly_change_rate(list(zip(days, [80, 79]))))

    def test_goal_date_none_when_not_losing(self):
        # 没在减重时不预测，别给一个永远达不到的日期
        self.assertIsNone(predict_goal_date(80, 70, None))
        self.assertIsNone(predict_goal_date(80, 70, 0))


if __name__ == "__main__":
    unittest.main()
