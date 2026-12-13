<template>
  <view class="sheet-root" v-show="rendered">
    <view
      class="mask"
      :class="{ show: opened }"
      @click="close"
      @touchmove.stop.prevent="noop"
    />

    <view class="panel" :class="{ show: opened }">
      <!-- 头部 -->
      <view class="s-head">
        <view class="s-title">
          <text class="st-main">{{ titleText }}</text>
          <text class="st-sub">{{ subtitleText }}</text>
        </view>
        <view class="s-close hit" @click="close">
          <AppIcon name="chevron-down" size="36" variant="default" />
        </view>
      </view>

      <scroll-view class="s-body" scroll-y>
        <!-- 加载中 -->
        <view class="s-loading" v-if="loading">
          <text class="sl-text">加载中…</text>
        </view>

        <template v-else-if="detail">
          <!-- 今日完成度 -->
          <view class="score-box" :class="'lv-' + detail.level">
            <view class="sb-left">
              <text class="sb-num num">{{ detail.score }}</text>
              <text class="sb-unit">%</text>
            </view>
            <view class="sb-right">
              <text class="sb-label">今日完成度</text>
              <text class="sb-level">{{ levelText }}</text>
            </view>
          </view>

          <!-- 体重 -->
          <view class="block">
            <view class="b-head">
              <AppIcon name="scale" size="30" color="var(--icon-weight)" />
              <text class="b-title">体重</text>
            </view>
            <view class="b-row">
              <text class="b-main num" v-if="weightText">{{ weightText }}</text>
              <text class="b-main empty" v-else>未记录</text>
              <text class="b-change num" :class="weightChangeClass" v-if="weightChangeText">
                {{ weightChangeText }}
              </text>
            </view>
          </view>

          <!-- 饮食 -->
          <view class="block">
            <view class="b-head">
              <AppIcon name="tools-kitchen-2" size="30" color="var(--icon-food)" />
              <text class="b-title">饮食</text>
            </view>
            <view class="b-row">
              <text class="b-main num">{{ calorieText }}</text>
              <text class="b-tag" :class="{ on: detail.status.calorieTargetMet }">
                {{ calorieTagText }}
              </text>
            </view>
            <view class="b-sub">
              <text>蛋白质 {{ proteinText }}g</text>
              <text class="dot-sep">·</text>
              <text>脂肪 {{ fatText }}g</text>
              <text class="dot-sep">·</text>
              <text>碳水 {{ carbsText }}g</text>
            </view>
          </view>

          <!-- 步数 -->
          <view class="block" v-if="detail.steps.available">
            <view class="b-head">
              <AppIcon name="shoe" size="30" color="var(--icon-exercise)" />
              <text class="b-title">步数</text>
            </view>
            <view class="b-row">
              <text class="b-main num">{{ stepsText }}</text>
              <text class="b-tag" :class="{ on: detail.status.stepsTargetMet }">
                {{ detail.status.stepsTargetMet ? "已达标" : "未达标" }}
              </text>
            </view>
          </view>

          <!-- 运动（不参与评分，只展示） -->
          <view class="block">
            <view class="b-head">
              <AppIcon name="run" size="30" color="var(--icon-exercise)" />
              <text class="b-title">运动</text>
            </view>
            <template v-if="detail.exercise.hasExercise">
              <view class="b-row">
                <text class="b-main">{{ exerciseNameText }}</text>
                <text class="b-tag" :class="{ on: true }">{{ exerciseMinutesText }}</text>
              </view>
              <view class="b-sub" v-if="detail.exercise.calories > 0">
                <text>消耗 {{ exerciseCaloriesText }} kcal</text>
              </view>
            </template>
            <text class="b-main empty" v-else>未记录</text>
          </view>

          <!-- 今日状态 -->
          <view class="status">
            <view class="st-item" v-for="s in statusList" :key="s.key">
              <view class="si-ico" :class="{ on: s.done }">
                <AppIcon v-if="s.done" name="check" size="24" variant="brand" />
              </view>
              <text class="si-text" :class="{ on: s.done }">{{ s.text }}</text>
            </view>
          </view>
        </template>

        <!-- 加载失败 -->
        <view class="s-error" v-else>
          <AppIcon name="alert-circle" size="56" variant="amber" />
          <text class="se-text">数据加载失败</text>
          <text class="se-btn" @click="$emit('retry')">点击重试</text>
        </view>
      </scroll-view>

      <!-- 补记入口：按缺失项动态显示 -->
      <view class="s-foot" v-if="detail && !detail.isFuture && makeupList.length">
        <view
          class="mk-btn"
          :class="{ primary: i === 0 }"
          v-for="(m, i) in makeupList"
          :key="m.key"
          @click="$emit('makeup', m)"
        >
          <AppIcon name="plus" size="26" :variant="i === 0 ? 'white' : 'default'" />
          <text>{{ m.label }}</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, ref, watch, nextTick, onUnmounted } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { weekdayCN } from "@/utils/date";
import { formatWeight, weightFromKg, weightUnitLabel } from "@/utils/weight-unit";

const props = defineProps({
  visible: { type: Boolean, default: false },
  date: { type: String, default: "" },
  /** /summary/day 归一化后的详情；null 且 loading=false 表示加载失败 */
  detail: { type: Object, default: null },
  loading: { type: Boolean, default: false },
});

const emit = defineEmits(["close", "retry", "makeup"]);

/* ---------------- 弹层动画 ---------------- */
const rendered = ref(false);
const opened = ref(false);
let animTimer = null;

function clearAnimTimer() {
  if (animTimer != null) {
    clearTimeout(animTimer);
    animTimer = null;
  }
}

watch(
  () => props.visible,
  (v) => {
    clearAnimTimer();
    if (v) {
      rendered.value = true;
      nextTick(() => {
        animTimer = setTimeout(() => {
          animTimer = null;
          opened.value = true;
        }, 20);
      });
    } else {
      opened.value = false;
      animTimer = setTimeout(() => {
        animTimer = null;
        rendered.value = false;
      }, 260);
    }
  },
  { immediate: true }
);

onUnmounted(clearAnimTimer);

function close() {
  emit("close");
}

/** 空处理：只为了让遮罩层阻止滚动穿透 */
function noop() {}

/* ---------------- 文案 ---------------- */
const LEVEL_TEXT = {
  excellent: "优秀",
  good: "良好",
  normal: "一般",
  empty: "未记录",
};

const titleText = computed(() => {
  const d = props.date;
  if (!d) return "";
  const [, m, day] = d.split("-");
  return `${Number(m)}月${Number(day)}日`;
});
const subtitleText = computed(() => {
  const d = props.date;
  return d ? `周${weekdayCN(d)}` : "";
});
const levelText = computed(() => LEVEL_TEXT[props.detail?.level] || "");

function num(v, decimals = 1) {
  const n = Number(v);
  return Number.isFinite(n) ? n.toFixed(decimals) : "--";
}

const weightText = computed(() => {
  const v = props.detail?.weight?.value;
  return v == null ? "" : `${formatWeight(v)} ${weightUnitLabel.value}`;
});
const weightChangeText = computed(() => {
  const v = props.detail?.weight?.change;
  if (v == null) return "";
  const n = Number(v);
  if (Math.abs(n) < 0.05) return "";
  return `${n < 0 ? "↓" : "↑"} ${Math.abs(weightFromKg(n)).toFixed(1)} ${weightUnitLabel.value}`;
});
const weightChangeClass = computed(() => {
  const v = props.detail?.weight?.change;
  if (v == null) return "";
  return Number(v) < 0 ? "down" : "up";
});

const calorieText = computed(() => {
  const c = props.detail?.calorie;
  if (!c) return "--";
  const intake = Math.round(Number(c.intake) || 0);
  const target = c.target == null ? null : Math.round(Number(c.target));
  return target == null ? `${intake} kcal` : `${intake} / ${target} kcal`;
});
const calorieTagText = computed(() => {
  const c = props.detail?.calorie;
  if (!c || c.target == null) return "未设目标";
  return props.detail.status.calorieTargetMet ? "已达标" : "未达标";
});
const proteinText = computed(() => Math.round(Number(props.detail?.nutrition?.protein) || 0));
const fatText = computed(() => Math.round(Number(props.detail?.nutrition?.fat) || 0));
const carbsText = computed(() => Math.round(Number(props.detail?.nutrition?.carbs) || 0));

const stepsText = computed(() => {
  const s = props.detail?.steps;
  if (!s) return "--";
  const v = s.value == null ? "--" : Number(s.value);
  return `${v} / ${s.target}`;
});

const exerciseNameText = computed(() => {
  const items = props.detail?.exercise?.items || [];
  if (!items.length) return "运动";
  return items.map((i) => i.name).join("、");
});
const exerciseMinutesText = computed(() => `${props.detail?.exercise?.minutes || 0}分钟`);
const exerciseCaloriesText = computed(() =>
  Math.round(Number(props.detail?.exercise?.calories) || 0)
);

const statusList = computed(() => {
  const d = props.detail;
  if (!d) return [];
  const list = [
    {
      key: "weight",
      done: !!d.status.weightRecorded,
      text: d.status.weightRecorded ? "已记录体重" : "未记录体重",
    },
    {
      key: "food",
      done: !!d.status.foodRecorded,
      text: d.status.foodRecorded ? "饮食记录完成" : "饮食记录未完成",
    },
    {
      key: "calorie",
      done: !!d.status.calorieTargetMet,
      text: d.status.calorieTargetMet ? "热量达标" : "热量未达标",
    },
  ];
  // 未授权微信步数时不显示步数状态，避免出现永远灰掉的无效项
  if (d.steps && d.steps.available) {
    list.push({
      key: "steps",
      done: !!d.status.stepsTargetMet,
      text: d.status.stepsTargetMet ? "步数达标" : "步数未达标",
    });
  }
  list.push({
    key: "exercise",
    done: !!d.exercise.hasExercise,
    text: d.exercise.hasExercise ? "今日有运动" : "今日无运动",
  });
  return list;
});

/* ---------------- 补记 ---------------- */
const makeupList = computed(() => {
  const d = props.detail;
  if (!d || d.isFuture) return [];
  const list = [];
  if (!d.status.weightRecorded) {
    list.push({ key: "weight", tab: 0, label: "补记体重" });
  }
  if (!d.status.foodRecorded) {
    list.push({ key: "food", tab: 1, label: "补记饮食" });
  }
  if (!d.exercise.hasExercise) {
    list.push({ key: "exercise", tab: 2, label: "添加运动" });
  }
  return list;
});
</script>

<style scoped lang="scss">
.sheet-root {
  position: fixed;
  inset: 0;
  z-index: 900;
}

.mask {
  position: absolute;
  inset: 0;
  background: var(--color-text-alpha-0-45);
  opacity: 0;
  transition: opacity var(--d-base) var(--e-out);
  &.show {
    opacity: 1;
  }
}

.panel {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  max-height: 82vh;
  background: var(--sheet-bg);
  border-radius: var(--r-card) var(--r-card) 0 0;
  box-shadow: var(--shadow-float);
  transform: translateY(100%);
  transition: transform var(--d-base) var(--e-out);
  display: flex;
  flex-direction: column;
  &.show {
    transform: translateY(0);
  }
}

.s-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 28rpx 32rpx 16rpx;
  border-bottom: 1rpx solid var(--line);
  flex-shrink: 0;
}
.s-title {
  display: flex;
  align-items: baseline;
}
.st-main {
  font-size: 34rpx;
  font-weight: 700;
  color: var(--ink);
}
.st-sub {
  font-size: 24rpx;
  color: var(--ink-3);
  margin-left: 16rpx;
}
.s-close {
  width: 64rpx;
  height: 64rpx;
  border-radius: 50%;
  background: var(--surface-2);
  display: flex;
  align-items: center;
  justify-content: center;
}

.s-body {
  flex: 1;
  min-height: 0;
  /* 兜底：部分机型 flex 高度算不出来时，至少保证内容可滚动 */
  max-height: 58vh;
  padding: 8rpx 32rpx 24rpx;
  box-sizing: border-box;
}

.s-loading,
.s-error {
  padding: 80rpx 0;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.sl-text {
  font-size: 26rpx;
  color: var(--ink-3);
}
.se-text {
  font-size: 28rpx;
  color: var(--ink-2);
  margin-top: 20rpx;
}
.se-btn {
  margin-top: 20rpx;
  font-size: 26rpx;
  color: var(--brand);
  padding: 12rpx 32rpx;
  border: 1rpx solid var(--brand);
  border-radius: var(--r-pill);
}

/* 完成度 */
.score-box {
  display: flex;
  align-items: center;
  padding: 28rpx 32rpx;
  border-radius: var(--r-md);
  background: var(--surface-2);
  margin: 24rpx 0 8rpx;
  &.lv-excellent {
    background: var(--brand-tint);
  }
  &.lv-good {
    background: var(--good-tint);
  }
  &.lv-normal {
    background: var(--amber-tint);
  }
}
.sb-left {
  display: flex;
  align-items: baseline;
  margin-right: 24rpx;
}
.sb-num {
  font-size: 64rpx;
  font-weight: 700;
  color: var(--ink);
  line-height: 1;
}
.sb-unit {
  font-size: 26rpx;
  color: var(--ink-3);
  margin-left: 4rpx;
}
.sb-label {
  display: block;
  font-size: 22rpx;
  color: var(--ink-3);
}
.sb-level {
  display: block;
  font-size: 30rpx;
  font-weight: 600;
  color: var(--ink);
  margin-top: 4rpx;
}

/* 分区 */
.block {
  padding: 24rpx 0;
  border-bottom: 1rpx solid var(--line);
}
.b-head {
  display: flex;
  align-items: center;
  margin-bottom: 12rpx;
}
.b-title {
  font-size: 24rpx;
  color: var(--ink-3);
  margin-left: 12rpx;
}
.b-row {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
}
.b-main {
  font-size: 34rpx;
  font-weight: 600;
  color: var(--ink);
  &.empty {
    font-size: 28rpx;
    font-weight: 400;
    color: var(--ink-3);
  }
}
.b-change {
  font-size: 24rpx;
  margin-left: 16rpx;
  &.down {
    color: var(--brand-deep);
  }
  &.up {
    color: var(--amber);
  }
}
.b-tag {
  margin-left: 16rpx;
  font-size: 20rpx;
  color: var(--ink-3);
  background: var(--surface-2);
  padding: 4rpx 16rpx;
  border-radius: var(--r-pill);
  &.on {
    color: var(--brand-deep);
    background: var(--brand-tint);
    font-weight: 600;
  }
}
.b-sub {
  margin-top: 8rpx;
  font-size: 22rpx;
  color: var(--ink-3);
}
.dot-sep {
  margin: 0 10rpx;
}

/* 今日状态 */
.status {
  padding: 24rpx 0 8rpx;
}
.st-item {
  display: flex;
  align-items: center;
  padding: 10rpx 0;
}
.si-ico {
  width: 36rpx;
  height: 36rpx;
  border-radius: 50%;
  border: 2rpx solid var(--dot-off);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 16rpx;
  flex-shrink: 0;
  &.on {
    border-color: var(--brand);
    background: var(--brand-tint);
  }
}
.si-text {
  font-size: 26rpx;
  color: var(--ink-3);
  &.on {
    color: var(--ink-2);
    font-weight: 500;
  }
}

/* 补记 */
.s-foot {
  display: flex;
  gap: 16rpx;
  padding: 20rpx 32rpx calc(24rpx + env(safe-area-inset-bottom));
  border-top: 1rpx solid var(--line);
  flex-shrink: 0;
}
.mk-btn {
  flex: 1;
  height: 84rpx;
  border-radius: var(--r-pill);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  font-size: 26rpx;
  color: var(--ink-2);
  background: var(--surface-2);
  border: 1rpx solid var(--line);
  &.primary {
    background: var(--grad-brand);
    color: var(--on-brand);
    border: none;
    box-shadow: var(--shadow-btn);
  }
}
</style>
