"""安全配置自检 与 时区收敛 的回归测试。

这两件事一旦回退，后果都是静默的：
- 配置自检没了 → 带弱密钥/后门接口上线也不会有人拦
- 时区分散回各写一句 → 凌晨的记录串到前一天，且数据已入库难修
所以这里各钉一组用例。
"""

import os
import unittest
import unittest.mock
from datetime import datetime, timedelta, timezone

from app.core import config
from app.core.time import TZ_CN, now_cn, now_cn_naive, today_cn


class ProductionGuardTest(unittest.TestCase):
    """生产配置自检：危险默认值必须被拦住"""

    def setUp(self):
        # 校验函数读的是模块级单例，这里临时替换
        self._orig = config.settings

    def tearDown(self):
        config.settings = self._orig

    def _expect_blocked(self, **overrides):
        config.settings = config.Settings(_env_file=None, **overrides)
        with self.assertRaises(RuntimeError):
            config.validate_production_settings()

    def _expect_allowed(self, **overrides):
        config.settings = config.Settings(_env_file=None, **overrides)
        config.validate_production_settings()  # 不抛即通过

    # ---- 应该被拦下的配置 ----

    def test_legacy_default_secret_is_blocked(self):
        self._expect_blocked(
            DEBUG=False,
            JWT_SECRET="please-change-this-to-a-random-string",
            WX_APPID="a",
            WX_SECRET="b",
            CORS_ORIGINS="https://x.com",
        )

    def test_placeholder_secret_is_blocked(self):
        # .env.example 里那种占位串也要拦住，否则照抄就能启动
        self._expect_blocked(
            DEBUG=False,
            JWT_SECRET="change-me-to-a-random-long-string",
            WX_APPID="a",
            WX_SECRET="b",
            CORS_ORIGINS="https://x.com",
        )

    def test_short_secret_is_blocked(self):
        self._expect_blocked(
            DEBUG=False,
            JWT_SECRET="abcdefghijkl",
            WX_APPID="a",
            WX_SECRET="b",
            CORS_ORIGINS="https://x.com",
        )

    def test_missing_wechat_credentials_is_blocked(self):
        # 没配 AppID 会全员登到同一个 mock 账号
        self._expect_blocked(
            DEBUG=False,
            JWT_SECRET="A" * 48,
            WX_APPID="",
            WX_SECRET="",
            CORS_ORIGINS="https://x.com",
        )

    def test_mock_login_enabled_is_blocked(self):
        self._expect_blocked(
            DEBUG=False,
            JWT_SECRET="A" * 48,
            WX_APPID="a",
            WX_SECRET="b",
            WX_MOCK_LOGIN=True,
            CORS_ORIGINS="https://x.com",
        )

    def test_wildcard_cors_is_blocked(self):
        self._expect_blocked(
            DEBUG=False,
            JWT_SECRET="A" * 48,
            WX_APPID="a",
            WX_SECRET="b",
            CORS_ORIGINS="*",
        )

    def test_trusting_openid_header_is_blocked(self):
        # 公网直连部署下伪造该头即可登录任意账号；
        # 测试机没有 CBR_ENV_ID（模拟非云托管环境），必须被拦
        with unittest.mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("CBR_ENV_ID", None)
            self._expect_blocked(
                DEBUG=False,
                JWT_SECRET="A" * 48,
                WX_APPID="a",
                WX_SECRET="b",
                CORS_ORIGINS="https://x.com",
                TRUST_OPENID_HEADER=True,
            )

    def test_trusting_openid_header_allowed_in_cloudrun(self):
        # 微信云托管容器会注入 CBR_ENV_ID，请求只能经 callContainer 网关进入，
        # 此时信任网关注入的 openid 是安全且必需的（2026-09-17 线上曾被自检拦死）
        with unittest.mock.patch.dict(os.environ, {"CBR_ENV_ID": "prod-test"}):
            self._expect_allowed(
                DEBUG=False,
                JWT_SECRET="A" * 48,
                WX_APPID="a",
                WX_SECRET="b",
                WX_MOCK_LOGIN=False,
                CORS_ORIGINS="",
                TRUST_OPENID_HEADER=True,
            )

    # ---- 应该放行的配置 ----

    def test_complete_production_config_passes(self):
        self._expect_allowed(
            DEBUG=False,
            JWT_SECRET="A" * 48,
            WX_APPID="a",
            WX_SECRET="b",
            WX_MOCK_LOGIN=False,
            CORS_ORIGINS="https://x.com",
            TRUST_OPENID_HEADER=False,
        )

    def test_debug_mode_skips_all_checks(self):
        # 本地开发本来就该开后门、看 SQL 日志，不能反而起不来
        self._expect_allowed(
            DEBUG=True,
            JWT_SECRET="",
            WX_APPID="",
            WX_SECRET="",
            WX_MOCK_LOGIN=True,
            CORS_ORIGINS="*",
            TRUST_OPENID_HEADER=True,
        )

    def test_empty_cors_passes(self):
        # 云托管 / 小程序 callContainer 场景：CORS_ORIGINS 留空 = 不挂 CORS 中间件，
        # 这是最安全的默认，不能被自检拦下（2026-09-15 云托管部署曾被默认 "*" 卡住）
        self._expect_allowed(
            DEBUG=False,
            JWT_SECRET="A" * 48,
            WX_APPID="a",
            WX_SECRET="b",
            WX_MOCK_LOGIN=False,
            CORS_ORIGINS="",
            TRUST_OPENID_HEADER=False,
        )

    def test_cors_default_is_empty(self):
        # 默认值必须能过自检：默认 "*" 会让零配置部署直接起不来
        s = config.Settings(_env_file=None)
        self.assertEqual(s.CORS_ORIGINS, "")


class SafeDefaultTest(unittest.TestCase):
    """默认值本身必须是安全的那一档"""

    def test_debug_defaults_off(self):
        s = config.Settings(_env_file=None)
        self.assertFalse(s.DEBUG)

    def test_mock_login_defaults_off(self):
        s = config.Settings(_env_file=None)
        self.assertFalse(s.WX_MOCK_LOGIN)

    def test_openid_header_not_trusted_by_default(self):
        s = config.Settings(_env_file=None)
        self.assertFalse(s.TRUST_OPENID_HEADER)

    def test_secret_has_no_default_value(self):
        s = config.Settings(_env_file=None)
        self.assertEqual(s.JWT_SECRET, "")

    def test_docs_disabled_by_default(self):
        s = config.Settings(_env_file=None)
        self.assertFalse(s.ENABLE_DOCS)


class BeijingTimeTest(unittest.TestCase):
    """业务日期必须是北京时间，且不随容器时区漂移"""

    def test_tz_is_utc_plus_8(self):
        self.assertEqual(TZ_CN.utcoffset(None), timedelta(hours=8))

    def test_today_cn_matches_utc_plus_8(self):
        expected = (datetime.now(timezone.utc) + timedelta(hours=8)).date()
        self.assertEqual(today_cn(), expected)

    def test_now_cn_is_timezone_aware(self):
        self.assertIsNotNone(now_cn().tzinfo)
        self.assertEqual(now_cn().utcoffset(), timedelta(hours=8))

    def test_now_cn_naive_has_no_tzinfo(self):
        # 落库统一用 naive，避免 tz-aware / naive 混用引出偏移
        self.assertIsNone(now_cn_naive().tzinfo)

    def test_naive_value_still_beijing_time(self):
        expected = datetime.now(timezone.utc) + timedelta(hours=8)
        self.assertAlmostEqual(
            now_cn_naive().timestamp(),
            expected.replace(tzinfo=None).timestamp(),
            delta=2,
        )


if __name__ == "__main__":
    unittest.main()
