<template>
  <view class="card" v-if="hasData">
    <view class="card-head">
      <view class="head-l">
        <text class="head-dot c-green" />
        <text class="card-title">本月总结</text>
      </view>
    </view>

    <view class="grid">
      <view class="item" v-for="s in items" :key="s.key">
        <view class="i-ico" :class="s.tone">
          <AppIcon :name="s.icon" size="30" :variant="s.variant" />
        </view>
        <view class="i-body">
          <text class="i-label">{{ s.label }}</text>
          <text class="i-value num" :class="s.valueClass">{{ s.value }}</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { weightFromKg, weightUnitLabel } from "@/utils/weight-unit";

const props = defineProps({
  /** 归一化后的月度统计；没有数据的字段为 null，前端直接隐藏整项 */
  summary: { type: Object, default: () => ({}) },
  hasData: { type: Boolean, default: false },
});

/** 体重 / 腰围变化：下降给绿色，上升给橙色（不用红色，避免制造失败感） */
function changeMeta(value, unit, decimals = 1) {
  if (value == null) return null;
  const v = Number(value);
  if (!Number.isFinite(v)) return null;
  const abs = Math.abs(v).toFixed(decimals);
  if (Math.abs(v) < 0.05) return { text: "持平", cls: "flat" };
  return {
    text: `${v < 0 ? "↓" : "↑"} ${abs}${unit}`,
    cls: v < 0 ? "down" : "up",
  };
}

const items = computed(() => {
  const s = props.summary || {};
  const weight = changeMeta(weightFromKg(s.weightChange), weightUnitLabel.value);
  const waist = changeMeta(s.waistChange, "cm");

  const list = [
    {
      key: "record",
      label: "记录天数",
      value: `${s.recordDays ?? 0}天`,
      icon: "calendar",
      variant: "brand",
      tone: "t-green",
    },
    {
      key: "excellent",
      label: "优秀天数",
      value: `${s.excellentDays ?? 0}天`,
      icon: "check",
      variant: "brand",
      tone: "t-green",
    },
    {
      key: "calorie",
      label: "热量达标",
      value: `${s.calorieTargetDays ?? 0}天`,
      icon: "flame",
      variant: "amber",
      tone: "t-amber",
    },
    {
      key: "exercise",
      label: "运动天数",
      value: `${s.exerciseDays ?? 0}天`,
      icon: "run",
      variant: "brand",
      tone: "t-green",
    },
    {
      key: "streak",
      label: "连续记录",
      value: `${s.streakDays ?? 0}天`,
      icon: "calendar-week",
      variant: "brand",
      tone: "t-green",
    },
    {
      key: "max-streak",
      label: "本月最长连续",
      value: `${s.maxStreakDays ?? 0}天`,
      icon: "trophy",
      variant: "brand",
      tone: "t-green",
    },
  ];

  // 没有数据的项直接不出现，避免出现 null / 0 cm / NaN
  if (s.avgSteps != null) {
    list.push({
      key: "steps",
      label: "平均步数",
      value: String(s.avgSteps),
      icon: "shoe",
      variant: "brand",
      tone: "t-green",
    });
  }
  if (weight) {
    list.push({
      key: "weight",
      label: "体重变化",
      value: weight.text,
      valueClass: weight.cls,
      icon: "scale",
      variant: "brand",
      tone: "t-green",
    });
  }
  if (waist) {
    list.push({
      key: "waist",
      label: "腰围变化",
      value: waist.text,
      valueClass: waist.cls,
      icon: "scale",
      variant: "default",
      tone: "t-plain",
    });
  }

  return list;
});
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
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24rpx;
}
.head-l {
  display: flex;
  align-items: center;
}
.head-dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  margin-right: 16rpx;
  &.c-green {
    background: var(--brand);
  }
}
.card-title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--ink);
}

.grid {
  display: flex;
  flex-wrap: wrap;
}
.item {
  width: 50%;
  display: flex;
  align-items: center;
  padding: 16rpx 0;
  box-sizing: border-box;
}
.i-ico {
  width: 60rpx;
  height: 60rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 18rpx;
  flex-shrink: 0;
  &.t-green {
    background: var(--brand-tint);
  }
  &.t-amber {
    background: var(--amber-tint);
  }
  &.t-plain {
    background: var(--surface-2);
  }
}
.i-body {
  min-width: 0;
}
.i-label {
  display: block;
  font-size: 24rpx;
  color: var(--ink-3);
  line-height: 1.4;
}
.i-value {
  display: block;
  font-size: 32rpx;
  font-weight: 700;
  color: var(--ink);
  line-height: 1.3;
  &.down {
    color: var(--brand-deep);
  }
  &.up {
    color: var(--amber);
  }
  &.flat {
    color: var(--ink-3);
  }
}
</style>
