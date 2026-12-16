"""扩展食物库。每份食材可食重量也是份量和营养计算的共同依据。"""

import re

from pypinyin import lazy_pinyin

from app.db.food_reference import REFERENCE_FOODS
from app.db.recipes_bakery import RECIPES as BAKERY
from app.db.recipes_chinese import RECIPES as CHINESE
from app.db.recipes_daily import RECIPES as DAILY
from app.db.recipes_staples import RECIPES as STAPLES


def _ingredients(recipe: str) -> list[tuple[str, int]]:
    parts = []
    for item in recipe.split():
        match = re.fullmatch(r"(.+?)([1-9]\d*)", item)
        if not match:
            raise ValueError(f"缺少配料或克重错误：{item}")
        parts.append((match[1], int(match[2])))
    return parts


RECIPES = [
    (name, category, unit, _ingredients(recipe))
    for name, category, unit, recipe in CHINESE + STAPLES + DAILY + BAKERY
]
EXTRA_UNITS = {
    name: (unit, grams) for _, name, _, unit, grams, *_ in REFERENCE_FOODS
}
EXTRA_UNITS.update({
    name: (unit, sum(g for _, g in parts)) for name, _, unit, parts in RECIPES
})


def _food(name, category, values):
    # 与旧库拼音列一致，去掉括号，保留数字及拉丁字母。
    syllables = lazy_pinyin(re.sub(r"[^\w]", "", name.lower()))
    pinyin = "".join(syllables)
    initials = "".join(s[0] for s in syllables)
    return (name, pinyin, initials, category, *values)


def build_extra_foods(base_foods: list[tuple]) -> list[tuple]:
    rows = [
        _food(name, category, values)
        for _, name, category, _, _, *values in REFERENCE_FOODS
    ]
    # 只依赖基础库及有来源的单项食材，配方间不串联，避免顺序影响估算。
    nutrients = {r[0]: r[4:] for r in base_foods + rows}
    nutrients["水"] = (0, 0, 0, 0)
    for name, category, _, parts in RECIPES:
        weight = EXTRA_UNITS[name][1]
        values = [
            round(sum(nutrients[item][i] * g for item, g in parts) / weight, 1)
            for i in range(4)
        ]
        rows.append(_food(name, category, values))
    return rows
