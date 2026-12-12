<template>
  <view class="card diet-score">
    <!-- 卡头：饮食评分 + AI 标签 · 右侧日期（与「记录饮食」卡头同源） -->
    <view class="card-head">
      <view class="head-l">
        <view class="icon-badge ai-bg">
          <AppIcon name="score-badge" size="32" color="var(--icon-ai)" />
        </view>
        <text class="card-title">饮食评分</text>
        <view class="ai-chip">
          <text class="ai-chip-star">✦</text>
          <text>AI</text>
        </view>
      </view>
      <text class="date-note">{{ dateLabel }}</text>
    </view>

    <!-- 空态：没有记录不给假分 -->
    <view v-if="!hasRecords" class="ds-empty">
      <text class="ds-empty-t">还没有足够的饮食记录</text>
      <text class="ds-empty-s">记录一餐后即可生成今日饮食评分</text>
    </view>

    <template v-else>
      <!-- 总评分：圆环 + 评语 + 标签 -->
      <view class="ds-overview">
        <view class="ds-ring" :style="{ '--p': ringPercent }">
          <view class="ds-ring-hole">
            <text class="ds-score num">{{ result.score }}</text>
          </view>
        </view>
        <view class="ds-overview-r">
          <text class="ds-level">{{ result.level }}</text>
          <text class="ds-summary">{{ result.summary }}</text>
          <view class="ds-tags" v-if="result.tags.length">
            <view
              v-for="(t, i) in result.tags"
              :key="i"
              class="ds-tag"
              :class="'tone-' + t.tone"
            >
              {{ t.label }}
            </view>
          </view>
        </view>
      </view>
      <text v-if="result.sparse" class="ds-sparse">当前评分仅供参考，记录更多餐次后会更准确</text>

      <!-- 营养完成情况 -->
      <view class="ds-nutrients">
        <view class="ds-sec-title">
          <text>营养完成情况</text>
        </view>
        <view class="ds-nrow" v-for="n in result.nutrients" :key="n.key">
          <view class="ds-nrow-top">
            <AppIcon :name="NUTRI_ICONS[n.key] || 'flame'" size="30" :color="NUTRI_COLORS[n.key] || 'var(--icon-food)'" />
            <text class="ds-nname">{{ n.name }}</text>
            <text class="ds-nval num">
              {{ n.current }} / {{ n.target || "--" }}{{ n.unit }}
            </text>
            <text class="ds-npct num">{{ n.target ? n.percent + "%" : "--" }}</text>
            <text class="ds-nstatus" :class="'tone-' + n.tone">{{ n.status }}</text>
          </view>
          <view class="ds-bar">
            <view class="ds-bar-fill" :class="'tone-' + n.tone" :style="{ width: n.barPercent + '%', backgroundColor: `var(--color-${n.key === 'calorie' ? 'food' : n.key})` }" />
          </view>
        </view>
      </view>

      <!-- 底部：轻量说明 + 重新分析 -->
      <view class="ds-foot">
        <text class="ds-foot-note">AI评分会随当天饮食记录动态更新</text>
        <text class="ds-refresh" :class="{ busy: refreshing }" @click="$emit('refresh')">
          ✦ 重新分析
        </text>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed } from "vue";
import AppIcon from "@/components/AppIcon.vue";

const props = defineProps({
  // calculateDietScore() 的结果；无记录时为 null
  result: { type: Object, default: null },
  hasRecords: { type: Boolean, default: false },
  dateLabel: { type: String, default: "今日" },
  refreshing: { type: Boolean, default: false },
});

defineEmits(["refresh"]);

// 营养行图标/配色：总热量=闪电（轻量、能量语义），碳水=米饭碗，蛋白质=肉，脂肪=奶酪
// 注意 key 必须与 dietScore.js 的 nutrients key 一致：carb 是单数，写成 carbs 会取不到而走 flame fallback
const NUTRI_ICONS = { calorie: "bolt", carb: "rice-bowl", protein: "meat", fat: "cheese" };
const NUTRI_COLORS = {
  calorie: "var(--icon-food)",
  carb: "var(--color-carb)",
  protein: "var(--color-protein)",
  fat: "var(--color-fat)",
};

// 评分环进度：UI 封顶 100%
const ringPercent = computed(() =>
  props.result ? Math.min(props.result.score, 100) : 0
);
</script>

<style scoped>
/* ============ AI 饮食评分卡 ============ */
/* 小程序组件样式隔离，页面 scoped 的 .card / .panel-diet .card 覆盖都进不到这里，
   这里自带一份与饮食面板卡片完全一致的骨架（36rpx 上边距 / 56rpx 圆角 / 31rpx 内边距 / 同描边投影） */
.diet-score {
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  border-radius: 32rpx;
  padding: 30rpx 28rpx;
  margin: 24rpx 28rpx 0;
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);
}
/* 页面作用域的公共类同样进不来，这里补齐卡头/数字所需 */
.diet-score .num {
  font-variant-numeric: tabular-nums;
}
.diet-score .card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.diet-score .card-title {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.2rpx;
}
.icon-badge {
  width: 52rpx;
  height: 52rpx;
  border-radius: 16rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-sizing: border-box;
  box-shadow: inset 0 2rpx 4rpx rgba(255, 255, 255, 0.85);
}
.icon-badge.ai-bg {
  background: linear-gradient(145deg, #eeeaff 0%, #f8f6ff 100%);
  border: 1rpx solid rgba(139, 124, 246, 0.18);
}

/* 卡头 */
.head-l {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.ai-chip {
  display: inline-flex;
  align-items: center;
  gap: 4rpx;
  padding: 4rpx 14rpx;
  border-radius: 999rpx;
  background: var(--color-ai-soft);
  color: var(--color-ai);
  font-size: 22rpx;
  font-weight: 600;
}
.ai-chip-star {
  font-size: 20rpx;
}
.date-note {
  font-size: 23rpx;
  color: var(--ink-3);
}

/* 空态 */
.ds-empty {
  margin-top: 20rpx;
  min-height: 168rpx;
  background: #f6f9f8;
  border-radius: 22rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
}
.ds-empty-t {
  font-size: 26rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.ds-empty-s {
  font-size: 23rpx;
  color: var(--ink-3);
}

/* 总评分 */
.ds-overview {
  margin-top: 22rpx;
  padding: 24rpx;
  background: #f6f9f8;
  border-radius: 22rpx;
  display: flex;
  align-items: center;
  gap: 24rpx;
}
.ds-ring {
  flex-shrink: 0;
  width: 144rpx;
  height: 144rpx;
  border-radius: 50%;
  background: conic-gradient(var(--color-ai) calc(var(--p) * 1%), #e8eceb 0);
  display: flex;
  align-items: center;
  justify-content: center;
}
.ds-ring-hole {
  position: relative;
  width: 118rpx;
  height: 118rpx;
  border-radius: 50%;
  background: #f6f9f8;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ds-score {
  font-size: 44rpx;
  font-weight: 800;
  color: var(--ink);
  line-height: 1;
}
.ds-overview-r {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.ds-level {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
}
.ds-summary {
  margin-top: 8rpx;
  font-size: 24rpx;
  line-height: 1.6;
  /* 比上方评语浅一档：正文色 45% 透明度（介于 --ink-2 与 --ink-3 之间） */
  color: var(--color-text-alpha-0-45);
}
.ds-tags {
  margin-top: 12rpx;
  display: flex;
  flex-wrap: wrap;
  gap: 10rpx;
}
.ds-tag {
  padding: 6rpx 16rpx;
  border-radius: 999rpx;
  font-size: 22rpx;
  font-weight: 600;
}
.ds-tag.tone-good {
  background: var(--brand-tint);
  color: var(--brand-600);
}
.ds-tag.tone-warn {
  background: var(--warn-tint);
  color: var(--icon-warn);
}
.ds-tag.tone-over {
  background: var(--warn-tint);
  color: var(--icon-warn);
}
.ds-sparse {
  display: block;
  margin-top: 14rpx;
  font-size: 22rpx;
  color: var(--ink-3);
}

/* 营养完成情况 */
.ds-nutrients {
  margin-top: 24rpx;
}
.ds-sec-title {
  display: flex;
  align-items: center;
  gap: 8rpx;
  font-size: 26rpx;
  font-weight: 700;
  color: var(--ink);
}
.ds-nrow {
  margin-top: 26rpx;
}
.ds-nrow-top {
  display: flex;
  align-items: center;
  gap: 10rpx;
}
.ds-nname {
  flex-shrink: 0;
  width: 96rpx;
  font-size: 24rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.ds-nval {
  flex: 1;
  min-width: 0;
  font-size: 23rpx;
  color: var(--ink-3);
}
.ds-npct {
  flex-shrink: 0;
  font-size: 23rpx;
  font-weight: 700;
  color: var(--ink-2);
}
.ds-nstatus {
  flex-shrink: 0;
  width: 108rpx;
  text-align: right;
  font-size: 23rpx;
  font-weight: 600;
}
.ds-nstatus.tone-good {
  color: var(--brand-600);
}
.ds-nstatus.tone-warn {
  color: var(--icon-warn);
}
.ds-nstatus.tone-over {
  color: var(--icon-warn);
}
.ds-nstatus.tone-muted {
  color: var(--ink-3);
}
.ds-bar {
  margin-top: 12rpx;
  height: 10rpx;
  border-radius: 999rpx;
  background: #edf2ef;
  overflow: hidden;
}
.ds-bar-fill {
  height: 100%;
  border-radius: 999rpx;
  background: var(--brand-600);
  transition: width 0.4s ease;
}
.ds-bar-fill.tone-warn {
  background: var(--icon-warn);
}
.ds-bar-fill.tone-over {
  background: var(--icon-warn);
}

/* 底部 */
.ds-foot {
  margin-top: 24rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid var(--line);
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.ds-foot-note {
  font-size: 22rpx;
  color: var(--ink-3);
}
.ds-refresh {
  font-size: 24rpx;
  font-weight: 600;
  color: var(--brand-600);
  padding: 6rpx 10rpx;
  transition: opacity 0.2s;
}
.ds-refresh.busy {
  opacity: 0.5;
}
</style>
