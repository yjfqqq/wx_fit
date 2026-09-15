<template>
<page-meta background-text-style="dark" background-color="#F1F3F9" background-color-top="#F1F3F9" background-color-bottom="#F1F3F9" page-style="background-color:#F1F3F9"><navigation-bar title="首页" front-color="#000000" background-color="#F1F3F9" /></page-meta>
  <view class="page">
    <!-- ============ 顶部问候（v4：日期一行，周记录数并入记录卡汇总） ============ -->
    <view class="hero">
      <text class="title">{{ greetTitle }}</text>
      <text class="date-chip num">{{ dateText }}</text>
    </view>

    <!-- ============ 卡 1 · 今日热量（强调卡：白卡 + 主色阴影） ============ -->
    <view class="card card-hero">
      <view class="card-head">
        <view class="head-l">
          <text class="card-title">今日热量</text>
        </view>
        <text class="tag amber" v-if="unknownCount">{{ unknownCount }} 条未计</text>
      </view>

      <view class="ring-row">
        <view
          class="ring"
          :style="ringStyle"
          role="img"
          :aria-label="'今日热量进度环：还可摄入 ' + remainingText + '，已摄入 ' + intake + ' 千卡，消耗 ' + burn + ' 千卡'"
        >
          <view class="ring-inner">
            <text class="ring-num">{{ remainingText }}</text>
            <text class="ring-label">还可摄入</text>
          </view>
        </view>

        <view class="ring-info">
          <view class="info-line">
            <view class="kpi">
              <view class="kpi-ico"><AppIcon name="tools-kitchen-2" size="34" variant="brand" /></view>
              <text>摄入</text>
            </view>
            <text class="info-num num">{{ intake }}</text>
          </view>
          <view class="info-line">
            <view class="kpi">
              <view class="kpi-ico"><AppIcon name="flame" size="34" variant="amber" /></view>
              <text>消耗</text>
            </view>
            <text class="info-num num">{{ burn }}</text>
          </view>
          <view class="info-line">
            <view class="kpi">
              <view class="kpi-ico"><AppIcon name="target" size="34" variant="blue" /></view>
              <text>预算</text>
            </view>
            <text class="info-num num">{{ budgetText }}</text>
          </view>
        </view>
      </view>

      <!-- 供能比：按蛋白×4 / 碳水×4 / 脂肪×9 计算 -->
      <view
        class="mbar"
        v-if="macroPct"
        role="img"
        :aria-label="'供能比：蛋白 ' + protein + ' 克、碳水 ' + carbs + ' 克、脂肪 ' + fat + ' 克'"
      >
        <view class="mseg p" :style="{ width: macroPct.p + '%' }" />
        <view class="mseg c" :style="{ width: macroPct.c + '%' }" />
        <view class="mseg f" :style="{ width: macroPct.f + '%' }" />
      </view>
      <view class="mlegend" v-if="macroPct">
        <view class="ml-item"><view class="ml-dot p" /><text>蛋白</text><text class="mv num">{{ protein }}g</text></view>
        <view class="ml-item"><view class="ml-dot c" /><text>碳水</text><text class="mv num">{{ carbs }}g</text></view>
        <view class="ml-item"><view class="ml-dot f" /><text>脂肪</text><text class="mv num">{{ fat }}g</text></view>
      </view>
    </view>

    <!-- ============ 卡 2+3 · 体重 / 今日步数 并排双卡 ============ -->
    <view class="pair">
      <view class="pair-card">
        <view class="pair-head">
          <view class="pair-label">
            <view class="lbl-ico"><AppIcon name="scale" size="34" variant="brand" /></view>
            <text>体重</text>
          </view>
          <view v-if="lastDelta" class="trend" :class="lastDelta.cls" role="img" :aria-label="lastDelta.aria">
            <view class="arw" />
            <text>{{ lastDelta.text }}</text>
          </view>
        </view>
        <view class="pair-num">
          <text class="num">{{ currentWeight ?? "--" }}</text>
          <text class="pair-unit">{{ weightUnitLabel }}</text>
        </view>
        <view class="pair-foot">
          <view class="pair-progress" v-if="progress !== null">
            <view class="bar"><view class="fill" :style="{ width: progress * 100 + '%' }" /></view>
            <view class="bar-ends">
              <text>{{ startWeight ?? "?" }} {{ weightUnitLabel }}起</text>
              <text>目标 {{ targetWeight }} {{ weightUnitLabel }}</text>
            </view>
          </view>
          <navigator v-else-if="!targetWeight" url="/pages/profile/goal" class="pair-goal hit">
            还没设目标 · 去设置
          </navigator>
        </view>
      </view>

      <view class="pair-card hit pair-tap" hover-class="pair-hover" @click="onStepsTap">
        <view class="pair-head">
          <view class="pair-label">
            <view class="lbl-ico"><AppIcon name="shoe" size="34" variant="blue" /></view>
            <text>步数</text>
          </view>
        </view>
        <view class="pair-num">
          <text class="num">{{ steps !== null ? steps : "--" }}</text>
          <text class="pair-unit">步</text>
        </view>
        <view class="pair-foot">
          <text class="pair-note">{{ stepsFoot }}</text>
        </view>
      </view>
    </view>

    <!-- ============ 卡 4 · 今日记录（任务 + 本周打卡 合并） ============ -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <text class="card-title">今日记录</text>
        </view>
        <text class="task-count num">{{ doneCount }}/{{ tasks.length }}</text>
      </view>

      <view class="task" v-for="t in tasks" :key="t.key">
        <view class="task-box" :class="{ done: t.done }">
          <AppIcon v-if="t.done" name="check" size="28" variant="white" />
        </view>
        <view class="task-ico"><AppIcon :name="t.icon" size="34" :variant="t.iconVar" /></view>
        <text class="task-text" :class="{ done: t.done }">{{ t.text }}</text>
        <view class="task-action hit" v-if="!t.done" @click="goRecord(t.tab)">去记录</view>
      </view>

      <view class="week-block">
        <view class="week-grid">
          <view v-for="d in week" :key="d.date" class="week-day">
            <text class="wd-label" :class="{ on: d.active }">{{ d.label }}</text>
            <view class="wd-badge" :class="{ on: d.active }">
              <AppIcon v-if="d.active" name="check" size="30" variant="white" />
            </view>
          </view>
        </view>
        <view class="week-sum">
          本周 <text class="hl num">{{ weekCount }}</text> 天 · 体重
          <text class="delta num" :class="weekDeltaCls">{{ weekChangeText }}</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from "vue";
import { onShow } from "@dcloudio/uni-app";
import { recordApi, statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { today, niceDate, addDays, weekdayCN } from "@/utils/date";
import { weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import {
  isWerunAutoSyncEnabled,
  resumeWerunAutoSync,
  syncWeRunSteps,
} from "@/utils/werun";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
const summary = ref(null);
const plan = ref(null);
const overview = ref(null);
const week = ref([]);
const weights = ref([]); // 近 30 天体重（升序），用于"较上次"徽章

const dateText = computed(() => niceDate(today()));
const greetText = computed(() => {
  const h = new Date().getHours();
  if (h < 6) return "夜深了";
  if (h < 11) return "早上好";
  if (h < 14) return "中午好";
  if (h < 18) return "下午好";
  return "晚上好";
});
// 带昵称的问候,如"早上好,小明"
const greetTitle = computed(() => {
  const n = user.displayName;
  const isDefault = n === "微信用户" || n === "运动达人" || n === "测试用户";
  return isDefault ? greetText.value : `${greetText.value},${n}`;
});

// 优先显示今天称的体重；今天没称则回退到最近一次记录（overview.current_weight）
const currentWeight = computed(() => {
  if (summary.value?.weight_kg != null) return weightFromKg(summary.value.weight_kg);
  if (overview.value?.current_weight != null)
    return weightFromKg(overview.value.current_weight);
  return null;
});
const targetWeight = computed(() =>
  overview.value?.target_weight != null ? weightFromKg(overview.value.target_weight) : null
);
const startWeight = computed(() =>
  overview.value?.start_weight != null ? weightFromKg(overview.value.start_weight) : null
);
const progress = computed(() => plan.value?.progress ?? null);

// "较上次"徽章：最近两次体重记录的差值（前端可算，不需要后端改动）
const lastDelta = computed(() => {
  const list = weights.value;
  if (!list || list.length < 2) return null;
  const latest = Number(list[list.length - 1].weight_kg);
  const prev = Number(list[list.length - 2].weight_kg);
  if (!Number.isFinite(latest) || !Number.isFinite(prev)) return null;
  const d = latest - prev;
  if (Math.abs(d) < 0.05) {
    return { cls: "flat", text: "持平", aria: "体重与上次基本持平" };
  }
  const shown = Math.abs(weightFromKg(d)).toFixed(1);
  return d < 0
    ? { cls: "down", text: shown, aria: `体重较上次下降 ${shown} ${weightUnitLabel.value}` }
    : { cls: "up", text: shown, aria: `体重较上次上升 ${shown} ${weightUnitLabel.value}` };
});

const intake = computed(() => Math.round(summary.value?.intake_kcal ?? 0));
const burn = computed(() => Math.round(summary.value?.burn_kcal ?? 0));
const protein = computed(() => Math.round(summary.value?.protein ?? 0));
const carbs = computed(() => Math.round(summary.value?.carbs ?? 0));
const fat = computed(() => Math.round(summary.value?.fat ?? 0));
const unknownCount = computed(() => summary.value?.unknown_calorie_count ?? 0);
const budget = computed(() =>
  summary.value?.budget_kcal != null ? Math.round(summary.value.budget_kcal) : null
);
const budgetText = computed(() => (budget.value ? budget.value : "先填资料"));
const remainingText = computed(() => {
  if (!budget.value) return "--";
  const rest = budget.value - intake.value;
  return rest > 0 ? String(rest) : "超 " + Math.abs(rest);
});

const ringStyle = computed(() => {
  const pct = budget.value
    ? (Math.min(intake.value / budget.value, 1.5) / 1.5) * 100
    : 0;
  const over = budget.value && intake.value > budget.value;
  const color = over ? "var(--red-fill)" : "var(--brand-fill)";
  return {
    background: `conic-gradient(${color} ${pct}%, var(--ring-track) ${pct}%)`,
  };
});

// 供能比：热量来源占比（蛋白/碳水 4 kcal/g，脂肪 9 kcal/g）
const macroPct = computed(() => {
  const p = protein.value * 4;
  const c = carbs.value * 4;
  const f = fat.value * 9;
  const t = p + c + f;
  if (!t) return null;
  const r = (v) => Math.round((v / t) * 1000) / 10;
  return { p: r(p), c: r(c), f: r(f) };
});

const tasks = computed(() => {
  const s = summary.value;
  return [
    { key: "w", tab: 0, text: "体重", icon: "scale", iconVar: "brand", done: !!(s && s.weight_kg) },
    { key: "m", tab: 1, text: "饮食", icon: "tools-kitchen-2", iconVar: "amber", done: !!(s && s.meal_count > 0) },
    { key: "e", tab: 2, text: "运动", icon: "run", iconVar: "blue", done: !!(s && s.exercise_count > 0) },
  ];
});
const doneCount = computed(() => tasks.value.filter((t) => t.done).length);

const weekCount = computed(() => week.value.filter((d) => d.active).length);
const weekChangeNum = computed(() => {
  const r = overview.value?.weekly_rate;
  return r == null ? null : Number(r);
});
const weekChangeText = computed(() => {
  const v = weekChangeNum.value;
  if (v == null) return "数据不足";
  if (Math.abs(v) < 0.1) return "持平";
  const shown = weightFromKg(v);
  return (shown > 0 ? "+" : "") + shown.toFixed(2);
});
const weekDeltaCls = computed(() => {
  const v = weekChangeNum.value;
  if (v == null || Math.abs(v) < 0.1) return "flat";
  return v < 0 ? "down" : "up";
});

function goRecord(tab) {
  uni.setStorageSync("record_tab", tab);
  uni.switchTab({ url: "/pages/record/record" });
}

async function load() {
  try {
    await user.ensureLogin();
    // 刷新用户资料，保证头像昵称修改后即时生效
    await user.loadProfile();
    const d = today();
    const [s, p, o, w] = await Promise.all([
      statsApi.summary(d),
      statsApi.plan(),
      statsApi.overview(),
      // 近 30 天体重：给"较上次"徽章用（接口与记录页共用，不新增后端）
      recordApi.listWeight({ start: addDays(d, -30), end: d }).catch(() => []),
    ]);
    summary.value = s;
    plan.value = p;
    overview.value = o;
    weights.value = w || [];

    // 近 7 天打卡情况（月历接口返回 { year, month, summary, days }）
    const cal = await statsApi.calendar(Number(d.slice(0, 4)), Number(d.slice(5, 7)));
    const map = {};
    ((cal && cal.days) || []).forEach((i) => (map[i.date] = i));
    const list = [];
    for (let i = 6; i >= 0; i--) {
      const date = addDays(d, -i);
      const item = map[date];
      list.push({
        date,
        label: weekdayCN(date),
        active: !!(item && (item.has_meal || item.weight_recorded || item.exercise)),
      });
    }
    week.value = list;

  } catch (e) {
    console.error(e);
  }
}

onShow(() => {
  load();
  loadSteps();
  // 已授权微信运动则静默同步；未授权不弹窗打扰，卡片上点击时再申请
  if (typeof wx !== "undefined" && wx.getSetting) {
    wx.getSetting({
      success: (s) => {
        if (s.authSetting && s.authSetting["scope.werun"]) {
          stepsDenied.value = false;
          if (isWerunAutoSyncEnabled()) syncSteps(true);
        } else {
          stepsDenied.value = true;
        }
      },
    });
  }
});

// ---------------- 今日步数（微信运动） ----------------
const steps = ref(null); // 今日步数，null = 还没有数据
const stepsAvg7 = ref(null);
const stepsSyncing = ref(false);
const stepsDenied = ref(false);

const stepsTip = computed(() =>
  stepsDenied.value ? "未授权微信运动，点这里去开启" : "点击同步微信运动"
);
// 底部提示三态：同步中 → 引导同步 → 已同步（不再展示日均，信息太挤）
const stepsFoot = computed(() => {
  if (stepsSyncing.value) return "同步中…";
  if (steps.value === null) return stepsTip.value;
  return "今日已同步";
});

async function loadSteps() {
  try {
    const list = await recordApi.listSteps(7);
    const d = today();
    const cur = (list || []).find((x) => x.record_date === d);
    steps.value = cur ? cur.steps : null;
    stepsAvg7.value =
      list && list.length
        ? Math.round(list.reduce((a, b) => a + Number(b.steps), 0) / list.length)
        : null;
  } catch (e) {
    /* 静默，卡片显示 -- */
  }
}

/** silent=true：仅已授权时静默同步，不打扰用户 */
async function syncSteps(silent) {
  if (stepsSyncing.value) return;
  stepsSyncing.value = true;
  try {
    await syncWeRunSteps(!silent);
    if (!silent) resumeWerunAutoSync();
    stepsDenied.value = false;
    await loadSteps();
    if (!silent) uni.showToast({ title: "已同步", icon: "success" });
  } catch (e) {
    if (/未授权/.test(e.message || "")) {
      stepsDenied.value = true;
      if (!silent) uni.showToast({ title: "需要微信运动授权", icon: "none" });
    } else if (!silent) {
      uni.showToast({ title: e.message || "同步失败", icon: "none" });
    }
  } finally {
    stepsSyncing.value = false;
  }
}

function onStepsTap() {
  syncSteps(false);
}
</script>

<style scoped lang="scss">
/* ============ 页面 ============ */
.page {
  background: var(--bg);
  padding-bottom: 48rpx;
  min-height: 100vh;
}
.num { font-variant-numeric: tabular-nums; }

/* ============ 顶部问候 ============ */
.hero {
  padding: 32rpx var(--pad-x) 8rpx;
  .title {
    display: block;
    font-size: 50rpx;
    font-weight: 600;
    color: var(--ink);
    letter-spacing: -1rpx;
    line-height: 1.25;
  }
  .date-chip {
    display: inline-block;
    margin-top: 8rpx;
    font-size: 25rpx;
    color: var(--ink-3);
    font-variant-numeric: tabular-nums;
  }
}

/* ============ 今日热量：图标三色分离（v4：靛蓝 / 深橙 / 深天蓝） ============ */
.tag {
  font-size: 22rpx;
  padding: 8rpx 20rpx;
  border-radius: var(--r-pill);
  flex-shrink: 0;
  &.amber { color: var(--amber); background: var(--amber-tint); }
}
.ring-row {
  display: flex;
  align-items: center;
}
.ring {
  width: 200rpx;
  height: 200rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.ring-inner {
  width: 156rpx;
  height: 156rpx;
  border-radius: 50%;
  background: var(--card);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.ring-num {
  font-size: 44rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -1rpx;
  font-variant-numeric: tabular-nums;
}
.ring-label {
  font-size: 21rpx;
  color: var(--ink-3);
  margin-top: 4rpx;
}
.ring-info {
  margin-left: 32rpx;
  flex: 1;
  min-width: 0;
}
.info-line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 26rpx;
  color: var(--ink-2);
  margin-bottom: 20rpx;
  &:last-child { margin-bottom: 0; }
}
.kpi { display: flex; align-items: center; }
.kpi-ico {
  display: flex;
  align-items: center;
  margin-right: 14rpx;
}
.info-num {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}

/* 供能比分段条 */
.mbar {
  display: flex;
  height: 16rpx;
  border-radius: var(--r-pill);
  overflow: hidden;
  background: var(--surface-2);
  margin-top: 32rpx;
}
.mseg {
  height: 100%;
  &.p { background: var(--brand-fill); }
  &.c { background: var(--amber-fill); }
  &.f { background: var(--blue-fill); }
}
.mlegend {
  display: flex;
  justify-content: space-between;
  margin-top: 16rpx;
  gap: 12rpx;
}
.ml-item {
  display: flex;
  align-items: center;
  gap: 8rpx;
  font-size: 23rpx;
  color: var(--ink-3);
  min-width: 0;
}
.ml-dot {
  width: 14rpx;
  height: 14rpx;
  border-radius: 4rpx;
  flex-shrink: 0;
  &.p { background: var(--brand-fill); }
  &.c { background: var(--amber-fill); }
  &.f { background: var(--blue-fill); }
}
.mv {
  color: var(--ink);
  font-weight: 600;
}

/* ============ 并排双卡 ============ */
.pair-tap .pair-label,
.pair-tap .pair-num { transition: opacity var(--d-fast) var(--e-out); }
.pair-hover { opacity: 0.82; }
.lbl-ico {
  display: flex;
  align-items: center;
}
.pair-goal {
  align-self: flex-start;
  font-size: 22rpx;
  font-weight: 600;
  color: var(--brand);
  background: var(--brand-tint);
  padding: 10rpx 20rpx;
  border-radius: var(--r-pill);
}

/* ============ 今日记录（任务 + 打卡） ============ */
.task-count {
  font-size: 22rpx;
  color: var(--ink-3);
  flex-shrink: 0;
}
.task {
  display: flex;
  align-items: center;
  padding: 16rpx 0;
  &:not(:last-child) { border-bottom: 1rpx solid var(--line); }
}
.task-box {
  width: 46rpx;
  height: 46rpx;
  border-radius: 50%;
  border: 2rpx solid var(--line-strong);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: var(--card);
  &.done { background: var(--grad-brand); border-color: transparent; }
}
.task-ico {
  display: flex;
  align-items: center;
  margin-left: 20rpx;
  flex-shrink: 0;
}
.task-text {
  font-size: 28rpx;
  color: var(--ink-2);
  margin-left: 16rpx;
  flex: 1;
  min-width: 0;
  &.done { color: var(--ink-4); }
}
.task-action {
  font-size: 24rpx;
  font-weight: 600;
  color: var(--brand);
  background: var(--brand-tint);
  padding: 12rpx 24rpx;
  border-radius: var(--r-pill);
  flex-shrink: 0;
}

/* 本周打卡（7 等分） */
.week-block {
  margin-top: 24rpx;
  padding-top: 24rpx;
  border-top: 1rpx solid var(--line);
}
.week-grid {
  display: flex;
  gap: 8rpx;
}
.week-day {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.wd-label {
  font-size: 23rpx;
  color: var(--ink-3);
  margin-bottom: 12rpx;
  &.on { color: var(--brand); font-weight: 700; }
}
.wd-badge {
  width: 56rpx;
  height: 56rpx;
  max-width: 100%;
  border-radius: 18rpx;
  background: var(--surface-2);
  display: flex;
  align-items: center;
  justify-content: center;
  &.on {
    background: var(--grad-brand);
  }
}
.week-sum {
  margin-top: 28rpx;
  font-size: 24rpx;
  color: var(--ink-2);
  line-height: 1.7;
  display: flex;
  align-items: center;
}
.hl {
  color: var(--brand);
  font-weight: 700;
  padding: 0 4rpx;
}
</style>
