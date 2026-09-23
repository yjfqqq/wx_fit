<template>
<page-meta background-text-style="dark" background-color="#F7F9F8" background-color-top="#F7F9F8" background-color-bottom="#F7F9F8" page-style="background-color:#F7F9F8"><navigation-bar title="减重目标" front-color="#000000" background-color="#F7F9F8" /></page-meta>
  <view class="page">
    <!-- 空状态：还没设定目标 -->
    <view v-if="stage === 'empty'" class="empty">
      <view class="empty-ico">
        <view class="empty-ico-ring"><AppIcon name="flag" size="72" color="var(--brand-600)" /></view>
      </view>
      <text class="empty-title">还没有减重目标</text>
      <text class="empty-desc">设定目标和体重节奏，就能看到每天可以吃多少</text>
      <view class="empty-list">
        <text class="empty-list-head">设定后你将会得到</text>
        <view class="empty-item"><AppIcon name="check" size="30" color="var(--brand-600)" /><text>每日热量预算，吃多少心里有数</text></view>
        <view class="empty-item"><AppIcon name="check" size="30" color="var(--brand-600)" /><text>距离目标的剩余天数</text></view>
        <view class="empty-item"><AppIcon name="check" size="30" color="var(--brand-600)" /><text>体重变化的进度追踪</text></view>
      </view>
      <button class="cta hit" hover-class="cta-hover" @click="goSetup">开始设定</button>
    </view>

    <block v-else>
      <!-- A. 减重进度主卡 -->
      <view class="hero">
        <view class="hero-head">
          <text class="hero-title">减重进度</text>
          <view class="hero-pill" :class="{ done: stage === 'done' }">{{ stage === "done" ? "已达成" : "进行中" }}</view>
        </view>

        <!-- 已达成：庆祝态 -->
        <block v-if="stage === 'done'">
          <view class="done-wrap">
            <view class="done-ring">
              <view class="done-hole"><AppIcon name="trophy" size="56" color="var(--brand-600)" /></view>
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
          <!-- 时间维度：倒计时 + 周进度（品牌蓝） -->
          <view class="timebar">
            <view class="time-ico"><AppIcon name="calendar-week" size="36" color="var(--goal-blue)" /></view>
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

          <!-- 进度维度：270° 圆环仪表盘（品牌绿） -->
          <view class="ring-row">
            <view class="ring" :style="{ background: ringBg }">
              <view class="ring-hole">
                <text class="ring-cap">目标需减重</text>
                <view class="ring-num-line">
                  <text class="ring-num num">{{ remainText }}</text>
                  <text class="ring-num-unit">{{ weightUnitLabel }}</text>
                </view>
                <text class="ring-done">完成 <text class="ring-done-num num">{{ pct }}%</text></text>
              </view>
            </view>
          </view>
          <text v-if="persistDays != null" class="ring-foot">累计坚持目标 {{ persistDays }} 天</text>

          <!-- 2×2 数据格 -->
          <view class="grid2">
            <view class="g-row">
              <view class="g-cell">
                <text class="g-k">初始</text>
                <text class="g-v num">{{ dStartText }}</text>
              </view>
              <view class="g-cell">
                <text class="g-k">当前</text>
                <text class="g-v num">{{ dCurrentText }}</text>
              </view>
            </view>
            <view class="g-row">
              <view class="g-cell">
                <text class="g-k">累计减重</text>
                <text class="g-v lost num">{{ lostText }}</text>
              </view>
              <view class="g-cell">
                <text class="g-k">目标</text>
                <text class="g-v goal num">{{ dGoalText }}</text>
              </view>
            </view>
          </view>
        </block>
      </view>

      <!-- B. 每日建议（进行中才展示）：建议摄入 + 建议运动消耗 -->
      <view v-if="stage === 'active'" class="advice">
        <view class="advice-cell">
          <text class="advice-k">建议每日摄入</text>
          <view class="advice-line">
            <text class="advice-v num blue">{{ intakeText }}</text>
            <text class="advice-u">千卡</text>
          </view>
        </view>
        <view class="advice-cell">
          <text class="advice-k">建议每日运动消耗</text>
          <view class="advice-line">
            <text class="advice-v num green">{{ burnText }}</text>
            <text class="advice-u">千卡</text>
          </view>
        </view>
      </view>
      <text v-if="stage === 'active'" class="advice-sub">{{ adviceSubText }}</text>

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

// 270° 仪表盘：绿色弧 = pct% × 270°，缺口固定在底部（135°~225°）。
// 注意：部分小程序 webview 不支持 conic-gradient 的 from 角度（表现=一律从顶部起画，
// 缺口会跑到左边），所以这里直接写绝对角度的 stops，不依赖 from。
const ringBg = computed(() => {
  const sweep = Math.max(0, Math.min(100, pct.value)) * 2.7; // 0..270
  if (sweep <= 135) {
    return `conic-gradient(var(--line) 0deg 135deg, transparent 135deg 225deg, var(--brand-600) 225deg ${225 + sweep}deg, var(--line) ${225 + sweep}deg 360deg)`;
  }
  return `conic-gradient(var(--brand-600) 0deg ${sweep - 135}deg, var(--line) ${sweep - 135}deg 135deg, transparent 135deg 225deg, var(--brand-600) 225deg 360deg)`;
});
const remainText = computed(() => remain.value.toFixed(1));

// 累计坚持天数：从第一条体重记录起算
const persistDays = computed(() => {
  const first = weightsKg.value.length ? weightsKg.value[0].record_date : null;
  if (!first) return null;
  const t = new Date(todayStr.replace(/-/g, "/"));
  const f = new Date(String(first).replace(/-/g, "/"));
  if (Number.isNaN(f.getTime())) return null;
  return Math.max(1, Math.floor((t.getTime() - f.getTime()) / 86400000) + 1);
});

// 每日建议：摄入 = /stats/plan 的 daily_budget（TDEE − 缺口）；
// 运动消耗 = 日常消耗的 20% 估算（量级约 300 千卡，与「多动多瘦、不计入预算」的口径分开）
const adviceInfo = computed(() => {
  const s = planData.value;
  const tdee = s && s.tdee != null ? Number(s.tdee) : null;
  const budget = s && s.daily_budget != null ? Math.round(Number(s.daily_budget)) : null;
  const burn = tdee != null ? Math.max(200, Math.round((tdee * 0.2) / 10) * 10) : 300;
  return { intake: budget, burn };
});
const intakeText = computed(() => (adviceInfo.value.intake != null ? adviceInfo.value.intake.toLocaleString("en-US") : "--"));
const burnText = computed(() => adviceInfo.value.burn.toLocaleString("en-US"));
const adviceSubText = computed(() =>
  adviceInfo.value.intake != null
    ? "摄入控制在预算内即可按节奏掉秤 · 运动消耗为额外建议，多动多瘦"
    : "补全身高、年龄等资料后自动测算"
);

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

<style scoped lang="scss">
.page {
  /* 时间维度 · 品牌蓝（仅本页作用域，与全局绿色进度体系区分） */
  --goal-blue: #0052d9;
  --goal-blue-deep: #00439b;
  --goal-blue-soft: #f2f3ff;
  min-height: 100vh;
  padding: 4rpx var(--pad-x) 0;
  background: var(--bg);
}

/* ---- 空状态 ---- */
.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 96rpx 48rpx 0;
  text-align: center;
}
.empty-ico {
  width: 208rpx;
  height: 208rpx;
  border-radius: 50%;
  background: var(--brand-tint);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 40rpx;
}
.empty-ico-ring {
  width: 140rpx;
  height: 140rpx;
  border-radius: 50%;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
}
.empty-title { font-size: 36rpx; font-weight: 700; color: var(--ink); }
.empty-desc { margin-top: 14rpx; font-size: 24rpx; color: var(--ink-3); line-height: 1.6; }
.empty-list {
  width: 100%;
  margin-top: 44rpx;
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: 36rpx;
  padding: 8rpx 32rpx 12rpx;
  box-shadow: 0 16rpx 44rpx var(--color-text-alpha-0-04);
  text-align: left;
}
.empty-list-head {
  display: block;
  padding: 22rpx 0 6rpx;
  font-size: 23rpx;
  color: var(--ink-3);
}
.empty-item {
  display: flex;
  align-items: center;
  gap: 16rpx;
  min-height: 84rpx;
  font-size: 26rpx;
  color: var(--ink-2);
  border-bottom: 1rpx solid var(--line);
  &:last-child { border-bottom: 0; }
}

/* ---- 主 CTA（蓝） ---- */
.cta {
  width: 100%;
  height: 100rpx;
  line-height: 100rpx;
  margin-top: 48rpx;
  border: none;
  border-radius: 32rpx;
  background: var(--brand-600);
  color: #fff;
  font-size: 30rpx;
  font-weight: 700;
  box-shadow: 0 18rpx 44rpx var(--color-primary-alpha-0-22);
  &::after { display: none; }
}
.cta-hover { transform: translateY(2rpx); opacity: 0.92; }
.ghost {
  margin-top: 24rpx;
  font-size: 26rpx;
  color: var(--ink-3);
  padding: 12rpx 32rpx;
}
.ghost-hover { opacity: 0.7; }

/* ---- A. 减重进度主卡 ---- */
.hero {
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: 52rpx;
  padding: 36rpx 36rpx 40rpx;
  margin-top: 16rpx;
  box-shadow: 0 20rpx 56rpx var(--color-text-alpha-0-05);
}
.hero-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 28rpx;
}
.hero-title { font-size: 30rpx; font-weight: 700; color: var(--ink); }
.hero-pill {
  padding: 10rpx 24rpx;
  border-radius: 999rpx;
  background: var(--goal-blue-soft);
  color: var(--goal-blue-deep);
  font-size: 22rpx;
  font-weight: 700;
  &.done { background: var(--brand-tint); color: var(--brand-deep); }
}

/* 时间维度：倒计时 + 周进度（品牌蓝） */
.timebar {
  display: flex;
  align-items: center;
  gap: 16rpx;
  background: var(--goal-blue-soft);
  border-radius: 28rpx;
  padding: 22rpx 28rpx;
}
.time-ico {
  width: 56rpx;
  height: 56rpx;
  border-radius: 18rpx;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.time-label { flex: 1; min-width: 0; font-size: 25rpx; font-weight: 600; color: var(--ink); }
.time-right { display: flex; align-items: baseline; gap: 6rpx; flex-shrink: 0; }
.time-num {
  font-size: 48rpx;
  line-height: 1;
  font-weight: 700;
  letter-spacing: -1rpx;
  color: var(--goal-blue);
}
.time-unit { font-size: 22rpx; font-weight: 600; color: var(--goal-blue-deep); }
.wkbar {
  display: flex;
  align-items: center;
  gap: 20rpx;
  margin-top: 22rpx;
  padding: 0 6rpx;
}
.wk-track {
  flex: 1;
  height: 12rpx;
  border-radius: 999rpx;
  background: var(--line);
  overflow: hidden;
}
.wk-fill {
  height: 100%;
  border-radius: 999rpx;
  background: linear-gradient(90deg, #5b8ff5, var(--goal-blue));
}
.wk-label { flex-shrink: 0; font-size: 22rpx; font-weight: 600; color: var(--ink-2); }

/* 进度维度：270° 圆环仪表盘（品牌绿） */
.ring-row {
  display: flex;
  justify-content: center;
  margin-top: 36rpx;
}
.ring {
  width: 320rpx;
  height: 320rpx;
  border-radius: 50%;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ring-hole {
  width: 236rpx;
  height: 236rpx;
  border-radius: 50%;
  background: var(--surface);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.ring-cap { font-size: 21rpx; color: var(--ink-3); }
.ring-num-line { display: flex; align-items: baseline; gap: 6rpx; margin-top: 4rpx; }
.ring-num {
  font-size: 64rpx;
  font-weight: 700;
  letter-spacing: -2rpx;
  color: var(--ink);
  line-height: 1.05;
}
.ring-num-unit { font-size: 22rpx; font-weight: 600; color: var(--ink-2); }
.ring-done { margin-top: 8rpx; font-size: 22rpx; color: var(--ink-3); }
.ring-done-num { color: var(--brand-600); font-weight: 700; }
.ring-foot {
  display: block;
  text-align: center;
  margin-top: 20rpx;
  font-size: 22rpx;
  color: var(--ink-3);
}

/* 2×2 数据格 */
.grid2 { margin-top: 32rpx; }
.g-row {
  display: flex;
  gap: 16rpx;
  & + .g-row { margin-top: 16rpx; }
}
.g-cell {
  flex: 1;
  min-width: 0;
  box-sizing: border-box;
  background: var(--surface-2);
  border-radius: 28rpx;
  padding: 22rpx 28rpx;
}
.g-k { display: block; font-size: 21rpx; color: var(--ink-3); }
.g-v {
  display: block;
  margin-top: 6rpx;
  font-size: 36rpx;
  font-weight: 700;
  letter-spacing: -1rpx;
  color: var(--ink);
  line-height: 1.15;
  &.lost { color: var(--brand-600); }
  &.goal { color: var(--brand-deep); }
}

/* ---- 已达成庆祝态 ---- */
.done-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16rpx 0 8rpx;
}
.done-ring {
  width: 200rpx;
  height: 200rpx;
  border-radius: 50%;
  background: conic-gradient(var(--brand-600) 100%, var(--line) 0);
  display: flex;
  align-items: center;
  justify-content: center;
}
.done-hole {
  width: 152rpx;
  height: 152rpx;
  border-radius: 50%;
  background: var(--surface);
  display: flex;
  align-items: center;
  justify-content: center;
}
.done-title { margin-top: 28rpx; font-size: 40rpx; font-weight: 700; color: var(--ink); }
.done-sub { margin-top: 10rpx; font-size: 26rpx; color: var(--brand-deep); font-weight: 600; }
.done-rows {
  width: 100%;
  margin-top: 36rpx;
  background: var(--surface-2);
  border-radius: 32rpx;
  padding: 8rpx 32rpx;
}
.done-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 88rpx;
  border-bottom: 1rpx solid var(--line);
  &:last-child { border-bottom: 0; }
  .k { font-size: 24rpx; color: var(--ink-3); }
  .v { font-size: 28rpx; font-weight: 700; color: var(--ink); }
}
.done-wrap .cta { margin-top: 40rpx; }

/* ---- 每日建议：摄入 + 运动消耗 ---- */
.advice {
  display: flex;
  gap: 16rpx;
  margin-top: 36rpx;
}
.advice-cell {
  flex: 1;
  min-width: 0;
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: 36rpx;
  padding: 28rpx 30rpx;
  box-shadow: 0 16rpx 44rpx var(--color-text-alpha-0-04);
}
.advice-k { display: block; font-size: 22rpx; color: var(--ink-3); }
.advice-line { display: flex; align-items: baseline; gap: 8rpx; margin-top: 12rpx; }
.advice-v {
  font-size: 48rpx;
  font-weight: 700;
  letter-spacing: -2rpx;
  line-height: 1;
  &.blue { color: var(--goal-blue); }
  &.green { color: var(--brand-600); }
}
.advice-u { font-size: 21rpx; color: var(--ink-2); }
.advice-sub {
  display: block;
  margin: 16rpx 6rpx 0;
  font-size: 21rpx;
  color: var(--ink-3);
  line-height: 1.5;
}

/* ---- 重新设定入口（主按钮） ---- */
.reset-row {
  padding: 40rpx 0 48rpx;
}
.reset-btn {
  width: 100%;
  height: 100rpx;
  line-height: 100rpx;
  border: none;
  border-radius: 32rpx;
  background: linear-gradient(135deg, #2a6bf2, var(--goal-blue));
  color: #fff;
  font-size: 30rpx;
  font-weight: 700;
  box-shadow: 0 18rpx 44rpx rgba(0, 82, 217, 0.24);
  &::after { display: none; }
}
.reset-btn-hover { transform: translateY(2rpx); opacity: 0.92; }
</style>
