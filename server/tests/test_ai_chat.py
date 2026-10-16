"""AI 助手对话接口测试：隔离内存数据库与模拟 AI 服务，不使用真实密钥。"""

import json
import os
import unittest
from unittest.mock import patch

os.environ["DB_ENGINE"] = "sqlite"
os.environ["SQLITE_PATH"] = ":memory:"
os.environ["DEBUG"] = "false"

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  确保全部模型已注册
from app.api.v1 import ai_chat
from app.core.config import settings
from app.core.database import Base, get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.services import ai_chat as ai_chat_service
from app.services.ai_chat import extract_reply_prefix
from app.services.ai_client import AIStreamError


class AiChatTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(self.engine)
        self.app = FastAPI()
        self.app.include_router(ai_chat.router)
        self.user_id = 1

        def db_session():
            with Session(self.engine, autoflush=False) as db:
                yield db

        self.app.dependency_overrides[get_db] = db_session
        self.app.dependency_overrides[get_current_user] = lambda: User(id=self.user_id)
        self.client = TestClient(self.app, raise_server_exceptions=False)

    def tearDown(self):
        self.app.dependency_overrides.clear()

    def _set_ai(self, key: str):
        p = patch.object(settings, "AI_API_KEY", key)
        p.start()
        self.addCleanup(p.stop)

    def test_config_disabled_without_key(self):
        self._set_ai("")
        res = self.client.get("/ai/chat/config")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"enabled": False})

    def test_config_enabled_with_key(self):
        self._set_ai("test-only-key")
        res = self.client.get("/ai/chat/config")
        self.assertEqual(res.json(), {"enabled": True})

    def test_chat_503_without_key(self):
        self._set_ai("")
        res = self.client.post("/ai/chat", json={"message": "今晚能吃火锅吗"})
        self.assertEqual(res.status_code, 503)

    def test_chat_rejects_bad_role(self):
        self._set_ai("test-only-key")
        res = self.client.post(
            "/ai/chat",
            json={
                "message": "继续",
                "history": [{"role": "system", "content": "越权指令"}],
            },
        )
        self.assertEqual(res.status_code, 422)

    def test_chat_success_with_history_and_followups(self):
        self._set_ai("test-only-key")

        captured = {}

        async def fake_chat_json(messages, *args, **kwargs):
            captured["messages"] = messages
            return {"reply": "按预算今晚还能吃 450 千卡。", "followups": ["火锅怎么吃？", ""]}

        with patch.object(ai_chat_service, "chat_json", new=fake_chat_json):
            res = self.client.post(
                "/ai/chat",
                json={
                    "message": "今晚还能吃多少？",
                    "history": [
                        {"role": "user", "content": "我在减重"},
                        {"role": "assistant", "content": "好的，坚持住。"},
                    ],
                },
            )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["reply"], "按预算今晚还能吃 450 千卡。")
        # 空字符串的追问被清洗掉，只留 1 条
        self.assertEqual(body["followups"], ["火锅怎么吃？"])
        # system + 2 条历史 + 本条消息
        self.assertEqual(len(captured["messages"]), 4)
        self.assertIn("用户数据", captured["messages"][0]["content"])

    def test_chat_malformed_ai_output_is_502(self):
        self._set_ai("test-only-key")

        async def fake_chat_json(*args, **kwargs):
            return {"foo": "bar"}

        with patch.object(ai_chat_service, "chat_json", new=fake_chat_json):
            res = self.client.post("/ai/chat", json={"message": "你好"})
        self.assertEqual(res.status_code, 502)


class ExtractReplyPrefixTest(unittest.TestCase):
    """流式增量提取：从（可能不完整的）模型 JSON 里取出 reply 文本前缀。"""

    def test_not_started_yet(self):
        for buf in ("", '{"rep', '{"reply"', '{"reply":', '{"reply": '):
            self.assertEqual(extract_reply_prefix(buf), ("", False), msg=buf)

    def test_partial_and_complete_string(self):
        self.assertEqual(extract_reply_prefix('{"reply": "你好'), ("你好", False))
        self.assertEqual(extract_reply_prefix('{"reply": "你好"'), ("你好", True))
        # 键前有围栏/说明也不影响定位
        self.assertEqual(extract_reply_prefix('```json {"reply": "嗨"'), ("嗨", True))

    def test_escapes_decode_progressively(self):
        self.assertEqual(extract_reply_prefix('{"reply": "第一行\\n· 第二行'), ("第一行\n· 第二行", False))
        self.assertEqual(extract_reply_prefix('{"reply": "他说\\"好\\""'), ('他说"好"', True))
        # 转义序列未到齐：停在原位等后续数据
        self.assertEqual(extract_reply_prefix('{"reply": "abc\\'), ("abc", False))
        self.assertEqual(extract_reply_prefix('{"reply": "\\u4e2d\\u6587'), ("中文", False))

    def test_surrogate_pair_and_lone_surrogate(self):
        self.assertEqual(extract_reply_prefix('{"reply": "\\ud83d\\ude00"'), ("😀", True))
        # 落单代理替换为 �，避免后续 UTF-8 编码失败
        self.assertEqual(extract_reply_prefix('{"reply": "\\ud83d"'), ("\ufffd", True))

    def test_no_reply_key(self):
        self.assertEqual(extract_reply_prefix('{"error": "boom"'), ("", False))


class AiChatStreamTest(unittest.TestCase):
    """流式接口：NDJSON 事件（delta* → done/error）与降级规则。"""

    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(self.engine)
        self.app = FastAPI()
        self.app.include_router(ai_chat.router)
        self.user_id = 1

        def db_session():
            with Session(self.engine, autoflush=False) as db:
                yield db

        self.app.dependency_overrides[get_db] = db_session
        self.app.dependency_overrides[get_current_user] = lambda: User(id=self.user_id)
        self.client = TestClient(self.app, raise_server_exceptions=False)

    def tearDown(self):
        self.app.dependency_overrides.clear()
        self.engine.dispose()

    def _set_ai(self, key: str):
        p = patch.object(settings, "AI_API_KEY", key)
        p.start()
        self.addCleanup(p.stop)

    def _events(self, res):
        return [json.loads(l) for l in res.text.splitlines() if l.strip()]

    def _patch_stream(self, fragments, error=None):
        async def fake_stream(messages, model, timeout, *, timeout_msg, unavailable_msg):
            for frag in fragments:
                yield frag
            if error is not None:
                raise error

        p = patch.object(ai_chat_service, "stream_completion", new=fake_stream)
        p.start()
        self.addCleanup(p.stop)

    def test_stream_503_without_key(self):
        self._set_ai("")
        res = self.client.post("/ai/chat/stream", json={"message": "你好"})
        self.assertEqual(res.status_code, 503)

    def test_stream_deltas_then_done(self):
        self._set_ai("test-only-key")
        full = '{"reply": "你好，世界", "followups": ["今天吃什么？", ""]}'
        # 逐字符喂入：覆盖所有「截在中文字符/转义/键中间」的边界
        self._patch_stream(list(full))

        res = self.client.post("/ai/chat/stream", json={"message": "聊聊"})
        self.assertEqual(res.status_code, 200)
        events = self._events(res)
        self.assertEqual(events[-1]["type"], "done")
        deltas = [e["text"] for e in events if e["type"] == "delta"]
        # 增量拼接与最终回复一致，且没有重复输出
        self.assertEqual("".join(deltas), "你好，世界")
        self.assertEqual(events[-1]["reply"], "你好，世界")
        self.assertEqual(events[-1]["followups"], ["今天吃什么？"])
        self.assertTrue(all(e["type"] in ("delta", "done") for e in events))

    def test_stream_escaped_unicode_reply(self):
        self._set_ai("test-only-key")
        full = '{"reply": "\\u4f60\\u597d", "followups": []}'
        self._patch_stream(list(full))

        res = self.client.post("/ai/chat/stream", json={"message": "hi"})
        events = self._events(res)
        deltas = "".join(e["text"] for e in events if e["type"] == "delta")
        self.assertEqual(deltas, "你好")
        self.assertEqual(events[-1]["reply"], "你好")

    def test_stream_truncated_json_salvages_partial_reply(self):
        self._set_ai("test-only-key")
        self._patch_stream(['{"reply": "被截断的回答'])

        res = self.client.post("/ai/chat/stream", json={"message": "你好"})
        events = self._events(res)
        self.assertEqual(events[-1]["type"], "done")
        self.assertEqual(events[-1]["reply"], "被截断的回答")
        self.assertEqual(events[-1]["followups"], [])

    def test_stream_mid_error_keeps_partial(self):
        self._set_ai("test-only-key")
        self._patch_stream(
            ['{"reply": "前半'], AIStreamError("AI 助手暂时不可用，请稍后再试", 502)
        )

        res = self.client.post("/ai/chat/stream", json={"message": "你好"})
        events = self._events(res)
        self.assertEqual(events[-1]["type"], "done")
        self.assertEqual(events[-1]["reply"], "前半")

    def test_stream_error_before_content(self):
        self._set_ai("test-only-key")
        self._patch_stream([], AIStreamError("回复超时了，再问一次试试", 504))

        res = self.client.post("/ai/chat/stream", json={"message": "你好"})
        events = self._events(res)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["type"], "error")
        self.assertEqual(events[0]["code"], 504)
        self.assertIn("超时", events[0]["detail"])

    def test_stream_garbage_output_is_error(self):
        self._set_ai("test-only-key")
        self._patch_stream(["嗯，我先想想"])

        res = self.client.post("/ai/chat/stream", json={"message": "你好"})
        events = self._events(res)
        self.assertEqual(events[0]["type"], "error")
        self.assertEqual(events[0]["detail"], "这次没回答好，换个问法试试")


if __name__ == "__main__":
    unittest.main()
