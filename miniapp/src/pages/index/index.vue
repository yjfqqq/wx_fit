<template>
<page-meta background-text-style="dark" background-color="#F5F7F6" background-color-top="#E8F6F0" background-color-bottom="#F5F7F6" page-style="background-color:#F5F7F6"><navigation-bar title="首页" front-color="#000000" background-color="#E8F6F0" /></page-meta>
  <view class="page">
    <!-- ============ 顶部问候 + 快捷周报入口 ============ -->
    <view class="header-bar">
      <view class="header-left">
        <text class="greet-title">{{ greetTitle }}</text>
        <text class="greet-date num">{{ dateText }}</text>
      </view>
      <view class="header-action hit" hover-class="btn-hover" @click="goReport">
        <AppIcon name="report-analytics" size="26" color="var(--brand)" />
        <text class="header-action-txt">周报</text>
      </view>
    </view>

    <!-- ============ 体重主卡（Hero 仪表盘 + 手绘趋势） ============ -->
    <view class="card-panel hero">
      <view class="hero-glow" />
      <view class="card-head-row">
        <view class="card-title-group">
          <view class="icon-badge weight-bg">
            <AppIcon name="scale" size="32" color="var(--icon-weight)" />
          </view>
          <text class="card-title-txt">今日体重</text>
        </view>
        <text class="state-chip" :class="{ none: !chartPoints.length }">{{ lastWeightText }}</text>
      </view>

      <view class="hero-main">
        <view class="weight-now">
          <text class="weight-num num">{{ currentWeightText }}</text>
          <text class="weight-unit">{{ weightUnitLabel }}</text>
        </view>
        <view class="quick-log-btn hit" hover-class="primary-hover" @click="goRecord(0)">
          <AppIcon name="plus" size="24" color="var(--on-brand)" />
          <text>记体重</text>
        </view>
      </view>

      <!-- 体重趋势：canvas 手绘（1 条=单点，2 条=连线，多条=平滑曲线） -->
      <view class="chart-box" v-if="chartPoints.length">
        <canvas id="heroChart" type="2d" class="hero-canvas" />
      </view>

      <!-- 目标进度条 + 双格 KPI -->
      <view class="goal-strip" v-if="targetWeight">
        <view class="goal-line">
          <text class="goal-target num">目标 {{ targetWeight }} {{ weightUnitLabel }}</text>
          <text class="goal-pct-pill num">已完成 {{ goalPct }}%</text>
        </view>
        <view class="goal-track" role="img" :aria-label="'目标进度 ' + goalPct + '%'">
          <view class="goal-fill" :style="{ width: goalPct + '%' }" />
        </view>
        <view class="hero-strip">
          <view class="hs-item">
            <view class="hs-head">
              <view class="hs-ico-chip brand-chip">
                <AppIcon name="flag" size="20" color="var(--brand)" />
              </view>
              <text class="hs-label">距目标</text>
            </view>
            <view class="hs-val-row">
              <text class="hs-val num">{{ goalRemain.value }}</text>
              <text v-if="goalRemain.unit" class="hs-unit num" :class="goalRemain.cls">{{ goalRemain.unit }}</text>
            </view>
          </view>
          <view class="hs-sep" />
          <view class="hs-item">
            <view class="hs-head">
              <view class="hs-ico-chip" :class="monthChange.cls ? monthChange.cls + '-chip' : 'neutral-chip'">
                <AppIcon :name="monthChange.icon" :color="monthChange.cls === 'down' ? 'var(--down)' : monthChange.cls === 'up' ? 'var(--red)' : 'var(--ink-3)'" size="20" />
              </view>
              <text class="hs-label">本月变化</text>
            </view>
            <view class="hs-val-row">
              <text class="hs-val num" :class="monthChange.cls">{{ monthChange.value }}</text>
              <text v-if="monthChange.unit" class="hs-unit num" :class="monthChange.cls">{{ monthChange.unit }}</text>
            </view>
          </view>
        </view>
      </view>
      <navigator v-else url="/pages/profile/goal" class="no-goal-bar" hover-class="link-hover">
        <view class="no-goal-l">
          <AppIcon name="flag" size="28" color="var(--brand)" />
          <text class="no-goal-txt">设定减重目标，自动追踪每日进度</text>
        </view>
        <view class="no-goal-r">
          <text>去设置</text>
          <AppIcon name="chevron-right" size="24" color="var(--brand)" />
        </view>
      </navigator>
    </view>

    <!-- ============ 今日热量卡（通透留白三栏仪表盘 + 去框三列营养素） ============ -->
    <view class="card-panel energy">
      <view class="card-head-row">
        <view class="card-title-group">
          <view class="icon-badge food-bg">
            <AppIcon name="flame" size="32" color="var(--icon-food)" />
          </view>
          <text class="card-title-txt">今日热量</text>
          <text class="energy-unit-hint">千卡</text>
        </view>
        <view class="food-action-btn hit" hover-class="btn-hover" @click="goRecord(1)">
          <AppIcon name="plus" size="22" color="var(--icon-food)" />
          <text>记饮食</text>
        </view>
      </view>

      <!-- 经典三栏对称布局：饮食摄入 | 细环仪表盘(还可摄入) | 运动消耗 -->
      <view class="energy-dashboard">
        <view class="ed-side" @click="goRecord(1)">
          <text class="ed-label">饮食摄入</text>
          <text class="ed-val num">{{ intake }}</text>
        </view>

        <view
          class="ring"
          :style="ringStyle"
          role="img"
          :aria-label="'今日预算已摄入 ' + usedPct + '%，还可摄入 ' + remainingText + ' 千卡'"
        >
          <view class="ring-core">
            <text class="ring-cap" :class="{ over: isNetOver }">{{ remainingCaption }}</text>
            <text class="ring-num num" :class="{ over: isNetOver }">{{ remainingValueText }}</text>
            <text class="ring-sub num">{{ budget ? "预算 " + budget : "kcal" }}</text>
          </view>
        </view>

        <view class="ed-side" @click="goRecord(2)">
          <text class="ed-label">运动消耗</text>
          <text class="ed-val num">{{ burn }}</text>
        </view>
      </view>

      <!-- 营养构成：去灰框白底 + 宽松间距三列（蛋白质 / 碳水 / 脂肪） -->
      <view
        class="macro-grid"
        v-if="macroTargets"
        role="img"
        :aria-label="'蛋白质 ' + protein + ' 克、碳水 ' + carbs + ' 克、脂肪 ' + fat + ' 克，目标分别为 ' + macroTargets.p + '、' + macroTargets.c + '、' + macroTargets.f + ' 克'"
      >
        <view class="macro-col">
          <view class="macro-head">
            <view class="macro-dot p" />
            <text class="macro-name">蛋白质</text>
          </view>
          <view class="macro-track"><view class="macro-fill p" :style="{ width: macroProgress.p + '%' }" /></view>
          <view class="macro-val num">
            <text class="mv-cur">{{ protein }}</text>
            <text class="mv-tar">/{{ macroTargets.p }}g</text>
          </view>
        </view>

        <view class="macro-col">
          <view class="macro-head">
            <view class="macro-dot c" />
            <text class="macro-name">碳水</text>
          </view>
          <view class="macro-track"><view class="macro-fill c" :style="{ width: macroProgress.c + '%' }" /></view>
          <view class="macro-val num">
            <text class="mv-cur">{{ carbs }}</text>
            <text class="mv-tar">/{{ macroTargets.c }}g</text>
          </view>
        </view>

        <view class="macro-col">
          <view class="macro-head">
            <view class="macro-dot f" />
            <text class="macro-name">脂肪</text>
          </view>
          <view class="macro-track"><view class="macro-fill f" :style="{ width: macroProgress.f + '%' }" /></view>
          <view class="macro-val num">
            <text class="mv-cur">{{ fat }}</text>
            <text class="mv-tar">/{{ macroTargets.f }}g</text>
          </view>
        </view>
      </view>
    </view>

    <!-- ============ 步数 + 饮水 并排双卡 ============ -->
    <view class="status-grid">
      <!-- 微信步数 -->
      <view class="metric-card steps-card" hover-class="mcard-hover" @click="onStepsTap">
        <view class="m-head">
          <view class="m-title">
            <view class="icon-badge exercise-bg">
              <AppIcon name="shoe" size="32" color="var(--icon-exercise)" />
            </view>
            <text class="mt-b">步数</text>
          </view>
          <view class="cfg-btn hit" hover-class="cfg-hover" @click.stop="openStepSheet">
            <AppIcon name="target" size="26" color="var(--ink-3)" />
          </view>
        </view>

        <view class="step-core">
          <view class="step-ring-clip">
            <view class="step-ring" :style="stepRingStyle">
              <view class="step-ring-in" />
            </view>
            <view class="sr-center">
              <view class="sr-halo">
                <AppIcon name="run" size="38" color="var(--icon-exercise)" />
              </view>
            </view>
          </view>
          <text class="sr-num num">{{ stepsDisplay }}</text>
          <view class="sr-sub num">
            <text>{{ stepsKm }} km</text>
            <text class="sr-sep">·</text>
            <text>{{ stepsKcal }} kcal</text>
          </view>
        </view>

        <view class="metric-cta step-cta">
          <AppIcon name="refresh" size="24" color="var(--icon-exercise)" />
          <text>{{ stepsTip }}</text>
        </view>
      </view>

      <!-- 饮水（本地记录不上云） -->
      <view class="metric-card water-card">
        <view class="m-head">
          <view class="m-title">
            <view class="icon-badge water-bg">
              <AppIcon name="drop" size="32" color="var(--icon-water)" />
            </view>
            <text class="mt-b">饮水</text>
          </view>
          <view class="cfg-btn hit" hover-class="cfg-hover" @click="openWaterSheet">
            <AppIcon name="settings" size="26" color="var(--ink-3)" />
          </view>
        </view>

        <view class="water-core">
          <view class="cup">
            <view class="cup-glass">
              <!-- 波峰会向上高出水面线，水量为 0 时不渲染避免杯底露出假水位 -->
              <view
                v-if="waterPct > 0"
                class="cup-wave"
                :style="{ top: `calc(${100 - waterFillHeight}% - 12rpx)` }"
              />
              <view class="cup-fill" :style="{ height: waterFillHeight + '%' }">
                <text v-if="waterPct >= 22" class="cf-pct num">{{ waterPct }}%</text>
              </view>
            </view>
          </view>
          <view class="water-hero">
            <view class="wh-cup-num">
              <text class="wh-cups-b num">{{ waterCups }}</text>
              <text class="wh-cups-s">杯</text>
            </view>
            <text class="wh-ml-sub num">{{ waterMl }}/{{ waterGoal }}ml</text>
          </view>
        </view>

        <view class="metric-cta water-cta hit" hover-class="wa-hover" @click="addWater">
          <AppIcon name="plus" size="24" color="var(--on-brand)" />
          <text class="num">喝一杯 {{ waterCup }}ml</text>
        </view>
      </view>
    </view>

    <!-- ============ 今日打卡 ============ -->
    <view class="card-panel today-check">
      <view class="card-head-row tc-head">
        <view class="card-title-group">
          <view class="icon-badge weight-bg">
            <AppIcon name="calendar-stats" size="32" color="var(--brand)" />
          </view>
          <text class="card-title-txt">今日打卡</text>
        </view>
        <view class="tc-progress-pill num" :class="{ all: checkDoneCount === checkRows.length }">
          <text>已完成 {{ checkDoneCount }}/{{ checkRows.length }}</text>
        </view>
      </view>

      <view class="check-list">
        <view
          class="check-row"
          v-for="r in checkRows"
          :key="r.key"
          hover-class="row-hover"
          @click="r.tap"
        >
          <view class="check-icon" :class="'tone-' + r.key">
            <AppIcon :name="r.icon" size="40" :variant="r.iconVar" />
          </view>
          <view class="check-copy">
            <text class="cc-b">{{ r.title }}</text>
            <text class="cc-s">{{ r.desc }}</text>
            <view class="mini-water-track" v-if="r.trackPct != null">
              <view class="mwt-fill" :style="{ width: r.trackPct + '%' }" />
            </view>
          </view>
          <view
            class="check-status"
            :class="{ done: r.done }"
            :style="r.done
              ? { color: `var(--color-${r.key === 'meal' ? 'food' : r.key})`, backgroundColor: `var(--color-${r.key === 'meal' ? 'food' : r.key}-soft)` }
              : {}"
          >
            <text>{{ r.statusText }}</text>
          </view>
        </view>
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
const remainingNum = computed(() => {
  if (!budget.value) return null;
  // 剩余 = 预算 − 已摄入 + 已消耗（消耗含微信步数），与右侧「运动消耗」同口径
  return budget.value - intake.value + burn.value;
});
const isNetOver = computed(() => remainingNum.value != null && remainingNum.value < 0);
const remainingText = computed(() => {
  if (remainingNum.value == null) return "--";
  return remainingNum.value >= 0 ? String(remainingNum.value) : "超 " + Math.abs(remainingNum.value);
});
const remainingCaption = computed(() => (isNetOver.value ? "已超预算" : "还可摄入"));
const remainingValueText = computed(() => {
  if (remainingNum.value == null) return "--";
  return String(Math.abs(remainingNum.value));
});
const isOver = computed(() => !!budget.value && intake.value > budget.value);
// 已使用（净口径）：（已摄入 − 已消耗）/ 预算，消耗含微信步数；下限 0，不为负
const usedPct = computed(() => {
  if (!budget.value) return 0;
  return Math.max(0, Math.round(((intake.value - burn.value) / budget.value) * 100));
});

const ringStyle = computed(() => {
  // 超预算时圆环直接画满（≥100% 即整圈），文字仍显示真实数值
  const pct = budget.value
    ? Math.min(Math.max((intake.value - burn.value) / budget.value, 0), 1) * 100
    : 0;
  // 正常能量圆环为饮食橙，净超预算转为珊瑚红提醒
  const color = isNetOver.value ? T.danger : T.iconFood;
  return {
    background: `conic-gradient(${color} ${pct}%, #EEF2F0 ${pct}%)`,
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
function goReport() {
  uni.navigateTo({ url: "/pages/report/report" });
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
const CHART_HALO = alpha(T.brand600, 0.18);
const CHART_FILL_TOP = alpha(T.brand600, 0.22);
const CHART_FILL_BOTTOM = alpha(T.brand600, 0.01);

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
      const h = f.height || 120;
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
      const padLeft = 18;
      const padRight = 18;
      const padTop = 22;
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
      const pad = (max - min) * 0.18;
      min -= pad;
      max += pad;

      const xs =
        n === 1
          ? [padLeft + plotW / 2]
          : vals.map((_, i) => padLeft + (plotW * i) / (n - 1));
      const ys = vals.map((v) => padTop + ((max - v) / (max - min)) * plotH);

      const AXIS = T.grid;
      const LABEL = T.ink3;

      // 1. 轻柔虚线参考线（中线 + 顶线），增加图表层次
      ctx.save();
      ctx.strokeStyle = AXIS;
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 4]);
      const midY = padTop + plotH * 0.5;
      ctx.beginPath();
      ctx.moveTo(padLeft, midY);
      ctx.lineTo(w - padRight, midY);
      ctx.stroke();
      ctx.restore();

      // 2. x 轴底线
      ctx.strokeStyle = AXIS;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(padLeft, axisY + 0.5);
      ctx.lineTo(w - padRight, axisY + 0.5);
      ctx.stroke();

      // 平滑曲线：相邻两点中点作控制点的三次贝塞尔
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

      // 3. 渐变面积（≥2 点）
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

      // 4. 描边曲线
      if (n > 1) {
        tracePath();
        ctx.strokeStyle = CHART_STROKE;
        ctx.lineWidth = 2.6;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.stroke();
      }

      // 5. 数据点（历史白心绿环，末点柔和光晕实心）+ 数值 + 日期
      ctx.textAlign = "center";
      for (let i = 0; i < n; i++) {
        const isLast = i === n - 1;
        if (isLast) {
          ctx.beginPath();
          ctx.arc(xs[i], ys[i], 8, 0, Math.PI * 2);
          ctx.fillStyle = CHART_HALO;
          ctx.fill();

          ctx.beginPath();
          ctx.arc(xs[i], ys[i], 4.5, 0, Math.PI * 2);
          ctx.fillStyle = "#FFFFFF";
          ctx.fill();

          ctx.beginPath();
          ctx.arc(xs[i], ys[i], 3.2, 0, Math.PI * 2);
          ctx.fillStyle = CHART_END;
          ctx.fill();
        } else {
          ctx.beginPath();
          ctx.arc(xs[i], ys[i], 3.2, 0, Math.PI * 2);
          ctx.fillStyle = "#FFFFFF";
          ctx.fill();
          ctx.lineWidth = 2;
          ctx.strokeStyle = CHART_STROKE;
          ctx.stroke();
        }

        // 数值标签
        ctx.font = isLast ? "bold 12px sans-serif" : "11px sans-serif";
        ctx.textBaseline = "bottom";
        ctx.fillStyle = isLast ? CHART_END : T.ink2;
        if (isLast && n > 1) {
          ctx.textAlign = "right";
          ctx.fillText(vals[i].toFixed(1), Math.min(xs[i] + 10, w - 4), ys[i] - 8);
          ctx.textAlign = "center";
        } else {
          ctx.fillText(vals[i].toFixed(1), xs[i], ys[i] - 7);
        }

        // 日期刻度
        ctx.font = "11px sans-serif";
        ctx.textBaseline = "top";
        ctx.fillStyle = isLast ? T.ink2 : LABEL;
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

const stepsDisplay = computed(() => {
  if (steps.value == null) return "--";
  return String(steps.value).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
});
const stepsKm = computed(() => {
  if (steps.value == null) return "--";
  return ((steps.value * 0.7) / 1000).toFixed(1);
});
// 底部轻提示：同步中给反馈；未授权引导授权；其余常规引导点击同步
const stepsTip = computed(() => {
  if (stepsSyncing.value) return "同步中…";
  if (steps.value === null && stepsDenied.value) return "授权步数";
  return "同步步数";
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
      title: "今日饮食",
      desc:
        s && s.meal_count > 0
          ? `今日摄入 ${intake.value} kcal`
          : "还没有饮食记录 · 点按补充",
      done: !!(s && s.meal_count > 0),
      recordedLabel: `${s?.meal_count || 0} 条记录`,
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
    statusText: r.done ? (r.recordedLabel || "已记录") : r.pendingLabel,
  }));
});
const checkDoneCount = computed(() => checkRows.value.filter((r) => r.done).length);

</script>

<style scoped lang="scss">
/* ============================================================
   首页主视觉：主流健康/减脂小程序风格（轻盈薄荷氛围渐变 + 精炼白卡）
   ============================================================ */
.page {
  /* ---- 本地语义别名 ---- */
  --t-bg: #f5f7f6;
  --t-surface: var(--surface);
  --t-s3: var(--color-surface-soft);
  --t-ink: var(--ink);
  --t-ink-2: var(--ink-2);
  --t-ink-3: var(--ink-3);
  --t-line: var(--line);

  /* ---- 品牌与功能色 ---- */
  --t-g50: var(--brand-tint);
  --t-g300: var(--brand-400);
  --t-g600: var(--brand-600);
  --t-g700: var(--brand-700);
  --t-g800: var(--brand-700);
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
  --down: var(--brand-600);
  --red: var(--danger);

  /* 卡片规范（主流小程序 32rpx 精致圆角 + 柔和浮起阴影） */
  --home-r: 32rpx;
  --home-r-inner: 22rpx;
  --home-gap: 24rpx;
  --home-pad: 28rpx;
  --home-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);

  background: linear-gradient(180deg, #e8f6f0 0%, #f1f8f5 220rpx, #f5f7f6 440rpx);
  padding: 10rpx 28rpx calc(156rpx + env(safe-area-inset-bottom));
  min-height: 100vh;
  box-sizing: border-box;
}
.num {
  font-variant-numeric: tabular-nums;
}

/* ============ 顶部问候 + 快捷周报 ============ */
.header-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
  padding: 14rpx 6rpx 28rpx;
}
.header-left {
  display: flex;
  flex-direction: column;
  gap: 4rpx;
  min-width: 0;
}
.greet-title {
  font-size: 34rpx;
  font-weight: 700;
  letter-spacing: -0.3rpx;
  color: var(--t-ink);
  line-height: 1.3;
}
.greet-date {
  font-size: 24rpx;
  font-weight: 400;
  color: var(--t-ink-2);
  line-height: 1.3;
}
.header-action {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  gap: 8rpx;
  height: 64rpx;
  padding: 0 24rpx;
  border-radius: var(--r-pill);
  background: rgba(255, 255, 255, 0.88);
  border: 1rpx solid rgba(49, 164, 124, 0.14);
  box-shadow: 0 4rpx 14rpx rgba(24, 33, 30, 0.05);
}
.header-action-txt {
  font-size: 24rpx;
  font-weight: 600;
  color: var(--brand-700);
}
.btn-hover {
  opacity: 0.78;
  transform: scale(0.97);
}
.primary-hover {
  opacity: 0.88;
  transform: scale(0.97);
}
.link-hover {
  opacity: 0.72;
}

/* ============ 通用卡片容器 & 头部 ============ */
.card-panel {
  position: relative;
  overflow: hidden;
  border-radius: var(--home-r);
  background: var(--t-surface);
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  box-shadow: var(--home-shadow);
  padding: var(--home-pad);
  box-sizing: border-box;
}
.card-panel + .card-panel {
  margin-top: var(--home-gap);
}
.card-head-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  position: relative;
  z-index: 2;
}
.card-title-group {
  display: flex;
  align-items: center;
  gap: 12rpx;
  min-width: 0;
}
.card-title-txt {
  font-size: 30rpx;
  font-weight: 700;
  letter-spacing: -0.2rpx;
  color: var(--t-ink);
  white-space: nowrap;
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
  &.weight-bg {
    background: linear-gradient(145deg, #dff6ec 0%, #f1fbf7 100%);
    border: 1rpx solid rgba(49, 164, 124, 0.14);
  }
  &.food-bg {
    background: linear-gradient(145deg, #ffe8d6 0%, #fff6ef 100%);
    border: 1rpx solid rgba(245, 155, 97, 0.18);
  }
  &.exercise-bg {
    background: linear-gradient(145deg, #e0edfe 0%, #f2f7ff 100%);
    border: 1rpx solid rgba(98, 157, 242, 0.18);
  }
  &.water-bg {
    background: linear-gradient(145deg, #ddf4f8 0%, #f0fafc 100%);
    border: 1rpx solid rgba(72, 183, 200, 0.18);
  }
}

/* ============ Hero · 体重主卡 ============ */
.hero-glow {
  position: absolute;
  top: -80rpx;
  right: -60rpx;
  width: 280rpx;
  height: 280rpx;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(49, 164, 124, 0.1) 0%, rgba(49, 164, 124, 0) 72%);
  pointer-events: none;
  z-index: 1;
}
.state-chip {
  font-size: 22rpx;
  font-weight: 600;
  color: var(--t-g700);
  background: var(--color-primary-pale);
  padding: 6rpx 16rpx;
  border-radius: var(--r-pill);
  white-space: nowrap;
  flex-shrink: 0;
  &.none {
    color: var(--t-ink-3);
    background: var(--color-surface-soft);
  }
}
.hero-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
  margin-top: 22rpx;
  position: relative;
  z-index: 2;
}
.weight-now {
  display: flex;
  align-items: baseline;
  gap: 8rpx;
}
.weight-num {
  font-size: 68rpx;
  line-height: 1.02;
  letter-spacing: -1.5rpx;
  font-weight: 800;
  color: var(--t-ink);
}
.weight-unit {
  font-size: 26rpx;
  font-weight: 500;
  color: var(--t-ink-3);
}
.quick-log-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6rpx;
  height: 64rpx;
  padding: 0 26rpx;
  border-radius: var(--r-pill);
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: var(--on-brand);
  font-size: 26rpx;
  font-weight: 600;
  box-shadow: 0 10rpx 22rpx rgba(49, 164, 124, 0.26);
  flex-shrink: 0;
}
.chart-box {
  height: 236rpx;
  margin: 22rpx -4rpx 0;
  position: relative;
  z-index: 2;
  overflow: hidden;
}
.hero-canvas {
  width: 100%;
  height: 100%;
}
.goal-strip {
  margin-top: 20rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid var(--t-line);
  position: relative;
  z-index: 2;
}
.goal-line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
}
.goal-target {
  font-size: 26rpx;
  font-weight: 500;
  color: var(--t-ink-2);
}
.goal-pct-pill {
  font-size: 22rpx;
  font-weight: 600;
  color: var(--t-g700);
  background: var(--color-primary-pale);
  padding: 6rpx 16rpx;
  border-radius: var(--r-pill);
}
.goal-track {
  height: 12rpx;
  border-radius: var(--r-pill);
  background: #edf2ef;
  overflow: hidden;
  margin-top: 14rpx;
}
.goal-fill {
  height: 100%;
  border-radius: var(--r-pill);
  background: linear-gradient(90deg, #5ec9a4 0%, #2a9d76 100%);
  transition: width var(--d-base) var(--e-out);
}
/* 双格 KPI：距目标 | 本月变化 */
.hero-strip {
  display: flex;
  align-items: center;
  margin-top: 18rpx;
  padding: 18rpx 20rpx;
  border-radius: var(--home-r-inner);
  background: #f6f9f8;
  position: relative;
  z-index: 2;
}
.hs-item {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6rpx;
}
.hs-head {
  display: flex;
  align-items: center;
  gap: 8rpx;
}
.hs-ico-chip {
  width: 34rpx;
  height: 34rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  &.brand-chip,
  &.down-chip {
    background: var(--color-primary-soft);
  }
  &.up-chip {
    background: var(--color-danger-soft);
  }
  &.neutral-chip {
    background: #e9efec;
  }
}
.hs-label {
  font-size: 24rpx;
  color: var(--t-ink-3);
  font-weight: 500;
}
.hs-val-row {
  display: flex;
  align-items: baseline;
  gap: 4rpx;
}
.hs-val {
  font-size: 32rpx;
  font-weight: 700;
  color: var(--t-ink);
  white-space: nowrap;
  &.down {
    color: var(--down);
  }
  &.up {
    color: var(--red);
  }
}
.hs-unit {
  font-size: 24rpx;
  font-weight: 500;
  color: var(--t-ink-2);
  white-space: nowrap;
  &.down {
    color: var(--down);
  }
  &.up {
    color: var(--red);
  }
}
.hs-sep {
  width: 2rpx;
  height: 44rpx;
  background: #e4eae7;
  margin: 0 12rpx;
  flex-shrink: 0;
}
.no-goal-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-top: 22rpx;
  padding: 20rpx 22rpx;
  border-radius: var(--home-r-inner);
  background: var(--color-primary-pale);
  position: relative;
  z-index: 2;
}
.no-goal-l {
  display: flex;
  align-items: center;
  gap: 10rpx;
  min-width: 0;
}
.no-goal-txt {
  font-size: 24rpx;
  font-weight: 600;
  color: var(--t-ink-2);
}
.no-goal-r {
  display: inline-flex;
  align-items: center;
  gap: 2rpx;
  flex-shrink: 0;
  font-size: 24rpx;
  font-weight: 700;
  color: var(--brand);
}

/* ============ 今日热量卡（通透留白三栏仪表盘 + 去框三列营养素） ============ */
.energy {
  margin-top: var(--home-gap);
  padding: 32rpx 32rpx 30rpx;
}
.energy-unit-hint {
  font-size: 24rpx;
  font-weight: 400;
  color: var(--t-ink-3);
  margin-left: -2rpx;
}
.food-action-btn {
  display: inline-flex;
  align-items: center;
  gap: 6rpx;
  height: 56rpx;
  padding: 0 22rpx;
  border-radius: var(--r-pill);
  background: var(--color-food-soft);
  color: var(--icon-food);
  font-size: 24rpx;
  font-weight: 600;
  flex-shrink: 0;
}
.energy-dashboard {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-top: 38rpx;
  padding: 6rpx 10rpx 8rpx;
}
.ed-side {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10rpx;
}
.ed-label {
  font-size: 24rpx;
  font-weight: 500;
  color: var(--t-ink-3);
}
.ed-val {
  font-size: 36rpx;
  line-height: 1.08;
  font-weight: 700;
  color: var(--t-ink);
  letter-spacing: -0.4rpx;
}
.ring {
  width: 216rpx;
  height: 216rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  position: relative;
  &::before {
    content: "";
    position: absolute;
    inset: 13rpx;
    border-radius: 50%;
    background: var(--surface);
  }
}
.ring-core {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
}
.ring-cap {
  font-size: 24rpx;
  font-weight: 500;
  color: var(--t-ink-3);
  &.over {
    color: var(--danger);
  }
}
.ring-num {
  font-size: 48rpx;
  line-height: 1.08;
  letter-spacing: -1.2rpx;
  font-weight: 800;
  color: var(--t-ink);
  margin-top: 6rpx;
  &.over {
    color: var(--danger);
  }
}
.ring-sub {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--t-ink-3);
  margin-top: 6rpx;
}

/* 三列营养素：去掉灰底套娃，白底轻分割线 + 宽松列间距 */
.macro-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 36rpx;
  margin-top: 36rpx;
  padding: 28rpx 8rpx 2rpx;
  border-top: 1rpx solid var(--t-line);
}
.macro-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 0;
}
.macro-head {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
}
.macro-dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  flex-shrink: 0;
  &.p {
    background: var(--color-protein);
    box-shadow: 0 0 0 4rpx rgba(108, 143, 240, 0.16);
  }
  &.c {
    background: var(--color-carb);
    box-shadow: 0 0 0 4rpx rgba(242, 184, 79, 0.18);
  }
  &.f {
    background: var(--color-fat);
    box-shadow: 0 0 0 4rpx rgba(231, 127, 168, 0.16);
  }
}
.macro-name {
  font-size: 24rpx;
  font-weight: 600;
  color: var(--t-ink-2);
}
.macro-track {
  width: 100%;
  height: 10rpx;
  border-radius: var(--r-pill);
  background: #edf2ef;
  overflow: hidden;
  margin: 14rpx 0 12rpx;
}
.macro-fill {
  height: 100%;
  border-radius: var(--r-pill);
  transition: width var(--d-base) var(--e-out);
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
.macro-val {
  display: flex;
  align-items: baseline;
  justify-content: center;
  white-space: nowrap;
}
.mv-cur {
  font-size: 26rpx;
  font-weight: 700;
  color: var(--t-ink);
}
.mv-tar {
  font-size: 22rpx;
  font-weight: 400;
  color: var(--t-ink-3);
}

/* ============ 步数 + 饮水 并排双卡 ============ */
.status-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20rpx;
  margin-top: var(--home-gap);
}
.metric-card {
  min-width: 0;
  min-height: 368rpx;
  padding: 24rpx;
  border-radius: var(--home-r);
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  box-shadow: var(--home-shadow);
  background: var(--t-surface);
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
}
.mcard-hover {
  opacity: 0.94;
  transform: scale(0.985);
}
.m-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12rpx;
  position: relative;
  z-index: 2;
}
.m-title {
  display: flex;
  align-items: center;
  gap: 10rpx;
  min-width: 0;
}
.mt-b {
  font-size: 30rpx;
  letter-spacing: -0.2rpx;
  color: var(--t-ink);
  font-weight: 700;
  white-space: nowrap;
}
.cfg-btn {
  width: 48rpx;
  height: 48rpx;
  border-radius: 50%;
  background: #f4f7f6;
  border: 1rpx solid rgba(24, 33, 30, 0.04);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  position: relative;
  box-sizing: border-box;
}
.cfg-hover {
  opacity: 0.7;
}

/* 步数卡 */
.step-core {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  margin-top: 12rpx;
}
.step-ring-clip {
  position: relative;
  width: 204rpx;
  height: 112rpx;
  overflow: hidden;
}
.step-ring {
  position: absolute;
  top: 0;
  left: 0;
  width: 204rpx;
  height: 204rpx;
  border-radius: 50%;
}
.step-ring-in {
  position: absolute;
  inset: 18rpx;
  border-radius: 50%;
  background: var(--t-surface);
}
.sr-center {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 4rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
.sr-halo {
  width: 68rpx;
  height: 68rpx;
  border-radius: 50%;
  background: linear-gradient(145deg, #e7f1fe 0%, #f5f9ff 100%);
  border: 1rpx solid rgba(98, 157, 242, 0.16);
  box-shadow: 0 6rpx 16rpx rgba(98, 157, 242, 0.15);
  display: flex;
  align-items: center;
  justify-content: center;
}
.sr-num {
  margin-top: 8rpx;
  font-size: 44rpx;
  line-height: 1.06;
  letter-spacing: -1rpx;
  font-weight: 800;
  color: var(--t-ink);
  white-space: nowrap;
  text-align: center;
}
.sr-sub {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6rpx;
  margin-top: 8rpx;
  font-size: 23rpx;
  font-weight: 400;
  color: var(--t-ink-3);
  white-space: nowrap;
}
.sr-sep {
  opacity: 0.5;
}

/* 饮水卡 */
.water-core {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 18rpx;
  margin-top: 16rpx;
  position: relative;
  z-index: 2;
}
.cup {
  flex-shrink: 0;
  display: flex;
  justify-content: center;
}
.cup-glass {
  width: 88rpx;
  height: 136rpx;
  border: 5rpx solid var(--color-water);
  border-top-width: 4rpx;
  border-radius: 14rpx 14rpx 28rpx 28rpx;
  overflow: hidden;
  position: relative;
  background: #f5fcfd;
}
.cup-fill {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(180deg, #56c5d6 0%, #3aaec1 100%);
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: height var(--d-slow) var(--e-out);
}
.cf-pct {
  position: relative;
  z-index: 2;
  font-size: 22rpx;
  font-weight: 700;
  color: var(--on-brand);
}
.cup-wave {
  position: absolute;
  left: -64rpx;
  width: 216rpx;
  height: 216rpx;
  border-radius: 42%;
  background: #56c5d6;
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
  align-items: flex-start;
  gap: 8rpx;
}
.wh-cup-num {
  display: flex;
  align-items: baseline;
  gap: 6rpx;
}
.wh-cups-b {
  font-size: 44rpx;
  line-height: 1.06;
  font-weight: 800;
  color: var(--t-ink);
  letter-spacing: -1rpx;
}
.wh-cups-s {
  font-size: 24rpx;
  color: var(--t-ink-3);
  font-weight: 500;
}
.wh-ml-sub {
  font-size: 23rpx;
  font-weight: 400;
  color: var(--t-ink-3);
  white-space: nowrap;
}

/* 双卡底部对称操作栏 */
.metric-cta {
  margin-top: 20rpx;
  width: 100%;
  height: 68rpx;
  border-radius: 20rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  font-size: 25rpx;
  font-weight: 600;
  position: relative;
  z-index: 2;
  box-sizing: border-box;
}
.step-cta {
  background: var(--color-exercise-soft);
  color: var(--icon-exercise);
}
.water-cta {
  background: linear-gradient(135deg, #4bc0d2 0%, #33a3b6 100%);
  color: var(--on-brand);
  box-shadow: 0 8rpx 18rpx rgba(72, 183, 200, 0.24);
}
.wa-hover {
  opacity: 0.88;
  transform: scale(0.975);
}

/* ============ 饮水 / 步数 底部弹层 ============ */
.sheet-mask {
  position: fixed;
  inset: 0;
  background: var(--color-text-alpha-0-45);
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
  border-radius: 36rpx 36rpx 0 0;
  padding: 16rpx 32rpx calc(40rpx + env(safe-area-inset-bottom));
  box-shadow: 0 -16rpx 48rpx var(--color-text-alpha-0-14);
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
  width: 72rpx;
  height: 8rpx;
  border-radius: var(--r-pill);
  background: var(--line-strong);
  margin: 6rpx auto 18rpx;
  flex-shrink: 0;
}
.sheet-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 20rpx;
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
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  background: var(--t-s3);
  display: flex;
  align-items: center;
  justify-content: center;
}
.sc-x {
  font-size: 24rpx;
  color: var(--t-ink-2);
}
.cfg-block + .cfg-block {
  margin-top: 28rpx;
}
.cfg-label {
  display: block;
  font-size: 24rpx;
  color: var(--t-ink-2);
  font-weight: 600;
  margin-bottom: 14rpx;
}
.cfg-options {
  display: flex;
  gap: 14rpx;
  flex-wrap: wrap;
}
.cfg-opt {
  height: 70rpx;
  padding: 0 32rpx;
  border-radius: 18rpx;
  background: var(--t-s3);
  color: var(--t-ink-2);
  font-size: 26rpx;
  font-weight: 700;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all var(--d-fast) var(--e-out);
  &.active {
    background: var(--brand);
    color: var(--on-brand);
    box-shadow: 0 6rpx 16rpx var(--color-primary-alpha-0-22);
  }
}
.sheet-save {
  margin-top: 36rpx;
  height: 88rpx;
  border-radius: 24rpx;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: var(--on-brand);
  font-size: 28rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 10rpx 24rpx var(--color-primary-alpha-0-24);
}
.save-hover {
  opacity: 0.88;
  transform: scale(0.985);
}

/* ---- 自定义输入 ---- */
.step-input-row {
  display: flex;
  align-items: center;
  gap: 14rpx;
}
.step-input {
  flex: 1;
  height: 76rpx;
  padding: 0 24rpx;
  border-radius: 18rpx;
  background: var(--t-s3);
  font-size: 28rpx;
  font-weight: 700;
  color: var(--t-ink);
}
.step-input-unit {
  flex-shrink: 0;
  font-size: 24rpx;
  font-weight: 600;
  color: var(--t-ink-3);
}
.step-tip {
  display: block;
  margin-top: 12rpx;
  font-size: 22rpx;
  color: var(--t-ink-3);
}
.cup-input-row {
  margin-top: 16rpx;
}

/* ---- 饮水弹层：设置 / 记录 分段 ---- */
.ws-tabs {
  display: flex;
  gap: 8rpx;
  padding: 6rpx;
  border-radius: 20rpx;
  background: var(--t-s3);
  margin-bottom: 26rpx;
}
.ws-tab {
  flex: 1;
  height: 64rpx;
  border-radius: 16rpx;
  font-size: 26rpx;
  font-weight: 700;
  color: var(--t-ink-3);
  display: flex;
  align-items: center;
  justify-content: center;
  &.on {
    background: var(--t-surface);
    color: var(--t-az600);
    box-shadow: 0 4rpx 12rpx var(--color-text-alpha-0-06);
  }
}

/* ---- 月历（按天看饮水量） ---- */
.wcal {
  border-radius: 24rpx;
  background: var(--t-s3);
  padding: 20rpx 18rpx 18rpx;
}
.wcal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.wcal-nav {
  width: 60rpx;
  height: 60rpx;
  border-radius: 50%;
  font-size: 36rpx;
  color: var(--t-ink-2);
  display: flex;
  align-items: center;
  justify-content: center;
}
.wcal-title {
  font-size: 28rpx;
  font-weight: 700;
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
  font-weight: 600;
}
.wcal-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 8rpx;
  margin-top: 12rpx;
}
.wcal-cell {
  height: 64rpx;
  border-radius: 16rpx;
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
  font-weight: 700;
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
  margin-top: 26rpx;
}
.wlog-date {
  font-size: 28rpx;
  font-weight: 700;
  color: var(--t-ink);
}
.wlog-sum {
  font-size: 24rpx;
  font-weight: 700;
  color: var(--t-az600);
}
.wlog-list {
  margin-top: 14rpx;
}
.wlog-item {
  display: flex;
  align-items: center;
  gap: 14rpx;
  height: 80rpx;
  padding-right: 8rpx;
  border-radius: 18rpx;
  background: var(--t-s3);
  margin-bottom: 12rpx;
}
.wli-dot {
  width: 14rpx;
  height: 14rpx;
  border-radius: 50%;
  background: var(--t-az400);
  margin: 0 6rpx 0 18rpx;
  flex-shrink: 0;
}
.wli-ml {
  font-size: 28rpx;
  font-weight: 700;
  color: var(--t-ink);
}
.wli-t {
  flex: 1;
  font-size: 22rpx;
  font-weight: 500;
  color: var(--t-ink-3);
}
.wli-del {
  width: 60rpx;
  height: 60rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.wlog-empty {
  padding: 40rpx 0;
  text-align: center;
  font-size: 24rpx;
  color: var(--t-ink-3);
}

/* ============ 今日打卡 ============ */
.today-check {
  margin-top: var(--home-gap);
  padding-bottom: 12rpx;
}
.tc-head {
  padding-bottom: 14rpx;
}
.tc-progress-pill {
  font-size: 23rpx;
  font-weight: 600;
  color: var(--t-ink-2);
  background: var(--color-surface-soft);
  padding: 6rpx 18rpx;
  border-radius: var(--r-pill);
  &.all {
    color: var(--brand-700);
    background: var(--color-primary-soft);
  }
}
.check-list {
  display: flex;
  flex-direction: column;
}
.row-hover {
  opacity: 0.82;
}
.check-row {
  width: 100%;
  display: grid;
  grid-template-columns: 76rpx minmax(0, 1fr) auto;
  align-items: center;
  gap: 20rpx;
  padding: 20rpx 0;
  position: relative;
  &::after {
    content: "";
    position: absolute;
    left: 96rpx;
    right: 0;
    bottom: 0;
    height: 1rpx;
    background: var(--t-line);
  }
  &:last-of-type::after {
    display: none;
  }
}
.check-icon {
  width: 76rpx;
  height: 76rpx;
  border-radius: 24rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  box-shadow: inset 0 2rpx 4rpx rgba(255, 255, 255, 0.85);
  &.tone-meal {
    background: linear-gradient(145deg, #ffe8d6 0%, #fff6ef 100%);
    border: 1rpx solid rgba(245, 155, 97, 0.18);
  }
  &.tone-water {
    background: linear-gradient(145deg, #ddf4f8 0%, #f0fafc 100%);
    border: 1rpx solid rgba(72, 183, 200, 0.18);
  }
  &.tone-weight {
    background: linear-gradient(145deg, #dff6ec 0%, #f1fbf7 100%);
    border: 1rpx solid rgba(49, 164, 124, 0.14);
  }
  &.tone-exercise {
    background: linear-gradient(145deg, #e0edfe 0%, #f2f7ff 100%);
    border: 1rpx solid rgba(98, 157, 242, 0.18);
  }
}
.check-copy {
  min-width: 0;
}
.cc-b {
  display: block;
  font-size: 28rpx;
  color: var(--t-ink);
  font-weight: 600;
  line-height: 1.35;
}
.cc-s {
  display: block;
  margin-top: 4rpx;
  font-size: 24rpx;
  color: var(--t-ink-3);
  font-weight: 400;
  line-height: 1.4;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.mini-water-track {
  display: block;
  height: 8rpx;
  max-width: 300rpx;
  border-radius: var(--r-pill);
  background: #eaf1ef;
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
  padding: 10rpx 22rpx;
  border-radius: var(--r-pill);
  text-align: center;
  font-size: 24rpx;
  font-weight: 600;
  white-space: nowrap;
  background: var(--color-surface-soft);
  color: var(--t-ink-2);
}

/* ============ 响应式（小屏收紧） ============ */
@media (max-width: 350px) {
  .page {
    padding-left: 22rpx;
    padding-right: 22rpx;
  }
  .weight-num {
    font-size: 60rpx;
  }
  .ring {
    width: 192rpx;
    height: 192rpx;
    &::before {
      inset: 12rpx;
    }
  }
  .ring-num {
    font-size: 42rpx;
  }
  .sr-num,
  .wh-cups-b {
    font-size: 40rpx;
  }
  .macro-grid {
    gap: 24rpx;
  }
  .status-grid {
    gap: 16rpx;
  }
  .metric-card {
    padding: 20rpx;
  }
}
</style>
