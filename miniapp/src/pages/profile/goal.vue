<template>
<page-meta background-text-style="dark" background-color="#F7F9F8" background-color-top="#F7F9F8" background-color-bottom="#F7F9F8" page-style="background-color:#F7F9F8"><navigation-bar title="减重目标" front-color="#000000" background-color="#F7F9F8" /></page-meta>
  <view class="page">
    <!-- A. 进度主视觉（去卡片化） -->
    <view class="hero">
      <view class="hero-row">
        <view class="hero-main">
          <text class="eyebrow">当前体重</text>
          <view class="now-line">
            <text class="now-num num">{{ dCurrentText }}</text>
            <text class="now-unit">{{ weightUnitLabel }}</text>
          </view>
        </view>
        <view class="achieve-badge" v-if="remain > 0 && dGoal != null">目标 {{ dGoalText }} {{ weightUnitLabel }}</view>
        <view class="achieve-badge done" v-else-if="dGoal != null">已达成目标</view>
      </view>
      <view class="ring-wrap">
        <view class="ring" :style="{ background: `conic-gradient(var(--brand-600) ${pct}%, var(--line) 0)` }">
          <view class="ring-hole">
            <text class="ring-pct num">{{ pct }}%</text>
            <text class="ring-cap">减重进度</text>
          </view>
        </view>
        <view class="ring-legend">
          <view class="lg-row"><text class="k">开始</text><text class="v num">{{ dStartText }}</text></view>
          <view class="lg-row"><text class="k">现在</text><text class="v now num">{{ dCurrentText }}</text></view>
          <view class="lg-row"><text class="k">目标</text><text class="v goal num">{{ dGoalText }}</text></view>
        </view>
      </view>
    </view>

    <!-- B. 目标体重编辑器 -->
    <view class="editor">
      <view class="editor-head">
        <text class="editor-title">目标体重</text>
        <text class="editor-hint">范围 {{ rangeText }}</text>
      </view>
      <view class="stepper-big">
        <view class="step-btn hit" hover-class="step-hover" aria-label="减少 0.1" @click="stepGoal(-1)"><text>−</text></view>
        <view class="step-mid">
          <text class="step-num num">{{ dGoalText }}</text>
          <text class="step-unit">{{ weightUnitLabel }}</text>
        </view>
        <view class="step-btn hit" hover-class="step-hover" aria-label="增加 0.1" @click="stepGoal(1)"><text>＋</text></view>
      </view>
    </view>

    <!-- C. 目标日期（选填） -->
    <view class="section">
      <view class="section-head">
        <text class="section-title">目标日期</text>
        <text class="section-note">选填 · 不设置则按节奏自动推算</text>
      </view>
      <view class="card-box">
        <view class="date-row">
          <view class="dr-ico"><AppIcon name="calendar" size="40" color="var(--brand-600)" /></view>
          <view class="dr-info">
            <text class="dr-title">目标日期</text>
            <text class="dr-desc">达成目标的期望截止日</text>
          </view>
          <view class="dr-right">
            <picker mode="date" :value="form.target_date || todayStr" :start="todayStr" @change="onDate">
              <view class="dr-value hit">
                <text>{{ dateValueText }}</text>
                <AppIcon name="chevron-right" size="24" color="var(--ink-3)" />
              </view>
            </picker>
            <view v-if="form.target_date" class="clear-date hit" aria-label="清除目标日期" @click="form.target_date = ''"><text>清除</text></view>
          </view>
        </view>
      </view>
    </view>

    <!-- D. 减重节奏（竖排单选） -->
    <view class="section">
      <view class="section-head">
        <text class="section-title">减重节奏</text>
        <text class="section-note">选择更容易坚持的速度</text>
      </view>
      <view class="card-box">
        <view
          v-for="p in paces"
          :key="p.kcal"
          class="pace-row"
          :class="{ active: form.daily_deficit === p.kcal }"
          hover-class="pace-hover"
          role="radio"
          :aria-checked="form.daily_deficit === p.kcal"
          @click="form.daily_deficit = p.kcal"
        >
          <view class="radio"><view v-if="form.daily_deficit === p.kcal" class="radio-dot" /></view>
          <view class="pace-info">
            <text class="pace-name">{{ p.name }}<text v-if="p.kcal === 300" class="reco"> · 推荐</text></text>
            <text class="pace-desc">{{ p.tip }}</text>
          </view>
          <view class="pace-week">
            <text class="pw-num num">-{{ weeklyTextByKcal(p.kcal) }} {{ weightUnitLabel }}</text>
            <text class="pw-kcal">{{ p.kcal }} kcal/日</text>
          </view>
        </view>
      </view>
    </view>

    <!-- E. 完成预估时间线 -->
    <view class="eta-card">
      <text class="eta-main">{{ remain > 0 ? (form.target_date ? "目标" : "预计") + " " + etaDateText + " 达成" : "已达成目标" }}</text>
      <text class="eta-sub">{{ remain > 0 ? (form.target_date ? "自设目标日期" : "按当前节奏推算 · 约 " + weeks + " 周后") : "保持住就是胜利" }}</text>
      <view class="timeline">
        <view class="tl-track" />
        <view class="tl-fill" :style="{ width: pct + '%' }" />
        <view class="tl-dot start" />
        <view class="tl-dot end" />
        <view class="tl-lab l">今天<text class="tl-date">{{ todayMD }}</text></view>
        <view class="tl-lab r"><text class="tl-date">{{ etaMD }}</text></view>
      </view>
    </view>

    <!-- 底部固定保存 -->
    <view class="bottom">
      <button class="save hit" hover-class="save-hover" :disabled="saving" @click="save">
        {{ saving ? "保存中…" : "保存目标" }}
      </button>
    </view>
    <view class="bottom-safe" />
  </view>
</template>

<script setup>
import { computed, ref, onMounted } from "vue";
import { authApi, recordApi } from "@/api";
import { useUserStore } from "@/store/user";
import { today } from "@/utils/date";
import { isJin, weightToKg, weightUnitLabel } from "@/utils/weight-unit";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
const todayStr = today();

// 减重节奏：每天热量缺口 → 每周掉重 = 缺口 × 7 ÷ 7700（1kg 脂肪 ≈ 7700 kcal）
const paces = [
  { kcal: 200, name: "轻松", tip: "对日常影响最小，适合刚开始" },
  { kcal: 300, name: "稳定", tip: "兼顾速度与可持续性" },
  { kcal: 500, name: "较快", tip: "掉重更快，需要饮食运动配合" },
];
function weeklyByKcal(kcal) {
  return (kcal * 7) / 7700 * unitFactor.value;
}
function weeklyTextByKcal(kcal) {
  return weeklyByKcal(kcal).toFixed(2);
}

const form = ref({ target_date: "", daily_deficit: 300 });
const startWeightKg = ref(null); // 起始体重（kg）：目标里存过的，没填过则取第一条记录
const weightsKg = ref([]); // 全部体重记录（升序，kg）
const saving = ref(false);

const unitFactor = computed(() => (isJin.value ? 2 : 1)); // kg → 展示单位
const dCurrent = computed(() => {
  const list = weightsKg.value;
  return list.length ? Number(list[list.length - 1].weight_kg) * unitFactor.value : null;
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

// 进度：开始 → 现在 / 开始 → 目标，封顶 0~100
const pct = computed(() => {
  if (dStart.value == null || dGoal.value == null || dCurrent.value == null) return 0;
  const total = dStart.value - dGoal.value;
  if (total <= 0) return 0;
  return Math.round(Math.max(0, Math.min(1, (dStart.value - dCurrent.value) / total)) * 100);
});

const rangeMin = computed(() => (isJin.value ? 90 : 45));
const rangeMax = computed(() => (dCurrent.value != null ? Math.round((dCurrent.value - 0.1) * 10) / 10 : null));
const rangeText = computed(() => `${rangeMin.value.toFixed(1)} ~ ${rangeMax.value != null ? rangeMax.value.toFixed(1) : "--"} ${weightUnitLabel.value}`);

// 目标体重步进：±0.1（展示单位），下限 90 斤 / 45kg，不超过「当前 - 0.1」
function stepGoal(dir) {
  let base = dGoal.value;
  if (base == null) {
    base = dCurrent.value != null ? dCurrent.value : isJin.value ? 120 : 60;
  }
  let next = Math.round((base + dir * 0.1) * 10) / 10;
  const max = rangeMax.value != null ? rangeMax.value : next;
  next = Math.min(max, Math.max(rangeMin.value, next));
  dGoal.value = next;
}

function onDate(e) {
  form.value.target_date = e.detail.value;
}

// 预计完成：设了目标日期用目标的，否则按节奏从今天往后推
const etaDate = computed(() => {
  if (form.value.target_date) return form.value.target_date;
  const d = new Date(todayStr.replace(/-/g, "/"));
  d.setDate(d.getDate() + weeks.value * 7);
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
});
const etaDateText = computed(() => {
  const d = new Date(etaDate.value.replace(/-/g, "/"));
  if (Number.isNaN(d.getTime())) return "--";
  return `${d.getFullYear()} 年 ${d.getMonth() + 1} 月 ${d.getDate()} 日`;
});
const todayMD = computed(() => {
  const [, m, d] = todayStr.split("-");
  return `${Number(m)} 月 ${Number(d)} 日`;
});
const etaMD = computed(() => {
  const [, m, d] = etaDate.value.split("-");
  return `${Number(m)} 月 ${Number(d)} 日`;
});
const dateValueText = computed(() => {
  if (!form.value.target_date) return "自动推算";
  const [, m, d] = form.value.target_date.split("-");
  return `${Number(m)} 月 ${Number(d)} 日`;
});

async function save() {
  if (dGoal.value == null) {
    return uni.showToast({ title: "请先设置目标体重", icon: "none" });
  }
  if (dCurrent.value != null && dGoal.value >= dCurrent.value) {
    return uni.showToast({ title: "目标要低于当前体重", icon: "none" });
  }
  saving.value = true;
  try {
    await user.ensureLogin();
    const payload = { daily_deficit: Number(form.value.daily_deficit) };
    payload.target_weight = weightToKg(String(dGoal.value));
    // 起始体重：已设置过就原样保留；没有则用第一条体重记录自动补上
    if (startWeightKg.value != null) payload.start_weight = startWeightKg.value;
    else if (weightsKg.value.length) payload.start_weight = Number(weightsKg.value[0].weight_kg);
    if (form.value.target_date) payload.target_date = form.value.target_date;
    await user.saveGoal(payload);
    uni.showToast({ title: "目标已保存", icon: "success" });
    setTimeout(() => uni.navigateBack(), 600);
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
    weightsKg.value = asc;
    if (g) {
      startWeightKg.value = g.start_weight != null ? Number(g.start_weight) : null;
      form.value.target_date = g.target_date || "";
      const deficit = Number(g.daily_deficit);
      form.value.daily_deficit = [200, 300, 500].includes(deficit) ? deficit : 300;
      if (g.target_weight != null) {
        dGoal.value = Number(g.target_weight) * unitFactor.value;
      }
    }
    // 没存过目标体重 → 用「当前 - 10 斤（或 5kg）」当起点，给步进器一个可调的初值
    if (dGoal.value == null && dCurrent.value != null) {
      dGoal.value = Math.round((dCurrent.value - (isJin.value ? 10 : 5)) * 10) / 10;
    }
  } catch (e) {
    console.error(e);
  }
});
</script>

<style scoped lang="scss">
.page {
  min-height: 100vh;
  padding: 4rpx var(--pad-x) 0;
  background: var(--bg);
}

/* ---- A. 进度主视觉（去卡片化） ---- */
.hero { padding: 4rpx 4rpx 24rpx; }
.hero-row {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24rpx;
}
.hero-main { flex: 1; min-width: 0; }
.eyebrow {
  display: block;
  font-size: 30rpx;
  font-weight: 600;
  color: var(--ink-2);
  margin-bottom: 12rpx;
}
.now-line { display: flex; align-items: baseline; gap: 12rpx; }
.now-num {
  font-size: 128rpx;
  line-height: 0.95;
  letter-spacing: -7rpx;
  font-weight: 700;
  color: var(--ink);
}
.now-unit { font-size: 32rpx; font-weight: 600; color: var(--ink-2); padding-bottom: 16rpx; }
.achieve-badge {
  flex-shrink: 0;
  padding: 16rpx 24rpx;
  border-radius: 999rpx;
  background: var(--brand-tint);
  color: var(--brand-deep);
  font-size: 26rpx;
  font-weight: 700;
  margin-bottom: 24rpx;
  &.done { background: var(--surface-2); color: var(--ink-2); }
}

.ring-wrap {
  display: flex;
  align-items: center;
  gap: 36rpx;
  margin-top: 28rpx;
}
.ring {
  width: 236rpx;
  height: 236rpx;
  border-radius: 50%;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ring-hole {
  width: 176rpx;
  height: 176rpx;
  border-radius: 50%;
  background: var(--screen);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.ring-pct { font-size: 44rpx; font-weight: 700; color: var(--ink); line-height: 1.1; }
.ring-cap { font-size: 20rpx; color: var(--ink-3); margin-top: 4rpx; }
.ring-legend { flex: 1; min-width: 0; }
.lg-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding: 14rpx 0;
  border-bottom: 1rpx dashed var(--line);
  &:last-child { border-bottom: 0; }
  .k { font-size: 22rpx; color: var(--ink-3); }
  .v { font-size: 28rpx; font-weight: 700; color: var(--ink); }
  .v.now { color: var(--brand-600); }
  .v.goal { color: var(--brand-deep); }
}

/* ---- B. 目标体重编辑器 ---- */
.editor {
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: 52rpx;
  padding: 36rpx 36rpx 32rpx;
  box-shadow: 0 20rpx 56rpx var(--color-text-alpha-0-05);
}
.editor-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 24rpx;
}
.editor-title { font-size: 28rpx; font-weight: 700; color: var(--ink); }
.editor-hint { font-size: 21rpx; color: var(--ink-3); }
.stepper-big {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.step-btn {
  width: 112rpx;
  height: 112rpx;
  border-radius: 36rpx;
  background: var(--surface-2);
  border: 1rpx solid var(--line);
  font-size: 52rpx;
  color: var(--ink);
  display: flex;
  align-items: center;
  justify-content: center;
}
.step-hover { background: var(--line); }
.step-mid { flex: 1; text-align: center; }
.step-num {
  display: block;
  font-size: 68rpx;
  font-weight: 700;
  letter-spacing: -2rpx;
  color: var(--ink);
  line-height: 1.1;
}
.step-unit { display: block; font-size: 20rpx; color: var(--ink-3); margin-top: 4rpx; }

/* ---- 通用分组 ---- */
.section { margin-top: 36rpx; }
.section-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 18rpx;
  padding: 0 4rpx;
}
.section-title { font-size: 28rpx; font-weight: 700; color: var(--ink); }
.section-note { font-size: 22rpx; color: var(--ink-3); }
.card-box {
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: 44rpx;
  overflow: hidden;
  box-shadow: 0 16rpx 44rpx var(--color-text-alpha-0-04);
}

/* ---- C. 目标日期行 ---- */
.date-row {
  display: flex;
  align-items: center;
  gap: 24rpx;
  min-height: 144rpx;
  padding: 0 32rpx;
}
.dr-ico {
  width: 80rpx;
  height: 80rpx;
  border-radius: 26rpx;
  background: var(--brand-tint);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.dr-info { flex: 1; min-width: 0; }
.dr-title { display: block; font-size: 28rpx; font-weight: 600; color: var(--ink); }
.dr-desc { display: block; margin-top: 6rpx; font-size: 21rpx; color: var(--ink-3); }
.dr-right { display: flex; align-items: center; gap: 16rpx; flex-shrink: 0; }
.dr-value {
  display: flex;
  align-items: center;
  gap: 8rpx;
  font-size: 25rpx;
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
}
.clear-date {
  padding: 8rpx 18rpx;
  border-radius: 999rpx;
  background: var(--surface-2);
  font-size: 22rpx;
  color: var(--ink-3);
}

/* ---- D. 减重节奏（竖排单选） ---- */
.pace-row {
  display: flex;
  align-items: center;
  gap: 24rpx;
  min-height: 128rpx;
  padding: 0 32rpx;
  border-bottom: 1rpx solid var(--line);
  &:last-child { border-bottom: 0; }
}
.pace-row.active { background: var(--brand-tint); }
.pace-hover { opacity: 0.85; }
.radio {
  width: 40rpx;
  height: 40rpx;
  border-radius: 50%;
  border: 3rpx solid var(--line-strong);
  position: relative;
  flex-shrink: 0;
}
.pace-row.active .radio { border-color: var(--brand-600); background: var(--brand-600); }
.radio-dot {
  position: absolute;
  inset: 9rpx;
  border-radius: 50%;
  background: #fff;
}
.pace-info { flex: 1; min-width: 0; }
.pace-name {
  display: block;
  font-size: 28rpx;
  font-weight: 690;
  color: var(--ink);
}
.pace-row.active .pace-name { color: var(--brand-deep); }
.pace-desc { display: block; margin-top: 6rpx; font-size: 21rpx; color: var(--ink-3); }
.pace-week { text-align: right; flex-shrink: 0; }
.pw-num { display: block; font-size: 25rpx; font-weight: 700; color: var(--ink-2); }
.pace-row.active .pw-num { color: var(--brand-deep); }
.pw-kcal { display: block; margin-top: 4rpx; font-size: 19rpx; color: var(--ink-3); }

/* ---- E. 完成预估时间线 ---- */
.eta-card {
  margin-top: 36rpx;
  background: var(--surface);
  border: 1rpx solid var(--line);
  border-radius: 44rpx;
  padding: 30rpx 36rpx 24rpx;
  box-shadow: 0 16rpx 44rpx var(--color-text-alpha-0-04);
}
.eta-main {
  display: block;
  font-size: 31rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.4rpx;
}
.eta-sub { display: block; margin-top: 8rpx; font-size: 21rpx; color: var(--ink-3); }
.timeline {
  margin-top: 30rpx;
  position: relative;
  height: 64rpx;
}
.tl-track {
  position: absolute;
  top: 22rpx;
  left: 12rpx;
  right: 12rpx;
  height: 6rpx;
  border-radius: 999rpx;
  background: var(--line);
}
.tl-fill {
  position: absolute;
  top: 22rpx;
  left: 12rpx;
  height: 6rpx;
  border-radius: 999rpx;
  background: linear-gradient(90deg, var(--brand-600), #58be97);
}
.tl-dot {
  position: absolute;
  top: 14rpx;
  width: 22rpx;
  height: 22rpx;
  border-radius: 50%;
  &.start { left: 4rpx; background: var(--brand-600); }
  &.end { right: 4rpx; background: #fff; border: 6rpx solid var(--brand-600); width: 26rpx; height: 26rpx; }
}
.tl-lab {
  position: absolute;
  top: 0;
  font-size: 20rpx;
  color: var(--ink-3);
  &.l { left: 4rpx; }
  &.r { right: 4rpx; color: var(--brand-deep); font-weight: 700; }
  .tl-date {
    display: block;
    margin-top: 26rpx;
    font-size: 22rpx;
    color: var(--ink-2);
    font-weight: 600;
    white-space: nowrap;
  }
}

/* ---- 底部固定保存 ---- */
.bottom {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 20;
  padding: 24rpx var(--pad-x) calc(24rpx + env(safe-area-inset-bottom));
  background: linear-gradient(180deg, rgba(247, 249, 248, 0), rgba(247, 249, 248, 0.94) 30%, #f7f9f8 62%);
}
.save {
  width: 100%;
  height: 104rpx;
  line-height: 104rpx;
  border: none;
  border-radius: 34rpx;
  background: var(--brand-600);
  color: var(--on-brand);
  font-size: 31rpx;
  font-weight: 700;
  box-shadow: 0 20rpx 48rpx var(--color-primary-alpha-0-18);
  &::after { display: none; }
}
.save-hover { transform: translateY(2rpx); opacity: 0.92; }
.bottom-safe { height: calc(140rpx + env(safe-area-inset-bottom)); }
</style>
