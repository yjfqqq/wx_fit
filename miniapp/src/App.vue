<script setup>
import { onLaunch } from "@dcloudio/uni-app";
import { useUserStore } from "@/store/user";
import { CLOUD_ENV_ID } from "@/config";

onLaunch(() => {
  const user = useUserStore();
  user.restore();

  // 微信云托管初始化；后续登录通过 callContainer 获取可信 openid。
  if (typeof wx !== "undefined" && wx.cloud) {
    wx.cloud.init({ env: CLOUD_ENV_ID });
  }
});
</script>

<style lang="scss">
@import "./styles/tokens.css";
@import "./styles/components.css";

/* Fresh Mint v3: color tokens are generated from styles/tokens.js. */
page {
  /* ---------- 空间尺度 ----------
     卡片三件套（全站统一，页面不要写死数值，一律引令牌）：
       卡片距屏幕两侧 = --pad-x    = 32rpx
       卡片内边距      = --pad-card = 32rpx
       相邻卡片间距    = --gap-card = 32rpx   */
  --pad-x: 32rpx;
  --gap-card: 32rpx;
  --pad-card: 32rpx;
  --gap-block: 32rpx;
  --gap-field: 24rpx;
  --gap-label: 8rpx;
  --gap-item: 16rpx;
  --hit-min: 88rpx;

  /* ---------- 圆角 ---------- */
  --r-card: 48rpx; /* 卡片统一圆角 */
  --r-lg: 48rpx; /* 卡片圆角（旧引用名，等同 --r-card） */
  --r-md: 20rpx; /* 输入框 / 按钮等卡片内控件 */
  --r-sm: 14rpx;
  --r-pill: 999rpx;

  /* ---------- 阴影：尺寸参数不变，只替换颜色 ---------- */
  --shadow-card: 0 2rpx 6rpx var(--color-text-alpha-0-05);
  --shadow-float: 0 16rpx 48rpx var(--color-text-alpha-0-14);
  --shadow-btn: 0 10rpx 24rpx var(--color-primary-alpha-0-26);
  --shadow-hero: 0 4rpx 20rpx var(--color-primary-alpha-0-1);  /* 首页强调卡 */

  /* ---------- 动效 ---------- */
  --e-out: cubic-bezier(0.22, 1, 0.36, 1);
  --d-fast: 140ms;
  --d-base: 240ms;
  --d-slow: 420ms;

  background: var(--bg);
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue",
    "PingFang SC", "Microsoft YaHei", sans-serif;
  font-size: 28rpx;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}

/* 窗口底色兜底（H5 / 非小程序端）。小程序端 page 已自带 background: var(--bg)。 */
html body,
uni-page-body {
  background: var(--color-bg);
}

/* 覆盖 uni-app <button> 的默认边框与内边距 */
button {
  padding: 0;
  margin: 0;
  background: transparent;
  line-height: normal;
  font-size: inherit;
}
button::after {
  border: none;
}
</style>
