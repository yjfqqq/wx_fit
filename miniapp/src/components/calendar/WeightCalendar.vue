<template>
  <view class="cal">
    <!-- ============ 月份切换 ============ -->
    <view class="card">
      <view class="m-head">
        <view class="m-title">
          <AppIcon name="calendar" size="34" variant="brand" />
          <text class="mt-text">减肥日历</text>
        </view>
        <view class="m-nav">
          <view class="m-arrow hit" @click="shift(-1)">
            <AppIcon name="chevron-left" size="34" variant="default" />
          </view>
          <text class="m-ym num">{{ year }}年{{ month }}月</text>
          <view class="m-arrow hit" :class="{ dim: atCurrentMonth }" @click="shift(1)">
            <AppIcon name="chevron-right" size="34" variant="default" />
          </view>
        </view>
      </view>

      <!-- 星期表头：中国习惯周一为首 -->
      <view class="week-row">
        <text class="wk" v-for="w in WEEK_LABELS" :key="w">{{ w }}</text>
      </view>

      <!-- ============ 月历网格 ============ -->
      <view class="grid">
        <CalendarDayCell
          v-for="(cellDate, i) in cells"
          :key="i"
          :day="dayMap[cellDate] || null"
          @tap="openDay"
        />
      </view>

      <!-- 状态点图例：颜色与格子里的点一一对应 -->
      <view class="legend">
        <view class="lg">
          <text class="dot d-weight on" />
          <text class="lg-t">体重</text>
        </view>
        <view class="lg">
          <text class="dot d-food on" />
          <text class="lg-t">饮食</text>
        </view>
        <view class="lg" v-if="stepsAvailable">
          <text class="dot d-steps on" />
          <text class="lg-t">步数</text>
        </view>
        <view class="lg">
          <AppIcon name="run" size="26" color="var(--icon-exercise)" />
          <text class="lg-t">运动</text>
        </view>
      </view>

      <!-- 加载 / 失败 -->
      <view class="state" v-if="loading">
        <text class="st-text">加载中…</text>
      </view>
      <view class="state" v-else-if="error">
        <AppIcon name="alert-circle" size="48" variant="amber" />
        <text class="st-text">数据加载失败</text>
        <text class="st-btn" @click="reload">点击重试</text>
      </view>
    </view>

    <!-- ============ 空月份 ============ -->
    <view class="card empty-card" v-if="showEmpty">
      <AppIcon name="chart-line" size="64" variant="brand" />
      <text class="e-title">这个月还没有记录</text>
      <text class="e-sub">开始记录体重、饮食或步数，这里就会生成你的减肥日历。</text>
      <view class="e-btn" @click="startRecord">
        <AppIcon name="plus" size="28" variant="white" />
        <text>开始记录</text>
      </view>
    </view>

    <!-- ============ 月度统计 ============ -->
    <MonthSummary :summary="summary" :has-data="!loading && !error && hasData" />

    <!-- ============ 每日详情 ============ -->
    <DayDetailSheet
      :visible="sheetVisible"
      :date="selectedDate"
      :detail="detail"
      :loading="detailLoading"
      @close="sheetVisible = false"
      @retry="openDay({ date: selectedDate })"
      @makeup="onMakeup"
    />
  </view>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { monthGrid, shiftMonth, today } from "@/utils/date";
import { hasWerunAuth } from "@/utils/werun";
import { openRecord } from "@/utils/record-intent";
import AppIcon from "@/components/AppIcon.vue";
import CalendarDayCell from "./CalendarDayCell.vue";
import DayDetailSheet from "./DayDetailSheet.vue";
import MonthSummary from "./MonthSummary.vue";

const WEEK_LABELS = ["一", "二", "三", "四", "五", "六", "日"];

const emit = defineEmits(["dirty"]);
const user = useUserStore();

const now = today();
const year = ref(Number(now.slice(0, 4)));
const month = ref(Number(now.slice(5, 7)));

const days = ref([]);
const summary = ref({});
const loading = ref(false);
const error = ref(false);

const stepsAvailable = ref(false);
const stepsAuthorized = ref(false);

/* ---------------- 缓存与并发控制 ---------------- */
// 页面生命周期内按月缓存；补记后由 refresh() 主动失效
const cache = new Map();
let monthSeq = 0;
let daySeq = 0;

const cells = computed(() => monthGrid(year.value, month.value));
const dayMap = computed(() => {
  const map = {};
  days.value.forEach((d) => {
    map[d.date] = d;
  });
  return map;
});
const hasData = computed(() => (summary.value.recordDays || 0) > 0);
const showEmpty = computed(() => !loading.value && !error.value && !hasData.value);

function monthKey(y, m) {
  return `${y}-${String(m).padStart(2, "0")}`;
}

const atCurrentMonth = computed(() => {
  const cy = Number(now.slice(0, 4));
  const cm = Number(now.slice(5, 7));
  return year.value === cy && month.value === cm;
});

/* ---------------- 数据归一化 ---------------- */
function normalizeDay(d) {
  return {
    date: d.date,
    score: Number(d.score) || 0,
    level: d.level || "empty",
    weight: d.weight == null ? null : Number(d.weight),
    weightRecorded: !!d.weight_recorded,
    foodRecorded: !!d.food_recorded,
    calorieTargetMet: !!d.calorie_target_met,
    stepsAvailable: !!d.steps_available,
    stepsTargetMet: !!d.steps_target_met,
    exercise: !!d.exercise,
    // 后端已按 UTC+8 判断，这里再兜一层本地日期，双保险
    isFuture: !!d.is_future || d.date > today(),
    isToday: !!d.is_today,
  };
}

function normalizeSummary(s) {
  return {
    recordDays: s.record_days || 0,
    excellentDays: s.excellent_days || 0,
    calorieTargetDays: s.calorie_target_days || 0,
    exerciseDays: s.exercise_days || 0,
    avgSteps: s.avg_steps == null ? null : Number(s.avg_steps),
    weightChange: s.weight_change == null ? null : Number(s.weight_change),
    waistChange: s.waist_change == null ? null : Number(s.waist_change),
    streakDays: s.streak_days || 0,
    maxStreakDays: s.max_streak_days || 0,
    stepsAvailable: !!s.steps_available,
  };
}

function normalizeDetail(d) {
  return {
    date: d.date,
    score: Number(d.score) || 0,
    level: d.level || "empty",
    isFuture: !!d.is_future || d.date > today(),
    weight: {
      value: d.weight?.value == null ? null : Number(d.weight.value),
      change: d.weight?.change == null ? null : Number(d.weight.change),
    },
    calorie: {
      intake: Number(d.calorie?.intake) || 0,
      target: d.calorie?.target == null ? null : Number(d.calorie.target),
    },
    nutrition: {
      protein: Number(d.nutrition?.protein) || 0,
      fat: Number(d.nutrition?.fat) || 0,
      carbs: Number(d.nutrition?.carbs) || 0,
    },
    steps: {
      available: !!d.steps?.available,
      value: d.steps?.value == null ? null : Number(d.steps.value),
      target: Number(d.steps?.target) || 8000,
    },
    exercise: {
      hasExercise: !!d.exercise?.has_exercise,
      minutes: Number(d.exercise?.minutes) || 0,
      calories: Number(d.exercise?.calories) || 0,
      items: (d.exercise?.items || []).map((i) => ({
        name: i.name || "运动",
        minutes: Number(i.minutes) || 0,
      })),
    },
    status: {
      weightRecorded: !!d.status?.weight_recorded,
      foodRecorded: !!d.status?.food_recorded,
      calorieTargetMet: !!d.status?.calorie_target_met,
      stepsTargetMet: !!d.status?.steps_target_met,
    },
  };
}

/* ---------------- 月历请求 ---------------- */
async function loadMonth(force = false) {
  const key = monthKey(year.value, month.value);
  if (!force && cache.has(key)) {
    const hit = cache.get(key);
    days.value = hit.days;
    summary.value = hit.summary;
    error.value = false;
    return;
  }

  const seq = ++monthSeq;
  loading.value = true;
  error.value = false;
  try {
    await user.ensureLogin();
    const data = await statsApi.calendar(year.value, month.value, stepsAuthorized.value);
    if (seq !== monthSeq) return; // 快速连点切月时丢弃旧请求结果
    const payload = {
      days: (data.days || []).map(normalizeDay),
      summary: normalizeSummary(data.summary || {}),
    };
    cache.set(key, payload);
    days.value = payload.days;
    summary.value = payload.summary;
    stepsAvailable.value = !!(data.summary && data.summary.steps_available);
  } catch (e) {
    if (seq !== monthSeq) return;
    console.error(e);
    error.value = true;
    days.value = [];
    summary.value = {};
  } finally {
    if (seq === monthSeq) loading.value = false;
  }
}

function shift(delta) {
  if (delta > 0 && atCurrentMonth.value) return; // 不允许翻到未来月份
  const next = shiftMonth(year.value, month.value, delta);
  year.value = next.year;
  month.value = next.month;
  loadMonth();
}

function reload() {
  loadMonth(true);
}

/** 补记返回后调用：让当前月份缓存失效并重新拉取 */
function refresh() {
  cache.delete(monthKey(year.value, month.value));
  return loadMonth(true);
}

/* ---------------- 每日详情 ---------------- */
const sheetVisible = ref(false);
const selectedDate = ref("");
const detail = ref(null);
const detailLoading = ref(false);

async function openDay(day) {
  if (!day || !day.date) return;
  const seq = ++daySeq;
  selectedDate.value = day.date;
  sheetVisible.value = true;
  detail.value = null;
  detailLoading.value = true;
  try {
    await user.ensureLogin();
    const data = await statsApi.day(day.date, stepsAuthorized.value);
    if (seq !== daySeq) return;
    detail.value = normalizeDetail(data);
  } catch (e) {
    if (seq !== daySeq) return;
    console.error(e);
    detail.value = null;
  } finally {
    if (seq === daySeq) detailLoading.value = false;
  }
}

/* ---------------- 补记 ---------------- */
function onMakeup(item) {
  const date = selectedDate.value;
  sheetVisible.value = false;
  emit("dirty"); // 通知页面：返回时需要刷新日历
  openRecord(date, item.tab);
}

function startRecord() {
  emit("dirty");
  openRecord(today(), 0);
}

onMounted(async () => {
  try {
    stepsAuthorized.value = await hasWerunAuth();
  } catch (e) {
    stepsAuthorized.value = false;
  }
  loadMonth();
});

defineExpose({ refresh });
</script>

<style scoped lang="scss">
.card {
  background: var(--card);
  border: 1rpx solid var(--line);
  border-radius: var(--r-card);
  padding: var(--pad-card);
  margin: var(--gap-card) var(--pad-x) 0;
  box-shadow: var(--shadow-card);
}

/* 月份切换 */
.m-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20rpx;
}
.m-title {
  display: flex;
  align-items: center;
}
.mt-text {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--ink);
  margin-left: 12rpx;
}
.m-nav {
  display: flex;
  align-items: center;
}
.m-arrow {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  background: var(--surface-2);
  display: flex;
  align-items: center;
  justify-content: center;
  &.dim {
    opacity: 0.35;
  }
}
.m-ym {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
  min-width: 180rpx;
  text-align: center;
}

/* 星期表头 */
.week-row {
  display: flex;
  padding-bottom: 14rpx;
  border-bottom: 1rpx solid var(--line);
}
.wk {
  flex: 1;
  text-align: center;
  font-size: 24rpx;
  font-weight: 500;
  color: var(--ink-3);
}

/* 7 列网格 */
.grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 10rpx;
  margin-top: 16rpx;
}

/* 图例：颜色与单元格状态点对应，字号放大保证可读 */
.legend {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 32rpx;
  margin-top: 26rpx;
  padding-top: 22rpx;
  border-top: 1rpx solid var(--line);
}
.lg {
  display: flex;
  align-items: center;
}
.lg-t {
  font-size: 24rpx;
  color: var(--ink-2);
  margin-left: 8rpx;
}
.dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  background: var(--dot-off);
}
.d-weight.on {
  background: var(--dot-weight);
}
.d-food.on {
  background: var(--dot-food);
}
.d-steps.on {
  background: var(--dot-steps);
}

/* 加载 / 失败 */
.state {
  padding: 48rpx 0 8rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.st-text {
  font-size: 24rpx;
  color: var(--ink-3);
  margin-top: 12rpx;
}
.st-btn {
  margin-top: 16rpx;
  font-size: 24rpx;
  color: var(--brand);
  padding: 10rpx 32rpx;
  border: 1rpx solid var(--brand);
  border-radius: var(--r-pill);
}

/* 空状态 */
.empty-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 56rpx 32rpx;
}
.e-title {
  font-size: 30rpx;
  font-weight: 600;
  color: var(--ink);
  margin-top: 24rpx;
}
.e-sub {
  font-size: 24rpx;
  color: var(--ink-3);
  text-align: center;
  margin-top: 12rpx;
  line-height: 1.6;
}
.e-btn {
  margin-top: 28rpx;
  height: 84rpx;
  padding: 0 48rpx;
  border-radius: var(--r-pill);
  background: var(--grad-brand);
  box-shadow: var(--shadow-btn);
  display: flex;
  align-items: center;
  gap: 10rpx;
  color: var(--on-brand);
  font-size: 28rpx;
  font-weight: 600;
}
</style>
