<template>
<page-meta background-text-style="dark" background-color="#F5F7F6" background-color-top="#E8F6F0" background-color-bottom="#F5F7F6" page-style="background-color:#F5F7F6"><navigation-bar title="我的健康档案" front-color="#000000" background-color="#E8F6F0" /></page-meta>
  <view class="page">
    <!-- ============ 档案摘要：BMI 为主数字 ============ -->
    <view class="card hero-card">
      <view class="card-head">
        <view class="head-l">
          <view class="icon-badge rose"><AppIcon name="heartbeat" size="32" color="#E56A63" /></view>
          <text class="card-title">身体概况</text>
        </view>
        <text class="pill" :class="summaryTone">{{ summaryText }}</text>
      </view>

      <view class="bmi-row" v-if="bmi != null">
        <view class="bmi-main">
          <text class="bmi-num num" :style="{ color: bmiColor(bmi) }">{{ bmi }}</text>
          <text class="bmi-tag">身体质量指数 BMI</text>
        </view>
        <view class="bmi-side">
          <text class="bmi-lvl" :class="bmiToneClass" :style="{ color: bmiColor(bmi) }">{{ bmiLevel || "--" }}</text>
        </view>
      </view>
      <text class="bmi-note" v-if="bmi != null">{{ bmiNote }}</text>

      <view class="scale" v-if="bmi != null">
        <view class="scale-bar">
          <view class="scale-fill" />
          <view class="scale-cursor" :style="{ left: cursorLeft, backgroundColor: bmiColor(bmi) }" />
        </view>
        <view class="scale-marks">
          <text>偏瘦</text><text>正常</text><text>超重</text><text>肥胖</text>
        </view>
        <text class="scale-hint">中国成人标准：18.5 / 24 / 28</text>
      </view>

      <!-- 加载完才知道缺什么，加载中先不渲染空态，避免闪一下 -->
      <view class="empty" v-if="!loading && bmi == null">
        <view class="empty-ico"><AppIcon name="heartbeat" size="56" color="#E56A63" /></view>
        <text class="empty-text">还差一点就能出档案</text>
        <text class="empty-sub">{{ emptyReason }}</text>
        <button class="link-btn" hover-class="btn-hover" @click="goInfo">去补全资料</button>
      </view>

      <view class="hero-foot" v-if="updatedText">
        <text class="hf-t">最近更新</text>
        <text class="hf-v num">{{ updatedText }}</text>
      </view>
    </view>

    <!-- 每日摄入结论前置，测算详情保留为二级入口 -->
    <view class="card energy-card" v-if="!loading">
      <view class="card-head">
        <view class="head-l">
          <view class="icon-badge food"><AppIcon name="flame" size="32" color="#E88B3A" /></view>
          <text class="card-title">每日建议摄入</text>
        </view>
        <view v-if="plan && plan.daily_budget != null" class="edit-entry" hover-class="tap-hover" @click="goPlan" role="button" aria-label="查看热量测算过程">
          <text class="ee-t">查看测算</text>
          <AppIcon name="chevron-right" size="24" color="#31A47C" />
        </view>
      </view>
      <template v-if="plan && plan.daily_budget != null">
        <view class="energy-value"><text class="energy-num num">{{ num(plan.daily_budget) }}</text><text class="energy-unit">千卡 / 天</text></view>
        <text class="energy-note">根据个人资料、活动量和减重目标估算</text>
        <view class="energy-breakdown">
          <view class="energy-item"><text class="energy-label">基础代谢 BMR</text><view class="energy-sub-row"><text class="energy-small num">{{ num(plan.bmr) }}</text><text class="energy-small-unit">千卡</text></view></view>
          <view class="energy-item"><text class="energy-label">日常消耗 TDEE</text><view class="energy-sub-row"><text class="energy-small num">{{ num(plan.tdee) }}</text><text class="energy-small-unit">千卡</text></view></view>
        </view>
      </template>
      <view class="energy-empty" v-else>
        <text>补全个人资料后，自动生成每日摄入建议</text>
        <button class="details-edit" hover-class="tap-hover" @click="goInfo">完善资料</button>
      </view>
    </view>

    <!-- ============ 体重与目标 ============ -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <view class="icon-badge weight"><AppIcon name="scale" size="32" color="#31A47C" /></view>
          <text class="card-title">体重与目标</text>
        </view>
        <text class="head-hint">最近记录</text>
      </view>

      <!-- 两列网格：拆成行渲染，不依赖 calc(50% - gap)，部分安卓 webview 会失效掉成单列 -->
      <view class="grid-row" v-for="(row, ri) in cardRows" :key="ri">
        <view
          class="cell"
          v-for="c in row"
          :key="c.key"
          :class="{ blank: !c.hasData }"
          hover-class="cell-hover"
          :hover-stay-time="80"
          @click="onCell(c)"
        >
          <view class="cell-hd">
            <text class="cell-l">{{ c.label }}</text>
            <text class="lvl" :class="c.tone" v-if="c.level">{{ c.level }}</text>
            <AppIcon v-else-if="c.key === 'goal'" name="chevron-right" size="24" color="#B0BAB6" />
          </view>
          <view class="cell-line">
            <text class="cell-num num" :class="{ unset: !c.hasData }">{{ c.value }}</text>
            <text class="cell-unit" v-if="c.unit && c.hasData">{{ c.unit }}</text>
          </view>
          <text class="cell-chg" :class="c.cls" v-if="c.change">{{ c.change }}</text>
          <text class="cell-foot">{{ c.foot }}</text>
        </view>
      </view>
    </view>

    <!-- 体重柱状 + BMI 折线，五条记录为一屏 -->
    <view class="card journey-card" v-if="!loading">
      <view class="card-head">
        <view class="head-l">
          <view class="icon-badge exercise"><AppIcon name="chart-line" size="32" color="#4A8CE8" /></view>
          <text class="card-title">体重与 BMI</text>
        </view>
        <view v-if="chartPoints.length" class="journey-change" :class="journeyChange.tone"><text>本段</text><text class="num">{{ journeyChange.text }}</text></view>
      </view>
      <template v-if="chartPoints.length">
        <view class="chart-legend"><view><text class="legend-bar" /><text>体重（{{ weightUnitLabel }}）</text></view><view><text class="legend-line" /><text>BMI</text></view></view>
        <canvas type="2d" id="healthWeightChart" class="journey-chart" :disable-scroll="chartDragActive" aria-label="体重柱状图与 BMI 折线图，左右滑动查看历史记录" @touchstart="onChartTouchStart" @touchmove="onChartTouchMove" @touchend="onChartTouchEnd" @touchcancel="onChartTouchEnd" />
        <view class="chart-history" v-if="chartPoints.length > CHART_PAGE_SIZE"><text>左右滑动查看历史</text><view v-if="chartStart < chartMaxStart" class="chart-latest-btn" @click="chartStart = chartMaxStart" role="button">回到最新</view></view>
        <text v-if="!hasVisibleBmi" class="chart-missing-bmi">补全身高后可查看 BMI 折线</text>
      </template>
      <view class="journey-empty" v-else>记录一次体重，就能从这里看到变化</view>
      <view class="journey-stats" v-if="overview">
        <view class="js-item"><text class="js-val num">{{ overview.recorded_days || 0 }}<text class="js-unit"> 天</text></text><text class="js-lab">累计记录</text></view>
        <view class="js-div" />
        <view class="js-item"><text class="js-val num">{{ overview.streak_days || 0 }}<text class="js-unit"> 天</text></text><text class="js-lab">连续打卡</text></view>
        <view class="js-div" />
        <view class="js-item"><text class="js-val num" :class="lostCls">{{ lostText }}<text class="js-unit"> {{ weightUnitLabel }}</text></text><text class="js-lab">累计变化</text></view>
      </view>
    </view>

    <!-- 档案解读 -->
    <view class="card" v-if="tips.length">
      <view class="card-head">
        <view class="head-l">
          <view class="icon-badge ai"><AppIcon name="bulb" size="32" color="#31A47C" /></view>
          <text class="card-title">档案解读</text>
        </view>
      </view>
      <view class="tip" v-for="(t, i) in tips" :key="i" :class="t.tone">
        <view class="tip-ico"><AppIcon :name="t.icon" size="28" :variant="t.iconVariant" /></view>
        <view class="tip-body">
          <text class="tip-t">{{ t.title }}</text>
          <text class="tip-d">{{ t.desc }}</text>
        </view>
        <text class="tip-act" v-if="t.act" @click.stop="open(t)">{{ t.act }}</text>
      </view>
      <text class="tip-foot">以上为通用参考区间，不构成医疗建议</text>
    </view>

    <view class="loading" v-if="loading">加载中…</view>
    <view class="safearea" />
  </view>
</template>

<script setup>
import T, { bmiColor } from "@/styles/tokens";
import { computed, getCurrentInstance, nextTick, ref, watch } from "vue";
import { onHide, onResize, onShow, onUnload } from "@dcloudio/uni-app";
import { authApi, statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { formatWeight, weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import { niceDate } from "@/utils/date";
import AppIcon from "@/components/AppIcon.vue";

// 拉取历史记录，图表每屏只显示五条。
const BODY_DAYS = 3650;
// BMI 刻度条取值范围：低于 15 / 高于 32 都贴边，避免指针跑出轨道
const SCALE_MIN = 15;
const SCALE_MAX = 32;

const user = useUserStore();
const loading = ref(true);
const profile = ref(null);
const goal = ref(null);
const plan = ref(null);
const overview = ref(null);
const metrics = ref([]);

/** 取体重与 BMI 指标 */
function metricOf(key) {
  return metrics.value.find((m) => m.key === key) || null;
}

const weightMetric = computed(() => metricOf("weight"));
const bmiMetric = computed(() => metricOf("bmi"));

function num(v) {
  return v == null ? "--" : Math.round(v);
}

/** 区间变化：体重类按展示单位换算，其余直接用原始单位 */
function changeText(metric, convert) {
  const raw = metric?.change;
  if (raw == null) return "";
  const v = convert ? weightFromKg(raw) : raw;
  if (v == null || Math.abs(v) < 0.05) return "持平";
  return `${v < 0 ? "↓" : "↑"} ${Math.abs(v).toFixed(1)}`;
}
// 减重场景：下降是好事（绿），上升需要注意（红）
function changeCls(raw) {
  if (raw == null || Math.abs(raw) < 0.05) return "";
  return raw < 0 ? "g" : "r";
}

const cards = computed(() => {
  const w = weightMetric.value;
  return [
    {
      key: "weight",
      label: "体重",
      hasData: !!(w && w.latest != null),
      value: w && w.latest != null ? formatWeight(w.latest) : "未记录",
      unit: weightUnitLabel.value,
      level: "",
      tone: "",
      change: changeText(w, true),
      cls: changeCls(w?.change),
      foot: w?.points?.length ? "最近一次称重" : "记一次就有",
    },
    {
      key: "goal",
      label: "目标体重",
      hasData: goal.value?.target_weight != null,
      value: goal.value?.target_weight != null ? formatWeight(goal.value.target_weight) : "未设置",
      unit: weightUnitLabel.value,
      level: "",
      tone: "",
      change: "",
      cls: "",
      foot: "点击调整减重目标",
    },
  ];
});

/** 体重与目标并排展示 */
const cardRows = computed(() => [cards.value]);

const CHART_PAGE_SIZE = 5;
const chartStart = ref(0);
const chartDragActive = ref(false);
const chartPoints = computed(() => {
  const bmiByDate = new Map((bmiMetric.value?.points || [])
    .filter((p) => p.value != null && Number.isFinite(Number(p.value)))
    .map((p) => [p.date, Number(p.value)]));
  return (weightMetric.value?.points || [])
    .filter((p) => p.value != null && Number.isFinite(Number(p.value)) && Number(p.value) > 0)
    .map((p) => ({ ...p, value: Number(p.value), bmi: bmiByDate.get(p.date) ?? null }))
    .sort((a, b) => String(a.date).localeCompare(String(b.date)));
});
const chartMaxStart = computed(() => Math.max(0, chartPoints.value.length - CHART_PAGE_SIZE));
const visibleChartPoints = computed(() => chartPoints.value.slice(chartStart.value, chartStart.value + CHART_PAGE_SIZE));
const hasVisibleBmi = computed(() => visibleChartPoints.value.some((p) => p.bmi != null));
watch(chartPoints, () => { chartStart.value = chartMaxStart.value; }, { flush: "sync" });
const journeyChange = computed(() => {
  const points = visibleChartPoints.value;
  if (points.length < 2) return { text: "待积累", tone: "" };
  const delta = weightFromKg(Number(points[points.length - 1].value) - Number(points[0].value));
  if (Math.abs(delta) < 0.05) return { text: "基本持平", tone: "" };
  return { text: (delta < 0 ? "↓ " : "↑ ") + Math.abs(delta).toFixed(1) + " " + weightUnitLabel.value, tone: delta < 0 ? "down" : "up" };
});

const bmi = computed(() => {
  if (plan.value?.bmi != null) return Number(plan.value.bmi).toFixed(1);
  const v = bmiMetric.value?.latest;
  return v == null ? null : Number(v).toFixed(1);
});
const bmiLevel = computed(() => plan.value?.bmi_level || bmiMetric.value?.level || "");
const bmiToneClass = computed(() => {
  const l = bmiLevel.value;
  if (l === "肥胖") return "bad";
  if (l === "超重" || l === "偏瘦") return "warn";
  if (l === "正常") return "good";
  return "";
});
const bmiNote = computed(() => {
  const p = profile.value;
  const parts = [];
  if (p?.height_cm) parts.push(`身高 ${p.height_cm}cm`);
  const w = weightMetric.value?.latest != null ? weightMetric.value.latest : plan.value?.current_weight;
  if (w != null) parts.push(`最近 ${formatWeight(w)} ${weightUnitLabel.value}`);
  return parts.join(" · ") || "补全身高与体重后计算";
});
const cursorLeft = computed(() => {
  const v = Number(bmi.value);
  if (!Number.isFinite(v)) return "0%";
  const ratio = (Math.min(Math.max(v, SCALE_MIN), SCALE_MAX) - SCALE_MIN) / (SCALE_MAX - SCALE_MIN);
  return `${(ratio * 100).toFixed(1)}%`;
});
const updatedText = computed(() => {
  const pts = weightMetric.value?.points || [];
  if (!pts.length) return "";
  return niceDate(pts[pts.length - 1].date);
});
const emptyReason = computed(() => {
  if (!profile.value?.height_cm) return "填了身高，BMI 就能算出来";
  return "记一次体重，档案立刻生成";
});

/** 状态仅根据已展示的 BMI 指标生成 */
const summaryTone = computed(() => bmi.value ? (bmiToneClass.value || "n") : "n");
const summaryText = computed(() => {
  if (!bmi.value) return "待完善";
  return { good: "状态良好", warn: "需要关注", bad: "建议改善", n: "待完善" }[summaryTone.value];
});

const lostText = computed(() => {
  const v = overview.value?.total_lost;
  if (v == null) return "--";
  const shown = weightFromKg(v);
  if (shown == null) return "--";
  return (shown > 0 ? "-" : shown < 0 ? "+" : "") + Math.abs(shown).toFixed(1);
});
const lostCls = computed(() => {
  const v = overview.value?.total_lost;
  if (v == null || Math.abs(v) < 0.05) return "";
  return v > 0 ? "hl" : "up";
});

const tips = computed(() => {
  const out = [];
  const p = profile.value || {};
  if (bmi.value) {
    const v = bmi.value;
    if (bmiLevel.value === "正常") {
      out.push({
        tone: "good",
        icon: "check",
        iconVariant: "brand",
        title: `BMI ${v} 在正常区间`,
        desc: "当前体重与身高匹配良好，按现有节奏维持即可。",
      });
    } else if (bmiLevel.value === "偏瘦") {
      out.push({
        tone: "warn",
        icon: "alert-triangle",
        iconVariant: "amber",
        title: `BMI ${v} 偏瘦`,
        desc: "不建议再扩大热量缺口，优先保证蛋白质和主食摄入。",
      });
    } else if (bmiLevel.value === "超重") {
      out.push({
        tone: "warn",
        icon: "alert-triangle",
        iconVariant: "amber",
        title: `BMI ${v} 超重`,
        desc: "每周减 0.5～1 公斤最稳，掉得太快容易反弹。",
      });
    } else if (bmiLevel.value === "肥胖") {
      out.push({
        tone: "bad",
        icon: "alert-circle",
        iconVariant: "amber",
        title: `BMI ${v} 属肥胖区间`,
        desc: "建议先从每天 300～500 千卡的热量缺口开始，配合规律运动。",
      });
    }
  }
  // 目标体重对应的 BMI：给一个可达性参考
  if (p.height_cm && goal.value?.target_weight) {
    const h = Number(p.height_cm) / 100;
    const tbmi = Number(goal.value.target_weight) / (h * h);
    if (Number.isFinite(tbmi)) {
      const lvl = tbmi < 18.5 ? "偏瘦" : tbmi < 24 ? "正常" : tbmi < 28 ? "超重" : "肥胖";
      out.push({
        tone: lvl === "正常" ? "good" : "warn",
        icon: "target",
        iconVariant: "brand",
        title: `目标达成后 BMI 约 ${tbmi.toFixed(1)}`,
        desc: lvl === "正常" ? "目标体重落在正常区间，方向合理。" : `目标体重落在「${lvl}」区间，可以考虑再调整一下目标。`,
      });
    }
  }
  if (!p.height_cm) {
    out.push({
      tone: "n",
      icon: "edit",
      iconVariant: "brand",
      title: "还缺身高信息",
      desc: "补全身高后自动计算 BMI。",
      act: "去填写",
      to: "/pages/profile/info",
    });
  }
  return out;
});

function onCell(c) {
  if (c.key === "goal") {
    uni.navigateTo({ url: "/pages/profile/goal" });
    return;
  }
  // 没数据的指标点一下直接去记录，比放个死数字有用
  if (!c.hasData) goRecord();
}
function open(t) {
  if (!t.to) return;
  if (t.to === "/pages/record/record") goRecord();
  else uni.navigateTo({ url: t.to });
}
function goRecord() {
  uni.switchTab({ url: "/pages/record/record" });
}
function goInfo() {
  uni.navigateTo({ url: "/pages/profile/info" });
}
function goPlan() {
  uni.navigateTo({ url: "/pages/profile/plan" });
}

const instance = getCurrentInstance();
let chartRenderToken = 0;

let chartSlotWidth = 48;
let chartTouch = null;
function onChartTouchStart(e) {
  const touch = e.touches?.[0];
  if (!touch) return;
  chartTouch = { x: touch.clientX, y: touch.clientY, start: chartStart.value, intent: "" };
  chartDragActive.value = false;
}
function onChartTouchMove(e) {
  const touch = e.touches?.[0];
  if (!chartTouch || !touch || !chartMaxStart.value) return;
  const dx = touch.clientX - chartTouch.x;
  const dy = touch.clientY - chartTouch.y;
  if (!chartTouch.intent) {
    if (Math.max(Math.abs(dx), Math.abs(dy)) < 12) return;
    chartTouch.intent = Math.abs(dx) > Math.abs(dy) ? "horizontal" : "vertical";
  }
  if (chartTouch.intent !== "horizontal") return;
  chartDragActive.value = true;
  const next = chartTouch.start - Math.round(dx / chartSlotWidth);
  chartStart.value = Math.max(0, Math.min(chartMaxStart.value, next));
}
function onChartTouchEnd() {
  chartTouch = null;
  chartDragActive.value = false;
}

function drawWeightChart() {
  const token = ++chartRenderToken;
  const points = visibleChartPoints.value;
  if (!points.length) return;
  uni.createSelectorQuery().in(instance.proxy)
    .select("#healthWeightChart").fields({ node: true, size: true })
    .exec((results) => {
      const info = results && results[0];
      if (token !== chartRenderToken || !info?.node || !info.width || !info.height) return;
      const canvas = info.node;
      const dpr = Math.min(uni.getSystemInfoSync().pixelRatio || 2, 3);
      const w = info.width;
      const h = info.height;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      const ctx = canvas.getContext("2d");
      ctx.scale(dpr, dpr);
      const weights = points.map((p) => weightFromKg(p.value));
      const bmiValues = points.filter((p) => p.bmi != null).map((p) => p.bmi);
      // 体重柱状以零为基线，BMI 使用独立且明确标注的右轴。
      const weightMax = Math.max(3, Math.ceil(Math.max(...weights) * 1.15 / 3) * 3);
      const bmiLow = bmiValues.length ? Math.max(0, Math.floor(Math.min(...bmiValues)) - 0.5) : 0;
      const bmiHigh = bmiValues.length ? Math.ceil(Math.max(...bmiValues)) + 0.5 : 1;
      const left = 30;
      const right = Math.max(left + 1, w - 30);
      const top = 20;
      const bottom = h - 24;
      const count = Math.max(CHART_PAGE_SIZE, points.length);
      const slot = (right - left) / count;
      chartSlotWidth = Math.max(1, slot);
      const xs = points.map((_, i) => left + slot * (i + 0.5));
      ctx.font = "10px sans-serif";
      ctx.textBaseline = "middle";
      for (let i = 0; i < 3; i++) {
        const ratio = i / 2;
        const y = top + (bottom - top) * ratio;
        ctx.beginPath();
        ctx.setLineDash(i < 2 ? [3, 3] : []);
        ctx.moveTo(left, y);
        ctx.lineTo(right, y);
        ctx.strokeStyle = i < 2 ? "#E9EFEC" : "#DDE6E2";
        ctx.lineWidth = 0.8;
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.textAlign = "right";
        ctx.fillStyle = T.ink3;
        ctx.fillText((weightMax * (1 - ratio)).toFixed(0), left - 6, y);
        if (bmiValues.length) {
          ctx.textAlign = "left";
          ctx.fillStyle = T.iconExercise;
          ctx.fillText((bmiHigh - (bmiHigh - bmiLow) * ratio).toFixed(1), right + 6, y);
        }
      }
      const barWidth = Math.min(26, slot * 0.46);
      weights.forEach((value, i) => {
        const y = bottom - value / weightMax * (bottom - top);
        const x = xs[i] - barWidth / 2;
        const bh = Math.max(4, bottom - y);
        const isLatest = chartStart.value + i === chartPoints.value.length - 1;
        const grad = ctx.createLinearGradient(0, y, 0, bottom);
        if (isLatest) {
          grad.addColorStop(0, "#35B488");
          grad.addColorStop(1, "#278E6B");
        } else {
          grad.addColorStop(0, "rgba(49, 164, 124, 0.36)");
          grad.addColorStop(1, "rgba(49, 164, 124, 0.14)");
        }
        const r = Math.min(6, barWidth / 2, bh);
        ctx.beginPath();
        ctx.moveTo(x, bottom);
        ctx.lineTo(x, y + r);
        ctx.quadraticCurveTo(x, y, x + r, y);
        ctx.lineTo(x + barWidth - r, y);
        ctx.quadraticCurveTo(x + barWidth, y, x + barWidth, y + r);
        ctx.lineTo(x + barWidth, bottom);
        ctx.closePath();
        ctx.fillStyle = grad;
        ctx.fill();

        ctx.fillStyle = isLatest ? T.brand600 : T.ink2;
        ctx.textAlign = "center";
        ctx.font = isLatest ? "600 11px sans-serif" : "11px sans-serif";
        ctx.fillText(value.toFixed(1), xs[i], y - 9);
        ctx.font = "10px sans-serif";
        ctx.fillStyle = isLatest ? T.ink : T.ink3;
        ctx.fillText(String(points[i].date).slice(5).replace("-", "/"), xs[i], bottom + 15);
      });
      ctx.beginPath();
      let connected = false;
      points.forEach((p, i) => {
        if (p.bmi == null) { connected = false; return; }
        const y = bottom - (p.bmi - bmiLow) / (bmiHigh - bmiLow) * (bottom - top);
        if (connected) ctx.lineTo(xs[i], y);
        else ctx.moveTo(xs[i], y);
        connected = true;
      });
      ctx.strokeStyle = T.iconExercise;
      ctx.lineWidth = 2.2;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.stroke();
      points.forEach((p, i) => {
        if (p.bmi == null) return;
        const y = bottom - (p.bmi - bmiLow) / (bmiHigh - bmiLow) * (bottom - top);
        ctx.beginPath();
        ctx.arc(xs[i], y, 3.5, 0, Math.PI * 2);
        ctx.fillStyle = T.surface;
        ctx.fill();
        ctx.strokeStyle = T.iconExercise;
        ctx.lineWidth = 2;
        ctx.stroke();
      });
    });
}

watch([visibleChartPoints, weightUnitLabel, loading], () => nextTick(drawWeightChart), { flush: "post" });
onResize(() => nextTick(drawWeightChart));
onHide(() => { chartRenderToken += 1; onChartTouchEnd(); });
onUnload(() => { chartRenderToken += 1; });

async function load() {
  loading.value = true;
  try {
    await user.ensureLogin();
    await user.loadProfile();
    profile.value = user.profile;
    const [body, pl, g, ov] = await Promise.all([
      statsApi.body(BODY_DAYS),
      statsApi.plan(),
      authApi.getGoal().catch(() => null),
      statsApi.overview().catch(() => null),
    ]);
    metrics.value = body?.metrics || [];
    plan.value = pl;
    goal.value = g;
    overview.value = ov;
  } catch (e) {
    console.error(e);
  } finally {
    loading.value = false;
  }
}

onShow(() => {
  load();
});
</script>

<style scoped lang="scss">
.page {
  min-height: 100vh;
  box-sizing: border-box;
  background: linear-gradient(180deg, #e8f6f0 0%, #f1f8f5 200rpx, #f5f7f6 420rpx);
  padding: 16rpx 0 calc(48rpx + env(safe-area-inset-bottom));
}
.num { font-variant-numeric: tabular-nums; }
.card {
  margin: 0 28rpx 24rpx;
  padding: 28rpx;
  background: #ffffff;
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  border-radius: 32rpx;
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);
}
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-bottom: 24rpx;
}
.head-l {
  display: flex;
  align-items: center;
  gap: 14rpx;
  min-width: 0;
}
.icon-badge {
  width: 52rpx;
  height: 52rpx;
  border-radius: 16rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: inset 0 2rpx 4rpx rgba(255, 255, 255, 0.85);
}
.icon-badge.rose {
  background: linear-gradient(145deg, #fff1f0 0%, #ffe0de 100%);
  border: 1rpx solid rgba(229, 106, 99, 0.16);
}
.icon-badge.food {
  background: linear-gradient(145deg, #fff5eb 0%, #ffe6ce 100%);
  border: 1rpx solid rgba(232, 139, 58, 0.16);
}
.icon-badge.weight,
.icon-badge.ai {
  background: linear-gradient(145deg, #e9f9f3 0%, #d2f2e6 100%);
  border: 1rpx solid rgba(49, 164, 124, 0.16);
}
.icon-badge.exercise {
  background: linear-gradient(145deg, #eef5ff 0%, #dceaff 100%);
  border: 1rpx solid rgba(74, 140, 232, 0.16);
}
.card-title { color: var(--ink); font-size: 30rpx; font-weight: 700; line-height: 1.3; }
.head-hint { flex-shrink: 0; font-size: 22rpx; color: var(--ink-3); font-weight: 500; }

.pill, .lvl { flex-shrink: 0; border-radius: 999rpx; padding: 8rpx 18rpx; font-size: 22rpx; font-weight: 600; line-height: 1.2; }
.pill.good, .lvl.good { color: #248866; background: #e8f7f1; }
.pill.warn, .lvl.warn { color: #d07b28; background: #fff3e4; }
.pill.bad, .lvl.bad { color: #d6554e; background: #ffeceb; }
.pill.n { color: var(--ink-3); background: #f2f5f4; }

.bmi-row { display: flex; align-items: center; justify-content: space-between; gap: 24rpx; }
.bmi-main { display: flex; flex-direction: column-reverse; gap: 8rpx; }
.bmi-tag { font-size: 24rpx; color: var(--ink-3); font-weight: 500; }
.bmi-num { font-size: 68rpx; font-weight: 800; line-height: 1.05; letter-spacing: -2rpx; }
.bmi-side { flex: 0 0 auto; }
.bmi-lvl {
  display: inline-block;
  padding: 10rpx 24rpx;
  border-radius: 999rpx;
  font-size: 26rpx;
  font-weight: 700;
  background: #f4f7f6;
}
.bmi-lvl.good { background: #e8f7f1; }
.bmi-lvl.warn { background: #fff3e4; }
.bmi-lvl.bad { background: #ffeceb; }
.bmi-note { display: block; margin-top: 16rpx; font-size: 24rpx; color: var(--ink-2); line-height: 1.5; }

.scale { margin-top: 28rpx; }
.scale-bar {
  position: relative;
  height: 14rpx;
  border-radius: 999rpx;
  background: linear-gradient(90deg, var(--color-bmi-low) 0 20.6%, var(--color-bmi-normal) 20.6% 52.9%, var(--color-bmi-high) 52.9% 76.5%, var(--color-bmi-obese) 76.5% 100%);
}
.scale-fill { height: 100%; }
.scale-cursor {
  position: absolute;
  top: -7rpx;
  width: 10rpx;
  height: 28rpx;
  margin-left: -5rpx;
  border-radius: 999rpx;
  box-shadow: 0 0 0 5rpx #ffffff, 0 4rpx 10rpx rgba(24, 33, 30, 0.16);
}
.scale-marks { display: flex; margin-top: 16rpx; color: var(--ink-2); font-size: 22rpx; font-weight: 500; }
.scale-marks text { flex: 1; text-align: center; }
.scale-hint { display: block; margin-top: 10rpx; font-size: 22rpx; color: var(--ink-3); text-align: center; }

.hero-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 24rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid #edf2f0;
  font-size: 22rpx;
  color: var(--ink-3);
}
.hf-v { color: var(--ink-2); font-weight: 500; }

.energy-card {
  background: linear-gradient(155deg, #f1faf6 0%, #ffffff 68%);
  border-color: rgba(49, 164, 124, 0.14);
}
.energy-value { display: flex; align-items: baseline; flex-wrap: wrap; gap: 10rpx; }
.energy-num { color: #248866; font-size: 60rpx; line-height: 1.05; font-weight: 800; letter-spacing: -1.5rpx; }
.energy-unit { font-size: 24rpx; font-weight: 600; color: var(--ink-2); }
.energy-note { display: block; margin-top: 12rpx; font-size: 23rpx; line-height: 1.5; color: var(--ink-3); }
.energy-breakdown { display: flex; gap: 16rpx; margin-top: 24rpx; }
.energy-item {
  flex: 1;
  min-width: 0;
  padding: 20rpx 22rpx;
  border-radius: 22rpx;
  background: rgba(255, 255, 255, 0.88);
  border: 1rpx solid rgba(49, 164, 124, 0.1);
}
.energy-label { display: block; margin-bottom: 10rpx; color: var(--ink-3); font-size: 22rpx; font-weight: 500; }
.energy-sub-row { display: flex; align-items: baseline; gap: 6rpx; }
.energy-small { font-size: 36rpx; color: var(--ink); font-weight: 700; line-height: 1.1; }
.energy-small-unit { font-size: 22rpx; color: var(--ink-3); }
.energy-empty { color: var(--ink-2); font-size: 25rpx; line-height: 1.6; }

.edit-entry {
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
  gap: 4rpx;
  padding: 8rpx 14rpx 8rpx 18rpx;
  border-radius: 999rpx;
  background: #e8f7f1;
}
.ee-t { font-size: 23rpx; font-weight: 600; color: #248866; }
.tap-hover { opacity: 0.72; }

.grid-row { display: flex; gap: 16rpx; }
.grid-row + .grid-row { margin-top: 16rpx; }
.cell {
  flex: 1;
  min-width: 0;
  min-height: 204rpx;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
  padding: 24rpx;
  border: 1rpx solid rgba(24, 33, 30, 0.03);
  border-radius: 24rpx;
  background: #f6f9f8;
}
.cell.blank { background: #ffffff; border: 1rpx dashed #ced8d4; }
.cell-hover { opacity: 0.76; }
.cell-hd { display: flex; align-items: center; justify-content: space-between; gap: 8rpx; min-height: 36rpx; }
.cell-l { color: var(--ink-2); font-size: 25rpx; font-weight: 600; }
.lvl { padding: 4rpx 12rpx; font-size: 22rpx; }
.cell-line { display: flex; align-items: baseline; flex-wrap: wrap; gap: 8rpx; margin-top: 16rpx; }
.cell-num { color: var(--ink); font-size: 44rpx; font-weight: 800; letter-spacing: -1rpx; line-height: 1.15; }
.cell-num.unset { color: var(--ink-3); font-size: 30rpx; letter-spacing: 0; font-weight: 600; }
.cell-unit { font-size: 23rpx; font-weight: 500; color: var(--ink-3); }
.cell-chg { display: block; margin-top: 10rpx; font-size: 23rpx; font-weight: 600; color: var(--ink-3); }
.cell-chg.g { color: #248866; }
.cell-chg.r { color: #d6554e; }
.cell-foot { display: block; margin-top: auto; padding-top: 14rpx; font-size: 22rpx; line-height: 1.4; color: var(--ink-3); }

.journey-card .card-head { margin-bottom: 22rpx; flex-wrap: wrap; }
.journey-change {
  display: inline-flex;
  align-items: center;
  gap: 8rpx;
  padding: 8rpx 16rpx;
  border-radius: 999rpx;
  background: #f2f6f4;
  font-size: 22rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.journey-change > text:first-child { color: var(--ink-3); font-weight: 500; }
.journey-change.down { color: #248866; background: #e8f7f1; }
.journey-change.up { color: #d6554e; background: #ffeceb; }
.journey-chart { display: block; width: 100%; height: 320rpx; }
.chart-legend { display: flex; align-items: center; gap: 28rpx; margin: 0 0 16rpx; color: var(--ink-2); font-size: 22rpx; }
.chart-legend view { display: flex; align-items: center; gap: 10rpx; }
.legend-bar { width: 14rpx; height: 20rpx; border-radius: 4rpx; background: linear-gradient(180deg, #35b488, #278e6b); }
.legend-line { width: 28rpx; height: 4rpx; border-radius: 999rpx; background: var(--color-exercise); }
.chart-history { display: flex; align-items: center; justify-content: center; gap: 20rpx; min-height: 56rpx; color: var(--ink-3); font-size: 22rpx; }
.chart-latest-btn { color: #248866; font-weight: 600; padding: 10rpx 16rpx; border-radius: 999rpx; background: #e8f7f1; }
.chart-missing-bmi { display: block; color: var(--ink-3); font-size: 22rpx; margin-bottom: 12rpx; }

.journey-stats {
  display: flex;
  align-items: center;
  margin-top: 20rpx;
  padding: 20rpx 12rpx;
  border-radius: 22rpx;
  background: #f6f9f8;
}
.js-item {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rpx;
}
.js-div { width: 1rpx; height: 40rpx; background: #e4ebe8; flex-shrink: 0; }
.js-val { font-size: 30rpx; font-weight: 700; color: var(--ink); line-height: 1.2; }
.js-val.hl { color: #248866; }
.js-val.up { color: #d6554e; }
.js-unit { font-size: 22rpx; font-weight: 500; color: var(--ink-3); }
.js-lab { font-size: 22rpx; color: var(--ink-3); }
.journey-empty { padding: 24rpx 0 28rpx; font-size: 24rpx; color: var(--ink-3); line-height: 1.6; text-align: center; }

.details-edit {
  margin: 22rpx 0 0;
  padding: 0 28rpx;
  height: 76rpx;
  line-height: 76rpx;
  border-radius: 999rpx;
  color: #248866;
  background: #e8f7f1;
  font-size: 26rpx;
  font-weight: 600;
}
.details-edit::after { border: 0; }

.tip {
  display: flex;
  align-items: flex-start;
  gap: 16rpx;
  padding: 22rpx;
  border-radius: 22rpx;
  background: #f6f9f8;
}
.tip + .tip { margin-top: 14rpx; }
.tip.good { background: #f1faf6; }
.tip.warn, .tip.bad { background: #fff9f2; }
.tip-ico {
  width: 48rpx;
  height: 48rpx;
  border-radius: 50%;
  background: #ffffff;
  box-shadow: 0 4rpx 12rpx rgba(24, 33, 30, 0.05);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 2rpx;
}
.tip-body { flex: 1; min-width: 0; }
.tip-t { display: block; color: var(--ink); font-size: 26rpx; font-weight: 700; line-height: 1.45; }
.tip-d { display: block; margin-top: 6rpx; color: var(--ink-2); font-size: 24rpx; line-height: 1.6; }
.tip-act {
  flex-shrink: 0;
  align-self: center;
  padding: 12rpx 20rpx;
  background: #ffffff;
  border-radius: 999rpx;
  color: #248866;
  font-size: 23rpx;
  font-weight: 600;
  box-shadow: 0 2rpx 8rpx rgba(24, 33, 30, 0.05);
}
.tip-foot { display: block; margin-top: 20rpx; color: var(--ink-3); font-size: 22rpx; line-height: 1.5; text-align: center; }

.empty { padding: 24rpx 0 12rpx; text-align: center; }
.empty-ico {
  width: 112rpx;
  height: 112rpx;
  border-radius: 50%;
  background: linear-gradient(145deg, #fff1f0 0%, #ffe0de 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 20rpx;
}
.empty-text { display: block; color: var(--ink); font-size: 30rpx; font-weight: 700; }
.empty-sub { display: block; color: var(--ink-3); font-size: 24rpx; line-height: 1.6; margin-top: 10rpx; }
.link-btn {
  margin: 28rpx 0 0;
  height: 88rpx;
  line-height: 88rpx;
  border-radius: 999rpx;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: #ffffff;
  font-size: 28rpx;
  font-weight: 700;
  box-shadow: 0 10rpx 24rpx rgba(49, 164, 124, 0.28);
}
.link-btn::after { border: 0; }
.btn-hover { opacity: 0.9; transform: scale(0.99); }
.loading { padding: 28rpx; text-align: center; font-size: 24rpx; color: var(--ink-3); }
.safearea { height: 16rpx; }
@media (max-width: 360px) {
  .card { padding: 24rpx; }
  .cell { padding: 20rpx; }
  .cell-num { font-size: 40rpx; }
  .energy-num { font-size: 54rpx; }
  .bmi-num { font-size: 60rpx; }
}
</style>
