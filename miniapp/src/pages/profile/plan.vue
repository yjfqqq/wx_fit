<template>
<page-meta background-text-style="dark" background-color="#F4F7F5" background-color-top="#F4F7F5" background-color-bottom="#F4F7F5" page-style="background-color:#F4F7F5"><navigation-bar title="我的热量测算" front-color="#000000" background-color="#F4F7F5" /></page-meta>
  <view class="page">
    <!-- ============ 每日预算（结论） ============ -->
    <view class="card hero-card">
      <view class="card-head">
        <text class="card-title">每日热量预算</text>
        <text class="head-hint" v-if="plan && plan.has_goal">按当前目标测算</text>
      </view>

      <view class="big-row" v-if="plan && plan.daily_budget != null">
        <text class="big num">{{ Math.round(plan.daily_budget) }}</text>
        <text class="big-unit">kcal / 天</text>
      </view>
      <view class="empty" v-else>
        <view class="empty-ico"><AppIcon name="flame" size="64" variant="amber-deep" /></view>
        <text class="empty-text">还无法测算</text>
        <text class="empty-sub">补全性别、年龄、身高和活动量后自动生成</text>
        <button class="link-btn" @click="goInfo">去完善资料</button>
      </view>
    </view>

    <!-- ============ 测算拆解 ============ -->
    <view class="card" v-if="plan">
      <view class="card-head">
        <text class="card-title">测算过程</text>
        <text class="head-hint">Mifflin-St Jeor 公式</text>
      </view>

      <view class="calc-row">
        <view class="calc-l">
          <text class="calc-t">基础代谢 BMR</text>
          <text class="calc-s">{{ bmrNote }}</text>
        </view>
        <text class="calc-v num">{{ num(plan.bmr) }}</text>
      </view>

      <view class="calc-row">
        <view class="calc-l">
          <text class="calc-t">活动系数</text>
          <text class="calc-s">{{ actNote }}</text>
        </view>
        <text class="calc-v num">× {{ factorText }}</text>
      </view>

      <view class="calc-row sum">
        <view class="calc-l">
          <text class="calc-t">日常消耗 TDEE</text>
          <text class="calc-s">BMR × 活动系数</text>
        </view>
        <text class="calc-v num">{{ num(plan.tdee) }}</text>
      </view>

      <view class="calc-row">
        <view class="calc-l">
          <text class="calc-t">每日缺口</text>
          <text class="calc-s">{{ deficitNote }}</text>
        </view>
        <text class="calc-v num minus">{{ deficitText }}</text>
      </view>

      <view class="calc-row total">
        <view class="calc-l">
          <text class="calc-t">建议摄入</text>
          <text class="calc-s">不低于基础代谢与安全下限</text>
        </view>
        <text class="calc-v num">{{ num(plan.daily_budget) }}</text>
      </view>
    </view>

    <!-- ============ BMI ============ -->
    <view class="card" v-if="plan && plan.bmi != null">
      <view class="card-head">
        <text class="card-title">身体质量指数 BMI</text>
        <text class="pill" :class="bmiClass">{{ plan.bmi_level }}</text>
      </view>
      <view class="bmi-row">
        <text class="bmi-num num">{{ plan.bmi }}</text>
        <view class="bmi-scale">
          <view class="scale-bar" />
          <view class="scale-marks">
            <text>偏瘦</text><text>正常</text><text>超重</text><text>肥胖</text>
          </view>
        </view>
      </view>
    </view>

    <!-- ============ 目标进展 ============ -->
    <view class="card" v-if="plan && plan.has_goal">
      <view class="card-head">
        <text class="card-title">目标进展</text>
        <text class="head-hint">来自最近记录</text>
      </view>
      <view class="kv">
        <text class="k">当前体重</text>
        <text class="v num">{{ plan.current_weight != null ? formatWeight(plan.current_weight) + " " + weightUnitLabel : "--" }}</text>
      </view>
      <view class="kv">
        <text class="k">周均变化</text>
        <text class="v num">{{ weeklyText }}</text>
      </view>
      <view class="kv">
        <text class="k">预计达成</text>
        <text class="v num">{{ plan.predict_date || "数据不足" }}</text>
      </view>
      <view class="progress" v-if="plan.progress != null">
        <view class="bar"><view class="fill" :style="{ width: Math.min(plan.progress, 1) * 100 + '%' }" /></view>
        <view class="bar-ends">
          <text>目标完成度</text>
          <text class="num">{{ Math.round(plan.progress * 100) }}%</text>
        </view>
      </view>
    </view>

    <view class="actions" v-if="plan">
      <button class="act-btn ghost" @click="goInfo">修改个人资料</button>
      <button class="act-btn" @click="goGoal">调整减重目标</button>
    </view>

    <view class="disclaimer">数据仅供个人参考，不构成医疗建议</view>
  </view>
</template>

<script setup>
import { ref, computed, onMounted } from "vue";
import { authApi, statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { formatWeight, weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
const plan = ref(null);
const profile = ref(null);
const goal = ref(null);

// 活动系数（与后端 calc.py ACTIVITY_FACTORS 一致）
const FACTORS = { 1: 1.2, 2: 1.375, 3: 1.55, 4: 1.725, 5: 1.9 };
const ACTS = {
  1: "久坐少动 · 日常几乎不运动",
  2: "轻度活动 · 每周运动 1-3 次",
  3: "中度活动 · 每周运动 3-5 次",
  4: "高活动量 · 每周运动 6-7 次",
  5: "运动员级 · 每天高强度训练",
};

function num(v) {
  return v == null ? "--" : Math.round(v);
}

const factorText = computed(() => FACTORS[profile.value?.activity_level || 1] ?? 1.2);
const actNote = computed(() => ACTS[profile.value?.activity_level || 1] || "未设置活动量");

const bmrNote = computed(() => {
  const p = profile.value;
  if (!p) return "补全资料后计算";
  const g = p.gender === 2 ? "女" : p.gender === 1 ? "男" : "未选性别";
  let age = "";
  if (p.birthday) {
    const b = new Date(p.birthday);
    const t = new Date();
    let a = t.getFullYear() - b.getFullYear();
    if (t.getMonth() + 1 < b.getMonth() + 1 || (t.getMonth() + 1 === b.getMonth() + 1 && t.getDate() < b.getDate())) a--;
    age = Math.max(a, 0) + "岁";
  }
  const h = p.height_cm ? p.height_cm + "cm" : "身高未填";
  return `${g}${age ? " · " + age : ""} · ${h}`;
});

const deficitText = computed(() => {
  if (!goal.value) return "--";
  const d = Number(goal.value.daily_deficit) || 0;
  return d > 0 ? `- ${d}` : "0";
});
const deficitNote = computed(() => {
  if (!goal.value) return "未设置目标";
  const d = Number(goal.value.daily_deficit) || 0;
  return d > 0 ? "按当前减重目标设定" : "当前为维持体重的节奏";
});
const weeklyText = computed(() => {
  const r = plan.value?.weekly_rate;
  if (r == null) return "数据不足";
  const v = Number(r);
  if (Math.abs(v) < 0.1) return "基本持平";
  const shown = weightFromKg(v);
  return (shown > 0 ? "+" : "") + shown.toFixed(2) + ` ${weightUnitLabel.value}/周`;
});
const bmiClass = computed(() => {
  const l = plan.value?.bmi_level || "";
  if (l.includes("肥胖")) return "r";
  if (l.includes("超重") || l.includes("偏胖")) return "a";
  if (l.includes("偏瘦")) return "b";
  return "g";
});

function goInfo() {
  uni.navigateTo({ url: "/pages/profile/info" });
}
function goGoal() {
  uni.navigateTo({ url: "/pages/profile/goal" });
}

onMounted(async () => {
  try {
    await user.ensureLogin();
    await user.loadProfile();
    profile.value = user.profile;
    const [pl, g] = await Promise.all([statsApi.plan(), authApi.getGoal().catch(() => null)]);
    plan.value = pl;
    goal.value = g;
  } catch (e) {
    console.error(e);
  }
});

</script>

<style scoped lang="scss">
/* ============================================================
   热量测算 · V20 语义令牌局部化（与首页/记录页同源）
   骨架：卡 56rpx 圆角 / 31rpx 内边距 / 2rpx 淡描边 / 轻投影
   主按钮：g700 实底 88rpx · 24rpx 圆角（去 v4 靛蓝渐变）
   ============================================================ */
.page {
  --surface: #ffffff;
  --surface-2: #eff3f1;
  --line: rgba(23, 34, 30, 0.055);
  --ink: #0d1815;
  --ink-2: #4a5a54;
  --ink-3: #64726c;
  --g-tint: #f0f8f4;
  --g300: #83cbae;
  --g600: #0f8a60;
  --g700: #0c6e4d;
  --am-tint: #fef6ec;
  --am500: #ce7226;
  --am700: #87471c;
  --red: #c0482b;
  --red-tint: #fdedea;
  --az-tint: #e8f0fd;
  --az600: #2360c4;
  --az400: #5795ee;

  min-height: 100vh;
  box-sizing: border-box;
  background: #f4f7f5;
  padding: 20rpx 0 64rpx;
}
.card {
  background: var(--surface);
  border: 2rpx solid var(--line);
  border-radius: 56rpx;
  padding: 31rpx;
  margin: 0 24rpx 20rpx;
  box-shadow: 0 32rpx 84rpx rgba(29, 44, 38, 0.06);
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24rpx;
}
.card-title {
  font-size: 31rpx;
  font-weight: 800;
  color: var(--ink);
  letter-spacing: -0.6rpx;
}
.head-hint {
  font-size: 21rpx;
  font-weight: 600;
  color: var(--ink-3);
  flex-shrink: 0;
}
.num { font-variant-numeric: tabular-nums; }

/* 预算大数字 */
.big-row {
  display: flex;
  align-items: baseline;
  gap: 12rpx;
}
.big {
  font-size: 88rpx;
  font-weight: 800;
  color: var(--g700);
  letter-spacing: -3rpx;
  line-height: 1.05;
}
.big-unit {
  font-size: 26rpx;
  font-weight: 700;
  color: var(--ink-3);
}
.empty {
  text-align: center;
  padding: 24rpx 0 8rpx;
  .empty-ico { display: flex; justify-content: center; margin-bottom: 16rpx; }
  .empty-text { display: block; font-size: 28rpx; font-weight: 700; color: var(--ink-2); }
  .empty-sub { display: block; font-size: 22rpx; color: var(--ink-3); margin-top: 8rpx; }
}
.link-btn {
  margin-top: 24rpx;
  padding: 0 48rpx;
  height: 80rpx;
  line-height: 80rpx;
  border-radius: 24rpx;
  background: var(--g700);
  color: #ffffff;
  font-size: 28rpx;
  font-weight: 800;
  box-shadow: 0 10rpx 24rpx rgba(12, 110, 77, 0.22);
  &::after { display: none; }
}

/* 测算过程
   注意：类名用 calc-row，不能用 .step——components.css 全局 .step 是
   72×72rpx 的步进器按钮（固定宽高），scoped 盖不掉宽高会把行锁死挤压 */
.calc-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
  padding: 20rpx 0;
  border-bottom: 2rpx solid var(--line);
  &:last-child { border-bottom: none; }
  .calc-l { min-width: 0; display: flex; flex-direction: column; gap: 4rpx; }
  .calc-t { font-size: 26rpx; font-weight: 700; color: var(--ink); }
  .calc-s { font-size: 20rpx; font-weight: 600; color: var(--ink-3); }
  .calc-v { font-size: 30rpx; font-weight: 800; color: var(--ink); flex-shrink: 0; }
  &.sum .calc-v { color: var(--ink-2); }
  .calc-v.minus { color: var(--am700); }
  &.total {
    .calc-v { color: var(--g700); font-size: 34rpx; }
  }
}

/* BMI */
.pill {
  font-size: 21rpx;
  font-weight: 800;
  padding: 6rpx 18rpx;
  border-radius: 999rpx;
  flex-shrink: 0;
  &.g { color: var(--g600); background: var(--g-tint); }
  &.a { color: var(--am700); background: var(--am-tint); }
  &.r { color: var(--red); background: var(--red-tint); }
  &.b { color: var(--az600); background: var(--az-tint); }
}
.bmi-row {
  display: flex;
  align-items: center;
  gap: 24rpx;
}
.bmi-num {
  font-size: 56rpx;
  font-weight: 800;
  color: var(--ink);
  letter-spacing: -2rpx;
  line-height: 1.1;
}
.bmi-scale {
  flex: 1;
  min-width: 0;
}
/* 四段等分渐变：每段首尾都写停靠值，兼容不支持双位置颜色的旧 webview */
.scale-bar {
  height: 12rpx;
  border-radius: 999rpx;
  background: linear-gradient(90deg,
    var(--az400) 0%, var(--az400) 25%,
    var(--g600) 25%, var(--g600) 50%,
    var(--am500) 50%, var(--am500) 75%,
    var(--red) 75%, var(--red) 100%);
}
.scale-marks {
  display: flex;
  justify-content: space-between;
  margin-top: 12rpx;
  font-size: 20rpx;
  font-weight: 600;
  color: var(--ink-3);
}

/* 目标进展 */
.kv {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16rpx 0;
  border-bottom: 2rpx solid var(--line);
  .k { font-size: 26rpx; font-weight: 600; color: var(--ink-2); }
  .v { font-size: 28rpx; font-weight: 700; color: var(--ink); }
}
.progress {
  margin-top: 24rpx;
}
.bar {
  height: 16rpx;
  background: rgba(13, 24, 21, 0.07);
  border-radius: 999rpx;
  overflow: hidden;
}
.fill {
  height: 100%;
  background: var(--g600);
  border-radius: 999rpx;
}
.bar-ends {
  display: flex;
  justify-content: space-between;
  margin-top: 12rpx;
  font-size: 22rpx;
  font-weight: 600;
  color: var(--ink-3);
}

/* 底部操作 */
.actions {
  display: flex;
  gap: 16rpx;
  margin: 4rpx 24rpx 0;
}
.act-btn {
  flex: 1;
  margin: 0;
  height: 88rpx;
  line-height: 88rpx;
  border-radius: 24rpx;
  background: var(--g700);
  color: #ffffff;
  font-size: 29rpx;
  font-weight: 800;
  box-shadow: 0 12rpx 26rpx rgba(12, 110, 77, 0.22);
  &::after { display: none; }
  &.ghost {
    background: var(--surface-2);
    color: var(--ink-2);
    box-shadow: none;
    border: 2rpx solid var(--line);
  }
}
.disclaimer {
  margin: 24rpx 24rpx 0;
  font-size: 20rpx;
  color: var(--ink-3);
  text-align: center;
}
</style>
