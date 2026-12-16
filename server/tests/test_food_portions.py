"""份量表完整性校验：没有份量的食物会静默退化成「1 份 = 100g」，热量系统性偏低。

这组测试的作用是让「新增食物忘了补份量」在 CI/本地就跑失败，而不是等用户发现记少了。
"""

import ast
import os
import unittest
from pathlib import Path

os.environ["DB_ENGINE"] = "sqlite"
os.environ["SQLITE_PATH"] = ":memory:"
os.environ["DEBUG"] = "false"

from sqlalchemy import create_engine, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.models  # noqa: E402,F401  确保全部模型已注册
from app.core.database import Base, get_db  # noqa: E402
from app.db.food_extra import EXTRA_UNITS, RECIPES, REFERENCE_FOODS  # noqa: E402
from app.db.food_groups import GROUP_BY_NAME, SYNONYMS, VARIANT_GROUPS  # noqa: E402
from app.db.food_portions import (  # noqa: E402
    COMMON_UNITS,
    SIZE_OVERRIDES,
    missing_portions,
    sizes_for,
)
from app.db.seed_data import FOODS, FOOD_SEARCH_ALIASES  # noqa: E402
from app.models.food import CustomFood, FavoriteFood, FoodItem  # noqa: E402

PORTIONS_PATH = Path(__file__).resolve().parents[1] / "app" / "db" / "food_portions.py"

# 份量表按分类拆成这些块再合并，重名会静默覆盖，所以要显式列出
PORTION_BLOCKS = (
    "STAPLE", "MEAT_EGG", "SEAFOOD", "BEAN_MILK", "VEGETABLE", "FRUIT",
    "NUT", "DRINK", "TAKEOUT", "DESSERT", "SNACK", "HOTPOT", "SEASONING", "INSTANT",
)

# 用户能直接感知的几个典型份量，改错了必须有人发现
LANDMARKS = {
    "牛肉面": ("碗", 400),
    "米饭": ("碗", 200),
    "鸡蛋": ("个", 50),
    "奶茶": ("杯", 500),
    "可乐": ("罐", 330),
    "苹果": ("个", 200),
    "全麦面包": ("片", 35),
}


class PortionCoverageTest(unittest.TestCase):
    def setUp(self):
        self.names = [f[0] for f in FOODS]

    def test_names_and_alias_targets(self):
        self.assertEqual(len(set(self.names)), len(self.names))
        self.assertFalse(FOOD_SEARCH_ALIASES.keys() - set(self.names))

    def test_groups_have_distinct_members_in_one_category(self):
        categories = {r[0]: r[3] for r in FOODS}
        self.assertEqual(len(set(categories.values())), 28)
        self.assertGreaterEqual(len(categories), 3000)
        members = set()
        for group in SYNONYMS + VARIANT_GROUPS:
            self.assertGreaterEqual(len(group), 2)
            self.assertEqual(len({categories[n] for n in group}), 1, group)
            for name in group:
                self.assertNotIn(name, members)
                members.add(name)

    def test_every_food_has_a_portion(self):
        missing = missing_portions(self.names)
        self.assertEqual(missing, [], f"{len(missing)} 条食物没有份量定义，会退化成 1份=100g")

    def test_no_orphan_portions(self):
        """份量表里不该有 FOODS 里不存在的名字（改名后忘了清理）。"""
        orphans = sorted(set(COMMON_UNITS) - set(self.names))
        self.assertEqual(orphans, [])

    def test_no_duplicate_keys_in_source(self):
        """dict 字面量的重复键会静默覆盖，python 不报错，只能在源码层面查。

        只查分类份量块：一个食物同时出现在两个块里，后者会悄悄盖掉前者。
        SIZE_OVERRIDES 之类共用同名键是正常的，不参与检查。
        """
        tree = ast.parse(PORTIONS_PATH.read_text(encoding="utf-8"))
        seen: dict[str, str] = {}
        dupes: list[str] = []
        blocks: dict[str, int] = {}

        for node in tree.body:
            # 份量块写的是带类型标注的赋值，是 AnnAssign 不是 Assign
            if isinstance(node, ast.AnnAssign):
                target, value = node.target, node.value
            elif isinstance(node, ast.Assign) and len(node.targets) == 1:
                target, value = node.targets[0], node.value
            else:
                continue
            if not isinstance(target, ast.Name) or target.id not in PORTION_BLOCKS:
                continue
            if not isinstance(value, ast.Dict):
                continue
            block = target.id
            blocks[block] = len(value.keys)
            for key in value.keys:
                self.assertIsInstance(
                    key, ast.Constant, f"{block} 里有非字面量的键，检查脚本会漏掉它"
                )
                self.assertIsInstance(key.value, str, f"{block} 里有非字符串的键")
                if key.value in seen:
                    dupes.append(f"{key.value}（{seen[key.value]} 与 {block}）")
                seen[key.value] = block

        self.assertEqual(sorted(set(dupes)), [])
        self.assertEqual(sorted(blocks), sorted(PORTION_BLOCKS), "份量块有增删，测试要同步")
        self.assertEqual(
            len(COMMON_UNITS), sum(blocks.values()) + len(EXTRA_UNITS), "合并后有键被覆盖，块之间存在重名"
        )

    def test_reference_and_recipe_integrity(self):
        self.assertEqual(len(EXTRA_UNITS), len(RECIPES) + len(REFERENCE_FOODS))
        self.assertEqual(len({r[0] for r in REFERENCE_FOODS}), len(REFERENCE_FOODS))
        self.assertEqual(len({tuple(sorted(r[3])) for r in RECIPES}), len(RECIPES))
        for name, pinyin, initial, category, *values in FOODS:
            with self.subTest(name=name):
                self.assertTrue(pinyin and len(pinyin) <= 64)
                self.assertTrue(initial and len(initial) <= 32)
                self.assertTrue(all(v >= 0 for v in values))
                self.assertLessEqual(values[0], 1000)
                self.assertTrue(all(v <= 100 for v in values[1:]))

    def test_portion_values_are_sane(self):
        for name, (unit, weight) in COMMON_UNITS.items():
            with self.subTest(name=name):
                self.assertTrue(unit and unit.strip(), f"{name} 缺单位")
                self.assertLessEqual(len(unit), 2, f"{name} 的单位过长：{unit}")
                self.assertGreater(float(weight), 0, f"{name} 克重必须为正")
                # 单个食物一份超过 2kg 基本可以确定是填错了
                self.assertLessEqual(float(weight), 2000, f"{name} 单份克重异常：{weight}")

    def test_units_stay_realistic(self):
        """防范退回「全库统一一份」：量词要有多样性，且不能全挤在同一个克重上。"""
        units = {unit for unit, _ in COMMON_UNITS.values()}
        self.assertGreaterEqual(len(units), 12, f"量词太少，疑似退化：{units}")
        weights = {float(w) for _, w in COMMON_UNITS.values()}
        self.assertGreaterEqual(len(weights), 25, "克重过于集中，疑似统一填了同一个值")

    def test_landmark_portions(self):
        for name, expected in LANDMARKS.items():
            with self.subTest(name=name):
                self.assertEqual(COMMON_UNITS.get(name), expected)


class SizeTierTest(unittest.TestCase):
    """小/中/大三档：中超必须等于 unit_weight_g，否则同屏会出现两个对不上的「中」。"""

    def setUp(self):
        self.names = [f[0] for f in FOODS]

    def test_every_food_has_three_tiers_in_order(self):
        for name in self.names:
            with self.subTest(name=name):
                tiers = sizes_for(COMMON_UNITS[name][1], name)
                self.assertEqual([label for label, _ in tiers], ["小", "中", "大"])
                small, mid, large = (grams for _, grams in tiers)
                self.assertLess(small, mid, f"{name} 小份不该 >= 中份")
                self.assertLess(mid, large, f"{name} 大份不该 <= 中份")
                self.assertTrue(all(g > 0 for g in (small, mid, large)))

    def test_mid_tier_always_equals_stored_portion(self):
        for name in self.names:
            with self.subTest(name=name):
                tiers = dict(sizes_for(COMMON_UNITS[name][1], name))
                self.assertEqual(tiers["中"], float(COMMON_UNITS[name][1]))

    def test_derived_tiers_use_factor_rounded_to_magnitude(self):
        self.assertEqual(dict(sizes_for(50))["中"], 50)
        self.assertEqual(dict(sizes_for(50))["小"], 40)     # 37.5 → 按 5g 取整
        self.assertEqual(dict(sizes_for(50))["大"], 65)
        self.assertEqual(dict(sizes_for(200))["小"], 150)   # 150 → 按 10g 取整
        self.assertEqual(dict(sizes_for(200))["大"], 260)
        self.assertEqual(dict(sizes_for(10))["小"], 8)      # <20g 按 1g 取整
        self.assertEqual(dict(sizes_for(10))["大"], 13)

    def test_overrides_beat_derivation_and_keep_mid(self):
        for name, (small, large) in SIZE_OVERRIDES.items():
            with self.subTest(name=name):
                self.assertIn(name, COMMON_UNITS, f"{name} 不在份量表里")
                base = float(COMMON_UNITS[name][1])
                self.assertLess(small, base, f"{name} 覆盖的小份不该 >= 中份")
                self.assertGreater(large, base, f"{name} 覆盖的大份不该 <= 中份")
                tiers = dict(sizes_for(base, name))
                self.assertEqual((tiers["小"], tiers["大"]), (float(small), float(large)))

    def test_unknown_name_falls_back_to_derivation(self):
        """自定义食物不查覆盖表：用户自己填的克重不该被同名系统食物带偏。"""
        self.assertEqual(dict(sizes_for(500))["大"], 650)          # 奶茶的系数值
        self.assertEqual(dict(sizes_for(500, "奶茶"))["大"], 700)  # 覆盖值

    def test_blank_input_is_safe(self):
        for value in (0, None, ""):
            with self.subTest(value=value):
                tiers = dict(sizes_for(value))
                self.assertEqual(tiers["中"], 100.0)


class FoodApiSizeTest(unittest.TestCase):
    """FoodOut 没声明 unit_sizes 的话接口会静默丢掉这个字段，前端只能退回单一档位。"""

    def setUp(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        from app.api.v1 import foods
        from app.core.deps import get_current_user
        from app.models.user import User

        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(self.engine)
        import importlib
        import sys

        sys.path.insert(0, str(PORTIONS_PATH.parents[2] / "scripts"))
        init_db = importlib.import_module("init_db")
        with Session(self.engine) as db:
            init_db.seed_foods(db)

        app = FastAPI()
        app.include_router(foods.router)

        def db_session():
            with Session(self.engine) as db:
                yield db

        app.dependency_overrides[get_db] = db_session
        app.dependency_overrides[get_current_user] = lambda: User(id=1)
        self.client = TestClient(app)
        self.FoodItem = FoodItem

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def one(self, keyword):
        res = self.client.get("/foods", params={"keyword": keyword})
        self.assertEqual(res.status_code, 200, res.text)
        items = res.json()["items"]
        self.assertTrue(items, f"搜不到 {keyword}")
        return items[0]

    def test_new_foods_search_and_servings(self):
        for keyword, name, unit, grams in [
            ("水煮蛋", "水煮蛋", "个", 50),
            ("鲜肉包", "鲜肉包", "个", 97),
            ("鸡蛋炒饭", "蛋炒饭", "份", 302),
            ("橄榄油", "橄榄油", "勺", 10),
            ("地瓜", "红薯", "个", 200),
            ("番茄牛腩饭", "番茄牛腩饭", "份", 420),
            ("NIUROUMIAN", "牛肉面", "碗", 400),
            ("szd", "水煮蛋", "个", 50),
        ]:
            with self.subTest(keyword=keyword):
                item = self.one(keyword)
                self.assertEqual((item["name"], item["common_unit"], item["unit_weight_g"]),
                                 (name, unit, grams))
        self.assertEqual(self.one("水煮鸡蛋")["calories_per_100g"], 155)

    def test_aliases_respect_category(self):
        params = {"keyword": "西红柿", "category": "蔬菜"}
        result = self.client.get("/foods", params=params).json()
        self.assertIn("番茄", [item["name"] for item in result["items"]])
        self.assertTrue(all(item["category"] == "蔬菜" for item in result["items"]))

    def test_instant_noodle_search_and_packet_calories(self):
        for keyword in ("火鸡面", "三养 火鸡面", "原味火鸡面", "HJM", "huo ji mian", "Buldak"):
            with self.subTest(keyword=keyword):
                item = self.one(keyword)
                self.assertEqual(item["name"], "三养火鸡面（原味）")
                self.assertEqual((item["common_unit"], item["unit_weight_g"]), ("包", 140))
                self.assertEqual(round(item["calories_per_100g"] * 1.4), 560)

        result = self.client.get("/foods", params={"keyword": "火鸡面", "category": "速食"})
        self.assertEqual(result.status_code, 200)
        items = result.json()["items"]
        self.assertGreaterEqual(len(items), 6)
        self.assertTrue(all(i["category"] == "速食" for i in items))
        self.assertEqual(self.one("奶油火鸡面")["unit_weight_g"], 130)
        self.assertEqual(self.one("杯装火鸡面")["unit_weight_g"], 70)

    def test_category_keyword_includes_products_without_category_in_name(self):
        result = self.client.get("/foods", params={"keyword": "速食", "size": 100}).json()
        self.assertIn("三养火鸡面（原味）", {row["name"] for row in result["items"]})

    def test_everyday_search_terms(self):
        for keyword, expected in [
            ("泡面", "方便面"),
            ("辛拉面", "农心辛拉面"),
            ("康师傅方便面", "康师傅红烧牛肉面"),
            ("kfc", "肯德基香辣鸡腿堡"),
            ("麦辣鸡腿堡", "麦当劳麦辣鸡腿汉堡"),
            ("罗森饭团", "罗森奥尔良鸡肉饭团"),
            ("瑞幸生椰拿铁", "瑞幸生椰拿铁"),
            ("卫龙辣条", "卫龙大面筋"),
            ("螺丝粉", "螺蛳粉"),
        ]:
            with self.subTest(keyword=keyword):
                self.assertEqual(self.one(keyword)["name"], expected)

    def daily(self, **params):
        response = self.client.get("/foods", params={"grouped": True, **params})
        self.assertEqual(response.status_code, 200, response.text[:300])
        return response.json()

    def test_buns_share_one_row_with_independent_portions_and_ids(self):
        for keyword, expected in [
            ("包子", "包子"), ("小笼包", "小笼包"), ("小龙包", "小笼包"),
            ("xiao long bao", "小笼包"), ("xlb", "小笼包"), ("肉包子", "鲜肉包"),
        ]:
            with self.subTest(keyword=keyword):
                rows = self.daily(keyword=keyword, category="早餐小吃")["items"]
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["name"], expected)
                variants = rows[0]["variants"]
                self.assertEqual(variants[0]["id"], rows[0]["id"])
                self.assertEqual(len(variants), len({v["id"] for v in variants}))
                by_name = {v["name"]: v for v in variants}
                self.assertEqual(by_name["包子"]["unit_weight_g"], 80)
                self.assertEqual(by_name["小笼包"]["unit_weight_g"], 25)
                self.assertEqual(by_name["小笼包"]["calories_per_100g"], 230)
                self.assertNotEqual(by_name["包子"]["id"], by_name["小笼包"]["id"])
                self.assertFalse(set(by_name).intersection(r["name"] for r in rows[1:]))
        self.assertFalse(self.daily(keyword="小笼包", category="水果")["items"])

    def test_grouped_search_retains_exact_matches_and_excludes_custom(self):
        with Session(self.engine) as db:
            db.add(CustomFood(user_id=1, name="火鸡面", calories_per_100g=100,
                              common_unit="份", unit_weight_g=100))
            db.commit()
        result = self.daily(keyword="火鸡面", size=1)
        self.assertEqual(result["total"], 1)
        self.assertEqual(len(result["items"][0]["variants"]), 6)
        self.assertEqual(self.daily(keyword="火鸡面", page=2, size=1)["items"], [])
        self.assertEqual(self.daily(keyword="奶油火鸡面")["items"][0]["unit_weight_g"], 130)
        self.assertEqual(self.daily(keyword="奇异果")["items"][0]["name"], "奇异果")
        self.assertEqual(self.daily(keyword="燕麦牛奶")["items"][0]["name"], "牛奶燕麦")
        self.assertEqual(self.daily(keyword="麻球")["items"][0]["name"], "麻团")
        self.assertEqual(self.daily(keyword="柠檬气泡水")["items"][0]["unit_weight_g"], 280)
        flat = self.client.get("/foods", params={"keyword": "火鸡面"}).json()
        self.assertTrue(flat["items"][0]["is_custom"])
        self.assertGreaterEqual(flat["total"], 7)

    def test_grouped_pages_cover_each_food_once(self):
        hidden = {name for group in SYNONYMS for name in group[1:]}
        expected = {r[0] for r in FOODS} - hidden
        primary = {name for name in expected if GROUP_BY_NAME.get(name, (name,))[0] == name}
        found, seen = [], []
        for page in range(1, (len(primary) + 99) // 100 + 1):
            result = self.daily(page=page, size=100)
            self.assertEqual(result["total"], len(primary))
            for item in result["items"]:
                seen.append(item["name"])
                found.extend(v["name"] for v in item.get("variants", [item]))
        self.assertCountEqual(found, expected)
        self.assertCountEqual(seen, primary)

    def test_search_returns_three_sizes(self):
        egg = self.one("鸡蛋")
        self.assertEqual([s["label"] for s in egg["unit_sizes"]], ["小", "中", "大"])
        self.assertEqual(egg["unit_sizes"][1]["grams"], float(egg["unit_weight_g"]))

    def test_override_flows_through_api(self):
        milk_tea = self.one("奶茶")
        self.assertEqual(
            [s["grams"] for s in milk_tea["unit_sizes"]], [400.0, 500.0, 700.0]
        )

    def test_custom_food_does_not_borrow_system_override(self):
        """用户自建的「奶茶」不该套用系统食物的覆盖表。"""
        with Session(self.engine) as db:
            db.add(CustomFood(user_id=1, name="奶茶", calories_per_100g=50,
                              common_unit="杯", unit_weight_g=500))
            db.commit()
        items = self.client.get("/foods", params={"keyword": "奶茶"}).json()["items"]
        custom = next(i for i in items if i["is_custom"])
        self.assertEqual(
            [s["grams"] for s in custom["unit_sizes"]], [380.0, 500.0, 650.0]
        )


class SeedSyncTest(unittest.TestCase):
    """份量表改了要能同步进库：只插不更新的话重跑 init_db 等于白跑。"""

    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def _seed(self):
        import importlib
        import sys

        sys.path.insert(0, str(PORTIONS_PATH.parents[2] / "scripts"))
        module = importlib.import_module("init_db")
        with Session(self.engine) as db:
            module.seed_foods(db)

    def test_seed_inserts_full_library_with_portions(self):
        self._seed()
        with Session(self.engine) as db:
            rows = db.scalars(select(FoodItem)).all()
            self.assertEqual(len(rows), len(FOODS))
            beef = db.scalar(select(FoodItem).where(FoodItem.name == "牛肉面"))
            self.assertEqual(beef.common_unit, "碗")
            self.assertEqual(float(beef.unit_weight_g), 400)
            self.assertEqual(float(beef.calories_per_100g), 130)

    def test_reseed_updates_stale_portion_without_changing_id(self):
        # 模拟历史库：牛肉面退化成 1 份 100g
        with Session(self.engine) as db:
            db.add(FoodItem(name="牛肉面", category="主食", calories_per_100g=130,
                            common_unit="份", unit_weight_g=100))
            db.commit()
            old_id = db.scalar(select(FoodItem.id))

        self._seed()

        with Session(self.engine) as db:
            beef = db.scalar(select(FoodItem).where(FoodItem.name == "牛肉面"))
            self.assertEqual(beef.id, old_id, "重跑种子不能换 id，meal_records.food_id 指着它")
            self.assertEqual(beef.common_unit, "碗")
            self.assertEqual(float(beef.unit_weight_g), 400)


class FavoriteRepairTest(unittest.TestCase):
    """旧版前端收藏时把 amount_g 写死成 100，常吃一键记录会少记，必须能修回来。"""

    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(self.engine)
        import importlib
        import sys

        sys.path.insert(0, str(PORTIONS_PATH.parents[2] / "scripts"))
        self.init_db = importlib.import_module("init_db")
        with Session(self.engine) as db:
            self.init_db.seed_foods(db)

    def tearDown(self):
        self.engine.dispose()

    def _favorite(self, name, amount_g, unit_weight_g):
        with Session(self.engine) as db:
            food = db.scalar(select(FoodItem).where(FoodItem.name == name))
            db.add(FavoriteFood(
                user_id=1, source="system", ref_id=food.id, name=name,
                amount_g=amount_g, unit_weight_g=unit_weight_g,
                calories_per_100g=food.calories_per_100g, unit_name=food.common_unit,
            ))
            db.commit()
            return food.id

    def test_repairs_bug_signature_and_keeps_100g_foods(self):
        self._favorite("牛肉面", 100, 400)   # 旧 bug：克数被写成 100
        self._favorite("馒头", 100, 100)     # 馒头本来就是一份 100g，不该动

        with Session(self.engine) as db:
            self.init_db.repair_favorite_portions(db)

        with Session(self.engine) as db:
            beef = db.scalar(select(FavoriteFood).where(FavoriteFood.name == "牛肉面"))
            self.assertEqual(float(beef.amount_g), 400, "一碗牛肉面应该记 400g")
            self.assertEqual(beef.unit_name, "碗")
            bun = db.scalar(select(FavoriteFood).where(FavoriteFood.name == "馒头"))
            self.assertEqual(float(bun.amount_g), 100)

    def test_repair_is_idempotent(self):
        self._favorite("牛肉面", 100, 400)
        with Session(self.engine) as db:
            self.init_db.repair_favorite_portions(db)
            self.init_db.repair_favorite_portions(db)
        with Session(self.engine) as db:
            beef = db.scalar(select(FavoriteFood).where(FavoriteFood.name == "牛肉面"))
            self.assertEqual(float(beef.amount_g), 400)


if __name__ == "__main__":
    unittest.main()
