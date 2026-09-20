<template>
  <!-- 空白占位：补齐上月末 / 下月初 -->
  <view v-if="!day" class="cell blank" />

  <view
    v-else
    class="cell"
    :class="[levelClass, { 'is-today': day.isToday, 'is-future': day.isFuture }]"
    hover-class="cell-hover"
    hover-stay-time="60"
    @click="onTap"
  >
    <!-- 运动标记：不参与评分，只做状态展示，尺寸刻意压小 -->
    <view class="c-run" v-if="day.exercise">
      <AppIcon name="run" size="18" color="var(--icon-exercise)" />
    </view>

    <!-- 等级色只落在日期圆环上，不再铺满整格：解决「深一块浅一块」的碎感 -->
    <view class="c-ring">
      <text class="c-num">{{ dayNum }}</text>
    </view>

    <!-- 体重：固定占位行，有没有数据行高都一样，整列数字对齐 -->
    <text class="c-weight num" :class="{ phantom: !weightText }">{{ weightText }}</text>

    <!-- 三个状态点分色：绿=体重 / 琥珀=饮食 / 蓝=步数。未授权步数时第三个点不显示 -->
    <view class="c-dots" v-if="!day.isFuture">
      <text class="dot d-weight" :class="{ on: day.weightRecorded }" />
      <text class="dot d-food" :class="{ on: day.foodRecorded }" />
      <text
        v-if="day.stepsAvailable"
        class="dot d-steps"
        :class="{ on: day.stepsTargetMet }"
      />
    </view>
    <view class="c-dots phantom" v-else />
  </view>
</template>

<script setup>
import { computed } from "vue";
import AppIcon from "@/components/AppIcon.vue";
import { formatWeight } from "@/utils/weight-unit";

const props = defineProps({
  /** 归一化后的单日数据；null 表示占位空格 */
  day: { type: Object, default: null },
});

const emit = defineEmits(["tap"]);

const dayNum = computed(() => {
  const d = props.day && props.day.date;
  return d ? Number(d.slice(8, 10)) : "";
});

// 只有当天真的记了体重才显示，没有就整行让位给状态点
const weightText = computed(() => {
  const w = props.day && props.day.weight;
  if (w == null) return "";
  return formatWeight(w);
});

const levelClass = computed(() => {
  if (!props.day || props.day.isFuture) return "lv-empty";
  return `lv-${props.day.level || "empty"}`;
});

function onTap() {
  if (!props.day || props.day.isFuture) return;
  emit("tap", props.day);
}
</script>

<style scoped lang="scss">
.cell {
  position: relative;
  height: 128rpx;
  border-radius: var(--r-sm);
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-start;
  padding-top: 10rpx;
  transition: background var(--d-fast) var(--e-out);
}

.cell-hover {
  background: var(--surface-2);
}

.blank {
  background: transparent;
}

/* ---------- 等级配色：颜色集中在日期圆环，绿 / 浅绿 / 橙 / 灰四档 ---------- */
.c-ring {
  width: 52rpx;
  height: 52rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 3rpx solid transparent; /* 常驻透明描边，今天高亮时不跳布局 */
  transition: background var(--d-fast) var(--e-out);
}
.lv-excellent .c-ring {
  background: var(--brand-tint);
}
.lv-good .c-ring {
  background: var(--good-tint);
}
.lv-normal .c-ring {
  background: var(--amber-tint);
}

.c-num {
  font-size: 27rpx;
  font-weight: 600;
  line-height: 1;
  color: var(--ink);
}
.lv-excellent .c-num {
  color: var(--brand-deep);
}
.lv-good .c-num {
  color: var(--brand);
}
.lv-normal .c-num {
  color: var(--amber);
}

/* 未来日期：浅灰，不判失败、不显示状态点 */
.is-future {
  .c-num {
    color: var(--ink-3);
    opacity: 0.45;
  }
}

/* 今天：品牌色圆环描边，克制高亮，不填满大面积绿色 */
.is-today .c-ring {
  border-color: var(--brand);
}
.is-today .c-num {
  font-weight: 700;
}

/* 体重：固定 26rpx 行，phantom 占位保证整列对齐 */
.c-weight {
  height: 26rpx;
  font-size: 20rpx;
  line-height: 26rpx;
  margin-top: 4rpx;
  color: var(--ink-2);
  &.phantom {
    color: transparent;
  }
}
.is-future .c-weight {
  color: var(--ink-3);
  opacity: 0.45;
}

.c-dots {
  display: flex;
  align-items: center;
  gap: 6rpx;
  margin-top: 5rpx;
  height: 12rpx;
  &.phantom {
    height: 12rpx;
  }
}

.dot {
  width: 11rpx;
  height: 11rpx;
  border-radius: 50%;
  background: var(--dot-off);
  transition: background var(--d-fast) var(--e-out);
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

/* 运动标记：右上角，不抢主状态视觉 */
.c-run {
  position: absolute;
  top: 4rpx;
  right: 6rpx;
  width: 22rpx;
  height: 22rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0.8;
}
</style>
