"""打卡提醒测试：系统提醒设置接口 + 微信智能提醒发送规则。

全部用内存 SQLite 与桩函数，不联网、不真实发订阅消息。
覆盖：
- /subscribe/status 新字段默认值；系统提醒同步接口（部分更新 / 非法时间拒绝）
- 微信开关与系统开关相互独立；grant 登记计数
- 发送规则：已记录不发 / 无授权不发 / 未开启不处理 / 成功消费 grant + 写日志
  / 失败不消费 grant 且释放占位 / 小时守卫与 force
"""

import os
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

os.environ["DB_ENGINE"] = "sqlite"
os.environ["SQLITE_PATH"] = ":memory:"
os.environ["DEBUG"] = "false"

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  确保全部模型已注册
from app.api.v1 import subscribe as subscribe_api
from app.core.config import settings
from app.core.database import Base, get_db
from app.core.deps import get_current_user
from app.models.notify import RemindLog, RemindSetting, SubscribeGrant
from app.models.record import WeightRecord
from app.models.user import User
from app.services import remind as remind_service


def _test_engine():
    return create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )


class SubscribeApiTest(unittest.TestCase):
    """接口层：状态读取 / 系统提醒同步 / 微信开关 / 授权登记"""

    def setUp(self):
        self.engine = _test_engine()
        Base.metadata.create_all(self.engine)
        self.app = FastAPI()
        self.app.include_router(subscribe_api.router)
        self.user_id = 1

        def db_session():
            with Session(self.engine, autoflush=False) as db:
                yield db

        self.app.dependency_overrides[get_db] = db_session
        self.app.dependency_overrides[get_current_user] = lambda: User(
            id=self.user_id, openid="openid_test"
        )
        self.client = TestClient(self.app, raise_server_exceptions=False)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.engine.dispose()

    def test_status_defaults(self):
        r = self.client.get("/subscribe/status")
        self.assertEqual(r.status_code, 200)
        d = r.json()
        self.assertFalse(d["system_reminder_enabled"])
        self.assertEqual(d["system_reminder_time"], "22:00")
        self.assertFalse(d["wechat_reminder_enabled"])
        self.assertEqual(d["available_subscribe_count"], 0)
        # 兼容字段仍在
        self.assertFalse(d["enabled"])
        self.assertEqual(d["unused_grants"], 0)

    def test_system_reminder_sync_full_and_partial(self):
        r = self.client.post(
            "/subscribe/system-reminder", json={"enabled": True, "time": "21:30"}
        )
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["system_reminder_enabled"])
        self.assertEqual(r.json()["system_reminder_time"], "21:30")

        # 只改时间：开关保持不变
        r2 = self.client.post("/subscribe/system-reminder", json={"time": "07:05"})
        self.assertTrue(r2.json()["system_reminder_enabled"])
        self.assertEqual(r2.json()["system_reminder_time"], "07:05")

        # 只关开关：时间保持不变
        r3 = self.client.post("/subscribe/system-reminder", json={"enabled": False})
        self.assertFalse(r3.json()["system_reminder_enabled"])
        self.assertEqual(r3.json()["system_reminder_time"], "07:05")

    def test_system_reminder_rejects_bad_input(self):
        for bad in ["25:00", "22:60", "2200", "22:0", ""]:
            r = self.client.post("/subscribe/system-reminder", json={"time": bad})
            self.assertEqual(r.status_code, 400, msg=f"time={bad!r} 应被拒绝")
        # 两个字段都不给也拒绝
        r = self.client.post("/subscribe/system-reminder", json={})
        self.assertEqual(r.status_code, 400)

    def test_two_channels_are_independent(self):
        # 微信开 + 系统开
        self.client.post("/subscribe/toggle", json={"enabled": True})
        r = self.client.post("/subscribe/system-reminder", json={"enabled": True})
        self.assertTrue(r.json()["wechat_reminder_enabled"])
        self.assertTrue(r.json()["system_reminder_enabled"])

        # 关微信不影响系统
        r2 = self.client.post("/subscribe/toggle", json={"enabled": False})
        self.assertFalse(r2.json()["wechat_reminder_enabled"])
        self.assertTrue(r2.json()["system_reminder_enabled"])

    def test_grant_increments_available_count(self):
        r = self.client.post("/subscribe/grant")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["available_subscribe_count"], 1)
        r2 = self.client.post("/subscribe/grant")
        self.assertEqual(r2.json()["available_subscribe_count"], 2)


class SendPendingRemindsTest(unittest.TestCase):
    """发送规则：recorded / grant / 开关 / 成功消费与失败释放"""

    NOW = datetime(2026, 10, 16, 22, 10)

    def setUp(self):
        self.engine = _test_engine()
        Base.metadata.create_all(self.engine)

        p = patch.object(settings, "WX_TEMPLATE_ID", "tmpl_test")
        p.start()
        self.addCleanup(p.stop)

        # remind.py 内部用 SessionLocal() 开库：替换成测试引擎
        p2 = patch.object(remind_service, "SessionLocal", lambda: Session(self.engine))
        p2.start()
        self.addCleanup(p2.stop)

    def tearDown(self):
        self.engine.dispose()

    def _seed_user(self, *, enabled=1, weight_today=False, grants=1, openid="openid_u1"):
        with Session(self.engine) as db:
            db.add(User(id=1, openid=openid, nickname="测试"))
            db.add(RemindSetting(user_id=1, enabled=enabled))
            if weight_today:
                db.add(
                    WeightRecord(user_id=1, record_date=self.NOW.date(), weight_kg=70.0)
                )
            for _ in range(grants):
                db.add(SubscribeGrant(user_id=1, openid=openid))
            db.commit()

    def test_template_missing_skips(self):
        with patch.object(settings, "WX_TEMPLATE_ID", ""):
            res = remind_service.send_pending_reminds(now=self.NOW)
        self.assertIn("skipped", res)

    def test_hour_guard_and_force(self):
        self._seed_user(grants=1)
        with patch.object(remind_service, "send_remind") as mock_send:
            res = remind_service.send_pending_reminds(now=datetime(2026, 10, 16, 20, 0))
        self.assertIn("skipped", res)
        mock_send.assert_not_called()

        with patch.object(remind_service, "send_remind", return_value=(True, "ok")):
            res2 = remind_service.send_pending_reminds(
                force=True, now=datetime(2026, 10, 16, 20, 0)
            )
        self.assertEqual(res2["sent"], 1)

    def test_recorded_today_not_sent(self):
        self._seed_user(weight_today=True, grants=1)
        with patch.object(remind_service, "send_remind") as mock_send:
            res = remind_service.send_pending_reminds(now=self.NOW)
        mock_send.assert_not_called()
        self.assertEqual(res["already_recorded"], 1)
        self.assertEqual(res["sent"], 0)

    def test_no_grant_not_sent_and_placeholder_released(self):
        self._seed_user(grants=0)
        with patch.object(remind_service, "send_remind") as mock_send:
            res = remind_service.send_pending_reminds(now=self.NOW)
        mock_send.assert_not_called()
        self.assertEqual(res["no_grant"], 1)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(RemindLog)))

    def test_disabled_user_not_processed(self):
        self._seed_user(enabled=0, grants=1)
        with patch.object(remind_service, "send_remind") as mock_send:
            res = remind_service.send_pending_reminds(now=self.NOW)
        mock_send.assert_not_called()
        self.assertEqual(res["checked"], 0)

    def test_success_consumes_grant_and_writes_log(self):
        self._seed_user(grants=1)
        with patch.object(
            remind_service, "send_remind", return_value=(True, "ok")
        ) as mock_send:
            res = remind_service.send_pending_reminds(now=self.NOW)
        self.assertEqual(res["sent"], 1)
        mock_send.assert_called_once()
        with Session(self.engine) as db:
            grant = db.scalar(select(SubscribeGrant))
            self.assertIsNotNone(grant.used_at)  # grant 已消费
            log = db.scalar(select(RemindLog))
            self.assertEqual(log.status, "ok")

        # 同日再跑：grant 已消费，不会再次发送（也不会重复消费）
        with patch.object(remind_service, "send_remind") as mock2:
            res2 = remind_service.send_pending_reminds(now=self.NOW)
        mock2.assert_not_called()
        self.assertEqual(res2["sent"], 0)

    def test_failure_keeps_grant_and_releases_placeholder(self):
        self._seed_user(grants=1)
        with patch.object(
            remind_service,
            "send_remind",
            return_value=(False, "user refuse (errcode=43101)"),
        ):
            res = remind_service.send_pending_reminds(now=self.NOW)
        self.assertEqual(res["failed"], 1)
        self.assertIn("43101", res["failures"][0]["reason"])
        with Session(self.engine) as db:
            grant = db.scalar(select(SubscribeGrant))
            self.assertIsNone(grant.used_at)  # 失败不消费
            self.assertIsNone(db.scalar(select(RemindLog)))  # 占位已释放


class InitDbRemindMigrationTest(unittest.TestCase):
    """scripts/init_db.py 的一次性迁移 add_remind_system_columns：
    补列 + schema_migrations 标记幂等 + 不动存量数据 + 失败抛明确错误。"""

    MIG = "remind_settings_system_columns"

    def setUp(self):
        self.engine = _test_engine()
        # 模拟线上老表：只有 id / user_id / enabled，没有系统提醒两列
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE remind_settings ("
                    " id INTEGER PRIMARY KEY,"
                    " user_id INTEGER NOT NULL,"
                    " enabled SMALLINT DEFAULT 0)"
                )
            )
            conn.execute(
                text("INSERT INTO remind_settings (user_id, enabled) VALUES (7, 1)")
            )
        import importlib
        import sys

        scripts_dir = str(Path(__file__).resolve().parents[1] / "scripts")
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        self.init_db = importlib.import_module("init_db")

    def tearDown(self):
        self.engine.dispose()

    def _columns(self):
        return {c["name"] for c in inspect(self.engine).get_columns("remind_settings")}

    def _marked(self):
        with self.engine.begin() as conn:
            return (
                conn.execute(
                    text("SELECT 1 FROM schema_migrations WHERE name = :n"),
                    {"n": self.MIG},
                ).first()
                is not None
            )

    def test_adds_missing_columns_once_and_keeps_data(self):
        with patch.object(self.init_db, "engine", self.engine):
            with Session(self.engine) as db:
                done = self.init_db.add_remind_system_columns(db)
                self.assertEqual(done, 2)
                # 幂等：已打标记，第二次直接跳过（不再 ALTER）
                self.assertEqual(self.init_db.add_remind_system_columns(db), 0)

        cols = self._columns()
        self.assertIn("system_reminder_enabled", cols)
        self.assertIn("system_reminder_time", cols)
        self.assertTrue(self._marked())

        with self.engine.begin() as conn:
            row = conn.execute(
                text(
                    "SELECT user_id, enabled, system_reminder_enabled, system_reminder_time"
                    " FROM remind_settings"
                )
            ).first()
        # 存量数据分毫未动；新列取默认值
        self.assertEqual(tuple(row), (7, 1, 0, "22:00"))

    def test_skips_when_columns_already_exist(self):
        # 列已齐（等价于新库 create_all 直接建全列）：应直接标记完成、返回 0、不报错
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "ALTER TABLE remind_settings ADD COLUMN system_reminder_enabled"
                    " SMALLINT NOT NULL DEFAULT 0"
                )
            )
            conn.execute(
                text(
                    "ALTER TABLE remind_settings ADD COLUMN system_reminder_time"
                    " VARCHAR(5) NOT NULL DEFAULT '22:00'"
                )
            )
        with patch.object(self.init_db, "engine", self.engine):
            with Session(self.engine) as db:
                self.assertEqual(self.init_db.add_remind_system_columns(db), 0)
        self.assertTrue(self._marked())

    def test_alter_failure_raises_clear_error_and_stays_unmarked(self):
        # 让 inspector「误报缺列」而真实表已有该列 → ALTER 必然报 duplicate column，
        # 用于验证失败路径：抛明确错误、不落标记（下次启动可重试）
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    "ALTER TABLE remind_settings ADD COLUMN system_reminder_enabled"
                    " SMALLINT NOT NULL DEFAULT 0"
                )
            )

        class _FakeInspector:
            def get_table_names(self):
                return ["remind_settings"]

            def get_columns(self, table):
                return [{"name": "id"}, {"name": "user_id"}, {"name": "enabled"}]

        with patch.object(self.init_db, "engine", self.engine), patch.object(
            self.init_db, "inspect", lambda _engine: _FakeInspector()
        ):
            with Session(self.engine) as db:
                with self.assertRaises(RuntimeError) as ctx:
                    self.init_db.add_remind_system_columns(db)
        msg = str(ctx.exception)
        self.assertIn("系统提醒字段迁移失败", msg)
        self.assertIn("system_reminder_enabled", msg)
        self.assertIn("ALTER TABLE", msg)
        self.assertFalse(self._marked())


if __name__ == "__main__":
    unittest.main()
