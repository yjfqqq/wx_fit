<template>
<page-meta background-text-style="dark" background-color="#F7F9F8" background-color-top="#F7F9F8" background-color-bottom="#F7F9F8" page-style="background-color:#F7F9F8"><navigation-bar title="首页" front-color="#000000" background-color="#F7F9F8" /></page-meta>
  <view class="page">
    <!-- ============ 顶部问候 ============ -->
    <view class="greeting">
      <text class="greet-small">{{ greetTitle }}</text>
      <text class="greet-date num">{{ dateText }}</text>
    </view>

    <!-- ============ 体重主卡（canvas 手绘趋势） ============ -->
    <view class="hero">
      <view class="hero-top">
        <view class="hero-title">
          <AppIcon name="scale" size="40" color="var(--icon-weight)" />
          <text class="eyebrow">今日体重</text>
        </view>
        <text class="record-state" :class="{ none: !chartPoints.length }">{{ lastWeightText }}</text>
      </view>

      <view class="hero-main">
        <view class="weight-now">
          <text class="weight-num num">{{ currentWeightText }}</text>
          <text class="weight-unit">{{ weightUnitLabel }}</text>
        </view>
      </view>

      <!-- 体重趋势：canvas 手绘（1 条=单点，2 条=连线，多条=平滑曲线） -->
      <view class="chart-box" v-if="chartPoints.length">
        <canvas id="heroChart" type="2d" class="hero-canvas" />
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
            <AppIcon :name="monthChange.icon" :color="monthChange.cls === 'down' ? 'var(--down)' : monthChange.cls === 'up' ? 'var(--red)' : 'var(--ink-3)'" size="40" />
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

    <!-- ============ 今日能量卡 ============ -->
    <view class="energy">
      <view class="energy-head">
        <view class="energy-label">
          <AppIcon name="flame" size="40" color="var(--icon-food)" />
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
          :aria-label="'今日预算已摄入 ' + usedPct + '%，还可摄入 ' + remainingText + ' 千卡'"
        >
          <view class="ring-core">
            <text class="ring-b num">{{ usedPct }}%</text>
            <text class="ring-s">已摄入</text>
          </view>
        </view>
      </view>

      <!-- 摄入/消耗：整宽底栏，两组各自在自己半区水平居中 -->
      <view class="energy-stats">
        <view class="es-item">
          <text class="es-s">已摄入</text>
          <view class="es-val">
            <text class="es-b num">{{ intake }}</text>
            <text class="es-unit">kcal</text>
          </view>
        </view>
        <view class="es-sep" />
        <view class="es-item">
          <text class="es-s">已消耗</text>
          <view class="es-val">
            <text class="es-b num">{{ burn }}</text>
            <text class="es-unit">kcal</text>
          </view>
        </view>
      </view>

      <!-- 营养构成：实际 vs 目标（目标按每日预算 × 标准减脂供能比现算） -->
      <view class="nutrient-panel" v-if="macroTargets" role="img" :aria-label="'蛋白质 ' + protein + ' 克、碳水 ' + carbs + ' 克、脂肪 ' + fat + ' 克，目标分别为 ' + macroTargets.p + '、' + macroTargets.c + '、' + macroTargets.f + ' 克'">
        <view class="nutrient-row">
          <view class="n-name"><AppIcon name="meat" size="32" color="var(--color-protein)" /><text>蛋白质</text></view>
          <view class="n-track"><view class="n-fill p" :style="{ width: macroProgress.p + '%' }" /></view>
          <view class="n-value"><text class="nv-b num">{{ protein }}g</text><text class="nv-s num">/ {{ macroTargets.p }}g</text></view>
        </view>
        <view class="nutrient-row">
          <view class="n-name"><AppIcon name="rice-bowl" size="32" color="var(--color-carb)" /><text>碳水</text></view>
          <view class="n-track"><view class="n-fill c" :style="{ width: macroProgress.c + '%' }" /></view>
          <view class="n-value"><text class="nv-b num">{{ carbs }}g</text><text class="nv-s num">/ {{ macroTargets.c }}g</text></view>
        </view>
        <view class="nutrient-row">
          <view class="n-name"><AppIcon name="cheese" size="32" color="var(--color-fat)" /><text>脂肪</text></view>
          <view class="n-track"><view class="n-fill f" :style="{ width: macroProgress.f + '%' }" /></view>
          <view class="n-value"><text class="nv-b num">{{ fat }}g</text><text class="nv-s num">/ {{ macroTargets.f }}g</text></view>
        </view>
      </view>
    </view>

    <!-- ============ 步数 + 饮水 并排双卡 ============ -->
    <view class="status-grid">
      <!-- 微信步数（白底） -->
      <view class="metric-card steps-card" hover-class="mcard-hover" @click="onStepsTap">
        <view class="m-head">
          <view class="m-title">
            <AppIcon name="shoe" size="40" color="var(--icon-exercise)" />
            <text class="mt-b">步数</text>
          </view>
          <view class="cfg-btn hit" hover-class="cfg-hover" @click.stop="openStepSheet">
            <AppIcon name="target" size="40" color="var(--icon-exercise)" />
          </view>
        </view>
        <view class="step-core">
          <view class="step-wrap">
            <!-- 半圆弧内只放跑步图标；数字与公里/千卡排在弧的下方 -->
            <view class="step-ring-clip">
              <view class="step-ring" :style="stepRingStyle">
                <view class="step-ring-in"></view>
              </view>
              <view class="sr-center">
                <view class="sr-walk">
                  <AppIcon name="run" size="64" color="var(--icon-exercise)" />
                </view>
              </view>
            </view>
            <text class="sr-num num">{{ steps !== null ? steps : "--" }}</text>
            <view class="sr-sub">
              <text class="num">{{ stepsKm }} 公里</text>
              <text class="sr-sep">·</text>
              <text class="num">{{ stepsKcal }} 千卡</text>
            </view>
            <view class="sr-tip">
              <text>{{ stepsTip }}</text>
            </view>
          </view>
        </view>
      </view>

      <!-- 饮水（晴蓝，本地记录不上云） -->
      <view class="metric-card water-card">
        <view class="m-head">
          <view class="m-title">
            <AppIcon name="drop" size="40" color="var(--icon-water)" />
            <text class="mt-b">饮水</text>
          </view>
          <view class="cfg-btn hit" hover-class="cfg-hover" @click="openWaterSheet">
            <AppIcon name="settings" size="40" variant="water" />
          </view>
        </view>
        <view class="water-core">
          <view class="cup">
            <view class="cup-glass">
              <!-- 波峰会向上高出水面线 15rpx，水量为 0 时若不摘掉，
                   这块波峰会在杯底露出一条「假水位」，所以 0% 时直接不渲染 -->
              <view
                v-if="waterPct > 0"
                class="cup-wave"
                :style="{ top: `calc(${100 - waterFillHeight}% - 15rpx)` }"
              />
              <view class="cup-fill" :style="{ height: waterFillHeight + '%' }">
                <text class="cf-pct">{{ waterPct }}%</text>
              </view>
            </view>
          </view>
          <view class="water-hero">
            <view class="wh-cup-num">
              <text class="wh-cups-b num">{{ waterCups }}</text>
              <text class="wh-cups-s">杯</text>
            </view>
          </view>
        </view>
        <view class="water-bottom">
          <view class="wh-num">
            <text class="wh-val num">{{ waterMl }}</text>
            <text class="wh-sep">/</text>
            <text class="wh-val num">{{ waterGoal }}</text>
            <text class="wh-unit">ml</text>
          </view>
        </view>
        <view class="water-add hit" hover-class="wa-hover" @click="addWater">
          <text>来一杯吧</text>
        </view>
      </view>
    </view>

    <!-- ============ 今日记录 ============ -->
    <view class="today-check">
      <view class="tc-head">
        <view class="tc-title">
          <AppIcon name="check" size="40" variant="green" />
          <text class="tc-t">今日记录</text>
        </view>
        <text class="tc-sub num">{{ doneCount }}/{{ totalCount }}</text>
      </view>

      <view
        class="check-row"
        v-for="r in checkRows"
        :key="r.key"
        hover-class="row-hover"
        @click="r.tap"
      >
        <view class="check-icon">
          <AppIcon :name="r.icon" size="40" :variant="r.iconVar" />
        </view>
        <view class="check-copy">
          <text class="cc-b">{{ r.title }}</text>
          <text class="cc-s">{{ r.desc }}</text>
          <view class="mini-water-track" v-if="r.trackPct != null">
            <view class="mwt-fill" :style="{ width: r.trackPct + '%' }" />
          </view>
        </view>
        <view class="check-status" :class="r.statusCls" :style="{ color: `var(--color-${r.key === 'meal' ? 'food' : r.key})`, backgroundColor: `var(--color-${r.key === 'meal' ? 'food' : r.key}-soft)` }">{{ r.statusText }}</view>
      </view>
    </view>

    <!-- ============ 饮水弹层（设置 / 记录） ============ -->
    <!-- touchmove 必须 catch 掉，否则手指在遮罩上滑动会带动底层页面滚动 -->
    <view
      class="sheet-mask"
      v-if="waterSheet"
      @click="closeWaterSheet"
      @touchmove.stop="noop"
    />
    <view class="sheet" v-if="waterSheet" @click.stop @touchmove.stop="noop">
      <view class="sheet-grab" />
      <view class="sheet-head">
        <text class="sheet-title">饮水</text>
        <view class="sheet-close hit" @click="closeWaterSheet"><text class="sc-x">✕</text></view>
      </view>

      <!-- 设置页内容短，不需要滚动（关掉 scroll-y 还能避免 iOS 的回弹）；
           只有记录页（月历 + 明细）才开启纵向滚动 -->
      <scroll-view :scroll-y="waterTab === 'log'" class="sheet-body">
        <view class="ws-tabs">
          <text
            class="ws-tab"
            :class="{ on: waterTab === 'cfg' }"
            @click="waterTab = 'cfg'"
          >设置</text>
          <text
            class="ws-tab"
            :class="{ on: waterTab === 'log' }"
            @click="waterTab = 'log'"
          >记录</text>
        </view>

        <!-- 设置：目标与单次饮用量，单位统一 ml -->
        <template v-if="waterTab === 'cfg'">
          <view class="cfg-block">
            <text class="cfg-label">每日目标</text>
            <view class="cfg-options">
              <text
                v-for="g in [1500, 2000, 2500]"
                :key="g"
                class="cfg-opt"
                :class="{ active: waterGoal === g }"
                @click="waterGoal = g"
              >{{ g }}ml</text>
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
                @click="pickWaterCup(c)"
              >{{ c }}ml</text>
            </view>
            <view class="step-input-row cup-input-row">
              <input
                class="step-input num"
                type="number"
                :value="String(waterCup)"
                @input="onWaterCupInput"
                placeholder="50 - 2000"
              />
              <text class="step-input-unit">ml</text>
            </view>
            <text class="step-tip">首页点「+」按此量记一笔</text>
          </view>
          <view class="sheet-save hit" hover-class="save-hover" @click="saveWaterSettings">保存设置</view>
        </template>

        <!-- 记录：月历选日期 + 当天明细，可删单条 -->
        <template v-else>
          <view class="wcal">
            <view class="wcal-head">
              <text class="wcal-nav hit" @click="shiftWaterMonth(-1)">‹</text>
              <text class="wcal-title num">{{ calYear }}年{{ calMonth }}月</text>
              <text class="wcal-nav hit" @click="shiftWaterMonth(1)">›</text>
            </view>
            <view class="wcal-week">
              <text v-for="w in ['一', '二', '三', '四', '五', '六', '日']" :key="w" class="wcal-w">{{ w }}</text>
            </view>
            <view class="wcal-grid">
              <view
                v-for="(d, i) in waterCalCells"
                :key="i"
                class="wcal-cell"
                :class="['lv' + waterLevel(d), { sel: !!d && d === waterViewDate, off: !d || isFuture(d) }]"
                @click="pickWaterDate(d)"
              >
                <text v-if="d" class="wcal-d num">{{ Number(d.slice(8)) }}</text>
              </view>
            </view>
            <view class="wcal-legend">
              <text class="lg-i lv1" /><text class="lg-i lv2" /><text class="lg-i lv3" />
              <text class="lg-t">颜色越深，当天喝得越多</text>
            </view>
          </view>

          <view class="wlog-head">
            <text class="wlog-date">{{ waterViewDate === today() ? "今天" : waterViewDate }}</text>
            <text class="wlog-sum">
              <text class="num">{{ waterViewTotal }}</text> / {{ waterGoal }} ml · {{ waterViewPct }}%
            </text>
          </view>
          <view class="wlog-list">
            <view v-for="r in waterViewRecords" :key="r.id" class="wlog-item">
              <view class="wli-dot" />
              <text class="wli-ml num">{{ r.ml }}ml</text>
              <text class="wli-t num">{{ r.t || "历史记录" }}</text>
              <view class="wli-del hit" @click="removeWaterRecord(r.id)">
                <AppIcon name="trash" size="30" variant="default" />
              </view>
            </view>
            <view v-if="!waterViewRecords.length" class="wlog-empty">
              <text>这一天还没有喝水记录</text>
            </view>
          </view>
        </template>
      </scroll-view>
    </view>

    <!-- ============ 步数目标弹层 ============ -->
    <view class="sheet-mask" v-if="stepSheet" @click="closeStepSheet" @touchmove.stop="noop" />
    <view class="sheet" v-if="stepSheet" @click.stop @touchmove.stop="noop">
      <view class="sheet-grab" />
      <view class="sheet-head">
        <text class="sheet-title">步数目标</text>
        <view class="sheet-close hit" @click="closeStepSheet"><text class="sc-x">✕</text></view>
      </view>
      <!-- 内容短，不需要滚动，用普通 view 避免 scroll-view 的回弹 -->
      <view class="sheet-body">
        <view class="cfg-block">
          <text class="cfg-label">每日目标</text>
          <view class="cfg-options">
            <text
              v-for="g in [4000, 6000, 8000, 10000, 12000]"
              :key="g"
              class="cfg-opt"
              :class="{ active: stepGoalDraft === g }"
              @click="pickStepGoal(g)"
            >{{ g }}</text>
          </view>
        </view>
        <view class="cfg-block">
          <text class="cfg-label">自定义</text>
          <view class="step-input-row">
            <input
              class="step-input num"
              type="number"
              :value="String(stepGoalDraft)"
              @input="onStepGoalInput"
              placeholder="1000 - 100000"
            />
            <text class="step-input-unit">步</text>
          </view>
          <text class="step-tip">进度环按目标步数计算今日完成度</text>
        </view>
        <view class="sheet-save hit" hover-class="save-hover" @click="saveStepSettings">保存设置</view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, getCurrentInstance, nextTick } from "vue";
import { onShow, onHide, onUnload } from "@dcloudio/uni-app";
import { recordApi, statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import {
  today,
  addDays,
  weekdayCN,
  monthGrid,
  shiftMonth,
  parts,
  isFuture,
} from "@/utils/date";
import { syncTabBar, setTabBarHidden } from "@/utils/tabbar";
import { weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import {
  isWerunAutoSyncEnabled,
  resumeWerunAutoSync,
  syncWeRunSteps,
} from "@/utils/werun";
import AppIcon from "@/components/AppIcon.vue";
import T, { alpha } from "@/styles/tokens";

const user = useUserStore();
const summary = ref(null);
const plan = ref(null);
const overview = ref(null);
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
// 体重大数字统一一位小数：142.0 斤 / 71.0 公斤
const currentWeightText = computed(() => {
  const v = currentWeight.value;
  return v == null ? "--" : Number(v).toFixed(1);
});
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
    : { value: `+${shown}`, unit: weightUnitLabel.value, cls: "up", icon: "trend-up", iconVar: "amber-deep" };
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

const intake = computed(() => Math.round(summary.value?.intake_kcal ?? 0));
// 已消耗 = 运动记录消耗（服务端口径）+ 微信步数消耗（步数×0.04，与步数卡同口径）
const burn = computed(
  () => Math.round(summary.value?.burn_kcal ?? 0) + (steps.value ? Math.round(steps.value * 0.04) : 0)
);
const protein = computed(() => Math.round(summary.value?.protein ?? 0));
const carbs = computed(() => Math.round(summary.value?.carbs ?? 0));
const fat = computed(() => Math.round(summary.value?.fat ?? 0));
const budget = computed(() =>
  summary.value?.budget_kcal != null ? Math.round(summary.value.budget_kcal) : null
);
const remainingText = computed(() => {
  if (!budget.value) return "--";
  // 剩余 = 预算 − 已摄入 + 已消耗（消耗含微信步数），与下方「已消耗」同口径
  const rest = budget.value - intake.value + burn.value;
  return rest > 0 ? String(rest) : "超 " + Math.abs(rest);
});
const isOver = computed(() => !!budget.value && intake.value > budget.value);
// 已使用（净口径）：（已摄入 − 已消耗）/ 预算，消耗含微信步数；下限 0，不为负
const usedPct = computed(() => {
  if (!budget.value) return 0;
  return Math.max(0, Math.round(((intake.value - burn.value) / budget.value) * 100));
});

const ringStyle = computed(() => {
  // 超预算时圆环直接画满（≥100% 即整圈），文字仍显示真实百分比
  const pct = budget.value
    ? Math.min(Math.max((intake.value - burn.value) / budget.value, 0), 1) * 100
    : 0;
  // Fresh Mint：正常能量圆环为饮食橙，超预算保留提醒色。
  const color = isOver.value ? T.warn : T.iconFood;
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

    renderHeroChart();
  } catch (e) {
    console.error(e);
  }
}

onShow(() => {
  syncTabBar("pages/index/index");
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

const instance = getCurrentInstance();
const dpr = uni.getSystemInfoSync().pixelRatio || 2;
let chartToken = 0;

// Color System v3：趋势线配色统一走品牌色（图表不彩虹化）
const CHART_STROKE = T.brand600;
const CHART_END = T.brand700;
const CHART_HALO = alpha(T.brand600, 0.16);
const CHART_FILL_TOP = alpha(T.brand600, 0.16);
const CHART_FILL_BOTTOM = alpha(T.brand600, 0);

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
      const h = f.height || 140;
      const node = f.node;
      node.width = w * dpr;
      node.height = h * dpr;
      const ctx = node.getContext("2d");
      ctx.scale(dpr, dpr);

      const vals = chartPoints.value.map((p) => Number(weightFromKg(p.weight_kg)));
      const dates = chartPoints.value.map((p) =>
        (p.record_date || "").slice(5).replace("-", "/")
      );
      const n = vals.length;
      // 内边距：左留 y 刻度值、上留点上方数值标签、下留 x 轴 + 日期
      const padLeft = 22;
      const padRight = 14;
      const padTop = 20;
      const padBottom = 22;
      const plotW = w - padLeft - padRight;
      const plotH = h - padTop - padBottom;
      const axisY = padTop + plotH;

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
          ? [padLeft + plotW / 2]
          : vals.map((_, i) => padLeft + (plotW * i) / (n - 1));
      const ys = vals.map((v) => padTop + ((max - v) / (max - min)) * plotH);

      // 轴/刻度配色：v3 中性灰绿
      const AXIS = T.grid;
      const LABEL = T.ink3;

      // 2. x 轴线（日期所在底线；左侧竖轴去掉，更干净）
      ctx.strokeStyle = AXIS;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(padLeft, axisY + 0.5);
      ctx.lineTo(w - padRight, axisY + 0.5);
      ctx.stroke();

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

      // 3. 渐变面积（≥2 点才有意义），填到 x 轴为止
      if (n > 1) {
        tracePath();
        ctx.lineTo(xs[n - 1], axisY);
        ctx.lineTo(xs[0], axisY);
        ctx.closePath();
        const grad = ctx.createLinearGradient(0, padTop, 0, axisY);
        grad.addColorStop(0, CHART_FILL_TOP);
        grad.addColorStop(1, CHART_FILL_BOTTOM);
        ctx.fillStyle = grad;
        ctx.fill();
      }

      // 4. 描边曲线（1 点时跳过）
      if (n > 1) {
        tracePath();
        ctx.strokeStyle = CHART_STROKE;
        ctx.lineWidth = 2.5;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.stroke();
      }

      // 5. 数据点 + 点上方数值 + 点正下方日期（同一 xs，严格对齐）
      ctx.textAlign = "center";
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

        // 数值标签（末点强调色）；末点右对齐贴点画，避免超出画布被裁切
        ctx.font = isLast ? "bold 11px sans-serif" : "10px sans-serif";
        ctx.textBaseline = "bottom";
        ctx.fillStyle = isLast ? CHART_END : T.ink2;
        if (isLast && n > 1) {
          ctx.textAlign = "right";
          ctx.fillText(vals[i].toFixed(1), Math.min(xs[i] + 9, w - 4), ys[i] - 7);
          ctx.textAlign = "center";
        } else {
          ctx.fillText(vals[i].toFixed(1), xs[i], ys[i] - 7);
        }

        // 日期刻度
        ctx.font = "10px sans-serif";
        ctx.textBaseline = "top";
        ctx.fillStyle = LABEL;
        ctx.fillText(dates[i], xs[i], axisY + 6);
      }
    });
  });
}

onUnload(() => {
  chartToken += 1;
});

// 弹层开着时切走页面：连带关掉弹层并恢复 tabBar，避免 tabBar 一直不显示
onHide(() => {
  if (waterSheet.value) closeWaterSheet();
  if (stepSheet.value) closeStepSheet();
});

// ---------------- 今日饮水（本地记录，目标与杯量可设置） ----------------
const WATER_KEY = "home_water_log_v1";
const WATER_CFG_KEY = "home_water_cfg_v1";
const waterGoal = ref(2000);
const waterCup = ref(300);
// { "2026-09-18": [{ id, ml, t }] } —— 按天存「每次饮用」，便于查看明细与删除单条
const waterLog = ref({});

// 老版本只存了「当天总量」这个数字，读的时候归一成一条记录，避免历史数据读不出来
function normalizeDay(v) {
  if (v == null) return [];
  if (Array.isArray(v)) return v.filter((x) => x && Number(x.ml) > 0);
  const n = Number(v);
  return n > 0 ? [{ id: "legacy", ml: n, t: null }] : [];
}
function dayRecords(date) {
  return normalizeDay(waterLog.value[date]);
}
function dayTotal(date) {
  return dayRecords(date).reduce((s, r) => s + Number(r.ml || 0), 0);
}
/** 当天总量（ml）：卡片、进度、记录行都基于它 */
const waterMl = computed(() => dayTotal(today()));

function loadWater() {
  try {
    const log = uni.getStorageSync(WATER_KEY) || {};
    const next = {};
    Object.keys(log || {}).forEach((k) => {
      next[k] = normalizeDay(log[k]);
    });
    waterLog.value = next;
    const cfg = uni.getStorageSync(WATER_CFG_KEY) || {};
    if ([1500, 2000, 2500].includes(Number(cfg.goal))) waterGoal.value = Number(cfg.goal);
    // 单次饮用量支持自定义值，只要在合法区间就接受
    const cup = Number(cfg.cup);
    if (cup >= WATER_CUP_MIN && cup <= WATER_CUP_MAX) waterCup.value = cup;
  } catch (e) {
    waterLog.value = {};
  }
}

function saveWater() {
  try {
    uni.setStorageSync(WATER_KEY, waterLog.value);
  } catch (e) {
    /* 存储失败静默：下次进入页面重读 */
  }
}

function addWater() {
  // 不封顶：可以一直累加；杯子与百分比显示封顶 100%
  const now = new Date();
  const t = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
  const d = today();
  const list = dayRecords(d).slice();
  list.push({
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
    ml: waterCup.value,
    t,
  });
  waterLog.value = { ...waterLog.value, [d]: list };
  saveWater();
  uni.showToast({ title: `已记录 ${waterCup.value}ml`, icon: "none" });
}

function removeWaterRecord(id) {
  const d = waterViewDate.value;
  waterLog.value = { ...waterLog.value, [d]: dayRecords(d).filter((r) => r.id !== id) };
  saveWater();
  uni.showToast({ title: "已删除这条记录", icon: "none" });
}

const waterSheet = ref(false);
const waterTab = ref("cfg"); // cfg = 设置 / log = 记录
const waterViewDate = ref(today()); // 记录 Tab 里查看的那一天
const calYear = ref(parts(today()).y);
const calMonth = ref(parts(today()).m);

const waterCalCells = computed(() => monthGrid(calYear.value, calMonth.value));
const waterViewRecords = computed(() => dayRecords(waterViewDate.value));
const waterViewTotal = computed(() => dayTotal(waterViewDate.value));
const waterViewPct = computed(() =>
  Math.min(100, Math.round((waterViewTotal.value / waterGoal.value) * 100))
);
function shiftWaterMonth(delta) {
  const r = shiftMonth(calYear.value, calMonth.value, delta);
  calYear.value = r.year;
  calMonth.value = r.month;
}
/** 月历格子的达成度：0 没喝 / 1 少量 / 2 过半 / 3 达标 */
function waterLevel(date) {
  if (!date || isFuture(date)) return -1;
  const v = dayTotal(date);
  if (v <= 0) return 0;
  const p = v / waterGoal.value;
  if (p >= 1) return 3;
  if (p >= 0.5) return 2;
  return 1;
}
function pickWaterDate(date) {
  if (!date || isFuture(date)) return;
  waterViewDate.value = date;
}

function openWaterSheet() {
  waterTab.value = "cfg";
  const p = parts(today());
  calYear.value = p.y;
  calMonth.value = p.m;
  waterViewDate.value = today();
  waterSheet.value = true;
  // tabBar 是固定在底部的浮层，弹层要盖住它得让它自己提前藏起来
  setTabBarHidden(true);
}
function closeWaterSheet() {
  waterSheet.value = false;
  setTabBarHidden(false);
}
// 给遮罩/弹层用：catch 掉 touchmove，避免滑动穿透到底层页面
function noop() {}
function saveWaterSettings() {
  // 自定义杯量夹取到合法区间，避免误输入导致首页计数异常
  const cup = Math.max(50, Math.min(2000, Number(waterCup.value) || 300));
  waterCup.value = cup;
  try {
    uni.setStorageSync(WATER_CFG_KEY, { goal: waterGoal.value, cup });
  } catch (e) {
    /* 忽略 */
  }
  saveWater();
  closeWaterSheet();
  uni.showToast({ title: "饮水设置已保存", icon: "none" });
}

// ---- 单次饮用：预设档位 + 自定义输入 ----
const WATER_CUP_MIN = 50;
const WATER_CUP_MAX = 2000;
function pickWaterCup(c) {
  waterCup.value = c;
}
function onWaterCupInput(e) {
  const raw = String((e.detail && e.detail.value) || "").replace(/[^\d]/g, "");
  const n = Number(raw);
  // 只在输入了合法数字时更新；清空/非法时保留上一个有效值，保存时再夹取
  if (raw.length > 0 && Number.isFinite(n) && n > 0) waterCup.value = n;
}

const waterPct = computed(() =>
  Math.min(100, Math.round((waterMl.value / waterGoal.value) * 100))
);
// 水位封顶 88%：满杯也给波峰留出起伏空间（百分比数字仍显示 100%）
const waterFillHeight = computed(() => Math.min(waterPct.value, 88));
const waterDone = computed(() => waterMl.value >= waterGoal.value);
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
// 底部轻提示：同步中给反馈；未授权引导授权；其余常规引导点击同步
const stepsTip = computed(() => {
  if (stepsSyncing.value) return "同步中…";
  if (steps.value === null && stepsDenied.value) return "点击授权微信运动";
  return "点击同步";
});

// ---------------- 步数目标（本地设置）与进度环 ----------------
const STEP_GOAL_KEY = "home_step_goal_v1";
const stepGoal = ref(8000);
const stepSheet = ref(false);
const stepGoalDraft = ref(8000);

// 走路千卡粗估：约 0.04 千卡/步（体重 60kg 上下的经验值，展示用足够）
const stepsKcal = computed(() => {
  if (steps.value == null) return "--";
  return Math.round(steps.value * 0.04);
});
const stepPct = computed(() => {
  if (steps.value == null || stepGoal.value <= 0) return 0;
  return Math.max(0, Math.min(100, Math.round((steps.value / stepGoal.value) * 100)));
});
const stepRingStyle = computed(() => {
  // 半圆环：可用弧只有上半 180°，进度按半圆刻度折算（100% = 填满半圆）
  const p = Math.max(0, Math.min(100, stepPct.value)) / 2;
  return {
    background: `conic-gradient(from 270deg, var(--color-exercise) 0turn ${p}%, var(--color-line) ${p}% 50%, transparent 50% 1turn)`,
  };
});

function openStepSheet() {
  stepGoalDraft.value = stepGoal.value;
  stepSheet.value = true;
  setTabBarHidden(true);
}
function closeStepSheet() {
  stepSheet.value = false;
  setTabBarHidden(false);
}
function pickStepGoal(g) {
  stepGoalDraft.value = g;
}
function onStepGoalInput(e) {
  const n = parseInt(e.detail.value, 10);
  stepGoalDraft.value = Number.isFinite(n) ? n : 0;
}
function saveStepSettings() {
  // 兜底：1 千步到 10 万步之间，空值回落 8000
  const g = Math.max(1000, Math.min(100000, Number(stepGoalDraft.value) || 8000));
  stepGoal.value = g;
  try {
    uni.setStorageSync(STEP_GOAL_KEY, g);
  } catch (e) {
    /* 忽略 */
  }
  closeStepSheet();
  uni.showToast({ title: "步数目标已保存", icon: "none" });
}

async function loadSteps() {
  try {
    const sg = Number(uni.getStorageSync(STEP_GOAL_KEY));
    if (sg >= 1000 && sg <= 100000) stepGoal.value = sg;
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

// ---------------- 今日记录打卡行（三餐 / 饮水 / 体重 / 运动） ----------------
const checkRows = computed(() => {
  const s = summary.value;
  const rows = [
    {
      key: "meal",
      icon: "tools-kitchen-2",
      iconVar: "meal",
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
      icon: "drop",
      iconVar: "water",
      title: "饮水",
      desc: `已喝 ${waterMl.value} / ${waterGoal.value} ml`,
      done: waterDone.value,
      pendingLabel: `${waterPct.value}%`,
      trackPct: waterPct.value,
      tap: addWater,
    },
    {
      key: "weight",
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
      icon: "run",
      iconVar: "sport",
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

</script>

<style scoped lang="scss">
/* ============================================================
   Color System v3：首页本地令牌全部改为「指向全局令牌的别名」，
   不再重复定义色值；改品牌色只需改 App.vue 一处。
   原则：功能色只属于图标，普通数字/标题/进度条/图表一律中性或品牌色。
   ============================================================ */
.page {
  /* ---- 中性 ---- */
  --t-bg: var(--bg);
  --t-surface: var(--surface);
  --t-s3: var(--color-line);
  --t-ink: var(--ink);
  --t-ink-2: var(--ink-2);
  --t-ink-3: var(--ink-3);
  --t-line: var(--line);

  /* ---- Fresh Mint 品牌色 ---- */
  --t-g50: var(--brand-tint);
  --t-g300: var(--brand-400);
  --t-g600: var(--brand-600);
  --t-g700: var(--brand-700);
  --t-g800: var(--brand-700);

  /* ---- 功能色：图标和对应的小面积可视化 ---- */
  --t-cy50: var(--icon-water-bg);
  --t-cy400: var(--icon-water);
  --t-cy500: var(--icon-water);
  --t-cy600: var(--icon-water);
  --t-az100: var(--color-water-soft);
  --t-az300: var(--color-water);
  --t-az400: var(--color-water);
  --t-az600: var(--color-water);
  --t-az700: var(--color-water);
  --t-am50: var(--icon-food-bg);
  --t-am500: var(--icon-food);
  --t-am700: var(--icon-warn);

  /* 全局公共类 .delta（.up/.down 方向色）：下降=品牌绿，上升=红 */
  --down: var(--brand-600);
  --red: var(--danger);

  background: var(--t-bg);
  /* 底部留出自定义 tabBar（100rpx + 安全区）的高度，避免最后一行被浮层压住 */
  padding: 4rpx var(--pad-x) calc(140rpx + env(safe-area-inset-bottom));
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
  border-radius: var(--r-card);
  background: var(--t-surface);
  border: 2rpx solid var(--color-text-alpha-0-06);
  box-shadow: 0 24rpx 68rpx var(--color-text-alpha-0-05);
  padding: var(--pad-card);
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
  color: var(--color-text-tertiary);
  padding-bottom: 0;
}
.chart-box {
  height: 280rpx;
  margin: 28rpx -2rpx 0;
  position: relative;
  z-index: 2;
  overflow: hidden;
}
.hero-canvas {
  width: 100%;
  height: 100%;
}
.goal-strip {
  margin-top: 26rpx;
  padding-top: 26rpx;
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
  color: var(--ink-2);
}
.goal-pct {
  color: var(--ink);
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
  background: var(--t-surface);
  border: 2rpx solid var(--t-line);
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
  /* 与前面标签同档字号/字重，整行视觉一致 */
  font-size: 26rpx;
  font-weight: 700;
  /* 方向色：下降=品牌绿（--down），上升=红（--red） */
  color: var(--ink);
  white-space: nowrap;
  &.down {
    color: var(--down);
  }
  &.up {
    color: var(--red);
  }
}
/* 单位：与前面标签同档小字 */
.hs-unit {
  font-size: 26rpx;
  font-weight: 700;
  color: var(--ink);
  white-space: nowrap;
  &.down {
    color: var(--down);
  }
  &.up {
    color: var(--red);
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
  background: var(--t-surface);
  border: 2rpx solid var(--t-line);
  font-size: 21rpx;
  font-weight: 800;
  color: var(--t-g800);
  position: relative;
}

/* ============ 今日能量卡 ============ */
.energy {
  position: relative;
  overflow: hidden;
  margin-top: var(--gap-card);
  padding: var(--pad-card);
  border-radius: var(--r-card);
  background: var(--t-surface);
  border: 2rpx solid var(--color-text-alpha-0-06);
  box-shadow: 0 24rpx 68rpx var(--color-text-alpha-0-05);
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
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6rpx;
}
/* 数值 + 单位：一行基线对齐 */
.es-val {
  display: flex;
  align-items: baseline;
  gap: 8rpx;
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
    background: var(--surface);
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
  /* 数值列定宽：避免数字宽度差异导致三条轨道长短不一（整块统一 24rpx 后 132rpx 足够） */
  grid-template-columns: 124rpx minmax(0, 1fr) 132rpx;
  align-items: center;
  gap: 20rpx;
  min-height: 84rpx;
  border-top: 2rpx solid var(--color-text-alpha-0-055);
  &:first-of-type {
    border-top: 0;
  }
}
.n-name {
  display: flex;
  align-items: center;
  gap: 12rpx;
  font-size: 24rpx;
  font-weight: 800;
  color: var(--t-ink-2);
}
.n-track {
  height: 12rpx;
  border-radius: var(--r-pill);
  background: var(--color-line);
  overflow: hidden;
}
.n-fill {
  display: block;
  height: 100%;
  border-radius: var(--r-pill);
  &.p {
    background: var(--color-protein);
  }
  &.c {
    background: var(--color-carb);
  }
  &.f {
    background: var(--color-fat);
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
  font-size: 24rpx;
  letter-spacing: 0;
  font-weight: 700;
  color: var(--t-ink);
}
.nv-s {
  font-size: 24rpx;
  color: var(--t-ink-3);
  font-weight: 700;
}

/* ============ 步数 + 饮水 双卡 ============ */
.status-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--gap-card);
  margin-top: var(--gap-card);
}
.metric-card {
  min-width: 0;
  min-height: 408rpx;
  padding: var(--pad-card);
  border-radius: var(--r-card);
  border: 2rpx solid var(--color-text-alpha-0-055);
  box-shadow: 0 24rpx 68rpx var(--color-text-alpha-0-05);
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
.steps-card,
.water-card {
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
/* 步数半圆进度环：整圆裁掉下半只留上半弧，数字落在环心，下方一行公里/千卡 */
.step-core {
  display: flex;
  justify-content: center;
  margin-top: 14rpx;
}
.step-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
}
.step-ring-clip {
  position: relative;
  /* 卡内边距统一 32rpx 后可用宽约 263rpx，环宽收到 240rpx 才不会被卡裁掉 */
  width: 240rpx;
  height: 135rpx; /* 半径 120 + 环宽 15：刚好露出上半弧，端点停在左右水平线上 */
  overflow: hidden;
}
.step-ring {
  position: absolute;
  top: 0;
  left: 0;
  width: 240rpx;
  height: 240rpx;
  border-radius: 50%;
}
/* 内圆用卡面同色把 conic 挖成环 */
.step-ring-in {
  position: absolute;
  inset: 20rpx;
  border-radius: 50%;
  background: var(--t-surface);
}
/* 弧内只放跑步图标：贴着弧内下部（用户圈选的位置） */
.sr-center {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 4rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
.sr-walk {
  display: flex;
  opacity: 0.9;
}
/* 数字与数据行排在弧下方，三段（图标/数字/数据）等间距 10rpx */
.sr-num {
  margin-top: 14rpx; /* 从步数起整体下移 */
  font-size: 58rpx;
  line-height: 1;
  letter-spacing: -2rpx;
  font-weight: 800;
  color: var(--t-ink);
  white-space: nowrap;
  text-align: center;
}
.sr-sub {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  margin-top: 18rpx;
  font-size: 28rpx;
  font-weight: 700;
  color: var(--t-ink-3);
}
.sr-tip {
  margin-top: 10rpx;
  text-align: center;
  font-size: 20rpx;
  font-weight: 700;
  color: var(--color-exercise);
  opacity: 0.85;
}
.sr-sep {
  opacity: 0.6;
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
  border: 6rpx solid var(--color-water);
  border-top-width: 4rpx;
  border-radius: 18rpx 18rpx 34rpx 34rpx;
  overflow: hidden;
  position: relative;
  background: var(--t-surface);
  box-shadow: inset 0 2rpx 0 var(--color-surface-alpha-0-65);
}
.cup-fill {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--color-water);
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: height var(--d-slow) var(--e-out);
}
.cf-pct {
  position: relative;
  z-index: 2;
  font-size: 20rpx;
  font-weight: 850;
  color: var(--on-brand);
}
/* 旋转液体：大圆角方块（同水体色）在杯内旋转，顶边即起伏的水面线；
   顶部高出水面线 15~40rpx 形成波峰，底部深入杯底无缝衔接 */
.cup-wave {
  position: absolute;
  left: -70rpx;
  width: 240rpx;
  height: 240rpx;
  border-radius: 42%;
  background: var(--color-water);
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
.wh-cup-num {
  display: flex;
  align-items: baseline;
  gap: 8rpx;
}
.wh-cups-b {
  font-size: 64rpx;
  line-height: 1;
  font-weight: 800;
  color: var(--ink);
}
.wh-cups-s {
  font-size: 24rpx;
  color: var(--ink-3);
  font-weight: 750;
}
/* 底部一行：饮水量 / 目标。四个元素同号同高、紧凑居中，
   不再两端撑开，也不再把单位缩成小字 */
.water-bottom {
  margin-top: auto;
  padding: 12rpx 22rpx;
  border-radius: 24rpx;
  background: var(--t-az100);
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  z-index: 2;
}
.wh-num {
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 8rpx;
}
.wh-val {
  font-size: 36rpx;
  line-height: 1.1;
  letter-spacing: -0.6rpx;
  font-weight: 800;
  color: var(--t-ink);
}
.wh-sep {
  font-size: 36rpx;
  line-height: 1.1;
  font-weight: 700;
  color: var(--ink-3);
}
.wh-unit {
  font-size: 36rpx;
  line-height: 1.1;
  color: var(--ink-3);
  font-weight: 700;
}
.water-add {
  margin-top: 16rpx;
  width: 100%;
  height: 80rpx;
  border-radius: 28rpx;
  background: var(--brand);
  color: var(--on-brand);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12rpx;
  font-size: 24rpx;
  font-weight: 850;
  box-shadow: 0 16rpx 36rpx var(--color-primary-alpha-0-2);
  position: relative;
  z-index: 2;
}
.wa-hover {
  background: var(--brand-press);
  transform: scale(0.985);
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
  background: var(--color-text-alpha-0-4);
  z-index: 98;
  animation: mask-fade 0.2s ease both;
}
.sheet {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 99;
  max-height: 84vh;
  display: flex;
  flex-direction: column;
  background: var(--t-surface);
  border-radius: 40rpx 40rpx 0 0;
  padding: 16rpx 32rpx calc(40rpx + env(safe-area-inset-bottom));
  box-shadow: 0 -18rpx 55rpx var(--color-text-alpha-0-17);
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
  background: var(--ink-4);
  margin: 8rpx auto 20rpx;
}
.sheet-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 20rpx;
}
/* 弹层滚动区：滚动交给 scroll-view，外层才能安心 catch 掉 touchmove */
.sheet-grab,
.sheet-head {
  flex-shrink: 0;
}
.sheet-body {
  flex: 1;
  min-height: 0;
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
}
.sc-x {
  font-size: 26rpx;
  color: var(--t-ink-3);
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
    background: var(--brand);
    color: var(--on-brand);
  }
}
.sheet-save {
  margin-top: 36rpx;
  height: 88rpx;
  border-radius: 24rpx;
  background: var(--brand);
  color: var(--on-brand);
  font-size: 28rpx;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
}
.save-hover {
  background: var(--t-az700);
}

/* ---- 步数目标：自定义输入 ---- */
.step-input-row {
  display: flex;
  align-items: center;
  gap: 14rpx;
}
.step-input {
  flex: 1;
  height: 76rpx;
  padding: 0 24rpx;
  border-radius: 20rpx;
  background: var(--t-s3);
  font-size: 28rpx;
  font-weight: 800;
  color: var(--t-ink);
}
.step-input-unit {
  flex-shrink: 0;
  font-size: 24rpx;
  font-weight: 700;
  color: var(--t-ink-3);
}
.step-tip {
  display: block;
  margin-top: 14rpx;
  font-size: 20rpx;
  color: var(--t-ink-3);
}
/* 饮水单次饮用：自定义输入行（复用 .step-input-* 样式） */
.cup-input-row {
  margin-top: 16rpx;
}

/* ---- 饮水弹层：设置 / 记录 分段 ---- */
.ws-tabs {
  display: flex;
  gap: 10rpx;
  padding: 6rpx;
  border-radius: 22rpx;
  background: var(--t-s3);
  margin-bottom: 28rpx;
}
.ws-tab {
  flex: 1;
  height: 66rpx;
  border-radius: 18rpx;
  font-size: 26rpx;
  font-weight: 800;
  color: var(--t-ink-3);
  display: flex;
  align-items: center;
  justify-content: center;
  &.on {
    background: var(--t-surface);
    color: var(--t-az600);
    box-shadow: 0 4rpx 14rpx var(--color-text-alpha-0-08);
  }
}

/* ---- 月历（按天看饮水量） ---- */
.wcal {
  border-radius: 28rpx;
  background: var(--t-s3);
  padding: 20rpx 18rpx 18rpx;
}
.wcal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.wcal-nav {
  width: 64rpx;
  height: 64rpx;
  border-radius: 50%;
  font-size: 36rpx;
  color: var(--t-ink-2);
  display: flex;
  align-items: center;
  justify-content: center;
}
.wcal-title {
  font-size: 28rpx;
  font-weight: 800;
  color: var(--t-ink);
}
.wcal-week {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  margin-top: 8rpx;
}
.wcal-w {
  text-align: center;
  font-size: 22rpx;
  color: var(--t-ink-3);
  font-weight: 700;
}
.wcal-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 8rpx;
  margin-top: 12rpx;
}
.wcal-cell {
  height: 68rpx;
  border-radius: 18rpx;
  background: var(--t-surface);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background var(--d-base) var(--e-out);
  &.off {
    opacity: 0.32;
  }
  &.lv1 {
    background: var(--t-az100);
  }
  &.lv2 {
    background: var(--t-az300);
  }
  &.lv3 {
    background: var(--t-az600);
  }
  &.lv3 .wcal-d {
    color: var(--on-brand);
  }
  &.sel {
    border: 4rpx solid var(--t-az700);
  }
}
.wcal-d {
  font-size: 24rpx;
  font-weight: 800;
  color: var(--t-ink-2);
}
.wcal-legend {
  display: flex;
  align-items: center;
  gap: 8rpx;
  margin-top: 16rpx;
}
.lg-i {
  width: 22rpx;
  height: 22rpx;
  border-radius: 8rpx;
  background: var(--t-surface);
  &.lv1 {
    background: var(--t-az100);
  }
  &.lv2 {
    background: var(--t-az300);
  }
  &.lv3 {
    background: var(--t-az600);
  }
}
.lg-t {
  margin-left: 6rpx;
  font-size: 20rpx;
  color: var(--t-ink-3);
}

/* ---- 当天喝水明细 ---- */
.wlog-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-top: 28rpx;
}
.wlog-date {
  font-size: 28rpx;
  font-weight: 800;
  color: var(--t-ink);
}
.wlog-sum {
  font-size: 24rpx;
  font-weight: 800;
  color: var(--t-az600);
}
.wlog-list {
  margin-top: 14rpx;
}
.wlog-item {
  display: flex;
  align-items: center;
  gap: 14rpx;
  height: 84rpx;
  padding-right: 8rpx;
  border-radius: 20rpx;
  background: var(--t-s3);
  margin-bottom: 12rpx;
}
.wli-dot {
  width: 16rpx;
  height: 16rpx;
  border-radius: 50%;
  background: var(--t-az400);
  margin: 0 6rpx 0 18rpx;
  flex-shrink: 0;
}
.wli-ml {
  font-size: 28rpx;
  font-weight: 800;
  color: var(--t-ink);
}
.wli-t {
  flex: 1;
  font-size: 22rpx;
  font-weight: 700;
  color: var(--t-ink-3);
}
.wli-del {
  width: 64rpx;
  height: 64rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.wlog-empty {
  padding: 44rpx 0;
  text-align: center;
  font-size: 24rpx;
  color: var(--t-ink-3);
}

/* ============ 今日记录 ============ */
.today-check {
  overflow: hidden;
  margin-top: var(--gap-card);
  padding: var(--pad-card);
  border-radius: var(--r-card);
  background: var(--t-surface);
  border: 2rpx solid var(--color-text-alpha-0-055);
  box-shadow: 0 24rpx 68rpx var(--color-text-alpha-0-05);
}
/* 卡内标题：图标 + 字号与上方「微信步数 / 饮水」卡头完全同源（.mt-b 30rpx） */
.tc-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  padding: 4rpx 0 8rpx;
}
.tc-title {
  display: flex;
  align-items: center;
  gap: 12rpx;
  min-width: 0;
}
.tc-t {
  font-size: 30rpx;
  letter-spacing: -0.3rpx;
  color: var(--t-ink);
  font-weight: 700;
  white-space: nowrap;
}
.tc-sub {
  flex-shrink: 0;
  padding: 6rpx 18rpx;
  border-radius: var(--r-pill);
  background: var(--t-s3);
  color: var(--t-ink-3);
  font-size: 20rpx;
  font-weight: 800;
}
.row-hover {
  opacity: 0.92;
}
.check-row {
  width: 100%;
  display: grid;
  grid-template-columns: 84rpx minmax(0, 1fr) auto;
  align-items: center;
  gap: 20rpx;
  padding: 18rpx 0;
  border-bottom: 2rpx solid var(--color-text-alpha-0-065);
  &:last-of-type {
    border-bottom: 0;
  }
}
.check-icon {
  width: 84rpx;
  height: 84rpx;
  border-radius: 28rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--t-s3);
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
  max-width: 360rpx;
  border-radius: var(--r-pill);
  background: var(--color-line);
  margin-top: 10rpx;
  overflow: hidden;
}
.mwt-fill {
  display: block;
  height: 100%;
  border-radius: var(--r-pill);
  background: var(--color-water);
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

/* ============ 响应式（小屏收紧） ============ */
@media (max-width: 350px) {
  .weight-num {
    font-size: 112rpx;
    letter-spacing: -6rpx;
  }
  .status-grid {
    gap: 16rpx;
  }
  .metric-card {
    padding: 24rpx 22rpx 22rpx;
  }
}
</style>
