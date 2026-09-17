<template>
<page-meta background-text-style="dark" background-color="#F4F7F5" background-color-top="#F4F7F5" background-color-bottom="#F4F7F5" page-style="background-color:#F4F7F5"><navigation-bar title="首页" front-color="#000000" background-color="#F4F7F5" /></page-meta>
  <view class="page">
    <!-- ============ 顶部问候（v20.2：问候左 · 日期右） ============ -->
    <view class="greeting">
      <text class="greet-small">{{ greetTitle }}</text>
      <text class="greet-date num">{{ dateText }}</text>
    </view>

    <!-- ============ Hero · 体重主卡（v20.5：去掉右侧状态/周变化，canvas 手绘趋势） ============ -->
    <view class="hero">
      <view class="hero-top">
        <view class="hero-title">
          <AppIcon name="scale" size="40" variant="green" />
          <text class="eyebrow">今日体重</text>
        </view>
        <text class="record-state" :class="{ none: !chartPoints.length }">{{ lastWeightText }}</text>
      </view>

      <view class="hero-main">
        <view class="weight-now">
          <text class="weight-num num">{{ currentWeight ?? "--" }}</text>
          <text class="weight-unit">{{ weightUnitLabel }}</text>
        </view>
      </view>

      <!-- 体重趋势：canvas 手绘（1 条=单点，2 条=连线，多条=平滑曲线） -->
      <view class="chart-box" v-if="chartPoints.length">
        <canvas id="heroChart" type="2d" class="hero-canvas" />
      </view>
      <view class="axis" v-if="chartPoints.length">
        <text>{{ chartStartLabel }}</text>
        <text>今天</text>
      </view>

      <!-- 目标进度条 -->
      <view class="goal-strip" v-if="targetWeight">
        <view class="goal-line">
          <text>目标 {{ targetWeight }} {{ weightUnitLabel }}</text>
          <text class="goal-pct num">完成 {{ goalPct }}%</text>
        </view>
        <view class="goal-track" role="img" :aria-label="'目标进度 ' + goalPct + '%'">
          <view class="goal-fill" :style="{ width: goalPct + '%' }" />
        </view>
        <view class="hero-strip">
          <view class="hs-item">
            <text class="hs-emoji">🎯</text>
            <text class="hs-label">距目标</text>
            <text class="hs-val num">{{ goalRemain.value }}</text>
            <text v-if="goalRemain.unit" class="hs-unit num" :class="goalRemain.cls">{{ goalRemain.unit }}</text>
          </view>
          <view class="hs-sep" />
          <view class="hs-item">
            <AppIcon :name="monthChange.icon" :variant="monthChange.iconVar" size="44" />
            <text class="hs-label">本月</text>
            <text class="hs-val num" :class="monthChange.cls">{{ monthChange.value }}</text>
            <text v-if="monthChange.unit" class="hs-unit num" :class="monthChange.cls">{{ monthChange.unit }}</text>
          </view>
        </view>
      </view>
      <navigator v-else url="/pages/profile/goal" class="no-goal hit">
        还没设目标 · 去设置
      </navigator>
    </view>

    <!-- ============ 今日能量卡（v11 版式：大数字 + 进度环 + 营养构成） ============ -->
    <view class="energy">
      <view class="energy-deco" aria-hidden="true" />
      <view class="energy-head">
        <view class="energy-label">
          <AppIcon name="flame" size="40" variant="green" />
          <text>今日能量</text>
        </view>
      </view>

      <view class="energy-main">
        <view class="energy-number">
          <text class="en-cap">今日剩余</text>
          <view class="en-num">
            <text class="en-val num">{{ remainingText }}</text>
            <text class="en-unit">kcal</text>
          </view>
        </view>
        <view
          class="ring"
          :style="ringStyle"
          role="img"
          :aria-label="'今日预算已使用 ' + usedPct + '%，还可摄入 ' + remainingText + ' 千卡'"
        >
          <view class="ring-core">
            <text class="ring-b num">{{ usedPct }}%</text>
            <text class="ring-s">已使用</text>
          </view>
        </view>
      </view>

      <!-- 摄入/消耗：整宽底栏，与 Hero 双格条同语言 -->
      <view class="energy-stats">
        <view class="es-item">
          <text class="es-s">已摄入</text>
          <text class="es-b num">{{ intake }}</text>
          <text class="es-unit">kcal</text>
        </view>
        <view class="es-sep" />
        <view class="es-item">
          <text class="es-s">已消耗</text>
          <text class="es-b num">{{ burn }}</text>
          <text class="es-unit">kcal</text>
        </view>
      </view>

      <!-- 营养构成：实际 vs 目标（目标按每日预算 × 标准减脂供能比现算） -->
      <view class="nutrient-panel" v-if="macroTargets" role="img" :aria-label="'蛋白质 ' + protein + ' 克、碳水 ' + carbs + ' 克、脂肪 ' + fat + ' 克，目标分别为 ' + macroTargets.p + '、' + macroTargets.c + '、' + macroTargets.f + ' 克'">
        <view class="nutrient-row">
          <view class="n-name"><AppIcon name="meat" size="32" variant="green" /><text>蛋白质</text></view>
          <view class="n-track"><view class="n-fill p" :style="{ width: macroProgress.p + '%' }" /></view>
          <view class="n-value"><text class="nv-b num">{{ protein }}g</text><text class="nv-s num">/ {{ macroTargets.p }}g</text></view>
        </view>
        <view class="nutrient-row">
          <view class="n-name"><AppIcon name="bread" size="32" variant="cyan" /><text>碳水</text></view>
          <view class="n-track"><view class="n-fill c" :style="{ width: macroProgress.c + '%' }" /></view>
          <view class="n-value"><text class="nv-b num">{{ carbs }}g</text><text class="nv-s num">/ {{ macroTargets.c }}g</text></view>
        </view>
        <view class="nutrient-row">
          <view class="n-name"><AppIcon name="cheese" size="32" variant="amber-deep" /><text>脂肪</text></view>
          <view class="n-track"><view class="n-fill f" :style="{ width: macroProgress.f + '%' }" /></view>
          <view class="n-value"><text class="nv-b num">{{ fat }}g</text><text class="nv-s num">/ {{ macroTargets.f }}g</text></view>
        </view>
      </view>
    </view>

    <!-- ============ 步数 + 饮水 并排双卡 ============ -->
    <view class="status-grid">
      <!-- 微信步数（白底） -->
      <view class="metric-card steps-card pair-tap" hover-class="mcard-hover" @click="onStepsTap">
        <view class="m-head">
          <view class="m-title">
            <AppIcon name="shoe" size="40" variant="cyan" />
            <text class="mt-b">微信步数</text>
          </view>
          <view class="sync-badge"><view class="sb-dot" /></view>
        </view>
        <view class="m-main">
          <text class="mm-num num">{{ steps !== null ? steps : "--" }}</text>
          <text class="mm-unit">步</text>
        </view>
        <view class="m-foot">
          <view class="mf-l"><view class="mf-dot" /><text>约 {{ stepsKm }} km</text></view>
          <text class="mf-r">{{ stepsFoot }}</text>
        </view>
      </view>

      <!-- 饮水（晴蓝，本地记录不上云） -->
      <view class="metric-card water-card">
        <view class="m-head">
          <view class="m-title">
            <AppIcon name="drop" size="40" variant="azure" />
            <text class="mt-b">饮水</text>
          </view>
          <view class="cfg-btn hit" hover-class="cfg-hover" @click="openWaterSheet">
            <AppIcon name="settings" size="38" variant="azure" />
          </view>
        </view>
        <view class="water-core">
          <view class="cup">
            <view class="cup-glass">
              <view
                class="cup-wave"
                :style="{ top: `calc(${100 - waterFillHeight}% - 15rpx)` }"
              />
              <view class="cup-fill" :style="{ height: waterFillHeight + '%' }">
                <text>{{ waterPct }}%</text>
              </view>
            </view>
          </view>
          <view class="water-hero">
            <text class="wh-cap">已喝</text>
            <view class="wh-cup-num">
              <text class="wh-cups-b num">{{ waterCups }}</text>
              <text class="wh-cups-s">杯</text>
            </view>
          </view>
        </view>
        <view class="water-bottom">
          <view class="wh-num">
            <text class="wh-val num">{{ waterLiters }}</text>
            <text class="wh-unit">/ {{ waterGoalLiters }}L</text>
          </view>
        </view>
        <view class="water-add hit" hover-class="wa-hover" @click="addWater">
          <text class="wa-plus">＋</text>
          <text>喝一杯</text>
        </view>
      </view>
    </view>

    <!-- ============ 今日记录（v14 版式：汇总 chips + 打卡行） ============ -->
    <view class="section-head record-head">
      <text class="sh-title">今日记录</text>
      <text class="sh-sub"><text class="done-strong num">{{ doneCount }}</text>/{{ totalCount }} 已完成 · <text class="pending-em num">{{ pendingCount }}</text> 项待补充</text>
    </view>

    <view class="today-check">
      <view class="check-summary">
        <view class="summary-chip pending-chip" v-if="pendingNames">
          <view class="sc-dot" />
          <text>待补充：{{ pendingNames }}</text>
        </view>
        <view class="summary-chip">
          <text>{{ doneCount >= totalCount ? "今日记录已全部完成" : "优先补全未记录项" }}</text>
        </view>
      </view>

      <view
        class="check-row"
        :class="{ pending: !r.done }"
        v-for="r in checkRows"
        :key="r.key"
        hover-class="row-hover"
        @click="r.tap"
      >
        <view class="check-icon" :class="r.tone">
          <AppIcon :name="r.icon" size="34" :variant="r.iconVar" />
        </view>
        <view class="check-copy">
          <text class="cc-b">{{ r.title }}</text>
          <text class="cc-s">{{ r.desc }}</text>
          <view class="mini-water-track" v-if="r.trackPct != null">
            <view class="mwt-fill" :style="{ width: r.trackPct + '%' }" />
          </view>
        </view>
        <view class="check-status" :class="r.statusCls">{{ r.statusText }}</view>
      </view>

      <!-- 本周打卡（原有功能保留，配色随 v20） -->
      <view class="week-block">
        <view class="week-grid">
          <view v-for="d in week" :key="d.date" class="week-day">
            <text class="wd-label" :class="{ on: d.active }">{{ d.label }}</text>
            <view class="wd-badge" :class="{ on: d.active }">
              <AppIcon v-if="d.active" name="check" size="30" variant="white" />
            </view>
          </view>
        </view>
        <view class="week-sum">
          本周 <text class="hl num">{{ weekCount }}</text> 天 · 体重
          <text class="delta num" :class="weekDeltaCls">{{ weekChangeText }}</text>
        </view>
      </view>
    </view>

    <!-- ============ 饮水设置弹层 ============ -->
    <view class="sheet-mask" v-if="waterSheet" @click="closeWaterSheet" />
    <view class="sheet" v-if="waterSheet" @click.stop>
      <view class="sheet-grab" />
      <view class="sheet-head">
        <text class="sheet-title">饮水设置</text>
        <view class="sheet-close hit" @click="closeWaterSheet"><text>✕</text></view>
      </view>
      <view class="cfg-block">
        <text class="cfg-label">每日目标</text>
        <view class="cfg-options">
          <text
            v-for="g in [1500, 2000, 2500]"
            :key="g"
            class="cfg-opt"
            :class="{ active: waterGoal === g }"
            @click="waterGoal = g"
          >{{ (g / 1000).toFixed(1) }}L</text>
        </view>
      </view>
      <view class="cfg-block">
        <text class="cfg-label">单次饮用</text>
        <view class="cfg-options">
          <text
            v-for="c in [200, 300, 500]"
            :key="c"
            class="cfg-opt"
            :class="{ active: waterCup === c }"
            @click="waterCup = c"
          >{{ c }}ml</text>
        </view>
      </view>
      <view class="sheet-save hit" hover-class="save-hover" @click="saveWaterSettings">保存设置</view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, getCurrentInstance, nextTick } from "vue";
import { onShow, onUnload } from "@dcloudio/uni-app";
import { recordApi, statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { today, addDays, weekdayCN } from "@/utils/date";
import { weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import {
  isWerunAutoSyncEnabled,
  resumeWerunAutoSync,
  syncWeRunSteps,
} from "@/utils/werun";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
const summary = ref(null);
const plan = ref(null);
const overview = ref(null);
const week = ref([]);
const weights = ref([]); // 近 30 天体重（升序），用于趋势图 / 徽章 / 本月累计

// 日期一行：「9月17日 周四」
const dateText = computed(() => {
  const d = today();
  return `${Number(d.slice(5, 7))}月${Number(d.slice(8, 10))}日 周${weekdayCN(d)}`;
});
const greetText = computed(() => {
  const h = new Date().getHours();
  if (h < 6) return "夜深了";
  if (h < 11) return "早上好";
  if (h < 14) return "中午好";
  if (h < 18) return "下午好";
  return "晚上好";
});
// 带昵称的问候,如"早上好,小明"
const greetTitle = computed(() => {
  const n = user.displayName;
  const isDefault = n === "微信用户" || n === "运动达人" || n === "测试用户";
  return isDefault ? greetText.value : `${greetText.value},${n}`;
});

// 优先显示今天称的体重；今天没称则回退到最近一次记录（overview.current_weight）
const currentWeight = computed(() => {
  if (summary.value?.weight_kg != null) return weightFromKg(summary.value.weight_kg);
  if (overview.value?.current_weight != null)
    return weightFromKg(overview.value.current_weight);
  return null;
});
const targetWeight = computed(() =>
  overview.value?.target_weight != null ? weightFromKg(overview.value.target_weight) : null
);
const progress = computed(() => plan.value?.progress ?? null);
const goalPct = computed(() =>
  progress.value == null ? 0 : Math.max(0, Math.min(100, Math.round(progress.value * 100)))
);
const goalRemain = computed(() => {
  if (currentWeight.value == null || targetWeight.value == null)
    return { value: "先完善资料", unit: "", cls: "" };
  const diff = currentWeight.value - targetWeight.value;
  if (diff <= 0.05) return { value: "已达成", unit: "", cls: "" };
  return { value: diff.toFixed(1), unit: weightUnitLabel.value, cls: "" };
});

// 本月累计变化（双格数据条右格）：数值带符号、方向着色、配趋势图标
const monthChange = computed(() => {
  const m = today().slice(0, 7);
  const list = weights.value.filter((w) => (w.record_date || "").slice(0, 7) === m);
  if (list.length < 2)
    return { value: "记录还少", unit: "", cls: "", icon: "minus", iconVar: "default" };
  const d = Number(list[list.length - 1].weight_kg) - Number(list[0].weight_kg);
  if (!Number.isFinite(d) || Math.abs(d) < 0.05)
    return { value: "持平", unit: "", cls: "", icon: "minus", iconVar: "default" };
  const shown = Math.abs(weightFromKg(d)).toFixed(1);
  return d < 0
    ? { value: `−${shown}`, unit: weightUnitLabel.value, cls: "down", icon: "trend-down", iconVar: "green" }
    : { value: `+${shown}`, unit: weightUnitLabel.value, cls: "up", icon: "trend-up", iconVar: "amber" };
});

// 最近一次体重记录状态：精确到时分（created_at 由后端带出），没有记录显示「未记录」
const lastWeightText = computed(() => {
  const last = weights.value[weights.value.length - 1];
  if (!last || !last.record_date) return "未记录";
  const hhmm = (last.created_at || "").slice(11, 16); // "2026-09-17T08:12:00" -> "08:12"
  const day = last.record_date.slice(5).replace("-", "/");
  if (last.record_date === today()) return hhmm ? `${hhmm} 已记录` : "今日已记录";
  return hhmm ? `${day} ${hhmm} 已记录` : `${day} 已记录`;
});

// 趋势数值（本周打卡汇总用）
const weekChangeNum = computed(() => {
  const r = overview.value?.weekly_rate;
  return r == null ? null : Number(r);
});

const weekChangeText = computed(() => {
  const v = weekChangeNum.value;
  if (v == null) return "数据不足";
  if (Math.abs(v) < 0.1) return "持平";
  const shown = weightFromKg(v);
  return (shown > 0 ? "+" : "") + shown.toFixed(2);
});
const weekDeltaCls = computed(() => {
  const v = weekChangeNum.value;
  if (v == null || Math.abs(v) < 0.1) return "flat";
  return v < 0 ? "down" : "up";
});

const intake = computed(() => Math.round(summary.value?.intake_kcal ?? 0));
const burn = computed(() => Math.round(summary.value?.burn_kcal ?? 0));
const protein = computed(() => Math.round(summary.value?.protein ?? 0));
const carbs = computed(() => Math.round(summary.value?.carbs ?? 0));
const fat = computed(() => Math.round(summary.value?.fat ?? 0));
const budget = computed(() =>
  summary.value?.budget_kcal != null ? Math.round(summary.value.budget_kcal) : null
);
const remainingText = computed(() => {
  if (!budget.value) return "--";
  const rest = budget.value - intake.value;
  return rest > 0 ? String(rest) : "超 " + Math.abs(rest);
});
const isOver = computed(() => !!budget.value && intake.value > budget.value);
const usedPct = computed(() => {
  if (!budget.value) return 0;
  return Math.round((intake.value / budget.value) * 100);
});

const ringStyle = computed(() => {
  const pct = budget.value
    ? (Math.min(intake.value / budget.value, 1.5) / 1.5) * 100
    : 0;
  const color = isOver.value ? "#CE7226" : "#1AA375"; // V20：brand-500 / amber-500
  return {
    background: `conic-gradient(${color} ${pct}%, var(--t-s3) ${pct}%)`,
  };
});

// 营养目标：后端暂无宏量目标，按每日预算 × 标准减脂供能比现算
// （蛋白 25% / 碳水 45% / 脂肪 30%，蛋白碳水 4 kcal/g、脂肪 9 kcal/g）
const macroTargets = computed(() => {
  if (!budget.value) return null;
  return {
    p: Math.round((budget.value * 0.25) / 4),
    c: Math.round((budget.value * 0.45) / 4),
    f: Math.round((budget.value * 0.3) / 9),
  };
});
const macroProgress = computed(() => {
  const t = macroTargets.value;
  if (!t) return null;
  const pct = (actual, target) =>
    target > 0 ? Math.min(100, Math.round((actual / target) * 100)) : 0;
  return {
    p: pct(protein.value, t.p),
    c: pct(carbs.value, t.c),
    f: pct(fat.value, t.f),
  };
});

function goRecord(tab) {
  uni.setStorageSync("record_tab", tab);
  uni.switchTab({ url: "/pages/record/record" });
}

async function load() {
  try {
    await user.ensureLogin();
    // 刷新用户资料，保证头像昵称修改后即时生效
    await user.loadProfile();
    const d = today();
    const [s, p, o, w] = await Promise.all([
      statsApi.summary(d),
      statsApi.plan(),
      statsApi.overview(),
      // 近 30 天体重：趋势图 / 徽章 / 本月累计共用（接口与记录页共用，不新增后端）
      recordApi.listWeight({ start: addDays(d, -30), end: d }).catch(() => []),
    ]);
    summary.value = s;
    plan.value = p;
    overview.value = o;
    weights.value = w || [];

    // 近 7 天打卡情况（月历接口返回 { year, month, summary, days }）
    const cal = await statsApi.calendar(Number(d.slice(0, 4)), Number(d.slice(5, 7)));
    const map = {};
    ((cal && cal.days) || []).forEach((i) => (map[i.date] = i));
    const list = [];
    for (let i = 6; i >= 0; i--) {
      const date = addDays(d, -i);
      const item = map[date];
      list.push({
        date,
        label: weekdayCN(date),
        active: !!(item && (item.has_meal || item.weight_recorded || item.exercise)),
      });
    }
    week.value = list;

    renderHeroChart();
  } catch (e) {
    console.error(e);
  }
}

onShow(() => {
  load();
  loadSteps();
  loadWater();
  // 已授权微信运动则静默同步；未授权不弹窗打扰，卡片上点击时再申请
  if (typeof wx !== "undefined" && wx.getSetting) {
    wx.getSetting({
      success: (s) => {
        if (s.authSetting && s.authSetting["scope.werun"]) {
          stepsDenied.value = false;
          if (isWerunAutoSyncEnabled()) syncSteps(true);
        } else {
          stepsDenied.value = true;
        }
      },
    });
  }
});

// ---------------- Hero 体重趋势（canvas 2d 手绘） ----------------
// 口径与趋势页一致：按「记录条数」取最近 7 条，不按自然日、不补空桶。
// 1 条记录只画一个点；2 条两点连线；≥3 条走设计稿的平滑曲线 + 渐变面积。
const chartPoints = computed(() => weights.value.slice(-7));
const chartStartLabel = computed(() => {
  const d = chartPoints.value[0]?.record_date || "";
  return d ? d.slice(5).replace("-", "/") : "";
});

const instance = getCurrentInstance();
const dpr = uni.getSystemInfoSync().pixelRatio || 2;
let chartToken = 0;

// 设计稿 V19/V20 趋势线配色：青绿描边 + 端点强调
const CHART_STROKE = "#0F8A60";
const CHART_END = "#0A5540";
const CHART_HALO = "rgba(26, 163, 117, 0.16)";
const CHART_FILL_TOP = "rgba(26, 163, 117, 0.16)";
const CHART_FILL_BOTTOM = "rgba(26, 163, 117, 0)";

function renderHeroChart() {
  chartToken += 1;
  if (!chartPoints.value.length) return;
  const expectedToken = chartToken;
  nextTick(() => {
    const q = uni.createSelectorQuery().in(instance.proxy);
    q.select("#heroChart").fields({ node: true, size: true });
    q.exec((res) => {
      const f = res && res[0];
      if (!f || !f.node || !f.width || expectedToken !== chartToken) return;
      if (!chartPoints.value.length) return;

      const w = f.width;
      const h = f.height || 80;
      const node = f.node;
      node.width = w * dpr;
      node.height = h * dpr;
      const ctx = node.getContext("2d");
      ctx.scale(dpr, dpr);

      const vals = chartPoints.value.map((p) => Number(weightFromKg(p.weight_kg)));
      const n = vals.length;
      const padX = 8;
      const padTop = 12;
      const padBottom = 10;
      const innerW = w - padX * 2;
      const innerH = h - padTop - padBottom;

      // 纵轴窗口：数据贴近时给对称窗口，避免曲线贴边
      let min = Math.min(...vals);
      let max = Math.max(...vals);
      if (max - min < 0.3) {
        const mid = (max + min) / 2;
        min = mid - 0.5;
        max = mid + 0.5;
      }
      const pad = (max - min) * 0.15;
      min -= pad;
      max += pad;

      const xs =
        n === 1
          ? [w / 2]
          : vals.map((_, i) => padX + (innerW * i) / (n - 1));
      const ys = vals.map((v) => padTop + ((max - v) / (max - min)) * innerH);

      // 平滑曲线：相邻两点中点作控制点的三次贝塞尔（设计稿同款手法）
      const tracePath = () => {
        ctx.beginPath();
        ctx.moveTo(xs[0], ys[0]);
        if (n > 1) {
          for (let i = 1; i < n; i++) {
            const mx = (xs[i - 1] + xs[i]) / 2;
            ctx.bezierCurveTo(mx, ys[i - 1], mx, ys[i], xs[i], ys[i]);
          }
        }
      };

      // 1. 渐变面积（≥2 点才有意义）
      if (n > 1) {
        tracePath();
        ctx.lineTo(xs[n - 1], h);
        ctx.lineTo(xs[0], h);
        ctx.closePath();
        const grad = ctx.createLinearGradient(0, padTop, 0, h);
        grad.addColorStop(0, CHART_FILL_TOP);
        grad.addColorStop(1, CHART_FILL_BOTTOM);
        ctx.fillStyle = grad;
        ctx.fill();
      }

      // 2. 描边曲线（1 点时跳过）
      if (n > 1) {
        tracePath();
        ctx.strokeStyle = CHART_STROKE;
        ctx.lineWidth = 2.5;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.stroke();
      }

      // 3. 数据点：中间点小圆，末点大圆 + 光晕强调
      for (let i = 0; i < n; i++) {
        const isLast = i === n - 1;
        if (isLast && n > 1) {
          ctx.beginPath();
          ctx.arc(xs[i], ys[i], 7, 0, Math.PI * 2);
          ctx.fillStyle = CHART_HALO;
          ctx.fill();
        }
        ctx.beginPath();
        ctx.arc(xs[i], ys[i], isLast ? 3.5 : 3, 0, Math.PI * 2);
        ctx.fillStyle = isLast ? CHART_END : CHART_STROKE;
        ctx.fill();
      }
    });
  });
}

onUnload(() => {
  chartToken += 1;
});

// ---------------- 今日饮水（v20.5：本地记录；v20.30 目标/杯量可设置） ----------------
const WATER_KEY = "home_water_log_v1";
const WATER_CFG_KEY = "home_water_cfg_v1";
const waterMl = ref(0);
const waterGoal = ref(2000);
const waterCup = ref(300);

function loadWater() {
  try {
    const log = uni.getStorageSync(WATER_KEY) || {};
    waterMl.value = Number(log[today()]) || 0;
    const cfg = uni.getStorageSync(WATER_CFG_KEY) || {};
    if ([1500, 2000, 2500].includes(Number(cfg.goal))) waterGoal.value = Number(cfg.goal);
    if ([200, 300, 500].includes(Number(cfg.cup))) waterCup.value = Number(cfg.cup);
  } catch (e) {
    waterMl.value = 0;
  }
}

function saveWater() {
  try {
    const log = uni.getStorageSync(WATER_KEY) || {};
    log[today()] = waterMl.value;
    uni.setStorageSync(WATER_KEY, log);
  } catch (e) {
    /* 存储失败静默：下次进入页面重读 */
  }
}

function addWater() {
  // 不封顶：可以一直累加；杯子与百分比显示封顶 100%
  waterMl.value += waterCup.value;
  saveWater();
  uni.showToast({ title: `已记录 ${waterCup.value}ml`, icon: "none" });
}

const waterSheet = ref(false);
function openWaterSheet() {
  waterSheet.value = true;
}
function closeWaterSheet() {
  waterSheet.value = false;
}
function saveWaterSettings() {
  if (waterMl.value > waterGoal.value) waterMl.value = waterGoal.value;
  try {
    uni.setStorageSync(WATER_CFG_KEY, { goal: waterGoal.value, cup: waterCup.value });
  } catch (e) {
    /* 忽略 */
  }
  saveWater();
  closeWaterSheet();
  uni.showToast({ title: "饮水设置已保存", icon: "none" });
}

const waterPct = computed(() =>
  Math.min(100, Math.round((waterMl.value / waterGoal.value) * 100))
);
// 水位封顶 88%：满杯也给波峰留出起伏空间（百分比数字仍显示 100%）
const waterFillHeight = computed(() => Math.min(waterPct.value, 88));
const waterDone = computed(() => waterMl.value >= waterGoal.value);
const waterLiters = computed(() => (waterMl.value / 1000).toFixed(1));
const waterGoalLiters = computed(() => (waterGoal.value / 1000).toFixed(1));
const waterCups = computed(() => Math.floor(waterMl.value / waterCup.value));

// ---------------- 今日步数（微信运动） ----------------
const steps = ref(null); // 今日步数，null = 还没有数据
const stepsAvg7 = ref(null);
const stepsSyncing = ref(false);
const stepsDenied = ref(false);

const stepsKm = computed(() => {
  if (steps.value == null) return "--";
  return ((steps.value * 0.7) / 1000).toFixed(1);
});
// 底部提示三态：同步中 → 引导同步 → 已同步
const stepsFoot = computed(() => {
  if (stepsSyncing.value) return "同步中…";
  if (steps.value === null)
    return stepsDenied.value ? "点击授权同步" : "点击同步";
  return "今日已同步";
});

async function loadSteps() {
  try {
    const list = await recordApi.listSteps(7);
    const d = today();
    const cur = (list || []).find((x) => x.record_date === d);
    steps.value = cur ? cur.steps : null;
    stepsAvg7.value =
      list && list.length
        ? Math.round(list.reduce((a, b) => a + Number(b.steps), 0) / list.length)
        : null;
  } catch (e) {
    /* 静默，卡片显示 -- */
  }
}

/** silent=true：仅已授权时静默同步，不打扰用户 */
async function syncSteps(silent) {
  if (stepsSyncing.value) return;
  stepsSyncing.value = true;
  try {
    await syncWeRunSteps(!silent);
    if (!silent) resumeWerunAutoSync();
    stepsDenied.value = false;
    await loadSteps();
    if (!silent) uni.showToast({ title: "已同步", icon: "success" });
  } catch (e) {
    if (/未授权/.test(e.message || "")) {
      stepsDenied.value = true;
      if (!silent) uni.showToast({ title: "需要微信运动授权", icon: "none" });
    } else if (!silent) {
      uni.showToast({ title: e.message || "同步失败", icon: "none" });
    }
  } finally {
    stepsSyncing.value = false;
  }
}

function onStepsTap() {
  syncSteps(false);
}

// ---------------- 今日记录打卡行（v14 版式：三餐 / 饮水 / 体重 / 运动） ----------------
const checkRows = computed(() => {
  const s = summary.value;
  const rows = [
    {
      key: "meal",
      tone: "food",
      icon: "tools-kitchen-2",
      iconVar: "amber-deep",
      title: "三餐饮食",
      desc:
        s && s.meal_count > 0
          ? `已记录 ${s.meal_count} 餐`
          : "还没有饮食记录 · 点按补充",
      done: !!(s && s.meal_count > 0),
      pendingLabel: "待记录",
      tap: () => goRecord(1),
    },
    {
      key: "water",
      tone: "water",
      icon: "drop",
      iconVar: "azure",
      title: "饮水",
      desc: `已喝 ${waterMl.value} / ${waterGoal.value} ml`,
      done: waterDone.value,
      pendingLabel: `${waterPct.value}%`,
      trackPct: waterPct.value,
      tap: addWater,
    },
    {
      key: "weight",
      tone: "",
      icon: "scale",
      iconVar: "green",
      title: "体重",
      desc:
        s && s.weight_kg != null
          ? `${currentWeight.value} ${weightUnitLabel.value} · 今日已记录`
          : "今日还没有称重",
      done: !!(s && s.weight_kg != null),
      pendingLabel: "去记录",
      tap: () => goRecord(0),
    },
    {
      key: "exercise",
      tone: "sport",
      icon: "run",
      iconVar: "cyan",
      title: "运动",
      desc:
        s && s.exercise_count > 0
          ? `已消耗 ${burn.value} kcal`
          : "还没有运动记录",
      done: !!(s && s.exercise_count > 0),
      pendingLabel: "去记录",
      tap: () => goRecord(2),
    },
  ];
  return rows.map((r) => ({
    ...r,
    statusCls: r.done ? "done-status" : r.key === "water" ? "water-status" : "pending-status",
    statusText: r.done ? "已记录" : r.pendingLabel,
  }));
});
const totalCount = computed(() => checkRows.value.length);
const doneCount = computed(() => checkRows.value.filter((r) => r.done).length);
const pendingCount = computed(() => totalCount.value - doneCount.value);
const pendingNames = computed(() =>
  checkRows.value.filter((r) => !r.done).map((r) => r.title).join("、")
);

const weekCount = computed(() => week.value.filter((d) => d.active).length);
</script>

<style scoped lang="scss">
/* ============================================================
   V20 色彩令牌（仅首页作用域，docs/ui-design-v20.html）
   主族: 青绿 brand  辅族: 湖青 cyan(运动) 晴蓝 azure(饮水)
        琥珀 amber(饮食)  中性: cool
   ============================================================ */
.page {
  /* ---- 中性 ---- */
  --t-bg: #f4f7f5;
  --t-surface: #ffffff;
  --t-s3: #eff3f1;
  --t-ink: #0d1815;
  --t-ink-2: #4a5a54;
  --t-ink-3: #64726c;
  --t-line: rgba(13, 24, 21, 0.08);

  /* ---- 主色 · 青绿 ---- */
  --t-g50: #f0f8f4;
  --t-g100: #dcefe5;
  --t-g200: #b4e2ce;
  --t-g300: #83cbae;
  --t-g400: #4bb68f;
  --t-g500: #1aa375;
  --t-g600: #0f8a60;
  --t-g700: #0c6e4d;
  --t-g800: #0a5540;
  --t-g900: #073b2c;

  /* ---- 运动 · 湖青 / 饮水 · 晴蓝 / 饮食 · 琥珀 ---- */
  --t-cy50: #eff9fa;
  --t-cy100: #d6eff3;
  --t-cy300: #6ec8d6;
  --t-cy400: #2faac0;
  --t-cy500: #0f8fa6;
  --t-cy600: #0b7387;
  --t-az50: #f1f6fe;
  --t-az100: #dce9fd;
  --t-az200: #b7d3fa;
  --t-az300: #8bb7f5;
  --t-az400: #5795ee;
  --t-az600: #2360c4;
  --t-az700: #1c4c9c;
  --t-am50: #fef6ec;
  --t-am100: #fce8d0;
  --t-am400: #e49044;
  --t-am500: #ce7226;
  --t-am700: #87471c;
  --t-danger: #c0482b;

  /* 全局公共类（.delta .up/.down）在本页的语义色重定向 */
  --down: #0c6e4d;
  --down-tint: #dcefe5;
  --red: #c0482b;
  --red-tint: #fce8d0;

  background: var(--t-bg);
  padding: 4rpx var(--pad-x) 96rpx;
  min-height: 100vh;
}
.num {
  font-variant-numeric: tabular-nums;
}

/* ============ 顶部问候 ============ */
.greeting {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 24rpx;
  padding: 36rpx 4rpx 36rpx;
}
.greet-small {
  font-size: 36rpx;
  font-weight: 700;
  letter-spacing: -0.5rpx;
  color: var(--t-ink);
  line-height: 1.4;
  min-width: 0;
}
.greet-date {
  flex-shrink: 0;
  font-size: 25rpx;
  font-weight: 700;
  color: var(--t-ink-3);
}

/* ============ Hero · 体重主卡 ============ */
.hero {
  position: relative;
  overflow: hidden;
  border-radius: 68rpx;
  background: var(--t-surface);
  border: 2rpx solid rgba(13, 24, 21, 0.06);
  box-shadow: 0 24rpx 68rpx rgba(22, 33, 29, 0.05);
  padding: 38rpx 36rpx 36rpx;
}
.hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  position: relative;
  z-index: 2;
}
.hero-title {
  display: flex;
  align-items: center;
  gap: 10rpx;
  min-width: 0;
}
.eyebrow {
  font-size: 30rpx;
  font-weight: 700;
  letter-spacing: -0.3rpx;
  color: var(--t-ink);
}
.record-state {
  font-size: 22rpx;
  color: var(--t-g700);
  font-weight: 700;
  &.none {
    color: var(--t-ink-3);
  }
}
.hero-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24rpx;
  margin-top: 24rpx;
  position: relative;
  z-index: 2;
}
.weight-now {
  display: flex;
  align-items: flex-end;
  gap: 24rpx;
}
.weight-num {
  font-size: 108rpx;
  line-height: 0.9;
  letter-spacing: -6rpx;
  font-weight: 800;
  color: var(--t-ink);
}
.weight-unit {
  font-size: 34rpx;
  font-weight: 800;
  color: var(--t-g700);
  padding-bottom: 0;
}
.chart-box {
  height: 160rpx;
  margin: 28rpx -2rpx 0;
  position: relative;
  z-index: 2;
}
.hero-canvas {
  width: 100%;
  height: 100%;
}
.axis {
  display: flex;
  justify-content: space-between;
  font-size: 20rpx;
  color: var(--t-ink-3);
  font-weight: 700;
  margin-top: 4rpx;
  position: relative;
  z-index: 2;
}
.goal-strip {
  margin-top: 26rpx;
  padding-top: 26rpx;
  border-top: 2rpx solid var(--t-line);
  position: relative;
  z-index: 2;
}
.goal-line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  font-size: 25rpx;
  font-weight: 750;
  color: var(--t-g700);
}
.goal-pct {
  color: var(--t-g800);
  font-weight: 800;
}
.goal-track {
  height: 12rpx;
  border-radius: var(--r-pill);
  background: var(--t-s3);
  overflow: hidden;
  margin-top: 16rpx;
}
.goal-fill {
  height: 100%;
  border-radius: var(--r-pill);
  background: linear-gradient(90deg, var(--t-g300), var(--t-g700));
  transition: width var(--d-base) var(--e-out);
}
/* 双格数据条：距目标 | 本月 */
.hero-strip {
  display: flex;
  align-items: center;
  margin-top: 24rpx;
  padding: 20rpx 24rpx;
  border-radius: 28rpx;
  background: var(--t-bg);
  position: relative;
  z-index: 2;
}
.hs-item {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 8rpx;
}
.hs-label {
  font-size: 26rpx;
  color: var(--t-ink-3);
  font-weight: 700;
  flex-shrink: 0;
}
.hs-val {
  font-size: 30rpx;
  font-weight: 800;
  color: var(--t-g800);
  white-space: nowrap;
  &.down {
    color: var(--t-g700);
  }
  &.up {
    color: var(--t-am700);
  }
}
/* 单位：与前面标签同档小字 */
.hs-unit {
  font-size: 26rpx;
  font-weight: 700;
  color: var(--t-g800);
  white-space: nowrap;
  &.down {
    color: var(--t-g700);
  }
  &.up {
    color: var(--t-am700);
  }
}
/* 靶心：直接用 🎯 emoji */
.hs-emoji {
  font-size: 34rpx;
  line-height: 1;
  flex-shrink: 0;
}
.hs-sep {
  width: 2rpx;
  height: 32rpx;
  background: var(--t-line);
  margin: 0 16rpx;
  flex-shrink: 0;
}
.no-goal {
  align-self: flex-start;
  display: inline-flex;
  align-items: center;
  margin-top: 24rpx;
  height: 64rpx;
  padding: 0 24rpx;
  border-radius: var(--r-pill);
  background: var(--t-bg);
  border: 2rpx solid var(--t-line);
  font-size: 21rpx;
  font-weight: 800;
  color: var(--t-g800);
  position: relative;
}

/* ============ 分区标题 ============ */
.section-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin: 48rpx 6rpx 24rpx;
}
.sh-title {
  font-size: 34rpx;
  font-weight: 700;
  letter-spacing: -0.5rpx;
  color: var(--t-ink);
}
.sh-sub {
  font-size: 21rpx;
  color: var(--t-ink-3);
  font-weight: 700;
}
.done-strong {
  font-size: 24rpx;
  color: var(--t-g900);
  font-weight: 800;
}
.pending-em {
  color: var(--t-am700);
  font-weight: 800;
}

/* ============ 今日能量卡（v11 版式） ============ */
.energy {
  position: relative;
  overflow: hidden;
  margin-top: 32rpx;
  padding: 34rpx 32rpx 30rpx;
  border-radius: 56rpx;
  background: linear-gradient(180deg, #ffffff 0%, var(--t-bg) 100%);
  border: 2rpx solid rgba(13, 24, 21, 0.06);
  box-shadow: 0 24rpx 68rpx rgba(22, 33, 29, 0.05);
}
.energy-deco {
  position: absolute;
  width: 320rpx;
  height: 320rpx;
  border-radius: 50%;
  right: -170rpx;
  top: -176rpx;
  background: radial-gradient(circle, rgba(215, 224, 219, 0.55), rgba(215, 224, 219, 0) 70%);
  pointer-events: none;
}
.energy-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24rpx;
  position: relative;
  z-index: 2;
}
.energy-label {
  display: flex;
  align-items: center;
  gap: 10rpx;
  font-size: 30rpx;
  font-weight: 700;
  letter-spacing: -0.3rpx;
  color: var(--t-ink);
}
.energy-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 28rpx;
  margin-top: 28rpx;
  position: relative;
  z-index: 2;
}
.energy-number {
  flex: 1;
  min-width: 0;
}
.en-cap {
  display: block;
  font-size: 26rpx;
  color: var(--t-ink-3);
  font-weight: 700;
}
.en-num {
  display: flex;
  align-items: baseline;
  gap: 10rpx;
  margin-top: 8rpx;
}
.en-val {
  font-size: 66rpx;
  line-height: 1;
  letter-spacing: -3rpx;
  font-weight: 800;
  color: var(--t-ink);
}
.en-unit {
  font-size: 24rpx;
  color: var(--t-ink-2);
  font-weight: 750;
}
.energy-stats {
  display: flex;
  align-items: center;
  margin-top: 28rpx;
  padding-top: 24rpx;
  border-top: 2rpx solid var(--t-line);
  position: relative;
  z-index: 2;
}
.es-item {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: baseline;
  gap: 12rpx;
}
.es-s {
  font-size: 24rpx;
  color: var(--t-ink-3);
  font-weight: 700;
  flex-shrink: 0;
}
.es-b {
  font-size: 32rpx;
  font-weight: 800;
  color: var(--t-ink);
  white-space: nowrap;
}
.es-unit {
  font-size: 22rpx;
  color: var(--t-ink-3);
  font-weight: 700;
  white-space: nowrap;
}
.es-sep {
  width: 2rpx;
  height: 36rpx;
  background: var(--t-line);
  margin: 0 24rpx;
  flex-shrink: 0;
}
.ring {
  width: 168rpx;
  height: 168rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  position: relative;
  &::before {
    content: "";
    position: absolute;
    inset: 18rpx;
    border-radius: 50%;
    background: #ffffff;
  }
}
.ring-core {
  position: relative;
  z-index: 2;
  text-align: center;
}
.ring-b {
  display: block;
  font-size: 32rpx;
  letter-spacing: -0.8rpx;
  font-weight: 700;
  color: var(--t-ink);
}
.ring-s {
  display: block;
  font-size: 18rpx;
  color: var(--t-ink-3);
  font-weight: 700;
  margin-top: 4rpx;
}

/* 营养构成面板 */
.nutrient-panel {
  margin-top: 32rpx;
  padding: 8rpx 26rpx;
  border-radius: 36rpx;
  background: var(--t-surface);
  border: 2rpx solid var(--t-line);
  position: relative;
  z-index: 2;
}
.nutrient-row {
  display: grid;
  grid-template-columns: 124rpx minmax(0, 1fr) auto;
  align-items: center;
  gap: 20rpx;
  min-height: 84rpx;
  border-top: 2rpx solid rgba(13, 24, 21, 0.055);
  &:first-of-type {
    border-top: 0;
  }
}
.n-name {
  display: flex;
  align-items: center;
  gap: 12rpx;
  font-size: 26rpx;
  font-weight: 800;
  color: var(--t-ink-2);
}
.n-track {
  height: 12rpx;
  border-radius: var(--r-pill);
  background: rgba(13, 24, 21, 0.07);
  overflow: hidden;
}
.n-fill {
  display: block;
  height: 100%;
  border-radius: var(--r-pill);
  &.p {
    background: var(--t-g600);
  }
  &.c {
    background: var(--t-cy600);
  }
  &.f {
    background: var(--t-am500);
  }
}
.n-value {
  display: flex;
  align-items: baseline;
  justify-content: flex-end;
  gap: 6rpx;
  white-space: nowrap;
}
.nv-b {
  font-size: 29rpx;
  letter-spacing: -0.7rpx;
  font-weight: 700;
  color: var(--t-ink);
}
.nv-s {
  font-size: 20rpx;
  color: var(--t-ink-3);
  font-weight: 700;
}

/* ============ 步数 + 饮水 双卡 ============ */
.status-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20rpx;
  margin-top: 20rpx;
}
.metric-card {
  min-width: 0;
  min-height: 408rpx;
  padding: 28rpx 26rpx 26rpx;
  border-radius: 52rpx;
  border: 2rpx solid rgba(13, 24, 21, 0.055);
  box-shadow: 0 24rpx 68rpx rgba(22, 33, 29, 0.05);
  background: var(--t-surface);
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.mcard-hover {
  opacity: 0.94;
  transform: scale(0.99);
}
.steps-card {
  background: var(--t-surface);
  border-color: var(--t-line);
}
.water-card {
  background: var(--t-surface);
  border-color: var(--t-line);
}
.m-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  position: relative;
  z-index: 2;
}
.m-title {
  display: flex;
  align-items: center;
  gap: 12rpx;
  min-width: 0;
}
.mt-b {
  font-size: 30rpx;
  letter-spacing: -0.3rpx;
  color: var(--t-ink);
  font-weight: 700;
  white-space: nowrap;
}
.sync-badge {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.68);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.sb-dot {
  width: 14rpx;
  height: 14rpx;
  border-radius: 50%;
  background: var(--t-cy500);
  box-shadow: 0 0 0 8rpx rgba(15, 143, 166, 0.14);
}
.m-main {
  display: flex;
  align-items: flex-end;
  gap: 10rpx;
  margin-top: 26rpx;
  position: relative;
  z-index: 2;
}
.mm-num {
  font-size: 76rpx;
  line-height: 0.95;
  letter-spacing: -3.8rpx;
  font-weight: 800;
  color: var(--t-ink);
}
.mm-unit {
  font-size: 26rpx;
  color: var(--t-cy600);
  font-weight: 780;
  padding-bottom: 8rpx;
}
.m-foot {
  margin-top: auto;
  padding-top: 20rpx;
  border-top: 2rpx solid var(--t-line);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16rpx;
  position: relative;
  z-index: 2;
}
.mf-l {
  display: flex;
  align-items: center;
  gap: 12rpx;
  font-size: 22rpx;
  color: var(--t-cy600);
  font-weight: 800;
  white-space: nowrap;
}
.mf-dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  background: var(--t-cy400);
}
.mf-r {
  font-size: 22rpx;
  color: var(--t-cy600);
  font-weight: 750;
  white-space: nowrap;
}

/* 饮水卡内容 */
.water-core {
  display: grid;
  grid-template-columns: 108rpx 1fr;
  gap: 22rpx;
  align-items: center;
  margin-top: 24rpx;
  position: relative;
  z-index: 2;
}
.cup {
  width: 108rpx;
  display: flex;
  justify-content: center;
}
.cup-glass {
  width: 100rpx;
  height: 152rpx;
  border: 6rpx solid var(--t-az400);
  border-top-width: 4rpx;
  border-radius: 18rpx 18rpx 34rpx 34rpx;
  overflow: hidden;
  position: relative;
  background: rgba(255, 255, 255, 0.4);
  box-shadow: inset 0 2rpx 0 rgba(255, 255, 255, 0.65);
}
.cup-fill {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--t-az400);
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: height var(--d-slow) var(--e-out);
  text {
    position: relative;
    z-index: 2;
    font-size: 20rpx;
    font-weight: 850;
    color: #ffffff;
  }
}
/* 旋转液体：大圆角方块（同水体色）在杯内旋转，顶边即起伏的水面线；
   顶部高出水面线 15~40rpx 形成波峰，底部深入杯底无缝衔接 */
.cup-wave {
  position: absolute;
  left: -70rpx;
  width: 240rpx;
  height: 240rpx;
  border-radius: 42%;
  background: var(--t-az400);
  animation: wave-rotate 6s linear infinite;
}
@keyframes wave-rotate {
  to {
    transform: rotate(360deg);
  }
}
.water-hero {
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
}
.wh-cap {
  font-size: 24rpx;
  color: var(--t-ink-3);
  font-weight: 700;
}
.wh-cup-num {
  display: flex;
  align-items: baseline;
  gap: 8rpx;
}
.wh-cups-b {
  font-size: 64rpx;
  line-height: 1;
  font-weight: 800;
  color: var(--t-az700);
}
.wh-cups-s {
  font-size: 24rpx;
  color: var(--t-az600);
  font-weight: 750;
}
/* 底部一行：饮水量 + 目标提示 */
.water-bottom {
  margin-top: auto;
  padding-top: 20rpx;
  border-top: 2rpx solid var(--t-line);
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12rpx;
  position: relative;
  z-index: 2;
}
.wh-num {
  display: flex;
  align-items: baseline;
  gap: 8rpx;
}
.wh-val {
  font-size: 44rpx;
  line-height: 1;
  letter-spacing: -1.6rpx;
  font-weight: 800;
  color: var(--t-ink);
}
.wh-unit {
  font-size: 22rpx;
  color: var(--t-az600);
  font-weight: 760;
}
.water-add {
  margin-top: 16rpx;
  width: 100%;
  height: 80rpx;
  border-radius: 28rpx;
  background: var(--t-az600);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12rpx;
  font-size: 24rpx;
  font-weight: 850;
  box-shadow: 0 16rpx 36rpx rgba(35, 96, 196, 0.2);
  position: relative;
  z-index: 2;
}
.wa-hover {
  background: var(--t-az700);
  transform: scale(0.985);
}
.wa-plus {
  font-size: 36rpx;
  line-height: 1;
}
/* 设置入口 */
.cfg-btn {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  position: relative;
}
.cfg-hover {
  opacity: 0.7;
}

/* ============ 饮水设置弹层 ============ */
.sheet-mask {
  position: fixed;
  inset: 0;
  background: rgba(13, 24, 21, 0.4);
  z-index: 98;
  animation: mask-fade 0.2s ease both;
}
.sheet {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 99;
  background: var(--t-surface);
  border-radius: 40rpx 40rpx 0 0;
  padding: 16rpx 32rpx calc(40rpx + env(safe-area-inset-bottom));
  box-shadow: 0 -18rpx 55rpx rgba(22, 33, 29, 0.17);
  animation: sheet-up 0.28s var(--e-out) both;
}
@keyframes mask-fade {
  from {
    opacity: 0;
  }
}
@keyframes sheet-up {
  from {
    transform: translateY(100%);
  }
}
.sheet-grab {
  width: 76rpx;
  height: 8rpx;
  border-radius: var(--r-pill);
  background: #bcc9c3;
  margin: 8rpx auto 20rpx;
}
.sheet-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 20rpx;
}
.sheet-title {
  font-size: 32rpx;
  font-weight: 700;
  color: var(--t-ink);
}
.sheet-close {
  width: 52rpx;
  height: 52rpx;
  border-radius: 18rpx;
  background: var(--t-s3);
  display: flex;
  align-items: center;
  justify-content: center;
  text {
    font-size: 26rpx;
    color: var(--t-ink-3);
  }
}
.cfg-block + .cfg-block {
  margin-top: 28rpx;
}
.cfg-label {
  display: block;
  font-size: 24rpx;
  color: var(--t-ink-3);
  font-weight: 700;
  margin-bottom: 14rpx;
}
.cfg-options {
  display: flex;
  gap: 16rpx;
  flex-wrap: wrap;
}
.cfg-opt {
  height: 72rpx;
  padding: 0 40rpx;
  border-radius: 20rpx;
  background: var(--t-s3);
  color: var(--t-ink-2);
  font-size: 26rpx;
  font-weight: 800;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  &.active {
    background: var(--t-az600);
    color: #ffffff;
  }
}
.sheet-save {
  margin-top: 36rpx;
  height: 88rpx;
  border-radius: 24rpx;
  background: var(--t-az600);
  color: #ffffff;
  font-size: 28rpx;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
}
.save-hover {
  background: var(--t-az700);
}

/* ============ 今日记录（v14 版式） ============ */
.today-check {
  overflow: hidden;
  padding: 24rpx;
  border-radius: 52rpx;
  background: rgba(250, 252, 250, 0.92);
  border: 2rpx solid rgba(13, 24, 21, 0.055);
  box-shadow: 0 24rpx 68rpx rgba(22, 33, 29, 0.05);
}
.check-summary {
  display: flex;
  gap: 16rpx;
  flex-wrap: wrap;
  margin-bottom: 20rpx;
}
.summary-chip {
  height: 60rpx;
  padding: 0 20rpx;
  border-radius: var(--r-pill);
  background: var(--t-s3);
  color: var(--t-ink-2);
  display: inline-flex;
  align-items: center;
  font-size: 20rpx;
  font-weight: 800;
  &.pending-chip {
    background: var(--t-am50);
    color: var(--t-am700);
  }
}
.sc-dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  background: var(--t-am400);
  margin-right: 14rpx;
}
.row-hover {
  opacity: 0.92;
}
.check-row {
  width: 100%;
  min-height: 126rpx;
  display: grid;
  grid-template-columns: 72rpx minmax(0, 1fr) auto;
  align-items: center;
  gap: 20rpx;
  padding: 20rpx 0;
  border-bottom: 2rpx solid rgba(13, 24, 21, 0.065);
  &:last-of-type {
    border-bottom: 0;
  }
  &.pending {
    background: transparent;
  }
}
.check-icon {
  width: 72rpx;
  height: 72rpx;
  border-radius: 26rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--t-g50);
  &.food {
    background: var(--t-am50);
  }
  &.water {
    background: var(--t-az100);
  }
  &.sport {
    background: var(--t-cy50);
  }
}
.check-copy {
  min-width: 0;
}
.cc-b {
  display: block;
  font-size: 25rpx;
  letter-spacing: -0.2rpx;
  color: var(--t-ink);
  font-weight: 700;
}
.cc-s {
  display: block;
  margin-top: 6rpx;
  font-size: 21rpx;
  color: var(--t-ink-3);
  font-weight: 650;
  line-height: 1.4;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.mini-water-track {
  display: block;
  height: 10rpx;
  border-radius: var(--r-pill);
  background: var(--t-az100);
  margin-top: 14rpx;
  overflow: hidden;
}
.mwt-fill {
  display: block;
  height: 100%;
  border-radius: var(--r-pill);
  background: linear-gradient(90deg, var(--t-az300), var(--t-az600));
  transition: width var(--d-base) var(--e-out);
}
.check-status {
  min-width: 116rpx;
  padding: 12rpx 16rpx;
  border-radius: var(--r-pill);
  text-align: center;
  font-size: 20rpx;
  font-weight: 850;
  white-space: nowrap;
}
.pending-status {
  background: var(--t-am50);
  color: var(--t-am700);
}
.done-status {
  background: var(--t-g50);
  color: var(--t-g700);
}
.water-status {
  background: var(--t-cy50);
  color: var(--t-cy500);
}

/* 本周打卡（原有功能保留，配色随 v20） */
.week-block {
  margin-top: 24rpx;
  padding-top: 24rpx;
  border-top: 2rpx solid rgba(13, 24, 21, 0.065);
}
.week-grid {
  display: flex;
  gap: 8rpx;
}
.week-day {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.wd-label {
  font-size: 23rpx;
  color: var(--t-ink-3);
  margin-bottom: 12rpx;
  &.on {
    color: var(--t-g700);
    font-weight: 700;
  }
}
.wd-badge {
  width: 56rpx;
  height: 56rpx;
  max-width: 100%;
  border-radius: 18rpx;
  background: var(--t-s3);
  display: flex;
  align-items: center;
  justify-content: center;
  &.on {
    background: linear-gradient(135deg, var(--t-g500), var(--t-g700));
  }
}
.week-sum {
  margin-top: 28rpx;
  font-size: 24rpx;
  color: var(--t-ink-2);
  line-height: 1.7;
  display: flex;
  align-items: center;
}
.hl {
  color: var(--t-g700);
  font-weight: 700;
  padding: 0 4rpx;
}

/* ============ 响应式（小屏收紧） ============ */
@media (max-width: 350px) {
  .weight-num {
    font-size: 112rpx;
    letter-spacing: -6rpx;
  }
  .week-chip {
    min-width: 160rpx;
    padding: 16rpx 20rpx;
  }
  .es-item {
    padding-right: 24rpx;
    &:not(:first-child) {
      padding-left: 24rpx;
    }
  }
  .status-grid {
    gap: 16rpx;
  }
  .metric-card {
    padding: 24rpx 22rpx 22rpx;
  }
}
</style>
