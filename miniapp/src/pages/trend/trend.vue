<template>
  <view class="page">
    <!-- 范围切换（紧凑药丸，不再独占一行的大卡片） -->
    <view class="range-row">
      <view class="rangepill" role="tablist" aria-label="体重趋势时间范围">
        <view
          v-for="r in ranges"
          :key="r"
          class="rangepill-item hit"
          :class="{ on: days === r }"
          role="tab"
          :aria-selected="days === r"
          @click="switchRange(r)"
        >
          <text class="num">{{ r }}</text>
          <text class="rp-unit">天</text>
        </view>
      </view>
    </view>

    <!-- 体重曲线 -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-green" />
          <text class="card-title">体重趋势</text>
        </view>
        <text class="p-meta">近 {{ days }} 天</text>
      </view>

      <view class="canvas-wrap" v-if="points.length >= 2">
        <canvas
          id="trendChart"
          type="2d"
          class="trend-canvas"
          :style="{ height: '230px' }"
          role="img"
          :aria-label="'体重趋势折线图，展示近 ' + days + ' 天体重变化'"
          @touchend="onTouchEnd"
        />
      </view>

      <view class="empty" v-else>
        <view class="empty-ico"><AppIcon name="chart-line" size="64" variant="brand" /></view>
        <text class="empty-text">还没有足够的体重记录</text>
        <text class="empty-sub">连续记录 2 天以上，这里就能看出趋势了</text>
      </view>

      <!-- 图例移到图表下方：375px 宽下标题 + 两个图例必然挤压 -->
      <view class="legend below" v-if="points.length >= 2">
        <view class="lg"><text class="lg-line raw" /><text class="lg-txt">实测体重</text></view>
        <view class="lg"><text class="lg-line avg" /><text class="lg-txt">7日均线</text></view>
      </view>

      <view class="metrics" v-if="points.length">
        <view class="metric">
          <text class="mv num" :class="changeClass">{{ changeText }}</text>
          <text class="ml">区间变化 kg</text>
        </view>
        <view class="metric">
          <text class="mv num">{{ rateText }}</text>
          <text class="ml">周均变化 kg</text>
        </view>
        <view class="metric">
          <text class="mv num">{{ points.length }}</text>
          <text class="ml">记录天数</text>
        </view>
      </view>
    </view>

    <!-- 热量收支 -->
    <view class="card" v-if="calories.length">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-amber" />
          <text class="card-title">热量收支</text>
        </view>
        <text class="p-meta">近 {{ days }} 天</text>
      </view>

      <view class="bars-wrap">
        <view class="bars-axis">
          <text class="by num">{{ maxCal }}</text>
          <text class="by num">0</text>
        </view>
        <view class="bars-inner">
          <view
            class="budget-line"
            v-if="budgetBottomPct !== null"
            :style="{ bottom: budgetBottomPct + '%' }"
          >
            <text class="bl-val num">预算 {{ budget }}</text>
          </view>
          <view class="bars">
            <view class="bar-col" v-for="c in calories" :key="c.date">
              <view class="bar-stack">
                <view class="bar-in" :style="{ height: barHeight(c.intake) + 'rpx' }" />
                <view class="bar-out" :style="{ height: barHeight(c.burn) + 'rpx' }" />
              </view>
            </view>
          </view>
        </view>
      </view>
      <view class="legend below">
        <view class="lg"><text class="lg-line bar-in" /><text class="lg-txt">摄入</text></view>
        <view class="lg"><text class="lg-line bar-out" /><text class="lg-txt">消耗</text></view>
        <view class="lg" v-if="budget"><text class="lg-line bl" /><text class="lg-txt">预算</text></view>
      </view>
    </view>

    <!-- AI 一键分析（AI 失败自动降级本地规则，始终只显示这一张） -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-ai" />
          <text class="card-title">AI 一键分析</text>
        </view>
        <text class="p-meta">近 {{ days }} 天</text>
      </view>

      <template v-if="aiResult">
        <view class="ai-summary" v-if="aiResult.summary">{{ aiResult.summary }}</view>

        <view class="score-row">
          <view class="score-wrap">
            <view class="score-ring">
              <view class="score-inner">
                <text class="score">{{ aiResult.score }}</text>
              </view>
            </view>
            <text class="score-label">综合评分</text>
          </view>
          <view class="stage-box">
            <text class="stage-label">当前阶段</text>
            <text class="stage">{{ aiResult.stage }}</text>
          </view>
        </view>

        <view class="block" v-if="aiResult.risks.length">
          <view class="block-title">
            <view class="bt-ico warn"><AppIcon name="alert-triangle" size="30" variant="amber" /></view>
            <text>风险提醒</text>
          </view>
          <view class="item risk" v-for="(r, i) in aiResult.risks" :key="'r' + i">{{ r }}</view>
        </view>

        <view class="block" v-if="aiResult.tips.length">
          <view class="block-title">
            <view class="bt-ico good"><AppIcon name="check" size="30" variant="brand" /></view>
            <text>下一步建议</text>
          </view>
          <view class="item tip" v-for="(t, i) in aiResult.tips" :key="'t' + i">{{ t }}</view>
        </view>

        <view class="ai-src">
          <text class="src-badge" :class="{ 'is-ai': !aiResult.ai_fallback }">{{ aiResult.source }}</text>
          <text class="src-ref">仅供参考</text>
        </view>
      </template>

      <button class="ai-btn" :disabled="aiLoading" @click="runAiAnalysis">
        <view class="ai-btn-content" v-if="!aiLoading">
          <AppIcon name="sparkles" size="34" variant="white" />
          <text>{{ aiResult ? "重新分析" : "一键分析" }}</text>
        </view>
        <text v-else>分析中…</text>
      </button>
    </view>

    <view class="disclaimer">数据仅供个人参考,不构成医疗建议</view>
  </view>
</template>

<script setup>
import { ref, computed, getCurrentInstance, watch, nextTick } from "vue";
import { onHide, onShow, onUnload } from "@dcloudio/uni-app";
import { statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { today } from "@/utils/date";
import { applyTheme, theme } from "@/utils/theme";
import AppIcon from "@/components/AppIcon.vue";
import uCharts from "@qiun/ucharts";

const user = useUserStore();
const ranges = [7, 30, 90];
const days = ref(30);

const points = ref([]);
const calories = ref([]);
// 周均变化：直接取体重接口返回值（原先依赖本地规则分析接口，已改为独立展示 AI 分析）
const weeklyRate = ref(null);

const changeText = computed(() => {
  if (points.value.length < 2) return "--";
  const d =
    points.value[points.value.length - 1].weight - points.value[0].weight;
  return (d > 0 ? "+" : "") + d.toFixed(1);
});
const changeClass = computed(() => {
  const t = changeText.value;
  if (t === "--") return "";
  return Number(t) > 0 ? "up" : "down";
});
const rateText = computed(() => {
  const r = weeklyRate.value;
  if (r == null) return "--";
  return (Number(r) > 0 ? "+" : "") + Number(r).toFixed(2);
});

const maxCal = computed(() => {
  // 用所有天 intake/burn 的最大值做基准；若全 0 给一个保底 800 让柱子有合理高度
  const vals = calories.value.flatMap((c) => [Number(c?.intake) || 0, Number(c?.burn) || 0]);
  const m = vals.length ? Math.max(...vals) : 0;
  return m > 0 ? m : 800;
});
// v >= 0 时按比例算高度，最小给 6rpx 让有数据的柱子可见；v == 0 时直接给 0（避免全是底部细线）
function barHeight(v) {
  const n = Number(v) || 0;
  if (n <= 0) return 0;
  return Math.max(6, Math.round((n / maxCal.value) * 120));
}

// 每日热量预算：用于柱状图上的虚线基线，没有设预算时不画
const budget = ref(null);
const budgetBottomPct = computed(() => {
  if (!budget.value) return null;
  const p = (Number(budget.value) / maxCal.value) * 100;
  if (!Number.isFinite(p) || p <= 0 || p >= 100) return null;
  return p;
});

function switchRange(r) {
  if (days.value === r) return;
  days.value = r;
  aiSeq += 1;
  aiResult.value = null;
  aiLoading.value = false;
  points.value = [];
  calories.value = [];
  weeklyRate.value = null;
  budget.value = null;
  destroyChart();
  load();
}

// === AI 一键分析 ===
const aiResult = ref(null);
const aiLoading = ref(false);
let aiSeq = 0;

async function runAiAnalysis() {
  if (aiLoading.value) return;
  const seq = ++aiSeq;
  const requestedDays = days.value;
  aiLoading.value = true;
  try {
    await user.ensureLogin();
    const result = await statsApi.aiAnalysis(requestedDays);
    if (seq === aiSeq && requestedDays === days.value) aiResult.value = result;
  } catch (e) {
    if (seq !== aiSeq || requestedDays !== days.value) return;
    // AI 接口报错才降级：改用本地规则分析，来源徽章会显示「本地规则分析」
    console.error("AI 分析失败，降级本地规则", e);
    try {
      const fallback = await statsApi.analysis(requestedDays);
      if (seq === aiSeq && requestedDays === days.value) aiResult.value = fallback;
    } catch (e2) {
      if (seq === aiSeq && requestedDays === days.value) {
        console.error(e2);
        uni.showToast({ title: "分析失败，稍后再试", icon: "none" });
      }
    }
  } finally {
    if (seq === aiSeq) aiLoading.value = false;
  }
}

// 图表数据
const chartCats = computed(() =>
  points.value.map((p) => String(p.date || "").slice(5).replace("-", "/"))
);
const chartSeries = computed(() => [
  {
    name: "实测体重",
    pointShape: "circle",
    lineType: "dash",
    dashLength: 4,
    data: points.value.map((p) => (p.weight == null ? null : Number(p.weight))),
  },
  {
    name: "7日均线",
    pointShape: "none",
    data: points.value.map((p) => (p.avg7 == null ? null : Number(p.avg7))),
  },
]);

// uCharts 仍需微信 Canvas 2D 节点；折线、坐标轴、数据点和 tooltip 均由 uCharts 绘制。
const instance = getCurrentInstance();
const dpr = uni.getSystemInfoSync().pixelRatio || 2;
let chart = null;
let ctx = null;
let widthPx = 0;
let heightPx = 230;
let chartToken = 0;

function computeRange() {
  const values = [];
  chartSeries.value.forEach((s) =>
    s.data.forEach((v) => {
      if (v != null && Number.isFinite(Number(v))) values.push(Number(v));
    })
  );
  if (!values.length) return { min: 0, max: 1 };
  const dataMin = Math.min(...values);
  const dataMax = Math.max(...values);
  const span = dataMax - dataMin;
  const padding = Math.max(0.5, span * 0.2);
  let min = Math.floor((dataMin - padding) * 2) / 2;
  let max = Math.ceil((dataMax + padding) * 2) / 2;
  if (max - min < 1) {
    min -= 0.5;
    max += 0.5;
  }
  return { min, max };
}

function xAxisLabelCount() {
  if (days.value <= 7) return Math.min(chartCats.value.length, 7);
  if (days.value <= 30) return Math.min(chartCats.value.length, 5);
  return Math.min(chartCats.value.length, 4);
}

function buildOpts() {
  const { min, max } = computeRange();
  // 主题感知：深色模式下把图表字面量配色切到暗色板（canvas 不支持 CSS 变量）
  const dark = theme.value === "dark";
  const c = {
    bg: dark ? "#16211C" : "#FFFFFF",
    axis: dark ? "#87998F" : "#5A7568",
    line: dark ? "#26352E" : "#E1E8E4",
    brand: dark ? "#4ECB8B" : "#0E9E68",
    ink: dark ? "#E8EFEA" : "#0F2419",
    track: dark ? "#87998F" : "#9AAEA2",
  };
  return {
    type: "line",
    context: ctx,
    width: widthPx * dpr,
    height: heightPx * dpr,
    pixelRatio: dpr,
    canvas2d: true,
    categories: chartCats.value,
    series: chartSeries.value.map((s, index) => ({
      ...s,
      color: index === 0 ? c.track : c.brand,
      connectNulls: false,
    })),
    animation: true,
    duration: 350,
    background: c.bg,
    color: [c.track, c.brand],
    dataLabel: false,
    padding: [14, 12, 4, 4],
    legend: { show: false },
    xAxis: {
      disableGrid: true,
      boundaryGap: "justify",
      labelCount: xAxisLabelCount(),
      fontSize: 10,
      fontColor: c.axis,
      axisLineColor: c.line,
    },
    yAxis: {
      data: [
        {
          min,
          max,
          position: "left",
          fontSize: 10,
          fontColor: c.axis,
          formatter: (v) => Number(v).toFixed(1),
        },
      ],
      gridType: "dash",
      dashLength: 4,
      gridColor: c.line,
      splitNumber: 4,
      min,
      max,
      fontSize: 10,
      fontColor: c.axis,
    },
    extra: {
      line: { type: "curve", width: 2.5, activeType: "hollow" },
      tooltip: {
        showCategory: true,
        showArrow: false,
        borderWidth: 1,
        borderColor: c.brand,
        bgColor: c.bg,
        fontColor: c.ink,
      },
    },
  };
}

function destroyChart() {
  chartToken += 1;
  if (chart && typeof chart.stopAnimation === "function") chart.stopAnimation();
  if (ctx && widthPx && heightPx) ctx.clearRect(0, 0, widthPx * dpr, heightPx * dpr);
  chart = null;
  ctx = null;
  widthPx = 0;
}

function init(expectedToken) {
  if (points.value.length < 2 || expectedToken !== chartToken) return;
  const q = uni.createSelectorQuery().in(instance.proxy);
  q.select("#trendChart").fields({ node: true, size: true });
  q.exec((res) => {
    const f = res && res[0];
    if (!f || !f.node || expectedToken !== chartToken || points.value.length < 2) return;
    widthPx = f.width;
    heightPx = f.height || 230;
    const node = f.node;
    node.width = widthPx * dpr;
    node.height = heightPx * dpr;
    ctx = node.getContext("2d");
    chart = new uCharts(buildOpts());
  });
}

function render() {
  destroyChart();
  if (points.value.length < 2) return;
  const expectedToken = chartToken;
  nextTick(() => init(expectedToken));
}

function onTouchEnd(e) {
  if (!chart) return;
  try {
    chart.showToolTip(e, {
      formatter: (item) => `${item.name}  ${Number(item.data).toFixed(1)} kg`,
    });
  } catch {
    // 触点落在图表外时 uCharts 可能没有可用索引，忽略即可。
  }
}

let loadSeq = 0;
async function load() {
  const seq = ++loadSeq;
  try {
    await user.ensureLogin();
    const [w, c, s] = await Promise.all([
      statsApi.weight(days.value),
      statsApi.calories(days.value),
      statsApi.summary(today()),
    ]);
    if (seq !== loadSeq) return;
    points.value = w?.points || [];
    weeklyRate.value = w?.weekly_rate ?? null;
    calories.value = c || [];
    budget.value = s?.budget_kcal != null ? Number(s.budget_kcal) : null;
  } catch (e) {
    if (seq === loadSeq) console.error(e);
  }
}

onShow(() => {
  applyTheme();
  load();
});

watch(points, render);

// 主题切换时重绘图表（canvas 用字面量配色，需主动重建）
watch(theme, render);
onHide(destroyChart);
onUnload(destroyChart);

defineExpose({ load });
</script>

<style scoped lang="scss">
.page {
  padding: 24rpx 0 40rpx;
}

/* 范围切换（紧凑药丸，靠 ::after 把热区补到 88rpx） */
.range-row {
  display: flex;
  justify-content: flex-end;
  padding: 8rpx var(--pad-x) 0;
}
.rangepill {
  display: flex;
  background: var(--surface-2);
  border-radius: var(--r-pill);
  padding: 6rpx;
}
.rangepill-item {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 60rpx;
  padding: 0 24rpx;
  border-radius: var(--r-pill);
  color: var(--ink-3);
  position: relative;
  transition: all var(--d-fast) var(--e-out);
  &::after { content: ""; position: absolute; inset: -12rpx 0; }
  &.on {
    background: var(--card);
    box-shadow: var(--shadow-card);
  }
  .num {
    font-size: 28rpx;
    line-height: 1;
  }
  .rp-unit {
    font-size: 20rpx;
    line-height: 1;
    margin-left: 4rpx;
  }
  &.on text {
    color: var(--brand);
    font-weight: 700;
  }
}

/* 卡片 */
.card {
  background: var(--card);
  border: 1rpx solid var(--line);
  border-radius: var(--r-lg);
  padding: var(--pad-card);
  margin: var(--gap-card) var(--pad-x) 0;
  box-shadow: var(--shadow-card);
  overflow: hidden;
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
  min-width: 0;
}
.head-dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  margin-right: 16rpx;
  flex-shrink: 0;
  &.c-green { background: var(--brand); }
  &.c-amber { background: var(--amber-fill); }
  &.c-blue  { background: var(--blue-fill); }
  &.c-ai    { background: var(--grad-brand); }
}
.card-title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--ink);
  letter-spacing: -0.4rpx;
}
.p-meta {
  font-size: 21rpx;
  color: var(--ink-3);
  flex-shrink: 0;
  font-variant-numeric: tabular-nums;
}
.legend {
  display: flex;
  justify-content: center;
  gap: 32rpx;
  &.below {
    margin-top: 20rpx;
    padding-top: 20rpx;
    border-top: 1rpx solid var(--line);
  }
  .lg {
    display: flex;
    align-items: center;
  }
  .lg-txt {
    font-size: 20rpx;
    color: var(--ink-3);
    margin-left: 8rpx;
  }
}
.lg-line {
  width: 26rpx;
  height: 6rpx;
  border-radius: 3rpx;
  &.raw {
    background: var(--line-strong);
  }
  &.avg {
    background: var(--grad-brand);
  }
  &.bl {
    background: repeating-linear-gradient(90deg, var(--ink-3) 0 6rpx, transparent 6rpx 12rpx);
    height: 2rpx;
    width: 30rpx;
  }
  &.bar-in {
    background: var(--brand);
    width: 18rpx;
  }
  &.bar-out {
    background: var(--blue);
    width: 18rpx;
  }
}

/* 图表 */
.canvas-wrap {
  padding: 0 8rpx;
}
.trend-canvas {
  width: 100%;
  display: block;
}
.empty {
  padding: 64rpx 0 40rpx;
  text-align: center;
  .empty-ico {
    display: flex;
    justify-content: center;
    margin-bottom: 20rpx;
  }
  .empty-text {
    display: block;
    font-size: 28rpx;
    font-weight: 500;
    color: var(--ink-2);
  }
  .empty-sub {
    display: block;
    font-size: 22rpx;
    color: var(--ink-3);
    margin-top: 8rpx;
  }
}

/* 指标 */
.metrics {
  display: flex;
  margin-top: 24rpx;
  padding-top: 24rpx;
  border-top: 1rpx solid var(--line);
}
.metric {
  flex: 1;
  text-align: center;
  &:not(:last-child) {
    border-right: 1rpx solid var(--line);
  }
  .mv {
    display: block;
    font-size: 36rpx;
    font-weight: 700;
    color: var(--ink);
    &.up {
      color: var(--red);
    }
    &.down {
      color: var(--brand-deep);
    }
  }
  .ml {
    display: block;
    font-size: 20rpx;
    color: var(--ink-3);
    margin-top: 8rpx;
  }
}

/* 热量柱状：加了 y 轴刻度与预算虚线基线，否则读不出绝对值 */
.bars-wrap {
  display: flex;
  gap: 12rpx;
}
.bars-axis {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: 180rpx;
  flex-shrink: 0;
  .by {
    font-size: 18rpx;
    color: var(--ink-3);
    line-height: 1;
    transform: translateY(-4rpx);
    &:last-child { transform: translateY(4rpx); }
  }
}
.bars-inner {
  flex: 1;
  min-width: 0;
  position: relative;
}
.budget-line {
  position: absolute;
  left: 0;
  right: 0;
  height: 0;
  border-top: 2rpx dashed var(--amber-fill);
  z-index: 2;
  .bl-val {
    position: absolute;
    right: 0;
    top: -32rpx;
    font-size: 18rpx;
    font-weight: 700;
    color: var(--amber);
    background: var(--card);
    padding: 0 6rpx;
    line-height: 1.4;
  }
}
.bars {
  display: flex;
  align-items: flex-end;
  height: 180rpx;
  gap: 4rpx;
  padding: 8rpx 4rpx 12rpx;
  overflow: hidden;
  box-sizing: border-box;
}
.bar-col {
  flex: 1;
  display: flex;
  justify-content: center;
  height: 100%;
  align-items: flex-end;
  min-width: 0;
}
.bar-stack {
  display: flex;
  align-items: flex-end;
  gap: 4rpx;
  width: 100%;
  justify-content: center;
  height: 100%;
}
.bar-in {
  width: 12rpx;
  background: var(--brand);
  border-radius: 6rpx 6rpx 0 0;
  box-sizing: border-box;
}
.bar-out {
  width: 12rpx;
  background: var(--blue-fill);
  border-radius: 6rpx 6rpx 0 0;
  box-sizing: border-box;
}

/* 阶段分析 */
.score-row {
  display: flex;
  align-items: center;
  margin-bottom: 8rpx;
}
.score-wrap {
  width: 240rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  flex-shrink: 0;
}
.score-ring {
  width: 170rpx;
  height: 170rpx;
  border-radius: 50%;
  background: conic-gradient(var(--brand) 0 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow-btn);
}
.score-inner {
  width: 132rpx;
  height: 132rpx;
  border-radius: 50%;
  background: var(--card);
  display: flex;
  align-items: center;
  justify-content: center;
}
.score {
  font-size: 56rpx;
  font-weight: 700;
  color: var(--brand-deep);
  line-height: 1;
}
.score-label {
  font-size: 22rpx;
  color: var(--ink-3);
  margin-top: 12rpx;
}
.stage-box {
  flex: 1;
  margin-left: 32rpx;
}
.stage-label {
  display: block;
  font-size: 22rpx;
  color: var(--ink-3);
  margin-bottom: 12rpx;
}
.stage {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--ink);
  line-height: 1.6;
}
.block {
  margin-top: 24rpx;
  padding-top: 24rpx;
  border-top: 1rpx solid var(--line);
}
.block-title {
  display: flex;
  align-items: center;
  font-size: 26rpx;
  font-weight: 600;
  color: var(--ink-2);
  margin-bottom: 16rpx;
}
.bt-ico {
  width: 36rpx;
  height: 36rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22rpx;
  margin-right: 12rpx;
  &.warn {
    background: var(--amber-tint);
    color: var(--amber);
    font-weight: 700;
  }
  &.good {
    background: var(--brand-tint);
    color: var(--brand-deep);
    font-weight: 700;
  }
}
.item {
  font-size: 26rpx;
  line-height: 1.7;
  padding: 16rpx 24rpx;
  border-radius: var(--r-sm);
  margin-bottom: 12rpx;
}
.risk {
  background: var(--red-tint);
  color: var(--red);
}
.tip {
  background: var(--brand-tint);
  color: var(--brand);
}

/* AI 一键分析 */
.c-ai {
  background: var(--grad-brand);
}
.ai-summary {
  font-size: 26rpx;
  line-height: 1.7;
  color: var(--ink-2);
  background: var(--surface-2);
  border-radius: var(--r-sm);
  padding: 20rpx 24rpx;
  margin-bottom: 24rpx;
}
.ai-src {
  display: flex;
  align-items: center;
  gap: 16rpx;
  margin-top: 24rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid var(--line);
}
.src-badge {
  font-size: 20rpx;
  color: var(--ink-3);
  background: var(--surface-2);
  padding: 6rpx 20rpx;
  border-radius: var(--r-pill);
  &.is-ai {
    color: var(--brand-deep);
    background: var(--brand-tint);
    font-weight: 600;
  }
}
.src-ref {
  font-size: 20rpx;
  color: var(--ink-3);
}
.ai-btn {
  margin-top: 28rpx;
  width: 100%;
  height: 88rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-pill);
  background: var(--grad-brand);
  box-shadow: var(--shadow-btn);
  font-size: 30rpx;
  font-weight: 600;
  color: #fff;
  border: none;
  &::after { border: none; }
  &[disabled] {
    opacity: 0.6;
    color: #fff;
  }
}
.ai-btn-content {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12rpx;
}
.disclaimer {
  margin: 24rpx 32rpx 0;
  font-size: 20rpx;
  color: var(--ink-3);
  text-align: center;
}
</style>
