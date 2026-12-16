"""验证小程序可匿名读取的食物缩略图及其缓存行为。"""

import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.config import settings


class FoodImageTest(unittest.TestCase):
    base = "/api/v1/food-images/v1"

    @classmethod
    def setUpClass(cls):
        # 只发静态请求，不启动数据库和定时任务，也不需要生产密钥。
        with patch.object(settings, "DEBUG", True):
            from app.main import app

        cls.client = TestClient(app)
        cls.addClassCleanup(cls.client.close)

    def test_all_thumbnails_are_served_as_jpeg(self):
        folder = Path(__file__).resolve().parents[1] / "app/static/food-images/v1"
        photos = list(folder.glob("*.jpg"))
        self.assertGreaterEqual(len(photos), 188)
        for photo in photos:
            with self.subTest(name=photo.name):
                result = self.client.get(f"{self.base}/{photo.name}")
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.headers["content-type"], "image/jpeg")
                self.assertEqual(result.content, photo.read_bytes())
                self.assertTrue(result.content.startswith(b"\xff\xd8\xff"))

    def test_cache_and_revalidation(self):
        url = f"{self.base}/rice.jpg"
        result = self.client.head(url)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.headers["cache-control"], "public, max-age=604800")
        cached = self.client.get(url, headers={"If-None-Match": result.headers["etag"]})
        self.assertEqual(cached.status_code, 304)
        self.assertEqual(cached.content, b"")

    def test_missing_files_and_writes(self):
        result = self.client.get(f"{self.base}/missing.jpg")
        self.assertEqual(result.status_code, 404)
        self.assertNotIn("cache-control", result.headers)
        self.assertEqual(self.client.post(f"{self.base}/rice.jpg").status_code, 405)
