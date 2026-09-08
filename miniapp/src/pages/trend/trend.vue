<template>
  <view class="page">
    <!-- 趋势 / 日历 二级切换（日历归属「数据」模块，不新增底部 Tab） -->
    <view class="subtabs" role="tablist" aria-label="趋势与日历切换">
      <view
        class="subtab hit"
        :class="{ on: tab === 'trend' }"
        role="tab"
        :aria-selected="tab === 'trend'"
        @click="setTab('trend')"
      >
        <text>趋势</text>
      </view>
      <view
        class="subtab hit"
        :class="{ on: tab === 'calendar' }"
        role="tab"
        :aria-selected="tab === 'calendar'"
        @click="setTab('calendar')"
      >
        <text>日历</text>
      </view>
    </view>

    <view v-show="tab === 'trend'">
    <!-- 体型趋势：体重 / BMI / 体脂 / 腰围 -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-green" />
          <text class="card-title">体型趋势</text>
        </view>
        <view class="head-actions">
          <text class="p-meta">近 7 天</text>
          <view
            class="fullscreen-entry hit"
            role="button"
            aria-label="横屏查看完整体型趋势"
            @click="openTrendDetail"
          >
            <text class="fullscreen-icon">⛶</text>
          </view>
        </view>
      </view>

      <!-- 四维指标切换 -->
      <view class="metric-tabs" role="tablist" aria-label="体型指标切换">
        <view
          v-for="m in bodyMetrics"
          :key="m.key"
          class="mtab hit"
          :class="{ on: activeKey === m.key, off: !m.has_data }"
          role="tab"
          :aria-selected="activeKey === m.key"
          @click="switchMetric(m.key)"
        >
          <text>{{ m.label }}</text>
        </view>
      </view>

      <view class="canvas-wrap" v-if="bodyPoints.length >= 2">
        <view class="unit-row">
          <text class="ur-t">单位：{{ activeUnit || "-" }}</text>
        </view>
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
        <text class="empty-text">{{ emptyText.title }}</text>
        <text class="empty-sub">{{ emptyText.sub }}</text>
      </view>

      <!-- 图例移到图表下方：375px 宽下标题 + 两个图例必然挤压 -->
      <view class="legend below" v-if="bodyPoints.length >= 2">
        <view class="lg"><text class="lg-line raw" /><text class="lg-txt">实测{{ activeLabel }}</text></view>
        <view class="lg"><text class="lg-line avg" /><text class="lg-txt">7日均线</text></view>
      </view>

      <view class="metrics" v-if="bodyPoints.length">
        <view class="metric">
          <text class="mv num">{{ latestText }}<text class="mu" v-if="activeUnit">{{ activeUnit }}</text></text>
          <text class="ml">
            {{ activeLabel }}
            <text class="level" :class="activeTone" v-if="activeLevel">{{ activeLevel }}</text>
          </text>
        </view>
        <view class="metric">
          <text class="mv num" :class="changeClass">{{ changeText }}</text>
          <text class="ml">区间变化 {{ activeUnit }}</text>
        </view>
        <view class="metric">
          <text class="mv num">{{ bodyPoints.length }}</text>
          <text class="ml">记录天数</text>
        </view>
      </view>

      <!-- 周均变化只对体重有意义，单独一行脚注 -->
      <view class="rate-note" v-if="activeKey === 'weight' && weeklyRate != null">
        <text class="rn-t">周均变化</text>
        <text class="rn-v num" :class="Number(weeklyRate) > 0 ? 'up' : 'down'">{{ rateText }} kg</text>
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

      <view class="unit-row">
        <text class="ur-t">单位：kcal</text>
      </view>
      <view class="bars-wrap">
        <view class="bars-axis">
          <text class="by num">{{ maxCal }}</text>
          <text class="by num">0</text>
        </view>
        <view class="bars-inner">
          <view class="bars">
            <view class="bar-col" v-for="c in calories" :key="c.date">
              <view class="bar-stack">
                <view class="bar-in" :style="{ height: barHeight(c.intake) + 'rpx' }" />
                <view class="bar-out" :style="{ height: barHeight(c.burn) + 'rpx' }" />
              </view>
            </view>
          </view>
          <!-- 日期轴独立于每日柱列，避免日期被挤进窄列后裁切 -->
          <view class="bar-labels">
            <text class="bl-c num" v-for="l in calLabels" :key="l.date">{{ l.text }}</text>
          </view>
        </view>
      </view>
      <view class="legend below">
        <view class="lg"><text class="lg-line bar-in" /><text class="lg-txt">摄入</text></view>
        <view class="lg"><text class="lg-line bar-out" /><text class="lg-txt">消耗</text></view>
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

    <!-- 减肥日历：首次切到「日历」才挂载，之后常驻，切回不重复请求 -->
    <WeightCalendar
      v-if="calOpened"
      v-show="tab === 'calendar'"
      ref="calRef"
      @dirty="calendarDirty = true"
    />
  </view>
</template>

<script setup>
import { ref, computed, getCurrentInstance, watch, nextTick } from "vue";
import { onHide, onShow, onUnload } from "@dcloudio/uni-app";
import { statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { applyTheme, theme } from "@/utils/theme";
import AppIcon from "@/components/AppIcon.vue";
import WeightCalendar from "@/components/calendar/WeightCalendar.vue";
import uCharts from "@qiun/ucharts";

// === 趋势 / 日历 二级切换 ===
const tab = ref("trend");
const calOpened = ref(false);
const calRef = ref(null);
// 从日历跳去补记后，返回时要让对应月份缓存失效重新拉
const calendarDirty = ref(false);

function setTab(next) {
  if (tab.value === next) return;
  tab.value = next;
  if (next === "calendar") calOpened.value = true;
}

const user = useUserStore();
// 概览页固定只看最近 7 天；更长时间范围放到独立横屏详情页。
const days = ref(7);

const calories = ref([]);
// 周均变化：直接取体重接口返回值（原先依赖本地规则分析接口，已改为独立展示 AI 分析）
const weeklyRate = ref(null);

// === 体型四维趋势：体重 / BMI / 体脂率 / 腰围 ===
const bodyMetrics = ref([]);
const activeKey = ref("weight");
const bodyHeight = ref(null);

const METRIC_FALLBACK = { key: "weight", label: "体重", unit: "kg", points: [] };
const activeMetric = computed(
  () =>
    bodyMetrics.value.find((m) => m.key === activeKey.value) || METRIC_FALLBACK
);
const bodyPoints = computed(() => activeMetric.value.points || []);
const activeLabel = computed(() => activeMetric.value.label || "体重");
const activeUnit = computed(() => activeMetric.value.unit || "");
const activeLevel = computed(() => activeMetric.value.level || "");
const activeTone = computed(() => activeMetric.value.tone || "");

const latestText = computed(() => {
  const v = activeMetric.value.latest;
  if (v == null) return "--";
  const dec = activeMetric.value.decimals ?? 1;
  return Number(v).toFixed(dec);
});

const EMPTY_TEXT = {
  weight: { title: "还没有足够的体重记录", sub: "连续记录 2 天以上，这里就能看出趋势了" },
  bmi: { title: "暂时算不出 BMI", sub: "在「我的」填上身高，并至少记录 2 天体重" },
  body_fat: { title: "还没有体脂记录", sub: "记录体重时顺手填上体脂率，这里就能连成线" },
  waist: { title: "还没有腰围记录", sub: "记录体重时顺手填上腰围，这里就能连成线" },
};
const emptyText = computed(() => {
  if (activeKey.value === "bmi" && !bodyHeight.value) {
    return { title: "还没填身高，BMI 算不出来", sub: "去「我的」补一下身高，BMI 会自动补齐" };
  }
  return EMPTY_TEXT[activeKey.value] || EMPTY_TEXT.weight;
});

function switchMetric(key) {
  if (activeKey.value === key) return;
  activeKey.value = key;
}

const changeText = computed(() => {
  if (bodyPoints.value.length < 2) return "--";
  const d =
    bodyPoints.value[bodyPoints.value.length - 1].value -
    bodyPoints.value[0].value;
  const dec = activeMetric.value.decimals ?? 1;
  return (d > 0 ? "+" : "") + d.toFixed(dec);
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
  return m > 0 ? Math.round(m) : 800;
});
// v >= 0 时按比例算高度，最小给 6rpx 让有数据的柱子可见；v == 0 时直接给 0（避免全是底部细线）
function barHeight(v) {
  const n = Number(v) || 0;
  if (n <= 0) return 0;
  return Math.max(6, Math.round((n / maxCal.value) * 120));
}

// 热量图只保留首 / 中 / 尾三个独立刻度，不再把文字塞进每一天的窄柱列。
const calLabels = computed(() => {
  const list = calories.value;
  const n = list.length;
  if (!n) return [];
  const indexes = [...new Set([0, Math.floor((n - 1) / 2), n - 1])];
  return indexes.map((i) => ({
    date: list[i].date,
    text: i === n - 1 && isToday(list[i].date) ? "今天" : shortDate(list[i].date),
  }));
});

function openTrendDetail() {
  uni.navigateTo({ url: `/pages/trend/detail?metric=${activeKey.value}` });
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

// 日期轴短格式：09/07 → 9/7。长格式在 30/90 天档最后一个刻度会被画布右缘裁掉
function shortDate(v) {
  const s = String(v || "");
  const parts = s.split("-");
  if (parts.length < 3) return s;
  return `${Number(parts[1])}/${Number(parts[2])}`;
}

function isToday(v) {
  const now = new Date();
  const key = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  return String(v || "") === key;
}

// 图表数据（跟着当前选中的体型指标走）
const chartCats = computed(() =>
  bodyPoints.value.map((p, index, list) =>
    index === list.length - 1 && isToday(p.date) ? "今天" : shortDate(p.date)
  )
);
const chartSeries = computed(() => [
  {
    name: "实测" + activeLabel.value,
    pointShape: "circle",
    lineType: "dash",
    dashLength: 4,
    data: bodyPoints.value.map((p) => (p.value == null ? null : Number(p.value))),
  },
  {
    name: "7日均线",
    pointShape: "none",
    data: bodyPoints.value.map((p) => (p.avg7 == null ? null : Number(p.avg7))),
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
  return Math.min(chartCats.value.length, 3);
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
    // 左 12 / 右 16：给首尾日期刻度留出文字半宽，避免 09/07 这类末位标签被裁
    padding: [14, 16, 4, 12],
    legend: { show: false },
    xAxis: {
      disableGrid: true,
      // 首尾刻度各让出半个带宽，配合 padding 保证标签完整可见
      boundaryGap: "default",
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
  if (bodyPoints.value.length < 2 || expectedToken !== chartToken) return;
  const q = uni.createSelectorQuery().in(instance.proxy);
  q.select("#trendChart").fields({ node: true, size: true });
  q.exec((res) => {
    const f = res && res[0];
    // 切到「日历」时趋势被 v-show 隐藏，此时宽度为 0，不能建图；
    // 切回来时 watch(tab) 会重新 render，这里直接放弃本次初始化。
    if (!f || !f.node || !f.width || expectedToken !== chartToken) return;
    if (bodyPoints.value.length < 2) return;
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
  if (bodyPoints.value.length < 2) return;
  const expectedToken = chartToken;
  nextTick(() => init(expectedToken));
}

function onTouchEnd(e) {
  if (!chart) return;
  const unit = activeUnit.value ? " " + activeUnit.value : "";
  const dec = activeMetric.value.decimals ?? 1;
  try {
    chart.showToolTip(e, {
      formatter: (item) =>
        `${item.name}  ${Number(item.data).toFixed(dec)}${unit}`,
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
    const [w, b, c] = await Promise.all([
      statsApi.weight(days.value),
      statsApi.body(days.value),
      statsApi.calories(days.value),
    ]);
    if (seq !== loadSeq) return;
    weeklyRate.value = w?.weekly_rate ?? null;
    bodyMetrics.value = b?.metrics || [];
    bodyHeight.value = b?.height_cm != null ? Number(b.height_cm) : null;
    // 当前指标没数据时自动落到第一个有数据的指标，避免开页就是空图
    if (bodyMetrics.value.length) {
      const cur = bodyMetrics.value.find((m) => m.key === activeKey.value);
      if (!cur || !cur.has_data) {
        const first = bodyMetrics.value.find((m) => m.has_data);
        if (first) activeKey.value = first.key;
      }
    }
    calories.value = c || [];
  } catch (e) {
    if (seq === loadSeq) console.error(e);
  }
}

onShow(() => {
  applyTheme();
  load();
  // 从日历跳去补记、保存后返回：刷新日历当前月份（缓存已失效）
  if (calendarDirty.value && calRef.value) {
    calendarDirty.value = false;
    calRef.value.refresh();
  }
});

watch(bodyPoints, render);
// 切换指标要重建图表（uCharts 换了数据系列与量纲）
watch(activeKey, render);
// 切回趋势页要重建图表（隐藏期间拿不到 canvas 宽度）
watch(tab, (v) => {
  if (v === "trend") nextTick(render);
});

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

/* 趋势 / 日历 二级切换 */
.subtabs {
  display: flex;
  background: var(--surface-2);
  border-radius: var(--r-pill);
  padding: 6rpx;
  margin: 0 var(--pad-x) 4rpx;
}
.subtab {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 68rpx;
  border-radius: var(--r-pill);
  font-size: 28rpx;
  color: var(--ink-3);
  position: relative;
  transition: all var(--d-fast) var(--e-out);
  &::after {
    content: "";
    position: absolute;
    inset: -12rpx 0;
  }
  &.on {
    background: var(--card);
    box-shadow: var(--shadow-card);
    color: var(--brand);
    font-weight: 700;
  }
}

/* 概览卡右上角的横屏详情入口 */
.head-actions {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.fullscreen-entry {
  width: 56rpx;
  height: 56rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--surface-2);
  color: var(--brand);
}
.fullscreen-icon {
  font-size: 30rpx;
  line-height: 1;
  transform: translateY(-1rpx);
}

/* 体型指标切换（体重 / BMI / 体脂 / 腰围） */
.metric-tabs {
  display: flex;
  background: var(--surface-2);
  border-radius: var(--r-pill);
  padding: 6rpx;
  margin-bottom: 24rpx;
}
.mtab {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 60rpx;
  border-radius: var(--r-pill);
  font-size: 24rpx;
  color: var(--ink-3);
  position: relative;
  transition: all var(--d-fast) var(--e-out);
  &::after { content: ""; position: absolute; inset: -12rpx 0; }
  &.on {
    background: var(--card);
    box-shadow: var(--shadow-card);
    color: var(--brand);
    font-weight: 700;
  }
  &.off:not(.on) {
    opacity: 0.55;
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
  &.bar-in {
    background: var(--brand);
    width: 18rpx;
  }
  &.bar-out {
    background: var(--blue-fill);
    width: 18rpx;
  }
}

/* 图表单位标注：右对齐小字，两张图统一 */
.unit-row {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 4rpx;
}
.ur-t {
  font-size: 20rpx;
  color: var(--ink-3);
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
/* 当前值后面的单位跟着走，比数值小一号 */
.mu {
  font-size: 22rpx;
  font-weight: 600;
  color: var(--ink-3);
  margin-left: 4rpx;
}
/* 分级徽章：BMI 分级 / 体脂分级 / 腰围分级 */
.level {
  display: inline-block;
  margin-left: 8rpx;
  padding: 2rpx 12rpx;
  border-radius: var(--r-pill);
  font-size: 18rpx;
  font-weight: 600;
  &.good { color: var(--brand-deep); background: var(--brand-tint); }
  &.warn { color: var(--amber); background: var(--amber-tint); }
  &.bad  { color: var(--red); background: var(--red-tint); }
}
/* 周均变化脚注：只对体重有意义，单独一行不挤占三格指标 */
.rate-note {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-top: 20rpx;
  padding: 16rpx 24rpx;
  background: var(--surface-2);
  border-radius: var(--r-sm);
  .rn-t { font-size: 22rpx; color: var(--ink-3); }
  .rn-v {
    font-size: 28rpx;
    font-weight: 700;
    &.up { color: var(--red); }
    &.down { color: var(--brand-deep); }
  }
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

/* 热量柱状：y 轴给最大值刻度，底部日期轴抽样标注 */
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
.bars {
  display: flex;
  align-items: flex-end;
  height: 180rpx;
  gap: 4rpx;
  padding: 8rpx 4rpx 0;
  box-sizing: border-box;
}
/* 日期轴独立分为三等份，不受每日柱宽影响 */
.bar-labels {
  display: flex;
  padding: 0 4rpx;
  margin-top: 12rpx;
}
.bl-c {
  flex: 1;
  min-width: 0;
  text-align: center;
  font-size: 18rpx;
  line-height: 1.2;
  color: var(--ink-3);
  white-space: nowrap;
  &:first-child { text-align: left; }
  &:last-child { text-align: right; }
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
