<template>
<page-meta background-text-style="dark" background-color="#F5F7F6" background-color-top="#E8F6F0" background-color-bottom="#F5F7F6" page-style="background-color:#F5F7F6"><navigation-bar title="设定减重目标" front-color="#000000" background-color="#E8F6F0" /></page-meta>
  <view class="page">
    <!-- 1. 当前体重（初始体重） -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <view class="head-ico ico-green"><AppIcon name="scale" size="32" color="#31A47C" /></view>
          <text class="card-title">当前体重</text>
        </view>
        <text class="head-tip">点击数字可输入</text>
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
          <view class="head-ico ico-blue"><AppIcon name="target" size="32" color="#4A8CE8" /></view>
          <text class="card-title">目标体重</text>
        </view>
        <text class="head-tip">点击数字可输入</text>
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
    <view class="card duration-card">
      <view class="card-head">
        <view class="head-l">
          <view class="head-ico ico-amber"><AppIcon name="calendar" size="32" color="#E88B3A" /></view>
          <text class="card-title">预期时长</text>
        </view>
        <text class="head-hint num">距今天 {{ daysText }} 天</text>
      </view>
      <view class="dpv-title">您预期达成时间是？</view>
      <view class="dpv-cols">
        <scroll-view class="dp-col" scroll-y :show-scrollbar="false" :scroll-top="yearScrollTop" scroll-with-animation aria-label="选择年份" @scroll="onDateScroll('y', $event)">
          <view class="dp-spacer" />
          <view
            v-for="y in yearList"
            :key="'y' + y"
            class="dp-item"
            :class="{ on: y === selY }"
            @click="pickDate('y', y)"
          ><text class="dp-txt num">{{ y }} 年</text></view>
          <view class="dp-spacer" />
        </scroll-view>
        <scroll-view class="dp-col" scroll-y :show-scrollbar="false" :scroll-top="monthScrollTop" scroll-with-animation aria-label="选择月份" @scroll="onDateScroll('m', $event)">
          <view class="dp-spacer" />
          <view
            v-for="m in monthList"
            :key="'m' + m"
            class="dp-item"
            :class="{ on: m === selM }"
            @click="pickDate('m', m)"
          ><text class="dp-txt num">{{ m }} 月</text></view>
          <view class="dp-spacer" />
        </scroll-view>
        <scroll-view class="dp-col" scroll-y :show-scrollbar="false" :scroll-top="dayScrollTop" scroll-with-animation aria-label="选择日期" @scroll="onDateScroll('d', $event)">
          <view class="dp-spacer" />
          <view
            v-for="d in dayList"
            :key="'d' + d"
            class="dp-item"
            :class="{ on: d === selD }"
            @click="pickDate('d', d)"
          ><text class="dp-txt num">{{ d }} 日</text></view>
          <view class="dp-spacer" />
        </scroll-view>
      </view>
      <view class="dur-sum">
        <text class="dur-sum-main">大约需 <text class="dur-sum-em num">{{ monthsText }}</text> 个月</text>
        <text class="dur-sum-sub">平均每月大约需减重 {{ perMonthText }} {{ weightUnitLabel }}</text>
      </view>
    </view>

    <!-- 节奏结论 -->
    <view class="card plan">
      <view class="plan-ico"><AppIcon name="sparkles" size="28" color="#248866" /></view>
      <text class="plan-main num">需减 {{ remainText }} {{ weightUnitLabel }}<text class="plan-sep">·</text>每周 -{{ weeklyText }} {{ weightUnitLabel }}</text>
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
import { computed, ref, onMounted, nextTick } from "vue";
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
const maxTargetDate = `${curY + 2}-12-31`;
const pad2 = (n) => String(n).padStart(2, "0");
const yearList = [curY, curY + 1, curY + 2];
const selY = computed(() => Number(targetDate.value.slice(0, 4)));
const selM = computed(() => Number(targetDate.value.slice(5, 7)));
const selD = computed(() => Number(targetDate.value.slice(8, 10)));
function monthListFor(y) {
  const start = y === curY ? curM : 1;
  return Array.from({ length: 13 - start }, (_, i) => start + i);
}
function dayListFor(y, m) {
  const start = y === curY && m === curM ? curD : 1;
  return Array.from({ length: daysInMonth(y, m) - start + 1 }, (_, i) => start + i);
}
const monthList = computed(() => monthListFor(selY.value));
const dayList = computed(() => dayListFor(selY.value, selM.value));
const rowPx = () => (typeof uni !== "undefined" && uni.upx2px ? uni.upx2px(72) : 36);
// 滚动位置与选中值分离：实时改日期时不反向写入 scroll-top，避免拖动被拉回。
const yearScrollTop = ref(Math.max(0, yearList.indexOf(selY.value)) * rowPx());
const monthScrollTop = ref(Math.max(0, monthList.value.indexOf(selM.value)) * rowPx());
const dayScrollTop = ref(Math.max(0, dayList.value.indexOf(selD.value)) * rowPx());
function syncDateScrollTops() {
  yearScrollTop.value = Math.max(0, yearList.indexOf(selY.value)) * rowPx();
  monthScrollTop.value = Math.max(0, monthList.value.indexOf(selM.value)) * rowPx();
  dayScrollTop.value = Math.max(0, dayList.value.indexOf(selD.value)) * rowPx();
}
function pickDate(kind, value, syncScroll = true) {
  let y = selY.value;
  let m = selM.value;
  let d = selD.value;
  if (kind === "y") y = value;
  if (kind === "m") m = value;
  if (kind === "d") d = value;
  const monthsForYear = monthListFor(y);
  m = Math.min(Math.max(m, monthsForYear[0]), monthsForYear[monthsForYear.length - 1]);
  const daysForMonth = dayListFor(y, m);
  d = Math.min(Math.max(d, daysForMonth[0]), daysForMonth[daysForMonth.length - 1]);
  targetDate.value = `${y}-${pad2(m)}-${pad2(d)}`;
  if (syncScroll) nextTick(syncDateScrollTops);
}

// 滚动过程中实时计算中间行；跨过半行即更新选中日期与下方测算结果。
function onDateScroll(kind, event) {
  const scrollTop = Number(event?.detail?.scrollTop) || 0;
  const list = kind === "y" ? yearList : kind === "m" ? monthList.value : dayList.value;
  if (!list.length) return;
  const index = Math.min(list.length - 1, Math.max(0, Math.round(scrollTop / rowPx())));
  const value = list[index];
  const selected = kind === "y" ? selY.value : kind === "m" ? selM.value : selD.value;
  if (value !== selected) pickDate(kind, value, false);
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
      if (toMs(saved) > toMs(todayStr)) {
        targetDate.value = saved > maxTargetDate ? maxTargetDate : saved;
      }
    }
  } catch (e) {
    console.error(e);
  }
  await nextTick();
  syncDateScrollTops();
});
</script>

<style scoped lang="scss">
.page {
  --goal-blue: #4a8ce8;
  --goal-blue-deep: #2c6cc7;
  --goal-blue-soft: #eef5ff;
  min-height: 100vh;
  padding: 16rpx 0 0;
  background: linear-gradient(180deg, #e8f6f0 0%, #f1f8f5 200rpx, #f5f7f6 420rpx);
}
.card {
  background: #ffffff;
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  border-radius: 32rpx;
  padding: 28rpx;
  margin: 0 28rpx 24rpx;
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);
}
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-bottom: 20rpx;
}
.head-l { display: flex; align-items: center; gap: 14rpx; min-width: 0; }
.head-ico {
  width: 52rpx;
  height: 52rpx;
  border-radius: 16rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: inset 0 2rpx 4rpx rgba(255, 255, 255, 0.85);
  &.ico-green {
    background: linear-gradient(145deg, #e9f9f3 0%, #d2f2e6 100%);
    border: 1rpx solid rgba(49, 164, 124, 0.16);
  }
  &.ico-blue {
    background: linear-gradient(145deg, #eef5ff 0%, #dceaff 100%);
    border: 1rpx solid rgba(74, 140, 232, 0.16);
  }
  &.ico-amber {
    background: linear-gradient(145deg, #fff5eb 0%, #ffe6ce 100%);
    border: 1rpx solid rgba(232, 139, 58, 0.16);
  }
}
.card-title { font-size: 30rpx; font-weight: 700; color: var(--ink); }
.head-tip { font-size: 22rpx; color: var(--ink-3); flex-shrink: 0; }
.head-hint {
  font-size: 22rpx;
  font-weight: 600;
  color: #d07b28;
  background: #fff3e4;
  padding: 6rpx 16rpx;
  border-radius: 999rpx;
  flex-shrink: 0;
}

.big-row { display: flex; align-items: baseline; justify-content: center; gap: 10rpx; margin-bottom: 8rpx; }
.big {
  font-size: 68rpx;
  font-weight: 800;
  letter-spacing: -2rpx;
  color: var(--ink);
  line-height: 1.08;
}
.big-unit { font-size: 26rpx; font-weight: 600; color: var(--ink-2); }
.big-input {
  width: 300rpx;
  height: 88rpx;
  box-sizing: border-box;
  padding: 0 24rpx;
  border-radius: 22rpx;
  background: #f4f7f6;
  font-size: 52rpx;
  font-weight: 700;
  color: var(--ink);
  text-align: center;
}
.big-placeholder {
  font-size: 38rpx;
  font-weight: 600;
  color: var(--ink-3);
  line-height: 1.2;
}

.ruler-help {
  display: block;
  margin-top: 14rpx;
  text-align: center;
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
}

.quick {
  display: flex;
  align-items: center;
  gap: 16rpx;
  margin-top: 20rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid #edf2f0;
}
.quick-lab { font-size: 22rpx; color: var(--ink-3); flex-shrink: 0; font-weight: 500; }
.quick-row { display: flex; gap: 12rpx; flex: 1; min-width: 0; }
.quick-chip {
  padding: 10rpx 22rpx;
  border-radius: 999rpx;
  background: #f4f7f6;
  border: 1rpx solid transparent;
  font-size: 23rpx;
  font-weight: 600;
  color: var(--ink-2);
  &.on {
    background: #eef5ff;
    border-color: rgba(74, 140, 232, 0.25);
    color: #2c6cc7;
  }
}
.chip-hover { opacity: 0.85; }
.warn { display: block; margin-top: 16rpx; font-size: 23rpx; font-weight: 600; color: var(--danger); }

/* 预期时长：五行滚轮；保留 scroll-view 以避免系统滚轮声音 */
.duration-card {
  padding-bottom: 32rpx;
  overflow: hidden;
}
.dpv-title {
  text-align: center;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink-2);
  padding: 6rpx 0 20rpx;
}
.dpv-cols {
  position: relative;
  display: flex;
  gap: 0;
  overflow: hidden;
  background: #ffffff;
}
.dpv-cols::before,
.dpv-cols::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  z-index: 2;
  height: 96rpx;
  pointer-events: none;
}
.dpv-cols::before {
  top: 0;
  background: linear-gradient(180deg, #ffffff 12%, rgba(255, 255, 255, 0));
}
.dpv-cols::after {
  bottom: 0;
  background: linear-gradient(0deg, #ffffff 12%, rgba(255, 255, 255, 0));
}
.dp-col {
  flex: 1;
  min-width: 0;
  height: 360rpx;
  background: transparent;
  scrollbar-width: none;
  -ms-overflow-style: none;
}
.dp-col::-webkit-scrollbar,
.dp-col ::-webkit-scrollbar {
  display: none;
  width: 0;
  height: 0;
  color: transparent;
}
.dp-spacer { height: 144rpx; }
.dp-item {
  height: 72rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
.dp-txt {
  font-size: 28rpx;
  font-weight: 500;
  color: var(--ink-3);
  opacity: 0.45;
}
.dp-item.on {
  background: transparent;
  box-shadow: none;
}
.dp-item.on .dp-txt {
  font-size: 36rpx;
  font-weight: 700;
  color: var(--ink);
  opacity: 1;
}
.dur-sum {
  margin-top: 28rpx;
  text-align: center;
  padding: 20rpx 20rpx 18rpx;
  border-radius: 22rpx;
  background: #f6f9f8;
}
.dur-sum-main { font-size: 30rpx; font-weight: 700; color: var(--ink); }
.dur-sum-em { font-size: 42rpx; font-weight: 800; color: #248866; }
.dur-sum-sub { display: block; margin-top: 8rpx; font-size: 23rpx; color: var(--ink-2); }

/* 节奏结论 */
.plan {
  display: flex;
  align-items: center;
  gap: 14rpx;
  padding: 24rpx 28rpx;
  background: linear-gradient(135deg, #ebf9f3 0%, #e1f5ec 100%);
  border: 1rpx solid rgba(49, 164, 124, 0.14);
  box-shadow: none;
}
.plan-ico {
  width: 48rpx;
  height: 48rpx;
  border-radius: 50%;
  background: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.plan-main {
  flex: 1;
  min-width: 0;
  font-size: 28rpx;
  font-weight: 700;
  color: #1f7457;
}
.plan-sep { padding: 0 10rpx; color: rgba(31, 116, 87, 0.45); font-weight: 400; }
.disclaimer {
  text-align: center;
  font-size: 22rpx;
  color: var(--ink-3);
  padding: 4rpx 0 12rpx;
}

.bottom {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 20;
  padding: 20rpx 28rpx calc(22rpx + env(safe-area-inset-bottom));
  background: rgba(255, 255, 255, 0.94);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border-top: 1rpx solid rgba(24, 33, 30, 0.05);
  border-radius: 32rpx 32rpx 0 0;
  box-shadow: 0 -6rpx 24rpx rgba(24, 33, 30, 0.05);
}
.save {
  width: 100%;
  height: 92rpx;
  line-height: 92rpx;
  border: none;
  border-radius: 999rpx;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: #ffffff;
  font-size: 28rpx;
  font-weight: 700;
  box-shadow: 0 10rpx 24rpx rgba(49, 164, 124, 0.3);
  &::after { display: none; }
}
.save-hover { transform: scale(0.99); opacity: 0.92; }
.bottom-safe { height: calc(160rpx + env(safe-area-inset-bottom)); }
</style>
