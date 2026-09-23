"""隔离内存数据库与模拟视觉服务，不使用真实密钥或业务数据库。"""

import base64
import json
import os
import unittest
from datetime import date
from unittest.mock import patch
from uuid import uuid4

os.environ["DB_ENGINE"] = "sqlite"
os.environ["SQLITE_PATH"] = ":memory:"
os.environ["DEBUG"] = "false"

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  确保全部模型已注册
from app.api.v1 import food_photo, records
from app.core.config import settings
from app.core.database import Base, get_db
from app.core.deps import get_current_user
from app.models.food_photo import PhotoMealSubmission
from app.models.record import DailySummary, MealRecord
from app.models.user import Goal, User

PHOTO = base64.b64encode(b"\xff\xd8\xff" + b"test image bytes").decode()
FOODS = [
    {"name": "米饭", "amount_g": 150, "calories_per_100g": 116, "carbs": 26, "protein": 3, "fat": 1},
    {"name": "煎鸡蛋", "amount_g": 50, "calories_per_100g": 200, "carbs": 1, "protein": 12, "fat": 15},
]


class PhotoTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", poolclass=StaticPool,
                                    connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.app = FastAPI()
        self.app.include_router(food_photo.router)
        self.app.include_router(records.router)
        self.user_id = 1

        def db_session():
            with Session(self.engine, autoflush=False) as db:
                yield db

        self.app.dependency_overrides[get_db] = db_session
        self.app.dependency_overrides[get_current_user] = lambda: User(id=self.user_id)
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.patches = [patch.object(settings, key, value) for key, value in {
            "AI_API_BASE": "https://api.deepseek.com/v1",
            "AI_API_KEY": "test-only-key",
            "FOOD_VISION_MODEL": "deepseek-v4-flash-vision-exp",
        }.items()]
        for p in self.patches:
            p.start()

    def tearDown(self):
        self.client.close()
        for p in self.patches:
            p.stop()
        self.engine.dispose()

    def body(self):
        return {"request_id": str(uuid4()), "record_date": "2026-01-02",
                "meal_type": 2, "items": [dict(item) for item in FOODS]}

    def count(self, model):
        with Session(self.engine) as db:
            return db.scalar(select(func.count()).select_from(model))

    def recognize(self, content=None, code=200, error=None):
        self.seen = []

        def handler(request):
            self.seen.append(request)
            if error:
                raise error
            return httpx.Response(code, json={"choices": [{"message": {"content": content}}]})

        original = httpx.AsyncClient
        with patch("app.services.ai_client.httpx.AsyncClient", side_effect=lambda **kw:
                   original(transport=httpx.MockTransport(handler), **kw)):
            return self.client.post("/foods/photo/recognize", json={"image_base64": PHOTO})

    def test_recognizes_multiple_foods_and_forwards_image(self):
        result = self.recognize(json.dumps({"items": FOODS}))
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["items"], FOODS)
        request = self.seen[0]
        self.assertEqual(str(request.url), "https://api.deepseek.com/v1/chat/completions")
        self.assertEqual(request.headers["Authorization"], "Bearer test-only-key")
        data = json.loads(request.content)
        self.assertEqual(data["model"], "deepseek-v4-flash-vision-exp")
        self.assertEqual(data["thinking"], {"type": "disabled"})
        self.assertEqual(data["response_format"], {"type": "json_object"})
        self.assertEqual(data["messages"][1]["content"][0]["image_url"]["url"],
                         "data:image/jpeg;base64," + PHOTO)
        self.assertEqual(self.count(MealRecord), 0)

    def test_accepts_fenced_json(self):
        result = self.recognize("```json\n" + json.dumps({"items": FOODS}) + "\n```")
        self.assertEqual(result.status_code, 200)

    def test_non_food_does_not_create_records(self):
        self.assertEqual(self.recognize('{"items":[]}').status_code, 422)
        self.assertEqual(self.count(MealRecord), 0)

    def test_invalid_model_output_is_rejected(self):
        for content in ["not json", "null", '{"items":[{"name":"米饭"}]}',
                        '{"items":[{"name":"油","amount_g":100,"calories_per_100g":-1}]}']:
            with self.subTest(content=content):
                self.assertEqual(self.recognize(content).status_code, 502)

    def test_timeout_and_provider_errors_are_sanitized(self):
        result = self.recognize(error=httpx.ReadTimeout("private provider details"))
        self.assertEqual(result.status_code, 504)
        result = self.recognize("private provider details", code=401)
        self.assertEqual(result.status_code, 502)
        self.assertNotIn("private", result.text)

    def test_not_configured(self):
        with patch.object(settings, "AI_API_KEY", ""):
            self.assertFalse(self.client.get("/foods/photo/config").json()["enabled"])
            self.assertEqual(self.client.post("/foods/photo/recognize",
                             json={"image_base64": PHOTO}).status_code, 503)

    def test_rejects_invalid_and_oversize_images(self):
        for value in ["!" * 30, base64.b64encode(b"not a photo at all").decode(), "A" * (90 * 1024 + 1)]:
            with self.subTest(length=len(value)):
                self.assertEqual(self.client.post("/foods/photo/recognize",
                                 json={"image_base64": value}).status_code, 422)

    def test_save_corrected_portions_and_summary(self):
        body = self.body()
        body["items"][0]["amount_g"] = 200
        result = self.client.post("/records/meal/photo", json=body)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["calories"], 332)
        self.assertEqual(len(result.json()["record_ids"]), 2)
        with Session(self.engine) as db:
            summary = db.scalar(select(DailySummary))
            self.assertEqual(float(summary.intake_kcal), 332)
            self.assertEqual(summary.meal_count, 2)
            self.assertEqual(summary.summary_date, date(2026, 1, 2))
            rows = db.scalars(select(MealRecord)).all()
            self.assertTrue(all(row.user_id == 1 and row.food_source == "photo" for row in rows))
            # 营养素按克数折算落库（米饭 200g × 每100克 protein 3 / carbs 26 / fat 1）
            self.assertEqual(float(rows[0].protein), 6.0)
            self.assertEqual(float(rows[0].carbs), 52.0)
            self.assertEqual(float(rows[0].fat), 2.0)

    def test_retry_does_not_double_count(self):
        body = self.body()
        first = self.client.post("/records/meal/photo", json=body)
        second = self.client.post("/records/meal/photo", json=body)
        self.assertEqual(first.json(), second.json())
        self.assertEqual(self.count(MealRecord), 2)
        self.assertEqual(self.count(PhotoMealSubmission), 1)

    def test_retry_changed_payload_conflicts(self):
        body = self.body()
        self.client.post("/records/meal/photo", json=body)
        body["items"][0]["amount_g"] = 300
        self.assertEqual(self.client.post("/records/meal/photo", json=body).status_code, 409)
        self.assertEqual(self.count(MealRecord), 2)

    def test_users_have_separate_submissions(self):
        body = self.body()
        self.client.post("/records/meal/photo", json=body)
        self.user_id = 2
        self.assertEqual(self.client.post("/records/meal/photo", json=body).status_code, 200)
        self.assertEqual(self.count(MealRecord), 4)

    def test_failed_summary_rolls_back_batch_and_receipt(self):
        body = self.body()
        with patch("app.api.v1.food_photo.recalc_daily_summary", side_effect=RuntimeError("test")):
            self.assertEqual(self.client.post("/records/meal/photo", json=body).status_code, 500)
        self.assertEqual(self.count(MealRecord), 0)
        self.assertEqual(self.count(PhotoMealSubmission), 0)
        self.assertEqual(self.client.post("/records/meal/photo", json=body).status_code, 200)

    def test_delete_recalculates_and_does_not_recreate_on_retry(self):
        body = self.body()
        result = self.client.post("/records/meal/photo", json=body).json()
        record_id = result["record_ids"][0]
        self.assertEqual(self.client.delete(f"/records/meal/{record_id}").status_code, 200)
        self.client.post("/records/meal/photo", json=body)
        self.assertEqual(self.count(MealRecord), 1)
        with Session(self.engine) as db:
            self.assertEqual(float(db.scalar(select(DailySummary)).intake_kcal), 100)

    def test_clear_all_clears_only_own_receipts(self):
        body = self.body()
        self.client.post("/records/meal/photo", json=body)
        self.user_id = 2
        self.client.post("/records/meal/photo", json=body)
        self.client.delete("/records/all")
        self.assertEqual(self.count(PhotoMealSubmission), 1)
        self.assertEqual(self.count(MealRecord), 2)

    def test_clear_all_clears_own_goal_only(self):
        """清除记录时减重目标一起清掉（体重记录没了，留半残目标没意义），别人的目标不动。"""
        with Session(self.engine) as db:
            db.add(Goal(user_id=1, start_weight=80, target_weight=70))
            db.add(Goal(user_id=2, start_weight=90, target_weight=80))
            db.commit()
        self.client.delete("/records/all")
        with Session(self.engine) as db:
            rows = db.scalars(select(Goal)).all()
        self.assertEqual([row.user_id for row in rows], [2])

    def test_save_validation(self):
        for changes in [{"items": []}, {"items": FOODS * 7}, {"meal_type": 5},
                        {"record_date": "2999-01-01"}, {"request_id": "invalid"},
                        {"items": [{"name": " ", "amount_g": 50, "calories_per_100g": 100}]},
                        {"items": [{"name": "饭", "amount_g": 0, "calories_per_100g": 100}]},
                        {"items": [{"name": "饭", "amount_g": "NaN", "calories_per_100g": 100}]}]:
            body = self.body() | changes
            self.assertEqual(self.client.post("/records/meal/photo", json=body).status_code, 422)
        self.assertEqual(self.count(MealRecord), 0)

    def test_endpoints_require_login(self):
        self.app.dependency_overrides.pop(get_current_user)
        self.assertEqual(self.client.get("/foods/photo/config").status_code, 401)
        self.assertEqual(self.client.post("/foods/photo/recognize", json={"image_base64": PHOTO}).status_code, 401)
        self.assertEqual(self.client.post("/records/meal/photo", json=self.body()).status_code, 401)


if __name__ == "__main__":
    unittest.main()
