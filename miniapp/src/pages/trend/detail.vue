<template>
  <page-meta :background-text-style="theme === 'dark' ? 'light' : 'dark'" :background-color="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :background-color-top="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :background-color-bottom="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :page-style="`background-color:${theme === 'dark' ? '#0E1512' : '#F6F8F7'}`" />
  <view class="detail-page" :class="{ dark: theme === 'dark' }">
    <view class="topbar" :style="{ paddingRight: menuInset + 'px' }">
      <view class="topbar-left">
        <view class="back-btn hit" role="button" aria-label="返回趋势页" @click="goBack">
          <AppIcon name="chevron-left" size="24px" variant="default" />
        </view>
        <text class="page-title">趋势详情</text>
      </view>

      <view class="metric-switch" role="tablist" aria-label="体型指标">
        <view
          v-for="metric in bodyMetrics"
          :key="metric.key"
          class="switch-item hit"
          :class="{ on: activeKey === metric.key, off: !metric.has_data }"
          role="tab"
          :aria-selected="activeKey === metric.key"
          @click="setMetric(metric.key)"
        >
          {{ metric.label }}
        </view>
      </view>

      <view class="period-switch" role="tablist" aria-label="时间粒度">
        <view
          v-for="item in modes"
          :key="item.key"
          class="period-item hit"
          :class="{ on: mode === item.key }"
          role="tab"
          :aria-selected="mode === item.key"
          @click="setMode(item.key)"
        >
          {{ item.label }}
        </view>
      </view>

      <view class="today-btn hit" v-if="canScroll" role="button" @click="backToToday">回到今天</view>
    </view>

    <view class="chart-card">
      <view class="summary-row">
        <view class="summary-main">
          <text class="summary-value num">{{ latestText }}</text>
          <text class="summary-unit">{{ activeUnit }}</text>
          <text class="summary-label">当前{{ activeLabel }}</text>
        </view>
        <view class="summary-item">
          <text class="summary-number num" :class="changeClass">{{ changeText }}</text>
          <text class="summary-caption">历史变化{{ activeUnit ? ` · ${activeUnit}` : "" }}</text>
        </view>
        <view class="summary-item">
          <text class="summary-number num">{{ recordCount }}</text>
          <text class="summary-caption">历史记录</text>
        </view>
        <view class="range-copy">
          <text class="range-title">{{ rangeTitle }}</text>
          <text class="range-tip">{{ canScroll ? "左右滑动查看历史 · 点击数据点看详情" : "点击数据点看详情" }}</text>
        </view>
      </view>

      <view class="chart-area" v-if="hasChartData">
        <canvas
          id="bodyDetailChart"
          type="2d"
          class="detail-canvas"
          :style="{ height: chartHeight + 'px' }"
          role="img"
          :aria-label="`${activeLabel}${activeMode.label}趋势图，可左右滑动查看历史`"
          @touchstart="onTouchStart"
          @touchmove="onTouchMove"
          @touchend="onTouchEnd"
        />
      </view>

      <view class="empty" v-else-if="!loading">
        <AppIcon name="chart-line" size="58" variant="brand" />
        <text class="empty-title">还没有{{ activeLabel }}记录</text>
        <text class="empty-sub">完成记录后，这里会按{{ activeMode.label }}展示长期变化</text>
      </view>

      <view class="empty" v-else>
        <text class="empty-title">正在加载趋势…</text>
      </view>

      <view class="legend" v-if="hasChartData">
        <view class="legend-item" v-for="(item, index) in visibleSeries" :key="item.name">
          <text class="legend-line" :class="index === 0 ? 'raw' : 'avg'" />
          <text>{{ item.name }}</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, ref, watch } from "vue";
import { onLoad, onResize, onShow, onUnload } from "@dcloudio/uni-app";
import uCharts from "@qiun/ucharts";
import { statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { applyTheme, theme } from "@/utils/theme";
import { weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import AppIcon from "@/components/AppIcon.vue";

// 日视图与概览页同一口径：轴上的点 = 真实记录（不按自然日补空桶）。
// 一屏显示 7 条（modes 里的 itemCount），更早的记录靠左右滑动查看，所以这里不能截断数据。
const modes = [
  { key: "day", label: "日", days: 365, itemCount: 7, labelCount: 5 },
  { key: "week", label: "周", days: 1095, itemCount: 10, labelCount: 6 },
  { key: "month", label: "月", days: 3650, itemCount: 12, labelCount: 7 },
  { key: "year", label: "年", days: 3650, itemCount: 5, labelCount: 6 },
];

const user = useUserStore();
const instance = getCurrentInstance();
const rawBodyMetrics = ref([]);
const activeKey = ref("weight");
const mode = ref("day");
const loading = ref(false);
const chartHeight = ref(230);
const menuInset = ref(0);
const dataCache = new Map();
let loadSeq = 0;

const bodyMetrics = computed(() =>
  rawBodyMetrics.value.map((metric) => {
    if (metric.key !== "weight") return metric;
    return {
      ...metric,
      unit: weightUnitLabel.value,
      latest: weightFromKg(metric.latest),
      points: (metric.points || []).map((point) => ({
        ...point,
        value: weightFromKg(point.value),
        avg7: weightFromKg(point.avg7),
      })),
    };
  })
);
const FALLBACK_METRIC = computed(() => ({
  key: "weight",
  label: "体重",
  unit: weightUnitLabel.value,
  decimals: 1,
  points: [],
  has_data: false,
}));

const activeMode = computed(() => modes.find((item) => item.key === mode.value) || modes[0]);
const activeMetric = computed(
  () => bodyMetrics.value.find((item) => item.key === activeKey.value) || FALLBACK_METRIC.value
);
const activeLabel = computed(() => activeMetric.value.label || "体重");
const activeUnit = computed(() => activeMetric.value.unit || "");
const decimals = computed(() => activeMetric.value.decimals ?? 1);
const metricPoints = computed(() => activeMetric.value.points || []);

function parseDate(value) {
  const parts = String(value || "").split("-").map(Number);
  return new Date(parts[0], (parts[1] || 1) - 1, parts[2] || 1);
}

function dateKey(value) {
  const d = value instanceof Date ? value : parseDate(value);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function startOfBucket(value, unit) {
  const d = value instanceof Date ? new Date(value) : parseDate(value);
  d.setHours(0, 0, 0, 0);
  if (unit === "week") {
    const weekday = d.getDay() || 7;
    d.setDate(d.getDate() - weekday + 1);
  } else if (unit === "month") {
    d.setDate(1);
  } else if (unit === "year") {
    d.setMonth(0, 1);
  }
  return d;
}

function addBucket(value, unit) {
  const d = new Date(value);
  if (unit === "day") d.setDate(d.getDate() + 1);
  else if (unit === "week") d.setDate(d.getDate() + 7);
  else if (unit === "month") d.setMonth(d.getMonth() + 1);
  else d.setFullYear(d.getFullYear() + 1);
  return d;
}

function categoryText(value, unit, index) {
  const d = value instanceof Date ? value : parseDate(value);
  const month = d.getMonth() + 1;
  const day = d.getDate();
  if (unit === "year") return `${d.getFullYear()}`;
  if (unit === "month") {
    return month === 1 || index === 0 ? `${String(d.getFullYear()).slice(2)}年${month}月` : `${month}月`;
  }
  return `${month}/${day}`;
}

function average(values) {
  const valid = values.filter((v) => v != null && Number.isFinite(Number(v))).map(Number);
  if (!valid.length) return null;
  return Number((valid.reduce((sum, value) => sum + value, 0) / valid.length).toFixed(decimals.value + 1));
}

// 生成连续时间桶：没有记录的桶保留 null，使断线和真实时间间隔保持一致。
const axisData = computed(() => {
  const unit = mode.value;
  const config = activeMode.value;
  // 日视图：每条记录一个点，断档不补空点；一屏 7 条，更早的靠滑动
  if (unit === "day") {
    const todayKey = dateKey(new Date());
    const list = metricPoints.value;
    return list.map((point, index) => ({
      key: String(point.date),
      label:
        index === list.length - 1 && dateKey(point.date) === todayKey
          ? "今天"
          : categoryText(point.date, unit, index),
      value: point.value == null ? null : Number(point.value),
      avg7: point.avg7 == null ? null : Number(point.avg7),
      records: 1,
    }));
  }
  // 周 / 月 / 年：连续时间桶，没有记录的桶保留 null
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const start = new Date(today);
  start.setDate(start.getDate() - config.days + 1);
  let cursor = startOfBucket(start, unit);
  const end = startOfBucket(today, unit);
  const buckets = new Map();

  metricPoints.value.forEach((point) => {
    const bucket = dateKey(startOfBucket(point.date, unit));
    if (!buckets.has(bucket)) buckets.set(bucket, []);
    buckets.get(bucket).push(point);
  });

  const result = [];
  let index = 0;
  while (cursor <= end) {
    const key = dateKey(cursor);
    const points = buckets.get(key) || [];
    result.push({
      key,
      label: categoryText(cursor, unit, index),
      value: average(points.map((item) => item.value)),
      avg7: unit === "day" ? average(points.map((item) => item.avg7)) : null,
      records: points.length,
    });
    cursor = addBucket(cursor, unit);
    index += 1;
  }
  return result;
});

// 一屏不足目标条数时补透明空槽，让已有记录从横轴中央开始排列。
// 日视图目标为 7 条；达到 7 条后恢复完整宽度，超过 7 条继续支持横向滚动。
const displayAxisData = computed(() => {
  const list = axisData.value;
  const slotCount = activeMode.value.itemCount;
  if (!list.length || list.length >= slotCount) return list;

  const emptyCount = slotCount - list.length;
  const leftCount = Math.floor(emptyCount / 2);
  const rightCount = emptyCount - leftCount;
  const placeholder = (side, index) => ({
    key: `placeholder-${side}-${index}`,
    label: "",
    value: null,
    avg7: null,
    records: 0,
  });

  return [
    ...Array.from({ length: leftCount }, (_, index) => placeholder("left", index)),
    ...list,
    ...Array.from({ length: rightCount }, (_, index) => placeholder("right", index)),
  ];
});

const useMovingAverage = computed(
  () => mode.value === "day" && ["weight", "bmi"].includes(activeKey.value)
);
const visibleSeries = computed(() => {
  const isDay = mode.value === "day";
  const primaryName = isDay ? `实测${activeLabel.value}` : `${activeMode.value.label}均${activeLabel.value}`;
  const series = [
    {
      name: primaryName,
      pointShape: "circle",
      textSize: 9,
      textColor: theme.value === "dark" ? "#7FDCA9" : "#0A7A4E",
      // 日视图只有 7 个点，数值直接标在点上；周/月/年点多，标了会糊成一片
      formatter: (value) => (isDay ? Number(value).toFixed(decimals.value) : ""),
      data: displayAxisData.value.map((item) => item.value),
    },
  ];
  if (useMovingAverage.value) {
    series.push({
      name: "7日均线",
      pointShape: "none",
      // 均线不显示数值标签
      formatter: () => "",
      data: displayAxisData.value.map((item) => item.avg7),
    });
  }
  return series;
});

const realValues = computed(() =>
  metricPoints.value
    .map((item) => Number(item.value))
    .filter((value) => Number.isFinite(value))
);
const recordCount = computed(() => realValues.value.length);
const hasChartData = computed(() => recordCount.value > 0);
const latestText = computed(() => {
  const list = realValues.value;
  return list.length ? list[list.length - 1].toFixed(decimals.value) : "--";
});
const changeNumber = computed(() => {
  const list = realValues.value;
  return list.length >= 2 ? list[list.length - 1] - list[0] : null;
});
const changeText = computed(() => {
  if (changeNumber.value == null) return "--";
  return `${changeNumber.value > 0 ? "+" : ""}${changeNumber.value.toFixed(decimals.value)}`;
});
const changeClass = computed(() => {
  if (changeNumber.value == null || changeNumber.value === 0) return "";
  return changeNumber.value > 0 ? "up" : "down";
});
const rangeTitle = computed(() => {
  const copy = { day: "每条记录一个点 · 一屏 7 条", week: "每周平均 · 一屏 10 周", month: "每月平均 · 一屏 12 个月", year: "每年平均 · 一屏 5 年" };
  return copy[mode.value];
});
// 只有实际记录超过当前视图的一屏容量时才需要滚动。
const canScroll = computed(() => axisData.value.length > activeMode.value.itemCount);

function setMetric(key) {
  if (activeKey.value === key) return;
  activeKey.value = key;
}

function setMode(key) {
  if (mode.value === key) return;
  mode.value = key;
  load();
}

function goBack() {
  uni.navigateBack();
}

function updateChartHeight() {
  const info = uni.getSystemInfoSync();
  chartHeight.value = Math.max(190, Number(info.windowHeight || 390) - 154);
  // 自定义导航栏仍会保留微信右上角胶囊，为它让出空间。
  try {
    if (typeof wx !== "undefined" && wx.getMenuButtonBoundingClientRect) {
      const rect = wx.getMenuButtonBoundingClientRect();
      menuInset.value = Math.max(0, Number(info.windowWidth || 0) - Number(rect.left || 0) + 8);
    } else {
      menuInset.value = 0;
    }
  } catch (error) {
    menuInset.value = 0;
  }
}

async function load() {
  const seq = ++loadSeq;
  const requestedDays = activeMode.value.days;
  loading.value = true;
  try {
    await user.ensureLogin();
    let result = dataCache.get(requestedDays);
    if (!result) {
      result = await statsApi.body(requestedDays);
      dataCache.set(requestedDays, result);
    }
    if (seq !== loadSeq) return;
    rawBodyMetrics.value = result?.metrics || [];
  } catch (error) {
    if (seq === loadSeq) {
      console.error(error);
      uni.showToast({ title: "趋势加载失败", icon: "none" });
    }
  } finally {
    if (seq === loadSeq) loading.value = false;
  }
}

const dpr = uni.getSystemInfoSync().pixelRatio || 2;
let chart = null;
let ctx = null;
let widthPx = 0;
let heightPx = 0;
let chartToken = 0;
let touchStartX = 0;
let touchMoved = false;

function computeRange() {
  const values = visibleSeries.value.flatMap((series) => series.data).filter((v) => v != null && Number.isFinite(Number(v))).map(Number);
  if (!values.length) return { min: 0, max: 1 };
  const dataMin = Math.min(...values);
  const dataMax = Math.max(...values);
  const span = dataMax - dataMin;
  const padding = Math.max(activeKey.value === "bmi" ? 0.3 : 0.5, span * 0.18);
  const step = decimals.value > 0 ? 0.5 : 1;
  let min = Math.floor((dataMin - padding) / step) * step;
  let max = Math.ceil((dataMax + padding) / step) * step;
  if (max <= min) max = min + step * 2;
  return { min, max };
}

function chartColors() {
  const dark = theme.value === "dark";
  return {
    bg: dark ? "#16211C" : "#FFFFFF",
    axis: dark ? "#87998F" : "#5A7568",
    grid: dark ? "#26352E" : "#E1E8E4",
    brand: dark ? "#4ECB8B" : "#078157",
    ink: dark ? "#E8EFEA" : "#0F2419",
    // 均线用蓝色系，跟绿色主色区分开
    avg: dark ? "#7FB8E0" : "#3D8BC9",
  };
}

function buildOptions() {
  const colors = chartColors();
  const { min, max } = computeRange();
  const config = activeMode.value;
  // 日视图只有 7 个点，日期全部显示（不传 labelCount，否则会被抽稀）
  const isDay = mode.value === "day";
  return {
    // 与概览页一致的区域图风格：曲线面积 + 数据点，不画描边折线
    type: "area",
    context: ctx,
    width: widthPx * dpr,
    height: heightPx * dpr,
    pixelRatio: dpr,
    canvas2d: true,
    categories: displayAxisData.value.map((item) => item.label),
    series: visibleSeries.value.map((series, index) => ({
      ...series,
      color: index === 0 ? colors.brand : colors.avg,
      connectNulls: false,
    })),
    enableScroll: axisData.value.length > config.itemCount,
    animation: true,
    duration: 280,
    background: colors.bg,
    color: [colors.brand, colors.avg],
    dataLabel: true,
    // 日视图点上有数值，顶部多留点空间，避免最高点的数字被裁
    padding: isDay ? [18, 18, 6, 12] : [12, 18, 4, 12],
    legend: { show: false },
    xAxis: {
      disableGrid: true,
      boundaryGap: "justify",
      itemCount: Math.min(config.itemCount, displayAxisData.value.length),
      labelCount: isDay ? undefined : config.labelCount,
      scrollAlign: "right",
      fontSize: 10,
      fontColor: colors.axis,
      axisLineColor: colors.grid,
      marginTop: 6,
    },
    yAxis: {
      data: [{
        min,
        max,
        position: "left",
        fontSize: 10,
        fontColor: colors.axis,
        formatter: (value) => Number(value).toFixed(decimals.value),
      }],
      gridType: "dash",
      dashLength: 4,
      gridColor: colors.grid,
      splitNumber: 4,
      min,
      max,
      fontSize: 10,
      fontColor: colors.axis,
    },
    extra: {
      area: {
        type: "curve",
        opacity: 0.28,
        // 渐变终点 uCharts 写死为 #FFFFFF 0.1，深色底会起白雾，深色模式回落纯色
        gradient: theme.value !== "dark",
        addLine: false,
        activeType: "hollow",
      },
      tooltip: {
        showCategory: true,
        showArrow: false,
        borderWidth: 1,
        borderColor: colors.brand,
        bgColor: colors.bg,
        fontColor: colors.ink,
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
  heightPx = 0;
}

function initChart(expectedToken) {
  if (!hasChartData.value || expectedToken !== chartToken) return;
  const query = uni.createSelectorQuery().in(instance.proxy);
  query.select("#bodyDetailChart").fields({ node: true, size: true });
  query.exec((res) => {
    const field = res && res[0];
    if (!field?.node || !field.width || expectedToken !== chartToken) return;
    widthPx = field.width;
    heightPx = field.height || chartHeight.value;
    field.node.width = widthPx * dpr;
    field.node.height = heightPx * dpr;
    ctx = field.node.getContext("2d");
    chart = new uCharts(buildOptions());
  });
}

function renderChart() {
  destroyChart();
  if (!hasChartData.value) return;
  const expectedToken = chartToken;
  nextTick(() => initChart(expectedToken));
}

function backToToday() {
  if (!chart || !canScroll.value) return;
  try {
    chart.updateData({ scrollPosition: "right", animation: false });
  } catch (error) {
    renderChart();
  }
}

function pointX(event) {
  const point = event?.touches?.[0] || event?.changedTouches?.[0] || event?.mp?.changedTouches?.[0];
  return Number(point?.x ?? point?.clientX ?? 0);
}

function onTouchStart(event) {
  if (!chart) return;
  touchStartX = pointX(event);
  touchMoved = false;
  chart.scrollStart(event);
}

function onTouchMove(event) {
  if (!chart) return;
  if (Math.abs(pointX(event) - touchStartX) > 5) touchMoved = true;
  chart.scroll(event);
}

function onTouchEnd(event) {
  if (!chart) return;
  chart.scrollEnd(event);
  if (touchMoved) return;
  try {
    const unit = activeUnit.value ? ` ${activeUnit.value}` : "";
    chart.showToolTip(event, {
      formatter: (item) => `${item.name}  ${Number(item.data).toFixed(decimals.value)}${unit}`,
    });
  } catch (error) {
    // 点击落在坐标区外时没有可展示的数据点，保持当前画面即可。
  }
}

onLoad((options) => {
  if (["weight", "bmi", "body_fat", "waist"].includes(options?.metric)) {
    activeKey.value = options.metric;
  }
  updateChartHeight();
});

onShow(() => {
  applyTheme();
  if (!rawBodyMetrics.value.length) load();
});

onResize(() => {
  updateChartHeight();
  nextTick(renderChart);
});

watch([activeKey, mode, bodyMetrics, theme], renderChart);
onUnload(destroyChart);
</script>

<style scoped lang="scss">
.detail-page {
  min-height: 100vh;
  box-sizing: border-box;
  padding: max(8px, env(safe-area-inset-top)) max(10px, env(safe-area-inset-right)) max(8px, env(safe-area-inset-bottom)) max(10px, env(safe-area-inset-left));
  background: var(--bg);
  overflow: hidden;
}

.topbar {
  min-height: 42px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.topbar-left {
  display: flex;
  align-items: center;
  flex-shrink: 0;
}
.back-btn {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: var(--surface-2);
}
.page-title {
  margin-left: 6px;
  font-size: 16px;
  font-weight: 700;
  color: var(--ink);
  white-space: nowrap;
}

.metric-switch,
.period-switch {
  display: flex;
  align-items: center;
  padding: 2px;
  border-radius: var(--r-pill);
  background: var(--surface-2);
}
.metric-switch { flex: 1; max-width: 300px; }
.period-switch { flex-shrink: 0; }
.switch-item,
.period-item {
  min-height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-pill);
  color: var(--ink-3);
  font-size: 13px;
  white-space: nowrap;
  transition: all var(--d-fast) var(--e-out);
  &.on {
    color: var(--brand);
    background: var(--card);
    box-shadow: var(--shadow-card);
    font-weight: 700;
  }
}
.switch-item {
  flex: 1;
  padding: 0 8px;
  &.off:not(.on) { opacity: 0.55; }
}
.period-item {
  width: 34px;
}
.today-btn {
  min-height: 34px;
  padding: 0 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-pill);
  border: 1px solid var(--line-strong);
  color: var(--brand);
  background: var(--card);
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
  flex-shrink: 0;
}

.chart-card {
  margin-top: 6px;
  padding: 8px 12px 6px;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: var(--card);
  box-shadow: var(--shadow-card);
  overflow: hidden;
}
.summary-row {
  min-height: 48px;
  display: flex;
  align-items: center;
  gap: 16px;
}
.summary-main {
  display: flex;
  align-items: baseline;
  min-width: 120px;
}
.summary-value {
  color: var(--ink);
  font-size: 24px;
  line-height: 1;
  font-weight: 700;
}
.summary-unit {
  margin-left: 3px;
  color: var(--ink-3);
  font-size: 11px;
  font-weight: 600;
}
.summary-label {
  margin-left: 7px;
  color: var(--ink-3);
  font-size: 11px;
}
.summary-item {
  min-width: 74px;
  padding-left: 14px;
  border-left: 1px solid var(--line);
}
.summary-number {
  display: block;
  color: var(--ink);
  font-size: 17px;
  line-height: 1.1;
  font-weight: 700;
  &.up { color: var(--red); }
  &.down { color: var(--brand-deep); }
}
.summary-caption {
  display: block;
  margin-top: 3px;
  color: var(--ink-3);
  font-size: 10px;
  white-space: nowrap;
}
.range-copy {
  margin-left: auto;
  text-align: right;
}
.range-title {
  display: block;
  color: var(--ink-2);
  font-size: 12px;
  font-weight: 600;
}
.range-tip {
  display: block;
  margin-top: 2px;
  color: var(--ink-3);
  font-size: 10px;
}

.chart-area { width: 100%; }
.detail-canvas {
  width: 100%;
  display: block;
}
.empty {
  min-height: 210px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.empty-title {
  margin-top: 7px;
  color: var(--ink-2);
  font-size: 15px;
  font-weight: 600;
}
.empty-sub {
  margin-top: 3px;
  color: var(--ink-3);
  font-size: 12px;
}
.legend {
  min-height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
}
.legend-item {
  display: flex;
  align-items: center;
  color: var(--ink-3);
  font-size: 10px;
}
/* 区域图没有线，图例用圆点表示系列 */
.legend-line {
  width: 8px;
  height: 8px;
  margin-right: 5px;
  border-radius: 50%;
  &.raw { background: var(--brand); }
  &.avg { background: var(--blue); }
}

@media (max-width: 720px) {
  .page-title,
  .range-tip { display: none; }
  .topbar { gap: 5px; }
  .switch-item { padding: 0 5px; }
  .summary-row { gap: 8px; }
  .summary-main { min-width: 96px; }
  .today-btn { padding: 0 8px; }
}
</style>
