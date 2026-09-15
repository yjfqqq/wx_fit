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
@import "./styles/components.css";

/* ============================================================
   设计系统 v4 ·「晨蓝 Morning Blue」
   ============================================================
   全站唯一的颜色与空间来源。所有页面只允许引用这里的令牌，
   禁止出现 #fff / #E9EBFC 这类字面量。
   文档：docs/ui-design-v4.html（色板）· v5-v9（页面布局）

   空间尺度（8 个值，其它一律不用）：
     --pad-x      32rpx   页面左右边距
     --gap-card   20rpx   卡片与卡片之间
     --pad-card   28rpx   卡片内边距
     --gap-block  32rpx   卡内区块（分隔线上下）
     --gap-field  24rpx   表单字段之间
     --gap-label   8rpx   标签 → 输入框
     --gap-item   16rpx   列表项之间
     --hit-min    88rpx   最小触摸目标
   ============================================================ */
page {
  /* ---------- 表面三层 ---------- */
  --bg: #f1f3f9;
  --card: #ffffff;
  --surface-2: #eceef6;
  --line: #dfe3ee;
  --line-strong: #c3cad9;

  /* ---------- 文字四档（冷灰调，与主色同色温） ---------- */
  --ink: #141a33;    /* 标题 / 主数字       17.14:1 */
  --ink-2: #3a4363;  /* 正文                9.71:1  */
  --ink-3: #5a6485;  /* 说明 / 单位 / 占位   5.84:1  */
  --ink-4: #656e8c;  /* 极弱文字 / 时间戳    5.07:1  */

  /* ---------- 品牌（靛蓝 Indigo 五阶） ---------- */
  --brand: #3b49b8;        /* 主色 / 文字      7.42:1 对白 */
  --brand-fill: #4a5bd6;   /* 填充 / 渐变起点   5.59:1 */
  --brand-press: #232c73;  /* 按压态           12.6:1  */
  --brand-deep: #2c378f;   /* 渐变终点         10.24:1 */
  --brand-light: #4a5bd6;  /* 兼容旧引用，等同填充档 */
  --brand-tint: #e9ebfc;   /* 浅底，配 --brand 文字 6.27:1 */
  --grad-brand: linear-gradient(135deg, #4a5bd6 0%, #2c378f 100%);
  --grad-blue: linear-gradient(135deg, #1187c0 0%, #0b6a99 100%);
  --on-brand: #ffffff;

  /* ---------- 语义色（文字 / 填充 / 浅底 三档） ---------- */
  --amber: #8a5300;      --amber-fill: #a8620a;  --amber-tint: #fff3dc;
  --red: #a8322a;        --red-fill: #d04538;    --red-tint: #fdecea;
  --blue: #0b6a99;       --blue-fill: #1187c0;   --blue-tint: #e3f1fa;

  /* ---------- 体重语义 ----------
     绿色只作为「体重下降」这一个语义信号出现（--down），
     主色与所有品牌表达仍是靛蓝。下降绿 #0F7A4A 5.38:1，上升复用 --red。 */
  --down: #0f7a4a;
  --down-tint: #e6f4ec;
  --ring-track: #adb8d0;                      /* 进度环未完成段，不能用白色 */

  /* ---------- 减肥日历等级色 ----------
     等级只有 靛蓝浅 / 靛蓝中 / 琥珀 / 灰 四档，不混入绿色；
     状态点按指标分色（体重靛蓝 / 饮食深橙 / 步数天蓝） */
  --good-tint: #e9ebfc;                       /* good 级浅底（原浅绿 → 靛蓝浅） */
  --dot-on: #4a5bd6;                          /* 状态点 · 已完成（兼容旧引用） */
  --dot-off: #d5dae6;                         /* 状态点 · 未完成 */
  --dot-weight: #4a5bd6;                      /* 体重 */
  --dot-food: #a8620a;                        /* 饮食 */
  --dot-steps: #1187c0;                       /* 步数 */
  --sheet-bg: #ffffff;                        /* 底部弹层底 */

  /* ---------- 空间尺度 ---------- */
  --pad-x: 32rpx;
  --gap-card: 20rpx;
  --pad-card: 28rpx;
  --gap-block: 32rpx;
  --gap-field: 24rpx;
  --gap-label: 8rpx;
  --gap-item: 16rpx;
  --hit-min: 88rpx;

  /* ---------- 圆角 ---------- */
  --r-lg: 28rpx;
  --r-md: 20rpx;
  --r-sm: 14rpx;
  --r-pill: 999rpx;

  /* ---------- 阴影：靠描边分层，阴影只做极轻辅助 ---------- */
  --shadow-card: 0 2rpx 6rpx rgba(20, 26, 51, 0.05);
  --shadow-float: 0 16rpx 48rpx rgba(20, 26, 51, 0.14);
  --shadow-btn: 0 10rpx 24rpx rgba(59, 73, 184, 0.26);
  --shadow-hero: 0 4rpx 20rpx rgba(59, 73, 184, 0.1);  /* 首页强调卡 */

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
  background: #f1f3f9;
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
