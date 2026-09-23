<template>
<page-meta background-text-style="dark" background-color="#F7F9F8" background-color-top="#F7F9F8" background-color-bottom="#F7F9F8" page-style="background-color:#F7F9F8"><navigation-bar title="设定减重目标" front-color="#000000" background-color="#F7F9F8" /></page-meta>
  <view class="page">
    <!-- 1. 当前体重（初始体重） -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <view class="head-ico ico-green"><AppIcon name="scale" size="32" color="var(--brand-600)" /></view>
          <text class="card-title">当前体重</text>
        </view>
      </view>
      <view class="big-row">
        <input
          v-if="curEditing"
          v-model="curInput"
          class="big-input num"
          type="digit"
          :focus="true"
          maxlength="6"
          aria-label="输入当前体重"
          confirm-type="done"
          @confirm="commitCur"
          @blur="commitCur"
        />
        <text v-else-if="curW != null" class="big num hit" @click="startCurEdit">{{ curText }}</text>
        <text v-else class="big-placeholder hit" @click="startCurEdit">请设置</text>
        <text v-if="curW != null && !curEditing" class="big-unit">{{ weightUnitLabel }}</text>
      </view>
      <WeightRuler
        v-model="curW"
        :min="rulerMin"
        :step="0.1"
        :min-val="rulerMinVal"
        canvas-id="ruler-cur"
        aria-label="当前体重刻度尺，左右滑动选择体重"
      />
      <text class="ruler-help">左右滑动刻度尺选择体重</text>
    </view>

    <!-- 2. 目标体重 -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <view class="head-ico ico-blue"><AppIcon name="target" size="32" color="var(--goal-blue)" /></view>
          <text class="card-title">目标体重</text>
        </view>
      </view>
      <view class="big-row">
        <input
          v-if="goalEditing"
          v-model="goalInput"
          class="big-input num"
          type="digit"
          :focus="true"
          maxlength="6"
          aria-label="输入目标体重"
          confirm-type="done"
          @confirm="commitGoal"
          @blur="commitGoal"
        />
        <text v-else-if="goalW != null" class="big num hit" @click="startGoalEdit">{{ goalText }}</text>
        <text v-else class="big-placeholder hit" @click="startGoalEdit">请设置</text>
        <text v-if="goalW != null && !goalEditing" class="big-unit">{{ weightUnitLabel }}</text>
      </view>
      <WeightRuler
        v-model="goalW"
        :min="rulerMin"
        :step="0.1"
        :min-val="rulerMinVal"
        canvas-id="ruler-goal"
        aria-label="目标体重刻度尺，左右滑动选择体重"
      />
      <text class="ruler-help">左右滑动刻度尺选择体重</text>
      <view class="quick">
        <text class="quick-lab">快速设定</text>
        <view class="quick-row">
          <view
            v-for="d in quickDrops"
            :key="d"
            class="quick-chip hit"
            :class="{ on: Math.abs(curW - d - goalW) < 0.05 }"
            hover-class="chip-hover"
            @click="dropBy(d)"
          ><text>-{{ d }} {{ weightUnitLabel }}</text></view>
        </view>
      </view>
      <text v-if="goalInvalid" class="warn">目标体重需低于当前体重</text>
    </view>

    <!-- 3. 预期时长：直接选目标达成日期 -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <view class="head-ico ico-amber"><AppIcon name="calendar" size="32" color="var(--color-warning)" /></view>
          <text class="card-title">预期时长</text>
        </view>
        <text class="head-hint">距今天 {{ daysText }} 天</text>
      </view>
      <view class="dpv-title">您预期达成时间是？</view>
      <view class="dpv-cols">
        <scroll-view class="dp-col" scroll-y :scroll-into-view="'y' + selY" scroll-with-animation>
          <view
            v-for="y in yearList"
            :id="'y' + y"
            :key="'y' + y"
            class="dp-item"
            :class="{ on: y === selY }"
            @click="pickDate('y', y)"
          ><text class="dp-txt num">{{ y }} 年</text></view>
        </scroll-view>
        <scroll-view class="dp-col" scroll-y :scroll-into-view="'m' + selM" scroll-with-animation>
          <view
            v-for="m in monthList"
            :id="'m' + m"
            :key="'m' + m"
            class="dp-item"
            :class="{ on: m === selM }"
            @click="pickDate('m', m)"
          ><text class="dp-txt num">{{ m }} 月</text></view>
        </scroll-view>
        <scroll-view class="dp-col" scroll-y :scroll-into-view="'d' + selD" scroll-with-animation>
          <view
            v-for="d in dayList"
            :id="'d' + d"
            :key="'d' + d"
            class="dp-item"
            :class="{ on: d === selD }"
            @click="pickDate('d', d)"
          ><text class="dp-txt num">{{ d }} 日</text></view>
        </scroll-view>
      </view>
      <view class="dur-sum">
        <text class="dur-sum-main">大约需 <text class="dur-sum-em num">{{ monthsText }}</text> 月</text>
        <text class="dur-sum-sub">平均每月大约需减重 {{ perMonthText }} {{ weightUnitLabel }}</text>
      </view>
    </view>

    <!-- 节奏结论 -->
    <view class="card plan">
      <text class="plan-main">需减 {{ remainText }} {{ weightUnitLabel }}<text class="plan-sep">·</text>每周 -{{ weeklyText }} {{ weightUnitLabel }}</text>
      <text class="plan-sub">{{ planSubText }}</text>
    </view>

    <view class="disclaimer">数据仅供个人参考，不构成医疗建议</view>

    <view class="bottom">
      <button class="save hit" hover-class="save-hover" :disabled="saving" @click="save">
        {{ saving ? "保存中…" : "保存并查看目标" }}
      </button>
    </view>
    <view class="bottom-safe" />
  </view>
</template>

<script setup>
import { computed, ref, onMounted } from "vue";
import { authApi, recordApi } from "@/api";
import { useUserStore } from "@/store/user";
import { addDays, daysInMonth, today } from "@/utils/date";
import { isJin, weightFromKg, weightToKg, weightUnitLabel } from "@/utils/weight-unit";
import WeightRuler from "@/components/WeightRuler.vue";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
const todayStr = today();
const unitFactor = computed(() => (isJin.value ? 2 : 1));
// 刻度尺锚点与可选下限：与记录页体重输入同款量程
const rulerMin = computed(() => (isJin.value ? 80 : 40));
const rulerMinVal = computed(() => (isJin.value ? 60 : 30));
const quickDrops = computed(() => (isJin.value ? [5, 10, 20] : [2.5, 5, 10]));

const curW = ref(null); // 当前/初始体重（展示单位）
const goalW = ref(null); // 目标体重（展示单位）
const saving = ref(false);
const lastRecordKg = ref(null);

/* 预期时长：年/月/日 三列滚轮直接选达成日期。
   可选范围 = 今天 ~ 今天 + 3 年（min 是今天，选当天时按 1 天夹底并提示偏快） */
const targetDate = ref(addDays(todayStr, 84)); // 默认约 3 个月后
function toMs(dateStr) {
  return new Date(`${dateStr}T00:00:00`).getTime();
}
const days = computed(() => Math.max(1, Math.round((toMs(targetDate.value) - toMs(todayStr)) / 86400000)));
const daysText = computed(() => String(days.value));
// 月数取整后再算「每月需减」，保证两个数字口径一致（3.6 ÷ 2 = 1.80）
const months = computed(() => Math.max(1, Math.round(days.value / 30.44)));
const monthsText = computed(() => String(months.value));

// 三列滚轮的列数据：年份固定 3 档；月/日的可选起点跟着「今天」收窄
const curY = Number(todayStr.slice(0, 4));
const curM = Number(todayStr.slice(5, 7));
const curD = Number(todayStr.slice(8, 10));
const yearList = [curY, curY + 1, curY + 2];
const selY = computed(() => Number(targetDate.value.slice(0, 4)));
const selM = computed(() => Number(targetDate.value.slice(5, 7)));
const selD = computed(() => Number(targetDate.value.slice(8, 10)));
function monthListFor(y) {
  const start = y === curY ? curM : 1;
  const list = [];
  for (let m = start; m <= 12; m++) list.push(m);
  return list;
}
function dayListFor(y, m) {
  const start = y === curY && m === curM ? curD : 1;
  const dim = daysInMonth(y, m);
  const list = [];
  for (let d = start; d <= Math.max(start, dim); d++) list.push(d);
  return list;
}
const monthList = computed(() => monthListFor(selY.value));
const dayList = computed(() => dayListFor(selY.value, selM.value));
const pad2 = (n) => String(n).padStart(2, "0");
// 点选某一年/月/日：越界的月/日自动夹回可选范围（如 1 月 31 日切到 2 月 → 28 日）
function pickDate(kind, v) {
  let y = selY.value;
  let m = selM.value;
  let d = selD.value;
  if (kind === "y") y = v;
  if (kind === "m") m = v;
  if (kind === "d") d = v;
  const ms = monthListFor(y);
  m = Math.min(Math.max(m, ms[0]), ms[ms.length - 1]);
  const ds = dayListFor(y, m);
  d = Math.min(Math.max(d, ds[0]), ds[ds.length - 1]);
  targetDate.value = `${y}-${pad2(m)}-${pad2(d)}`;
}

// 点击大数字直接键入体重（与记录页同款交互），松手/确定后刻度尺跟着滑过去
const curEditing = ref(false);
const curInput = ref("");
const goalEditing = ref(false);
const goalInput = ref("");
function startCurEdit() {
  curInput.value = curW.value != null ? String(curW.value) : "";
  curEditing.value = true;
}
function commitCur() {
  if (!curEditing.value) return;
  const v = Number(curInput.value);
  if (Number.isFinite(v) && v > 0) curW.value = clampWeight(v);
  curEditing.value = false;
}
function startGoalEdit() {
  goalInput.value = goalW.value != null ? String(goalW.value) : "";
  goalEditing.value = true;
}
function commitGoal() {
  if (!goalEditing.value) return;
  const v = Number(goalInput.value);
  if (Number.isFinite(v) && v > 0) goalW.value = clampWeight(v);
  goalEditing.value = false;
}

const curText = computed(() => (curW.value != null ? curW.value.toFixed(1) : ""));
const goalText = computed(() => (goalW.value != null ? goalW.value.toFixed(1) : ""));

function clampWeight(v) {
  // 与刻度尺量程一致：下限 60 斤 / 30 公斤，上限 600 斤 / 300 公斤（防手滑到离谱值）
  const min = rulerMinVal.value;
  const max = isJin.value ? 600 : 300;
  return Math.min(Math.max(Math.round(v * 10) / 10, min), max);
}
function dropBy(d) {
  if (curW.value == null) return;
  goalW.value = clampWeight(curW.value - d);
}

const remainDisp = computed(() => (curW.value != null && goalW.value != null ? Math.max(0, curW.value - goalW.value) : 0));
const remainText = computed(() => remainDisp.value.toFixed(1));
const goalInvalid = computed(() => curW.value != null && goalW.value != null && goalW.value >= curW.value);
const perMonthText = computed(() => (remainDisp.value / months.value).toFixed(2));
const weeklyDisp = computed(() => remainDisp.value / (days.value / 7));
const weeklyText = computed(() => weeklyDisp.value.toFixed(2));

// 每日缺口 = 需减重(kg) × 7700 ÷ 天数；夹在 200~500，超出即按最快节奏并提示
const needDeficit = computed(() => {
  const kg = remainDisp.value / unitFactor.value;
  return Math.round((kg * 7700) / days.value);
});
const deficit = computed(() => Math.min(500, Math.max(200, needDeficit.value)));
const tooFast = computed(() => {
  if (!curW.value || !weeklyDisp.value) return false;
  return weeklyDisp.value / curW.value > 0.01; // 每周掉重超过体重 1%
});
const weeklyKgText = computed(() => (weeklyDisp.value / unitFactor.value).toFixed(2));
const planSubText = computed(() => {
  const base = `每日热量缺口约 ${deficit.value} 千卡`;
  if (needDeficit.value > 500) return `${base} · 预期偏快，已按最快节奏（500 千卡）测算`;
  if (needDeficit.value < 200) return `${base} · 预期很宽松，已按最慢节奏（200 千卡）测算`;
  return tooFast.value ? `${base} · 每周 ${weeklyKgText.value} 公斤偏快，注意别掉太快` : `${base} · 节奏健康，可持续`;
});

async function save() {
  if (curW.value == null) {
    return uni.showToast({ title: "请先在刻度尺上设置当前体重", icon: "none" });
  }
  if (goalW.value == null) {
    return uni.showToast({ title: "请先在刻度尺上设置目标体重", icon: "none" });
  }
  if (goalInvalid.value) {
    return uni.showToast({ title: "目标要低于当前体重", icon: "none" });
  }
  saving.value = true;
  try {
    await user.ensureLogin();
    await user.saveGoal({
      start_weight: weightToKg(String(curW.value)),
      target_weight: weightToKg(String(goalW.value)),
      daily_deficit: deficit.value,
      target_date: targetDate.value,
    });
    // 第一次设目标且从没记过体重：把设置的当前体重自动补一条体重记录，
    // 记录页/目标页的「当前体重」从此有真实数据（失败不阻断目标保存）
    if (lastRecordKg.value == null) {
      try {
        await recordApi.addWeight({
          record_date: todayStr,
          weight_kg: weightToKg(String(curW.value)),
        });
      } catch (e) {
        console.error("自动补记初始体重失败", e);
      }
    }
    uni.showToast({ title: "目标已保存", icon: "success" });
    setTimeout(() => {
      // 上一页就是目标页 → 直接回退（目标页 onShow 会重拉数据）；否则跳转过去
      const pages = typeof getCurrentPages === "function" ? getCurrentPages() : [];
      const prev = pages[pages.length - 2];
      const prevRoute = prev && (prev.route || prev.$page && prev.$page.path) ? String(prev.route || (prev.$page && prev.$page.path)) : "";
      if (prevRoute && prevRoute.indexOf("profile/goal") >= 0) {
        uni.navigateBack();
      } else {
        uni.redirectTo({ url: "/pages/profile/goal" });
      }
    }, 500);
  } catch (e) {
    console.error(e);
    uni.showToast({ title: "保存失败，请重试", icon: "none" });
  } finally {
    saving.value = false;
  }
}

onMounted(async () => {
  try {
    await user.ensureLogin();
    const [g, weights] = await Promise.all([
      authApi.getGoal().catch(() => null),
      recordApi.listWeight({ start: "2000-01-01", end: todayStr }).catch(() => []),
    ]);
    const asc = (weights || []).slice().sort((a, b) => (a.record_date < b.record_date ? -1 : 1));
    if (asc.length) lastRecordKg.value = Number(asc[asc.length - 1].weight_kg);
    // 当前体重：有记录取最新一条；新用户没记录 → null（大字显示「请设置」）
    if (asc.length) {
      curW.value = clampWeight(weightFromKg(lastRecordKg.value));
    } else {
      curW.value = null;
    }
    // 目标体重：沿用已保存的目标；没存过 → null（大字显示「请设置」）
    const targetKg = g && g.target_weight != null ? Number(g.target_weight) : null;
    goalW.value = targetKg != null ? clampWeight(weightFromKg(targetKg)) : null;
    // 已存过目标：直接沿用上次选的达成日期（超出滚轮范围/过期则回落到默认约 3 个月后）
    if (g && g.target_date) {
      const saved = String(g.target_date);
      const maxStr = `${curY + 2}-12-31`;
      if (toMs(saved) > toMs(todayStr)) {
        targetDate.value = saved > maxStr ? maxStr : saved;
      }
    }
  } catch (e) {
    console.error(e);
  }
});
</script>

<style scoped lang="scss">
.page {
  --goal-blue: #0052d9;
  --goal-blue-deep: #00439b;
  --goal-blue-soft: #f2f3ff;
  min-height: 100vh;
  padding: 20rpx 0 0;
  background: var(--bg);
}
/* 卡片边距与「我的」页一致：两侧 24rpx、内边距 31rpx、56rpx 圆角 */
.card {
  background: var(--surface);
  border: 2rpx solid var(--line);
  border-radius: 56rpx;
  padding: 31rpx;
  margin: 0 24rpx 20rpx;
  box-shadow: 0 32rpx 84rpx var(--color-text-alpha-0-06);
}
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20rpx;
}
.head-l { display: flex; align-items: center; gap: 16rpx; min-width: 0; }
.head-ico {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  /* 三张卡图标色各自独立，不统一 */
  &.ico-green { background: var(--brand-tint); }
  &.ico-blue { background: var(--goal-blue-soft); }
  &.ico-amber { background: var(--amber-tint); }
}
.card-title { font-size: 30rpx; font-weight: 700; color: var(--ink); }
.head-hint { font-size: 21rpx; color: var(--ink-3); flex-shrink: 0; }

.big-row { display: flex; align-items: baseline; gap: 10rpx; }
.big {
  font-size: 76rpx;
  font-weight: 700;
  letter-spacing: -3rpx;
  color: var(--ink);
  line-height: 1.05;
}
.big-unit { font-size: 24rpx; font-weight: 600; color: var(--ink-2); }
.big-input {
  width: 320rpx;
  height: 92rpx;
  box-sizing: border-box;
  padding: 0 26rpx;
  border-radius: 22rpx;
  background: var(--surface-2);
  font-size: 56rpx;
  font-weight: 700;
  color: var(--ink);
}
.big-placeholder {
  font-size: 40rpx;
  font-weight: 600;
  color: var(--ink-3);
  line-height: 1.2;
}

.ruler-help {
  display: block;
  margin-top: 16rpx;
  text-align: center;
  font-size: 20rpx;
  font-weight: 600;
  color: var(--ink-3);
}

.quick {
  display: flex;
  align-items: center;
  gap: 16rpx;
  margin-top: 18rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid var(--line);
}
.quick-lab { font-size: 21rpx; color: var(--ink-3); flex-shrink: 0; }
.quick-row { display: flex; gap: 12rpx; flex: 1; min-width: 0; }
.quick-chip {
  padding: 10rpx 22rpx;
  border-radius: 999rpx;
  background: var(--surface-2);
  font-size: 22rpx;
  font-weight: 600;
  color: var(--ink-2);
  &.on { background: var(--goal-blue-soft); color: var(--goal-blue-deep); }
}
.chip-hover { opacity: 0.85; }
.warn { display: block; margin-top: 16rpx; font-size: 22rpx; color: var(--danger); }

/* 预期时长：年/月/日 三列点选（scroll-view 滚动无声，替代系统滚轮的哒哒声） */
.dpv-title {
  text-align: center;
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
  padding: 8rpx 0 12rpx;
}
.dpv-cols {
  display: flex;
  gap: 16rpx;
}
.dp-col {
  flex: 1;
  min-width: 0;
  height: 420rpx;
  box-sizing: border-box;
  padding: 66rpx 0;
  background: var(--surface-2);
  border-radius: 24rpx;
}
.dp-item {
  height: 88rpx;
  line-height: 88rpx;
  text-align: center;
  margin: 0 8rpx;
  border-radius: 20rpx;
}
.dp-txt { font-size: 28rpx; font-weight: 600; color: var(--ink-3); }
.dp-item.on { background: #fff; }
.dp-item.on .dp-txt { font-size: 32rpx; font-weight: 700; color: var(--ink); }
.dur-sum { margin-top: 20rpx; text-align: center; padding-bottom: 8rpx; }
.dur-sum-main { font-size: 30rpx; font-weight: 700; color: var(--ink); }
.dur-sum-em { font-size: 44rpx; color: var(--ink); }
.dur-sum-sub { display: block; margin-top: 10rpx; font-size: 25rpx; color: var(--ink-2); }

/* 节奏结论 */
.plan {
  background: var(--brand-tint);
  border-color: transparent;
}
.plan-main {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: var(--brand-deep);
}
.plan-sep { padding: 0 10rpx; color: var(--ink-3); font-weight: 400; }
.plan-sub { display: block; margin-top: 10rpx; font-size: 22rpx; color: var(--ink-2); line-height: 1.5; }

.disclaimer {
  text-align: center;
  font-size: 20rpx;
  color: var(--ink-3);
  padding: 4rpx 0 8rpx;
}

.bottom {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 20;
  padding: 24rpx 24rpx calc(24rpx + env(safe-area-inset-bottom));
  background: linear-gradient(180deg, rgba(247, 249, 248, 0), rgba(247, 249, 248, 0.94) 30%, #f7f9f8 62%);
}
.save {
  width: 100%;
  height: 104rpx;
  line-height: 104rpx;
  border: none;
  border-radius: 34rpx;
  background: var(--brand-600);
  color: #fff;
  font-size: 31rpx;
  font-weight: 700;
  box-shadow: 0 20rpx 48rpx var(--color-primary-alpha-0-22);
  &::after { display: none; }
}
.save-hover { transform: translateY(2rpx); opacity: 0.92; }
.bottom-safe { height: calc(140rpx + env(safe-area-inset-bottom)); }
</style>
