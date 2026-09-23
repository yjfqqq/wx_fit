"""「清除记录也能出预算」：/stats/plan 用目标初始体重兜底的回归测试。"""

import os
import unittest
from datetime import date

os.environ["DB_ENGINE"] = "sqlite"
os.environ["SQLITE_PATH"] = ":memory:"
os.environ["DEBUG"] = "false"

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  确保全部模型已注册
from app.api.v1 import records, stats
from app.core.database import Base, get_db
from app.core.deps import get_current_user
from app.models.user import Goal, User, UserProfile


class PlanFallbackTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine()
        Base.metadata.create_all(self.engine)
        self.app = FastAPI()
        self.app.include_router(stats.router)
        self.app.include_router(records.router)
        self.user_id = 1

        def db_session():
            with Session(self.engine, autoflush=False) as db:
                yield db

        self.app.dependency_overrides[get_db] = db_session
        self.app.dependency_overrides[get_current_user] = lambda: User(id=self.user_id)
        self.client = TestClient(self.app, raise_server_exceptions=False)

    def tearDown(self):
        self.client.close()
        self.engine.dispose()

    def seed(self, with_profile=True, with_goal=True):
        with Session(self.engine) as db:
            db.add(User(id=1, openid="o1"))
            if with_profile:
                db.add(
                    UserProfile(
                        user_id=1,
                        gender=1,
                        birthday=date(1995, 6, 15),
                        height_cm=175.0,
                        activity_level=3,
                    )
                )
            if with_goal:
                db.add(
                    Goal(
                        user_id=1,
                        start_weight=70.0,
                        target_weight=65.0,
                        daily_deficit=300,
                    )
                )
            db.commit()

    def test_budget_falls_back_to_goal_start_weight(self):
        """没有体重记录时：预算/进度用目标初始体重兜底，不再整体为 None。"""
        self.seed()
        result = self.client.get("/stats/plan")
        self.assertEqual(result.status_code, 200, result.text)
        data = result.json()
        self.assertTrue(data["has_goal"])
        self.assertIsNotNone(data["current_weight"])
        self.assertIsNotNone(data["daily_budget"])
        self.assertIsNotNone(data["tdee"])
        self.assertEqual(data["current_weight"], 70.0)
        self.assertEqual(data["progress"], 0.0)

    def test_clear_all_then_plan_still_works(self):
        """清记录（连目标一起清）后：预算回到 None，但不报错。"""
        self.seed()
        self.client.delete("/records/all")
        result = self.client.get("/stats/plan")
        self.assertEqual(result.status_code, 200, result.text)
        data = result.json()
        self.assertFalse(data["has_goal"])
        self.assertIsNone(data["current_weight"])
        self.assertIsNone(data["daily_budget"])

    def test_no_profile_no_budget(self):
        """资料不全（没身高/生日）时预算仍为 None，前端显示引导补全。"""
        self.seed(with_profile=False)
        result = self.client.get("/stats/plan")
        self.assertEqual(result.status_code, 200, result.text)
        self.assertIsNone(result.json()["daily_budget"])


def create_engine():
    from sqlalchemy import create_engine as _ce

    return _ce("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})


if __name__ == "__main__":
    unittest.main()
