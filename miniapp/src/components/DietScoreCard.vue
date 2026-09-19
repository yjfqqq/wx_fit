<template>
  <view class="card diet-score">
    <!-- 卡头：● 饮食评分 ✦AI · 右侧日期 -->
    <view class="card-head">
      <view class="head-l">
        <text class="head-dot c-amber" />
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
            <text class="ds-score-unit">分</text>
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
        <text class="ds-sec-title">营养完成情况</text>
        <view class="ds-nrow" v-for="n in result.nutrients" :key="n.key">
          <view class="ds-nrow-top">
            <text class="ds-nname">{{ n.name }}</text>
            <text class="ds-nval num">
              {{ n.current }} / {{ n.target || "--" }}{{ n.unit }}
            </text>
            <text class="ds-npct num">{{ n.target ? n.percent + "%" : "--" }}</text>
            <text class="ds-nstatus" :class="'tone-' + n.tone">{{ n.status }}</text>
          </view>
          <view class="ds-bar">
            <view class="ds-bar-fill" :class="'tone-' + n.tone" :style="{ width: n.barPercent + '%' }" />
          </view>
        </view>
      </view>

      <!-- AI 分析 -->
      <view class="ds-analysis">
        <text class="ds-sec-title">✦ AI 分析</text>
        <view class="ds-sug" v-for="(s, i) in result.suggestions" :key="i">
          <view class="ds-sug-ico" :class="s.type">{{ s.type === "good" ? "✓" : "!" }}</view>
          <view class="ds-sug-body">
            <text class="ds-sug-t">{{ s.title }}</text>
            <text class="ds-sug-d">{{ s.desc }}</text>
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

const props = defineProps({
  // calculateDietScore() 的结果；无记录时为 null
  result: { type: Object, default: null },
  hasRecords: { type: Boolean, default: false },
  dateLabel: { type: String, default: "今日" },
  refreshing: { type: Boolean, default: false },
});

defineEmits(["refresh"]);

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
  background: #ffffff;
  border: 1rpx solid rgba(23, 34, 30, 0.055);
  border-radius: 56rpx;
  padding: 31rpx;
  margin: 36rpx var(--pad-x, 32rpx) 0;
  box-shadow: 0 32rpx 84rpx rgba(29, 44, 38, 0.06);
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
  color: #344052;
}
.diet-score .head-dot {
  width: 14rpx;
  height: 14rpx;
  border-radius: 50%;
  background: var(--amber-fill, #f5c064);
  flex-shrink: 0;
}

/* 卡头 */
.head-l {
  display: flex;
  align-items: center;
  gap: 10rpx;
}
.ai-chip {
  display: inline-flex;
  align-items: center;
  gap: 4rpx;
  margin-left: 4rpx;
  padding: 4rpx 14rpx;
  border-radius: 999rpx;
  background: #e8f5ef;
  color: #176f56;
  font-size: 20rpx;
  font-weight: 700;
}
.ai-chip-star {
  font-size: 20rpx;
}
.date-note {
  font-size: 22rpx;
  color: #818c9a;
}

/* 空态 */
.ds-empty {
  margin-top: 16rpx;
  min-height: 160rpx;
  background: #f7faf9;
  border-radius: 20rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
}
.ds-empty-t {
  font-size: 26rpx;
  font-weight: 600;
  color: #344052;
}
.ds-empty-s {
  font-size: 22rpx;
  color: #818c9a;
}

/* 总评分 */
.ds-overview {
  margin-top: 20rpx;
  padding: 24rpx;
  background: #f7faf9;
  border-radius: 24rpx;
  display: flex;
  align-items: center;
  gap: 24rpx;
}
.ds-ring {
  flex-shrink: 0;
  width: 156rpx;
  height: 156rpx;
  border-radius: 50%;
  background: conic-gradient(#19805f calc(var(--p) * 1%), #e9edf0 0);
  display: flex;
  align-items: center;
  justify-content: center;
}
.ds-ring-hole {
  width: 120rpx;
  height: 120rpx;
  border-radius: 50%;
  background: #f7faf9;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.ds-score {
  font-size: 44rpx;
  font-weight: 800;
  color: #176f56;
  line-height: 1;
}
.ds-score-unit {
  margin-top: 4rpx;
  font-size: 20rpx;
  color: #818c9a;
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
  color: #344052;
}
.ds-summary {
  margin-top: 8rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #818c9a;
}
.ds-tags {
  margin-top: 12rpx;
  display: flex;
  flex-wrap: wrap;
  gap: 10rpx;
}
.ds-tag {
  padding: 6rpx 18rpx;
  border-radius: 999rpx;
  font-size: 21rpx;
  font-weight: 600;
}
.ds-tag.tone-good {
  background: #e8f5ef;
  color: #176f56;
}
.ds-tag.tone-warn {
  background: #fff3df;
  color: #9d691c;
}
.ds-tag.tone-over {
  background: #fdeee4;
  color: #a05a2c;
}
.ds-sparse {
  display: block;
  margin-top: 12rpx;
  font-size: 20rpx;
  color: #818c9a;
}

/* 营养完成情况 */
.ds-nutrients {
  margin-top: 24rpx;
}
.ds-sec-title {
  display: block;
  font-size: 26rpx;
  font-weight: 700;
  color: #344052;
}
.ds-nrow {
  margin-top: 18rpx;
}
.ds-nrow-top {
  display: flex;
  align-items: baseline;
  gap: 14rpx;
}
.ds-nname {
  flex-shrink: 0;
  width: 96rpx;
  font-size: 24rpx;
  font-weight: 600;
  color: #344052;
}
.ds-nval {
  flex: 1;
  min-width: 0;
  font-size: 22rpx;
  color: #818c9a;
}
.ds-npct {
  flex-shrink: 0;
  font-size: 22rpx;
  font-weight: 700;
  color: #344052;
}
.ds-nstatus {
  flex-shrink: 0;
  width: 108rpx;
  text-align: right;
  font-size: 22rpx;
  font-weight: 600;
}
.ds-nstatus.tone-good {
  color: #176f56;
}
.ds-nstatus.tone-warn {
  color: #9d691c;
}
.ds-nstatus.tone-over {
  color: #a05a2c;
}
.ds-nstatus.tone-muted {
  color: #818c9a;
}
.ds-bar {
  margin-top: 10rpx;
  height: 12rpx;
  border-radius: 999rpx;
  background: #e9edf0;
  overflow: hidden;
}
.ds-bar-fill {
  height: 100%;
  border-radius: 999rpx;
  background: #31836b;
  transition: width 0.4s ease;
}
.ds-bar-fill.tone-warn {
  background: #e4b95b;
}
.ds-bar-fill.tone-over {
  background: #e08a5a;
}

/* AI 分析 */
.ds-analysis {
  margin-top: 28rpx;
  padding-top: 24rpx;
  border-top: 1rpx solid #eef1f2;
}
.ds-sug {
  margin-top: 16rpx;
  display: flex;
  align-items: flex-start;
  gap: 14rpx;
}
.ds-sug-ico {
  flex-shrink: 0;
  width: 36rpx;
  height: 36rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22rpx;
  font-weight: 700;
  margin-top: 2rpx;
}
.ds-sug-ico.good {
  background: #e8f5ef;
  color: #176f56;
}
.ds-sug-ico.attention {
  background: #fff3df;
  color: #9d691c;
}
.ds-sug-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.ds-sug-t {
  font-size: 25rpx;
  font-weight: 600;
  color: #344052;
}
.ds-sug-d {
  margin-top: 4rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #818c9a;
}

/* 底部 */
.ds-foot {
  margin-top: 24rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid #eef1f2;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.ds-foot-note {
  font-size: 20rpx;
  color: #818c9a;
}
.ds-refresh {
  font-size: 22rpx;
  font-weight: 600;
  color: #176f56;
  padding: 6rpx 10rpx;
  transition: opacity 0.2s;
}
.ds-refresh.busy {
  opacity: 0.5;
}
</style>
