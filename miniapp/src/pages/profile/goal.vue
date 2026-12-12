<template>
<page-meta background-text-style="dark" background-color="#F5F7F6" background-color-top="#E8F6F0" background-color-bottom="#F5F7F6" page-style="background-color:#F5F7F6"><navigation-bar title="减重目标" front-color="#000000" background-color="#E8F6F0" /></page-meta>
  <view class="page">
    <!-- 空状态：还没设定目标 -->
    <view v-if="stage === 'empty'" class="empty">
      <view class="empty-ico">
        <view class="empty-ico-ring"><AppIcon name="flag" size="64" color="#31A47C" /></view>
      </view>
      <text class="empty-title">还没有减重目标</text>
      <text class="empty-desc">设定目标和体重节奏，就能看到每天可以吃多少</text>
      <view class="empty-list">
        <text class="empty-list-head">设定后你将会得到</text>
        <view class="empty-item"><view class="empty-check"><AppIcon name="check" size="24" color="#31A47C" /></view><text>每日热量预算，吃多少心里有数</text></view>
        <view class="empty-item"><view class="empty-check"><AppIcon name="check" size="24" color="#31A47C" /></view><text>距离目标的剩余天数</text></view>
        <view class="empty-item"><view class="empty-check"><AppIcon name="check" size="24" color="#31A47C" /></view><text>体重变化的进度追踪</text></view>
      </view>
      <button class="cta hit" hover-class="cta-hover" @click="goSetup">开始设定</button>
    </view>

    <block v-else>
      <!-- A. 减重进度主卡 -->
      <view class="hero">
        <view class="hero-head">
          <view class="head-l">
            <view class="icon-badge goal"><AppIcon name="flag" size="32" color="#31A47C" /></view>
            <text class="hero-title">减重进度</text>
          </view>
          <view class="hero-pill" :class="{ done: stage === 'done' }">{{ stage === "done" ? "已达成" : "进行中" }}</view>
        </view>

        <!-- 已达成：庆祝态 -->
        <block v-if="stage === 'done'">
          <view class="done-wrap">
            <view class="done-ring">
              <view class="done-hole"><AppIcon name="trophy" size="56" color="#31A47C" /></view>
            </view>
            <text class="done-title">目标达成</text>
            <text class="done-sub">共减重 {{ lostText }} {{ weightUnitLabel }}</text>
            <view class="done-rows">
              <view class="done-row"><text class="k">开始体重</text><text class="v num">{{ dStartText }} {{ weightUnitLabel }}</text></view>
              <view class="done-row"><text class="k">当前体重</text><text class="v num">{{ dCurrentText }} {{ weightUnitLabel }}</text></view>
              <view class="done-row"><text class="k">目标体重</text><text class="v num">{{ dGoalText }} {{ weightUnitLabel }}</text></view>
            </view>
            <button class="cta hit" hover-class="cta-hover" @click="goSetup">设定新目标</button>
            <view class="ghost hit" hover-class="ghost-hover" @click="goBack">暂不调整</view>
          </view>
        </block>

        <!-- 进行中 -->
        <block v-else>
          <!-- 时间维度：倒计时 + 周进度（品牌绿） -->
          <view class="timebar">
            <view class="time-ico"><AppIcon name="calendar-week" size="32" color="#31A47C" /></view>
            <text class="time-label">距离目标达成</text>
            <view class="time-right">
              <text class="time-num num">{{ daysLeftText }}</text>
              <text class="time-unit">天</text>
            </view>
          </view>
          <view class="wkbar">
            <text class="wk-label">第 {{ currentWeek }} 周</text>
            <view class="wk-track"><view class="wk-fill" :style="{ width: weekPct + '%' }" /></view>
            <text class="wk-label">共 {{ weeks }} 周</text>
          </view>

          <!-- 进度维度：圆环只突出剩余目标 -->
          <view class="ring-row">
            <view class="ring" :style="{ background: ringBg }">
              <view class="ring-hole">
                <text class="ring-cap">还需减重</text>
                <view class="ring-num-line">
                  <text class="ring-num num">{{ remainText }}</text>
                  <text class="ring-num-unit">{{ weightUnitLabel }}</text>
                </view>
                <text class="ring-pct num">已完成 {{ pct }}%</text>
              </view>
            </view>
          </view>

          <!-- 2×2 数据格 -->
          <view class="grid2">
            <view class="g-row">
              <view class="g-cell">
                <text class="g-k">初始体重</text>
                <view class="g-value"><text class="g-v num">{{ dStartText }}</text><text class="g-unit">{{ weightUnitLabel }}</text></view>
              </view>
              <view class="g-cell">
                <text class="g-k">当前体重</text>
                <view class="g-value"><text class="g-v num">{{ dCurrentText }}</text><text class="g-unit">{{ weightUnitLabel }}</text></view>
              </view>
            </view>
            <view class="g-row">
              <view class="g-cell">
                <text class="g-k">累计减重</text>
                <view class="g-value"><text class="g-v lost num">{{ lostText }}</text><text class="g-unit">{{ weightUnitLabel }}</text></view>
              </view>
              <view class="g-cell">
                <text class="g-k">目标体重</text>
                <view class="g-value"><text class="g-v goal num">{{ dGoalText }}</text><text class="g-unit">{{ weightUnitLabel }}</text></view>
              </view>
            </view>
          </view>
        </block>
      </view>

      <view v-if="stage === 'active'" class="advice">
        <view class="advice-cell">
          <view class="advice-hd">
            <view class="advice-ico food"><AppIcon name="rice-bowl" size="26" color="#E88B3A" /></view>
            <text class="advice-k">建议每日摄入</text>
          </view>
          <view class="advice-line"><text class="advice-v num">{{ intakeText }}</text><text class="advice-u">千卡</text></view>
        </view>
        <view class="advice-cell">
          <view class="advice-hd">
            <view class="advice-ico exercise"><AppIcon name="run" size="26" color="#4A8CE8" /></view>
            <text class="advice-k">建议每日消耗</text>
          </view>
          <view class="advice-line"><text class="advice-v num">{{ exerciseText }}</text><text class="advice-u">千卡</text></view>
        </view>
      </view>

      <!-- 重新设定 -->
      <view v-if="stage === 'active'" class="reset-row">
        <button class="reset-btn hit" hover-class="reset-btn-hover" @click="goSetup">重新设定目标</button>
      </view>
    </block>
  </view>
</template>

<script setup>
import { computed, ref, onMounted } from "vue";
import { onShow } from "@dcloudio/uni-app";
import { authApi, recordApi, statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { today } from "@/utils/date";
import { isJin, weightUnitLabel } from "@/utils/weight-unit";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
const todayStr = today();

// 每周掉重 = 每日缺口 × 7 ÷ 7700（1kg 脂肪 ≈ 7700 kcal）；缺口来自设定页，本页只读
function weeklyByKcal(kcal) {
  return (kcal * 7) / 7700 * unitFactor.value;
}

const form = ref({ target_date: "", daily_deficit: 300 });
const startWeightKg = ref(null); // 起始体重（kg）：目标里存过的，没填过则取第一条记录
const weightsKg = ref([]); // 全部体重记录（升序，kg）
const hasSavedGoal = ref(false); // 后端是否存过目标体重：决定是否走「设定页」引导
const planData = ref(null); // /stats/plan：daily_budget / tdee / predict_date 等测算结果

const unitFactor = computed(() => (isJin.value ? 2 : 1)); // kg → 展示单位
const dCurrent = computed(() => {
  const list = weightsKg.value;
  if (list.length) return Number(list[list.length - 1].weight_kg) * unitFactor.value;
  // 还没记过体重：用设定目标时的「初始体重」当当前体重，倒计时/进度/缺口才有意义
  return startWeightKg.value != null ? Number(startWeightKg.value) * unitFactor.value : null;
});
const dStart = computed(() => {
  if (startWeightKg.value != null) return Number(startWeightKg.value) * unitFactor.value;
  const list = weightsKg.value;
  return list.length ? Number(list[0].weight_kg) * unitFactor.value : null;
});
// 目标体重（展示单位）：步进器维护；没存过目标时默认「当前 - 10 斤（或 5kg）」
const dGoal = ref(null);
const dGoalText = computed(() => (dGoal.value != null ? dGoal.value.toFixed(1) : "--"));
const dCurrentText = computed(() => (dCurrent.value != null ? dCurrent.value.toFixed(1) : "--"));
const dStartText = computed(() => (dStart.value != null ? dStart.value.toFixed(1) : "--"));

const remain = computed(() => {
  if (dCurrent.value == null || dGoal.value == null) return 0;
  return Math.max(0, dCurrent.value - dGoal.value);
});
const weekly = computed(() => weeklyByKcal(form.value.daily_deficit)); // 每周掉重（展示单位）
const weeks = computed(() => (remain.value <= 0 ? 0 : Math.max(1, Math.ceil(remain.value / weekly.value))));
const lostText = computed(() => {
  if (dStart.value == null || dCurrent.value == null) return "--";
  return Math.max(0, dStart.value - dCurrent.value).toFixed(1);
});

// 页面三态：empty（没存过目标）/ active（进行中）/ done（已达成）
const stage = computed(() => {
  if (!hasSavedGoal.value) return "empty";
  if (dCurrent.value != null && dGoal.value != null && remain.value <= 0) return "done";
  return "active";
});

// 进度：开始 → 现在 / 开始 → 目标，封顶 0~100
const pct = computed(() => {
  if (dStart.value == null || dGoal.value == null || dCurrent.value == null) return 0;
  const total = dStart.value - dGoal.value;
  if (total <= 0) return 0;
  return Math.round(Math.max(0, Math.min(1, (dStart.value - dCurrent.value) / total)) * 100);
});

function goSetup() {
  uni.navigateTo({ url: "/pages/profile/goal-setup" });
}
function goBack() {
  uni.navigateBack();
}

// 预计完成：自设日期 > /stats/plan 按真实掉重速率预测 > 按当前节奏从今天往后推
const etaDate = computed(() => {
  if (form.value.target_date) return form.value.target_date;
  const predicted = planData.value && planData.value.predict_date ? String(planData.value.predict_date) : "";
  if (predicted && !Number.isNaN(new Date(predicted.replace(/-/g, "/")).getTime())) return predicted;
  const d = new Date(todayStr.replace(/-/g, "/"));
  d.setDate(d.getDate() + weeks.value * 7);
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
});

// 倒计时（时间维度）：今天 → 预计/自设达成日
const daysLeft = computed(() => {
  if (dCurrent.value == null || dGoal.value == null || remain.value <= 0) return null;
  const d = new Date(etaDate.value.replace(/-/g, "/"));
  const t = new Date(todayStr.replace(/-/g, "/"));
  if (Number.isNaN(d.getTime())) return null;
  return Math.max(0, Math.ceil((d.getTime() - t.getTime()) / 86400000));
});
const daysLeftText = computed(() => (daysLeft.value == null ? "--" : String(daysLeft.value)));

// 周进度：第几周按第一条体重记录起算，封顶在总周数内
const currentWeek = computed(() => {
  const first = weightsKg.value.length ? weightsKg.value[0].record_date : null;
  if (!first || weeks.value <= 0) return 1;
  const t = new Date(todayStr.replace(/-/g, "/"));
  const f = new Date(String(first).replace(/-/g, "/"));
  if (Number.isNaN(f.getTime())) return 1;
  const days = Math.floor((t.getTime() - f.getTime()) / 86400000);
  return Math.min(Math.max(Math.floor(days / 7) + 1, 1), weeks.value);
});
const weekPct = computed(() => (weeks.value > 0 ? Math.min(100, Math.round((currentWeek.value / weeks.value) * 100)) : 0));

// 270° 开放式进度环：底部保留 90° 缺口，贴近参考图的轻量仪表盘。
const ringBg = computed(() => {
  const sweep = Math.max(0, Math.min(100, pct.value)) * 2.7;
  if (sweep <= 135) {
    return `conic-gradient(var(--brand-tint) 0deg 135deg, transparent 135deg 225deg, var(--brand-600) 225deg ${225 + sweep}deg, var(--brand-tint) ${225 + sweep}deg 360deg)`;
  }
  return `conic-gradient(var(--brand-600) 0deg ${sweep - 135}deg, var(--brand-tint) ${sweep - 135}deg 135deg, transparent 135deg 225deg, var(--brand-600) 225deg 360deg)`;
});
const remainText = computed(() => remain.value.toFixed(1));
const intakeText = computed(() => {
  const value = planData.value?.daily_budget;
  return value == null ? "--" : Math.round(Number(value)).toLocaleString("en-US");
});
const exerciseText = computed(() => {
  const value = planData.value?.tdee;
  return value == null ? "--" : Math.max(200, Math.round((Number(value) * 0.2) / 10) * 10).toLocaleString("en-US");
});

let loaded = false;

async function load() {
  try {
    await user.ensureLogin();
    const [g, weights, plan] = await Promise.all([
      authApi.getGoal().catch(() => null),
      recordApi.listWeight({ start: "2000-01-01", end: todayStr }).catch(() => []),
      statsApi.plan().catch(() => null),
    ]);
    const asc = (weights || []).slice().sort((a, b) => (a.record_date < b.record_date ? -1 : 1));
    weightsKg.value = asc;
    planData.value = plan;
    if (g) {
      startWeightKg.value = g.start_weight != null ? Number(g.start_weight) : null;
      form.value.target_date = g.target_date || "";
      const deficit = Number(g.daily_deficit);
      // 设定页可能算出 200~500 之间的任意值：不是三档就保留原值（只做边界收敛）
      if (Number.isFinite(deficit) && deficit > 0) {
        form.value.daily_deficit = Math.min(500, Math.max(200, Math.round(deficit)));
      }
      if (g.target_weight != null) {
        dGoal.value = Number(g.target_weight) * unitFactor.value;
        hasSavedGoal.value = true;
      }
    }
    // 没存过目标体重 → 用「当前 - 10 斤（或 5kg）」当起点，给步进器一个可调的初值
    if (dGoal.value == null && dCurrent.value != null) {
      dGoal.value = Math.round((dCurrent.value - (isJin.value ? 10 : 5)) * 10) / 10;
    }
    loaded = true;
  } catch (e) {
    console.error(e);
  }
}

onMounted(load);
// 从「设定减重目标」页返回时重新拉取，避免停在旧空态
onShow(() => {
  if (loaded) load();
});
</script>

<style>
page {
  min-height: 100%;
  background-color: #f5f7f6;
}
</style>

<style scoped lang="scss">
.page {
  --goal-blue: var(--brand-600);
  --goal-blue-deep: var(--brand-deep);
  --goal-blue-soft: var(--brand-tint);
  box-sizing: border-box;
  position: relative;
  min-height: 100vh;
  padding: 16rpx 28rpx calc(180rpx + env(safe-area-inset-bottom));
  background: linear-gradient(180deg, #e8f6f0 0%, #f1f8f5 200rpx, #f5f7f6 420rpx);
  color: var(--ink);
}

/* ---- 空状态 ---- */
.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 64rpx 20rpx 0;
  text-align: center;
}
.empty-ico {
  width: 184rpx;
  height: 184rpx;
  border-radius: 50%;
  background: linear-gradient(145deg, #e4f7ef 0%, #d1f0e3 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 36rpx;
}
.empty-ico-ring {
  width: 128rpx;
  height: 128rpx;
  border-radius: 50%;
  background: #ffffff;
  box-shadow: 0 8rpx 24rpx rgba(49, 164, 124, 0.14);
  display: flex;
  align-items: center;
  justify-content: center;
}
.empty-title { font-size: 36rpx; font-weight: 700; color: var(--ink); }
.empty-desc { margin-top: 12rpx; font-size: 24rpx; color: var(--ink-3); line-height: 1.6; }
.empty-list {
  width: 100%;
  box-sizing: border-box;
  margin-top: 40rpx;
  background: #ffffff;
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  border-radius: 32rpx;
  padding: 12rpx 28rpx 16rpx;
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);
  text-align: left;
}
.empty-list-head {
  display: block;
  padding: 18rpx 0 8rpx;
  font-size: 23rpx;
  font-weight: 600;
  color: var(--ink-3);
}
.empty-item {
  display: flex;
  align-items: center;
  gap: 16rpx;
  min-height: 82rpx;
  font-size: 26rpx;
  color: var(--ink-2);
  border-bottom: 1rpx solid #eef2f0;
  &:last-child { border-bottom: 0; }
}
.empty-check {
  width: 40rpx;
  height: 40rpx;
  border-radius: 50%;
  background: #e8f7f1;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

/* ---- 主 CTA ---- */
.cta {
  width: 100%;
  height: 92rpx;
  line-height: 92rpx;
  margin-top: 44rpx;
  border: none;
  border-radius: 999rpx;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: #ffffff;
  font-size: 28rpx;
  font-weight: 700;
  box-shadow: 0 12rpx 28rpx rgba(49, 164, 124, 0.3);
  &::after { display: none; }
}
.cta-hover { transform: scale(0.99); opacity: 0.92; }
.ghost {
  margin-top: 24rpx;
  font-size: 26rpx;
  color: var(--ink-3);
  padding: 12rpx 32rpx;
}
.ghost-hover { opacity: 0.7; }

/* ---- A. 减重进度主卡 ---- */
.hero {
  background: #ffffff;
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  border-radius: 32rpx;
  padding: 28rpx;
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);
}
.hero-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 22rpx;
}
.head-l {
  display: flex;
  align-items: center;
  gap: 14rpx;
  min-width: 0;
}
.icon-badge {
  width: 52rpx;
  height: 52rpx;
  border-radius: 16rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: inset 0 2rpx 4rpx rgba(255, 255, 255, 0.85);
}
.icon-badge.goal {
  background: linear-gradient(145deg, #e9f9f3 0%, #d2f2e6 100%);
  border: 1rpx solid rgba(49, 164, 124, 0.16);
}
.hero-title { font-size: 30rpx; font-weight: 700; color: var(--ink); }
.hero-pill {
  padding: 8rpx 20rpx;
  border-radius: 999rpx;
  background: #e8f7f1;
  color: #248866;
  font-size: 22rpx;
  font-weight: 600;
  &.done { background: #e8f7f1; color: #248866; }
}

/* 时间维度：倒计时 + 周进度（品牌绿） */
.timebar {
  display: flex;
  align-items: center;
  gap: 16rpx;
  background: linear-gradient(135deg, #edf9f4 0%, #e5f5ee 100%);
  border: 1rpx solid rgba(49, 164, 124, 0.1);
  border-radius: 24rpx;
  padding: 16rpx 22rpx;
}
.time-ico {
  width: 56rpx;
  height: 56rpx;
  border-radius: 16rpx;
  background: #ffffff;
  box-shadow: 0 4rpx 12rpx rgba(49, 164, 124, 0.1);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.time-label { flex: 1; min-width: 0; font-size: 25rpx; font-weight: 600; color: var(--ink); }
.time-right { display: flex; align-items: baseline; gap: 6rpx; flex-shrink: 0; }
.time-num {
  font-size: 36rpx;
  line-height: 1;
  font-weight: 800;
  letter-spacing: -1rpx;
  color: #248866;
}
.time-unit { font-size: 22rpx; font-weight: 600; color: #248866; }
.wkbar {
  display: flex;
  align-items: center;
  gap: 16rpx;
  margin-top: 18rpx;
  padding: 0 4rpx;
}
.wk-track {
  flex: 1;
  height: 12rpx;
  border-radius: 999rpx;
  background: #edf2f0;
  overflow: hidden;
}
.wk-fill {
  height: 100%;
  border-radius: 999rpx;
  background: linear-gradient(90deg, #35b488 0%, #278e6b 100%);
}
.wk-label { flex-shrink: 0; font-size: 23rpx; font-weight: 600; color: var(--ink-2); }

/* 进度维度：270° 开放圆环 */
.ring-row {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 32rpx;
  margin-bottom: 12rpx;
}
.ring {
  position: relative;
  width: 280rpx;
  height: 280rpx;
  border-radius: 50%;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ring-hole {
  position: absolute;
  inset: 14rpx;
  border-radius: 50%;
  background: #ffffff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.ring-cap { font-size: 23rpx; font-weight: 500; color: var(--ink-3); }
.ring-num-line { display: flex; align-items: baseline; gap: 6rpx; margin-top: 8rpx; }
.ring-num {
  font-size: 60rpx;
  font-weight: 800;
  letter-spacing: -2rpx;
  color: var(--ink);
  line-height: 1.05;
}
.ring-num-unit { font-size: 24rpx; font-weight: 600; color: var(--ink-2); }
.ring-pct {
  margin-top: 14rpx;
  padding: 6rpx 16rpx;
  border-radius: 999rpx;
  background: #e8f7f1;
  color: #248866;
  font-size: 22rpx;
  font-weight: 600;
}

/* 2×2 数据格 */
.grid2 { margin-top: 8rpx; }
.g-row {
  display: flex;
  gap: 16rpx;
  & + .g-row { margin-top: 16rpx; }
}
.g-cell {
  flex: 1;
  min-width: 0;
  box-sizing: border-box;
  background: #f6f9f8;
  border: 1rpx solid rgba(24, 33, 30, 0.025);
  border-radius: 24rpx;
  padding: 20rpx 22rpx;
}
.g-k { display: block; font-size: 23rpx; color: var(--ink-3); font-weight: 500; }
.g-value { display: flex; align-items: baseline; gap: 6rpx; margin-top: 10rpx; }
.g-v {
  font-size: 36rpx;
  font-weight: 800;
  letter-spacing: -1rpx;
  color: var(--ink);
  line-height: 1.15;
  &.lost { color: #248866; }
  &.goal { color: #248866; }
}
.g-unit { font-size: 22rpx; font-weight: 500; color: var(--ink-3); }

/* ---- 每日建议 ---- */
.advice {
  display: flex;
  gap: 18rpx;
  margin-top: 22rpx;
}
.advice-cell {
  flex: 1;
  min-width: 0;
  box-sizing: border-box;
  padding: 24rpx;
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  border-radius: 28rpx;
  background: #ffffff;
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);
}
.advice-hd {
  display: flex;
  align-items: center;
  gap: 10rpx;
}
.advice-ico {
  width: 42rpx;
  height: 42rpx;
  border-radius: 12rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.advice-ico.food {
  background: linear-gradient(145deg, #fff5eb 0%, #ffe6ce 100%);
  border: 1rpx solid rgba(232, 139, 58, 0.14);
}
.advice-ico.exercise {
  background: linear-gradient(145deg, #eef5ff 0%, #dceaff 100%);
  border: 1rpx solid rgba(74, 140, 232, 0.14);
}
.advice-k { font-size: 23rpx; font-weight: 600; color: var(--ink-2); }
.advice-line { display: flex; align-items: baseline; gap: 8rpx; margin-top: 16rpx; }
.advice-v { font-size: 40rpx; line-height: 1.05; font-weight: 800; color: var(--ink); letter-spacing: -1rpx; }
.advice-u { font-size: 22rpx; font-weight: 500; color: var(--ink-3); }

/* ---- 已达成庆祝态 ---- */
.done-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16rpx 0 8rpx;
}
.done-ring {
  width: 192rpx;
  height: 192rpx;
  border-radius: 50%;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 12rpx 28rpx rgba(49, 164, 124, 0.24);
}
.done-hole {
  width: 150rpx;
  height: 150rpx;
  border-radius: 50%;
  background: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
}
.done-title { margin-top: 26rpx; font-size: 38rpx; font-weight: 800; color: var(--ink); }
.done-sub { margin-top: 10rpx; font-size: 26rpx; color: #248866; font-weight: 600; }
.done-rows {
  width: 100%;
  box-sizing: border-box;
  margin-top: 32rpx;
  background: #f6f9f8;
  border-radius: 26rpx;
  padding: 8rpx 28rpx;
}
.done-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 84rpx;
  border-bottom: 1rpx solid #e9efec;
  &:last-child { border-bottom: 0; }
  .k { font-size: 24rpx; color: var(--ink-3); }
  .v { font-size: 28rpx; font-weight: 700; color: var(--ink); }
}
.done-wrap .cta { margin-top: 36rpx; }

/* ---- 重新设定入口（固定底栏） ---- */
.reset-row {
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
.reset-btn {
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
.reset-btn-hover { transform: scale(0.99); opacity: 0.92; }
</style>
