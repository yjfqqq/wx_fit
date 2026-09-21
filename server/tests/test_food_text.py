"""隔离内存数据库与模拟 AI 服务，不使用真实密钥或业务数据库。"""

import json
import os
import unittest
from datetime import date
from unittest.mock import patch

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
from app.api.v1 import food_text, records
from app.core.config import settings
from app.core.database import Base, get_db
from app.core.deps import get_current_user
from app.models.record import DailySummary, MealRecord
from app.models.user import User

FOODS = [
    {"name": "麻辣烫", "amount_g": 500, "calories_per_100g": 130, "carbs": 12, "protein": 5, "fat": 6},
    {"name": "鹌鹑蛋", "amount_g": 30, "calories_per_100g": 160, "carbs": 1, "protein": 12, "fat": 11},
]


class TextEstimateTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(self.engine)
        self.app = FastAPI()
        self.app.include_router(food_text.router)
        self.app.include_router(records.router)
        self.user_id = 1

        def db_session():
            with Session(self.engine, autoflush=False) as db:
                yield db

        self.app.dependency_overrides[get_db] = db_session
        self.app.dependency_overrides[get_current_user] = lambda: User(id=self.user_id)
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.patches = [
            patch.object(settings, key, value)
            for key, value in {
                "AI_API_BASE": "https://api.deepseek.com/v1",
                "AI_API_KEY": "test-only-key",
                "AI_MODEL": "deepseek-chat",
            }.items()
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        self.client.close()
        for p in self.patches:
            p.stop()
        self.engine.dispose()

    def estimate(self, content=None, code=200, error=None, text="午饭 一碗麻辣烫加两个鹌鹑蛋"):
        self.seen = []

        def handler(request):
            self.seen.append(request)
            if error:
                raise error
            return httpx.Response(code, json={"choices": [{"message": {"content": content}}]})

        original = httpx.AsyncClient
        with patch(
            "app.services.ai_client.httpx.AsyncClient",
            side_effect=lambda **kw: original(transport=httpx.MockTransport(handler), **kw),
        ):
            return self.client.post("/foods/text/estimate", json={"text": text})

    # ---------------- 估算 ----------------

    def test_estimates_and_forwards_text(self):
        result = self.estimate(json.dumps({"items": FOODS}))
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["items"], FOODS)
        request = self.seen[0]
        self.assertEqual(str(request.url), "https://api.deepseek.com/v1/chat/completions")
        self.assertEqual(request.headers["Authorization"], "Bearer test-only-key")
        data = json.loads(request.content)
        self.assertEqual(data["model"], "deepseek-chat")
        self.assertEqual(data["response_format"], {"type": "json_object"})
        self.assertIn("一碗麻辣烫", data["messages"][1]["content"])
        self.assertEqual(self.count(MealRecord), 0)

    def test_accepts_fenced_json(self):
        result = self.estimate("```json\n" + json.dumps({"items": FOODS}) + "\n```")
        self.assertEqual(result.status_code, 200)

    def test_non_food_is_rejected(self):
        self.assertEqual(self.estimate('{"items":[]}').status_code, 422)

    def test_invalid_model_output_is_rejected(self):
        for content in [
            "not json",
            "null",
            '{"items":[{"name":"麻辣烫"}]}',
            '{"items":[{"name":"油","amount_g":100,"calories_per_100g":-1}]}',
        ]:
            with self.subTest(content=content):
                self.assertEqual(self.estimate(content).status_code, 502)

    def test_timeout_and_provider_errors_are_sanitized(self):
        self.assertEqual(self.estimate(error=httpx.ReadTimeout("private details")).status_code, 504)
        result = self.estimate("private provider details", code=401)
        self.assertEqual(result.status_code, 502)
        self.assertNotIn("private", result.text)

    def test_not_configured(self):
        with patch.object(settings, "AI_API_KEY", ""):
            self.assertFalse(self.client.get("/foods/text/config").json()["enabled"])
            self.assertEqual(self.estimate(json.dumps({"items": FOODS})).status_code, 503)

    def test_text_validation(self):
        for value in ["", " ", "   ", "\n", "饭" * 121]:
            with self.subTest(value=value[:8], length=len(value)):
                self.assertEqual(
                    self.client.post("/foods/text/estimate", json={"text": value}).status_code, 422
                )
        self.assertEqual(self.client.post("/foods/text/estimate", json={}).status_code, 422)

    def test_endpoints_require_login(self):
        self.app.dependency_overrides.pop(get_current_user)
        self.assertEqual(self.client.get("/foods/text/config").status_code, 401)
        self.assertEqual(
            self.client.post("/foods/text/estimate", json={"text": "午饭"}).status_code, 401
        )

    # ---------------- 带热量保存 ----------------

    def count(self, model):
        with Session(self.engine) as db:
            return db.scalar(select(func.count()).select_from(model))

    def test_quick_meal_saves_estimated_calories(self):
        body = {
            "record_date": "2026-01-02",
            "meal_type": 2,
            "title": "午饭 麻辣烫",
            "calories": 650.4,
            "note": "AI 估算 · 热量为估算值",
        }
        result = self.client.post("/records/meal", json=body)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["calories"], 650.4)
        self.assertIsNone(result.json()["protein"])
        with Session(self.engine) as db:
            row = db.scalar(select(MealRecord))
            self.assertEqual(row.note, "AI 估算 · 热量为估算值")
            summary = db.scalar(select(DailySummary))
            self.assertEqual(summary.summary_date, date(2026, 1, 2))
            self.assertEqual(float(summary.intake_kcal), 650.4)
            self.assertEqual(summary.meal_count, 1)

    def test_quick_meal_without_calories_still_works(self):
        result = self.client.post(
            "/records/meal",
            json={"record_date": "2026-01-02", "meal_type": 3, "title": "晚饭 随便吃了点"},
        )
        self.assertEqual(result.status_code, 200, result.text)
        self.assertIsNone(result.json()["calories"])

    def test_quick_meal_calories_bounds(self):
        for value in [-1, 20001]:
            with self.subTest(value=value):
                result = self.client.post(
                    "/records/meal",
                    json={
                        "record_date": "2026-01-02",
                        "meal_type": 2,
                        "title": "午饭",
                        "calories": value,
                    },
                )
                self.assertEqual(result.status_code, 422)


if __name__ == "__main__":
    unittest.main()
