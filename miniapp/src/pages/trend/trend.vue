<template>
  <page-meta :background-text-style="theme === 'dark' ? 'light' : 'dark'" :background-color="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :background-color-top="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :background-color-bottom="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :page-style="`background-color:${theme === 'dark' ? '#0E1512' : '#F6F8F7'}`"><navigation-bar title="趋势" :front-color="theme === 'dark' ? '#ffffff' : '#000000'" :background-color="theme === 'dark' ? '#0E1512' : '#F6F8F7'" /></page-meta>
  <view class="page" :class="{ dark: theme === 'dark' }">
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
          <text class="p-meta">{{ trendRangeText }}</text>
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

      <view class="canvas-wrap" v-if="bodyPoints.length">
        <view class="unit-row">
          <text class="ur-t">单位：{{ activeUnit || "-" }}</text>
        </view>
        <canvas
          id="trendChart"
          type="2d"
          class="trend-canvas"
          :style="{ height: '250px' }"
          role="img"
          :aria-label="'体型趋势折线图，展示最近 ' + TREND_POINTS + ' 条' + activeLabel + '记录的变化'"
          @touchend="onTouchEnd"
        />
      </view>

      <view class="empty" v-else>
        <view class="empty-ico"><AppIcon name="chart-line" size="64" variant="brand" /></view>
        <text class="empty-text">{{ emptyText.title }}</text>
        <text class="empty-sub">{{ emptyText.sub }}</text>
      </view>

      <!-- 图例移到图表下方：375px 宽下标题 + 两个图例必然挤压 -->
      <view class="legend below" v-if="bodyPoints.length">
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
        <text class="rn-v num" :class="Number(weeklyRate) > 0 ? 'up' : 'down'">{{ rateText }} {{ weightUnitLabel }}</text>
      </view>
    </view>

    <!-- 热量收支 -->
    <view class="card" v-if="calories.length">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-amber" />
          <text class="card-title">热量收支</text>
        </view>
        <text class="p-meta">{{ calRangeText }}</text>
      </view>

      <view class="unit-row">
        <text class="ur-t">单位：kcal</text>
      </view>
      <!-- 圆角 + 渐变 + 半透明柱状图（uCharts），日期全部显示，数值标在柱顶 -->
      <canvas
        id="calChart"
        type="2d"
        class="trend-canvas"
        :style="{ height: '190px' }"
        role="img"
        aria-label="热量收支柱状图，展示最近 7 次记录的摄入与消耗"
        @touchend="onCalTouchEnd"
      />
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
        <text class="p-meta">{{ aiRangeText }}</text>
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
import { weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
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
// 概览页所有模块统一口径：按「记录条数」取最近 7 条，不按自然日。
// 记录不连续时也要凑够 7 条，所以后端取数窗口放大，取回后截取末尾 7 条。
const TREND_POINTS = 7;
const BODY_FETCH_DAYS = 90;
// 热量收支：取 30 天窗口，过滤掉没数据的日子后再取末尾 7 条
const CAL_FETCH_DAYS = 30;
// 周均变化用最小二乘拟合，样本太少算不出来，取 30 天窗口更稳。
const WEEK_RATE_DAYS = 30;

const calories = ref([]);
// 周均变化：直接取体重接口返回值（原先依赖本地规则分析接口，已改为独立展示 AI 分析）
const weeklyRate = ref(null);

// === 体型四维趋势：体重 / BMI / 体脂率 / 腰围 ===
const rawBodyMetrics = ref([]);
const activeKey = ref("weight");
const bodyHeight = ref(null);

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
const METRIC_FALLBACK = computed(() => ({
  key: "weight",
  label: "体重",
  unit: weightUnitLabel.value,
  points: [],
}));
const activeMetric = computed(
  () =>
    bodyMetrics.value.find((m) => m.key === activeKey.value) || METRIC_FALLBACK.value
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
  weight: { title: "还没有体重记录", sub: "完成第一条记录后，这里就会显示体重趋势" },
  bmi: { title: "暂时算不出 BMI", sub: "在「我的」填上身高，并记录一次体重" },
  body_fat: { title: "还没有体脂记录", sub: "记录体重时顺手填上体脂率，这里就会显示变化" },
  waist: { title: "还没有腰围记录", sub: "记录体重时顺手填上腰围，这里就会显示变化" },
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
  const shown = weightFromKg(r);
  return (shown > 0 ? "+" : "") + shown.toFixed(2);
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
  const requestedDays = aiDays.value;
  aiLoading.value = true;
  try {
    await user.ensureLogin();
    const result = await statsApi.aiAnalysis(requestedDays);
    if (seq === aiSeq && requestedDays === aiDays.value) aiResult.value = result;
  } catch (e) {
    if (seq !== aiSeq || requestedDays !== aiDays.value) return;
    // AI 接口报错才降级：改用本地规则分析，来源徽章会显示「本地规则分析」
    console.error("AI 分析失败，降级本地规则", e);
    try {
      const fallback = await statsApi.analysis(requestedDays);
      if (seq === aiSeq && requestedDays === aiDays.value) aiResult.value = fallback;
    } catch (e2) {
      if (seq === aiSeq && requestedDays === aiDays.value) {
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

// 少于 7 条时仍按完整的 7 个槽位排版：真实数据整体居中，空槽不画标签或数值。
// 这样 1 条记录会落在正中央，2～6 条也不会被 uCharts 强行拉满整张图。
function centerSparseChart(categories, series, slotCount = TREND_POINTS) {
  const count = categories.length;
  if (!count || count >= slotCount) return { categories, series };

  const emptyCount = slotCount - count;
  const leftCount = Math.floor(emptyCount / 2);
  const rightCount = emptyCount - leftCount;
  const leftCategories = Array(leftCount).fill("");
  const rightCategories = Array(rightCount).fill("");
  const leftData = Array(leftCount).fill(null);
  const rightData = Array(rightCount).fill(null);

  return {
    categories: [...leftCategories, ...categories, ...rightCategories],
    series: series.map((item) => ({
      ...item,
      data: [...leftData, ...item.data, ...rightData],
    })),
  };
}
// 卡片右上角的范围说明：不足 7 条记录时按实际条数显示
const trendRangeText = computed(() => {
  const n = bodyPoints.value.length;
  return n ? `近 ${n} 次记录` : `近 ${TREND_POINTS} 次记录`;
});
const calRangeText = computed(() => {
  const n = calories.value.length;
  return n ? `近 ${n} 次记录` : `近 ${TREND_POINTS} 次记录`;
});
// 体重记录（取数后已截成 7 条），用来换算 AI 分析该看多少天
const weightPoints = computed(
  () => bodyMetrics.value.find((m) => m.key === "weight")?.points || []
);
const aiRangeText = computed(() => {
  const n = weightPoints.value.length;
  return n ? `近 ${n} 次记录` : `近 ${TREND_POINTS} 次记录`;
});
// AI 分析接口按天取数（ge=7 le=90），这里把「最近 7 条体重记录」换算成它覆盖的天数，
// 保证 AI 看到的数据区间和图表上画的一致
const aiDays = computed(() => {
  const list = weightPoints.value;
  if (list.length < 2) return 7;
  const parts = String(list[0].date || "").split("-").map(Number);
  if (parts.length < 3) return 7;
  const first = new Date(parts[0], parts[1] - 1, parts[2]);
  const span = Math.round((Date.now() - first.getTime()) / 86400000) + 1;
  return Math.max(7, Math.min(90, span || 7));
});

const chartSeries = computed(() => {
  // 数据标签的小数位跟当前指标走
  const dec = activeMetric.value.decimals ?? 1;
  return [
    // 实测是主角：面积填充 + 数据点 + 点上数值
    {
      name: "实测" + activeLabel.value,
      pointShape: "circle",
      textSize: 9,
      textColor: theme.value === "dark" ? "#7FDCA9" : "#0A7A4E",
      formatter: (v) => Number(v).toFixed(dec),
      data: bodyPoints.value.map((p) => (p.value == null ? null : Number(p.value))),
    },
    // 均线是辅助参考：只留面积，不画点也不显示数值（formatter 返回空串）
    {
      name: "7日均线",
      pointShape: "none",
      textSize: 9,
      formatter: () => "",
      data: bodyPoints.value.map((p) => (p.avg7 == null ? null : Number(p.avg7))),
    },
  ];
});

// uCharts 仍需微信 Canvas 2D 节点；折线、坐标轴、数据点和 tooltip 均由 uCharts 绘制。
const instance = getCurrentInstance();
const dpr = uni.getSystemInfoSync().pixelRatio || 2;
let chart = null;
let ctx = null;
let widthPx = 0;
let heightPx = 250;
let chartToken = 0;

// 纵轴刻度取整：先算出「好看」的步长（1 / 2 / 2.5 / 5 的量级），
// 再把 min / max 对齐到步长的整数倍，避免出现 70.83 这种刻度。
function computeRange() {
  const values = [];
  chartSeries.value.forEach((s) =>
    s.data.forEach((v) => {
      if (v != null && Number.isFinite(Number(v))) values.push(Number(v));
    })
  );
  if (!values.length) return { min: 0, max: 1, split: 4, decimals: 1 };
  let dataMin = Math.min(...values);
  let dataMax = Math.max(...values);
  // 全平（或只有一条线）时给一个对称窗口，避免曲线贴着画布边线
  if (dataMax - dataMin < 0.2) {
    const mid = (dataMax + dataMin) / 2;
    dataMin = mid - 0.5;
    dataMax = mid + 0.5;
  }
  const pad = (dataMax - dataMin) * 0.18;
  const lo = dataMin - pad;
  const hi = dataMax + pad;
  const rawStep = (hi - lo) / 4;
  const mag = Math.pow(10, Math.floor(Math.log10(Math.max(rawStep, 1e-6))));
  // 只用整齐步长，且 ≥1 的步长都是整数：刻度才会是 69 / 70 / 71，而不是 69.25
  const steps = [0.1, 0.2, 0.5, 1, 2, 5, 10].map((n) => n * mag);
  // 在 3~6 档里挑跨度最小的那个：既能铺满画布，刻度又不会太密
  let best = null;
  for (const step of steps) {
    const min = Math.floor(lo / step) * step;
    const max = Math.ceil(hi / step) * step;
    const n = Math.round((max - min) / step);
    if (n < 3 || n > 6) continue;
    const range = max - min;
    if (!best || range < best.range - 1e-9) best = { step, min, max, split: n, range };
  }
  // 极端跨度下没有落在 3~6 档的步长，退化为最接近 5 档的那个
  if (!best) {
    for (const step of steps) {
      const min = Math.floor(lo / step) * step;
      const max = Math.ceil(hi / step) * step;
      const n = Math.round((max - min) / step);
      const score = Math.abs(n - 5);
      if (!best || score < best.score) {
        best = { step, min, max, split: n || 1, range: max - min, score };
      }
    }
  }
  return {
    min: Number(best.min.toFixed(2)),
    max: Number(best.max.toFixed(2)),
    split: Math.max(2, Math.min(6, best.split)),
    // 小数位跟着步长走：步长 0.05 时要两位小数，否则刻度会出现 70.2 / 70.2 重复
    decimals:
      best.step >= 1
        ? 0
        : Math.min(2, Math.max(1, Math.ceil(-Math.log10(best.step)))),
  };
}

// X 轴：日期全部显示。注意 uCharts 的 labelCount 是「档位数-1」抽稀，设了反而会少显，
// 所以这里必须不传 labelCount，让 7 个日期一个不漏地画出来。

function buildOpts() {
  const { min, max, split, decimals } = computeRange();
  // 主题感知：深色模式下把图表字面量配色切到暗色板（canvas 不支持 CSS 变量）
  const dark = theme.value === "dark";
  const c = {
    bg: dark ? "#16211C" : "#FFFFFF",
    axis: dark ? "#87998F" : "#5A7568",
    line: dark ? "#26352E" : "#E1E8E4",
    brand: dark ? "#4ECB8B" : "#078157",
    ink: dark ? "#E8EFEA" : "#0F2419",
    // 均线换成蓝色系，跟绿色主色区分开（浅色 #3D8BC9 / 深色 #7FB8E0）
    avg: dark ? "#7FB8E0" : "#3D8BC9",
  };
  const display = centerSparseChart(chartCats.value, chartSeries.value);
  return {
    // 区域图风格：曲线面积填充 + 数据点，不画描边折线（extra.area.addLine 默认 false）
    type: "area",
    context: ctx,
    width: widthPx * dpr,
    height: heightPx * dpr,
    pixelRatio: dpr,
    canvas2d: true,
    categories: display.categories,
    series: display.series.map((s, index) => ({
      ...s,
      color: index === 0 ? c.brand : c.avg,
      connectNulls: false,
    })),
    animation: true,
    duration: 350,
    background: c.bg,
    color: [c.brand, c.avg],
    // 数据点数值直接标在点上方（均线标签已被 formatter 隐藏）
    dataLabel: true,
    // 上 18 / 右 16 / 下 6 / 左 14：顶部留出最高点的呼吸空间，
    // 左右给首尾日期刻度与纵轴数字留出文字半宽，避免末位标签被裁
    padding: [18, 16, 6, 14],
    legend: { show: false },
    xAxis: {
      disableGrid: true,
      // 始终按 7 个槽位等分；数据不足时两侧的 null 槽让真实记录保持居中。
      boundaryGap: "justify",
      // 不传 labelCount：全部日期都显示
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
          // 步长 ≥1 时不带小数（69 / 70 / 71），小于 1 时才保留一位
          formatter: (v) => Number(v).toFixed(decimals),
        },
      ],
      gridType: "dash",
      dashLength: 4,
      gridColor: c.line,
      splitNumber: split,
      min,
      max,
      fontSize: 10,
      fontColor: c.axis,
    },
    extra: {
      area: {
        type: "curve",
        // 面积透明度：太淡会显得发虚，0.28 主色实、均线不抢
        opacity: 0.28,
        // 上深下浅渐变。深色模式不用：uCharts 的渐变终点写死是 #FFFFFF 0.1，
        // 在暗底上会糊出一层白雾，深色模式改用纯色填充
        gradient: !dark,
        // 关键：不画描边折线，只留面积 + 数据点（时间轴区域图风格）
        addLine: false,
        activeType: "hollow",
      },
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
  if (!bodyPoints.value.length || expectedToken !== chartToken) return;
  const q = uni.createSelectorQuery().in(instance.proxy);
  q.select("#trendChart").fields({ node: true, size: true });
  q.exec((res) => {
    const f = res && res[0];
    // 切到「日历」时趋势被 v-show 隐藏，此时宽度为 0，不能建图；
    // 切回来时 watch(tab) 会重新 render，这里直接放弃本次初始化。
    if (!f || !f.node || !f.width || expectedToken !== chartToken) return;
    if (!bodyPoints.value.length) return;
    widthPx = f.width;
    heightPx = f.height || 250;
    const node = f.node;
    node.width = widthPx * dpr;
    node.height = heightPx * dpr;
    ctx = node.getContext("2d");
    chart = new uCharts(buildOpts());
  });
}

function render() {
  destroyChart();
  if (!bodyPoints.value.length) return;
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

// === 热量收支柱状图：圆角 + 渐变 + 半透明（参考 uCharts 官方示例） ===
let calChart = null;
let calCtx = null;
let calWidth = 0;
let calHeight = 190;
let calToken = 0;

// 纵轴取 100 的整数倍上限，刻度干净且柱子不会被压扁
function niceCalMax() {
  const vals = calories.value.flatMap((c) => [
    Number(c?.intake) || 0,
    Number(c?.burn) || 0,
  ]);
  const m = Math.max(...vals, 100);
  const steps = [100, 200, 300, 400, 600, 800, 1000, 1500, 2000];
  return steps.find((s) => s >= m) || Math.ceil(m / 1000) * 1000;
}

function buildCalOpts() {
  const dark = theme.value === "dark";
  const c = {
    bg: dark ? "#16211C" : "#FFFFFF",
    axis: dark ? "#87998F" : "#5A7568",
    line: dark ? "#26352E" : "#E1E8E4",
    intake: dark ? "#4ECB8B" : "#06794C",
    burn: dark ? "#7FB8E0" : "#3D8BC9",
  };
  const display = centerSparseChart(
    calories.value.map((item, index, list) =>
      index === list.length - 1 && isToday(item.date) ? "今天" : shortDate(item.date)
    ),
    [
      {
        name: "摄入",
        color: c.intake,
        textSize: 9,
        textColor: c.axis,
        data: calories.value.map((item) => Number(item?.intake) || 0),
      },
      {
        name: "消耗",
        color: c.burn,
        textSize: 9,
        textColor: c.axis,
        data: calories.value.map((item) => Number(item?.burn) || 0),
      },
    ]
  );
  return {
    type: "column",
    context: calCtx,
    width: calWidth * dpr,
    height: calHeight * dpr,
    pixelRatio: dpr,
    canvas2d: true,
    categories: display.categories,
    series: display.series,
    animation: true,
    duration: 350,
    background: c.bg,
    dataLabel: true,
    // 顶部留给柱顶数值，左右给首尾日期半宽
    padding: [18, 16, 6, 12],
    legend: { show: false },
    xAxis: {
      disableGrid: true,
      // 全部日期都显示（不传 labelCount），并画出 X 轴线
      axisLine: true,
      axisLineColor: c.line,
      fontSize: 10,
      fontColor: c.axis,
    },
    yAxis: {
      data: [
        {
          position: "left",
          fontSize: 10,
          fontColor: c.axis,
          formatter: (v) => `${Math.round(v)}`,
        },
      ],
      gridType: "dash",
      dashLength: 4,
      gridColor: c.line,
      splitNumber: 3,
    },
    extra: {
      column: {
        width: 10,
        // opacity = 从顶部半透明渐变到底部实色，配合圆角就是官方「圆角+渐变+半透明」样式
        linearType: "opacity",
        linearOpacity: 0.3,
        barBorderRadius: [5, 5, 0, 0],
        seriesGap: 2,
        activeBgColor: "#000000",
        activeBgOpacity: 0.06,
      },
      tooltip: {
        showCategory: true,
        showArrow: false,
        borderWidth: 1,
        borderColor: c.intake,
        bgColor: c.bg,
        fontColor: dark ? "#E8EFEA" : "#0F2419",
      },
    },
  };
}

function destroyCalChart() {
  calToken += 1;
  if (calChart && typeof calChart.stopAnimation === "function") {
    calChart.stopAnimation();
  }
  if (calCtx && calWidth && calHeight) {
    calCtx.clearRect(0, 0, calWidth * dpr, calHeight * dpr);
  }
  calChart = null;
  calCtx = null;
  calWidth = 0;
}

function initCalChart(expectedToken) {
  if (!calories.value.length || expectedToken !== calToken) return;
  const q = uni.createSelectorQuery().in(instance.proxy);
  q.select("#calChart").fields({ node: true, size: true });
  q.exec((res) => {
    const f = res && res[0];
    if (!f || !f.node || !f.width || expectedToken !== calToken) return;
    if (!calories.value.length) return;
    calWidth = f.width;
    calHeight = f.height || 190;
    const node = f.node;
    node.width = calWidth * dpr;
    node.height = calHeight * dpr;
    calCtx = node.getContext("2d");
    calChart = new uCharts(buildCalOpts());
  });
}

function renderCalChart() {
  destroyCalChart();
  if (!calories.value.length) return;
  const expectedToken = calToken;
  nextTick(() => initCalChart(expectedToken));
}

function onCalTouchEnd(e) {
  if (!calChart) return;
  try {
    calChart.showToolTip(e, {
      formatter: (item) => `${item.name}  ${Math.round(item.data)} kcal`,
    });
  } catch {
    // 触点落在图表外时忽略。
  }
}

let loadSeq = 0;
async function load() {
  const seq = ++loadSeq;
  try {
    await user.ensureLogin();
    const [w, b, c] = await Promise.all([
      statsApi.weight(WEEK_RATE_DAYS),
      statsApi.body(BODY_FETCH_DAYS),
      statsApi.calories(CAL_FETCH_DAYS),
    ]);
    if (seq !== loadSeq) return;
    weeklyRate.value = w?.weekly_rate ?? null;
    // 每个指标都只保留末尾 7 条记录：图表 X 轴就是「最后一次 + 前面 6 次」的日期
    rawBodyMetrics.value = (b?.metrics || []).map((m) => ({
      ...m,
      points: (m.points || []).slice(-TREND_POINTS),
    }));
    bodyHeight.value = b?.height_cm != null ? Number(b.height_cm) : null;
    // 当前指标没数据时自动落到第一个有数据的指标，避免开页就是空图
    if (bodyMetrics.value.length) {
      const cur = bodyMetrics.value.find((m) => m.key === activeKey.value);
      if (!cur || !cur.has_data) {
        const first = bodyMetrics.value.find((m) => m.has_data);
        if (first) activeKey.value = first.key;
      }
    }
    // 热量同样按记录条数取：先丢掉没有收支数据的日子，再取末尾 7 条
    calories.value = (c || [])
      .filter((item) => (Number(item?.intake) || 0) > 0 || (Number(item?.burn) || 0) > 0)
      .slice(-TREND_POINTS);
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
// 热量数据到位/更新时重建柱状图
watch(calories, renderCalChart);
// 切回趋势页要重建图表（隐藏期间拿不到 canvas 宽度）
watch(tab, (v) => {
  if (v === "trend") nextTick(() => {
    render();
    renderCalChart();
  });
});

// 主题切换时重绘图表（canvas 用字面量配色，需主动重建）
watch(theme, () => {
  render();
  renderCalChart();
});
onHide(() => {
  destroyChart();
  destroyCalChart();
});
onUnload(() => {
  destroyChart();
  destroyCalChart();
});

defineExpose({ load });
</script>

<style scoped lang="scss">
.page {
  min-height: 100vh;
  padding: 24rpx 0 40rpx;
  background: var(--bg);
  box-sizing: border-box;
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
  /* 区域图没有线了，图例用圆点表示系列 */
  &.raw {
    width: 14rpx;
    height: 14rpx;
    border-radius: 50%;
    background: var(--grad-brand);
  }
  &.avg {
    width: 14rpx;
    height: 14rpx;
    border-radius: 50%;
    background: var(--blue);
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
