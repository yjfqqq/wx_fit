<template>
<page-meta background-text-style="dark" background-color="#F1F3F9" background-color-top="#F1F3F9" background-color-bottom="#F1F3F9" page-style="background-color:#F1F3F9"><navigation-bar title="记录" front-color="#000000" background-color="#F1F3F9" /></page-meta>
  <view class="page">
    <!-- ============ 分段切换 ============ -->
    <view class="tabs" role="tablist" aria-label="记录类型">
      <view
        v-for="(t, i) in tabs"
        :key="i"
        class="tab"
        :class="{ on: current === i }"
        role="tab"
        :aria-selected="current === i"
        @click="current = i"
      >
        <text>{{ t }}</text>
      </view>
    </view>

    <!-- 日期切换：胶囊样式（运动 tab；饮食 tab 的日期胶囊已收进「饮食摄入」卡内） -->
    <view class="date-bar" v-if="current === 2">
      <view class="date-pill">
        <view class="d-arrow hit" aria-label="前一天" @click="shiftDay(-1)">
          <view class="tri tri-left" />
        </view>
        <text class="date-pill-txt num" @click="openCal">{{ dateMainText }}</text>
        <view class="d-arrow hit" :class="{ dim: isToday }" aria-label="后一天" @click="shiftDay(1)">
          <view class="tri tri-right" />
        </view>
      </view>
    </view>

    <!-- ============ 体重（按 v8 设计稿全量重写：选日期 → 选体重 → 保存 → 趋势/历史） ============ -->
    <view v-if="current === 0" class="panel">
      <!-- 记录体重卡 -->
      <view class="wc-card">
        <view class="wc-head">
          <view class="wc-title-wrap">
            <AppIcon name="scale" size="38" variant="green" />
            <text class="wc-title">记录体重</text>
          </view>
          <!-- 日期胶囊（侧边）：实心三角切日，点日期弹日历 -->
          <view class="date-pill sm">
            <view class="d-arrow hit" aria-label="前一天" @click="shiftDay(-1)">
              <view class="tri tri-left" />
            </view>
            <text class="date-pill-txt num" @click="openCal">{{ dateMainText }}</text>
            <view class="d-arrow hit" :class="{ dim: isToday }" aria-label="后一天" @click="shiftDay(1)">
              <view class="tri tri-right" />
            </view>
          </view>
        </view>

        <!-- 大数字体重：拖刻度尺实时更新，点击数字可直接键入 -->
        <view class="w-display">
          <text
            v-if="!weightEditing"
            class="w-num num"
            :class="{ dragging: rulerDragging }"
            aria-label="点击输入体重"
            @click="startWeightEdit"
          >{{ weightDisplay }}</text>
          <input
            v-else
            class="w-num-edit num"
            type="digit"
            :focus="true"
            maxlength="6"
            v-model="weightForm.weight_kg"
            confirm-type="done"
            aria-label="输入体重"
            @confirm="endWeightEdit"
            @blur="endWeightEdit"
          />
          <text class="w-unit">{{ weightUnitLabel }}</text>
        </view>

        <!-- 刻度尺：canvas 是原生组件，弹层盖不住，弹日历时直接隐藏 -->
        <view class="ruler-wrap" v-show="!calOpen">
          <canvas
            id="wruler"
            type="2d"
            class="ruler-canvas"
            disable-scroll
            aria-label="体重刻度尺，左右滑动选择体重"
            @touchstart="onRulerTouchStart"
            @touchmove="onRulerTouchMove"
            @touchend="onRulerTouchEnd"
            @touchcancel="onRulerTouchEnd"
          ></canvas>
        </view>
        <text class="ruler-help">左右滑动刻度尺选择体重</text>

        <view class="wc-actions">
          <view
            v-if="isWeightEdited"
            class="wc-cancel hit"
            hover-class="wc-cancel-hover"
            aria-label="取消修改"
            @click="cancelWeightEdit"
          >
            <text>取消</text>
          </view>
          <view class="wc-save hit" hover-class="wc-save-hover" aria-label="保存体重记录" @click="saveWeight">
            <text>{{ savingWeight ? "保存中…" : hasDayRecord && !isWeightEdited ? "更新体重" : "保存体重" }}</text>
          </view>
        </view>
      </view>

      <!-- 体重趋势：标题+图标+变化胶囊进卡内 -->
      <view class="trend-card-v8">
        <view class="trend-head">
          <view class="trend-title-row">
            <AppIcon name="chart-line" size="19px" variant="green" />
            <text class="trend-title">体重趋势</text>
          </view>
          <text class="delta-chip" :class="trendDelta.tone">{{ trendDelta.text }}</text>
        </view>
        <view class="mini-block">
          <text class="mini-label">最近 {{ trendPoints.length }} 条 · 相比 {{ trendDeltaPrev || "—" }}</text>
          <view class="mini-chart">
            <canvas id="wtrend" type="2d" class="trend-canvas" role="img" :aria-label="trendAria"></canvas>
            <view class="tc-empty" v-if="!trendPoints.length" @click="goTrend">
              <text>记录一次体重，这里就会出现你的第一条曲线</text>
            </view>
          </view>
        </view>
        <view class="mini-block bmi-block" v-if="trendBmi">
          <view class="bmi-head">
            <text class="mini-label" :class="bmiTone">BMI {{ trendBmi.value }}（{{ trendBmi.level || "--" }}）</text>
            <text class="bmi-hint">中国成人标准 18.5 / 24 / 28</text>
          </view>
          <view class="bmi-bar"><view class="bmi-cursor" :style="{ left: bmiCursorLeft }" /></view>
          <view class="bmi-marks"><text>偏瘦</text><text>正常</text><text>超重</text><text>肥胖</text></view>
        </view>
      </view>

      <!-- 最近记录 -->
      <template v-if="weightList.length">
        <view class="sec-title">
          <view class="st-title-row">
            <AppIcon name="history" size="19px" variant="green" />
            <text class="st-b">最近记录</text>
          </view>
        </view>
        <view class="hist-list">
          <view v-for="w in weightList.slice(0, 5)" :key="w.id" class="hist-row">
            <view class="hi-icon">
              <AppIcon name="calendar" size="34" variant="green" />
            </view>
            <view class="hi-copy">
              <text class="hi-date">{{ histDate(w.record_date) }}{{ w.record_date === todayStr ? " · 今天" : "" }}</text>
              <text class="hi-time">{{ histTime(w) }}</text>
            </view>
            <view class="hi-right">
              <text class="hi-val num">{{ formatWeight(w.weight_kg) }} {{ weightUnitLabel }}</text>
            </view>
            <view class="hi-del hit" aria-label="删除这条记录" @click="confirmDelWeight(w)">
              <AppIcon name="trash" size="30" variant="danger" />
            </view>
          </view>
        </view>
      </template>
    </view>

    <!-- ============ 饮食 ============ -->
    <!-- 本面板局部把品牌色重映射为青绿系，与首页/体重页主视觉统一 -->
    <view v-show="current === 1" class="panel panel-diet">
      <!-- ① 饮食摄入 Hero：大数字 + 预算进度环 + 四餐占比，口径对齐首页「今日能量」 -->
      <view class="card diet-hero">
        <view class="hero-top">
          <view class="head-l">
            <AppIcon name="tools-kitchen-2" size="38" variant="brand" />
            <text class="card-title">饮食摄入</text>
          </view>
          <!-- 日期胶囊（侧边）：与体重卡同款 -->
          <view class="date-pill sm">
            <view class="d-arrow hit" aria-label="前一天" @click="shiftDay(-1)">
              <view class="tri tri-left" />
            </view>
            <text class="date-pill-txt num" @click="openCal">{{ dateMainText }}</text>
            <view class="d-arrow hit" :class="{ dim: isToday }" aria-label="后一天" @click="shiftDay(1)">
              <view class="tri tri-right" />
            </view>
          </view>
        </view>
        <!-- 半圆弧仪表：card 正中，两侧 = 摄入 / 消耗 -->
        <view class="arc-row">
          <view class="arc-side">
            <text class="as-num num">{{ dietIntake }}</text>
            <text class="as-label">摄入 · 千卡</text>
          </view>
          <view class="arc-gauge" :class="{ over: dietOver }" :style="{ '--p': arcConic }">
            <view class="arc-hole">
              <text class="arc-rest-label">剩余</text>
              <text class="arc-rest num">{{ dietRemain ?? "--" }}</text>
              <text class="arc-sub">推荐摄入 {{ dietBudget ?? "--" }}</text>
            </view>
          </view>          <view class="arc-side">
            <text class="as-num num">{{ dietBurn }}</text>
            <text class="as-label">消耗 · 千卡</text>
          </view>
        </view>

        <!-- 三大营养素：圆环占比 + 克数 -->
        <view class="macro-row">
          <view class="macro-item" v-for="m in dietMacros" :key="m.label">
            <view
              class="macro-ring"
              :style="{ background: `conic-gradient(${m.color} ${m.pct}%, var(--surface-2) 0)` }"
            >
              <view class="macro-hole">
                <text class="mr-pct num">{{ m.pctText }}%</text>
              </view>
            </view>
            <text class="macro-name">{{ m.label }}</text>
            <text class="macro-val num">{{ m.v }}g<text v-if="m.t"> / {{ m.t }}g</text></text>
          </view>
        </view>
      </view>

      <!-- ② 餐次 Tab + 当前餐次详情：本身就是一张完整白色卡片，无连接桥 -->
      <view class="card meal-card">
        <!-- 卡头：记录饮食 -->
        <view class="meal-card-head">
          <AppIcon name="flame" size="38" variant="brand" />
          <text class="meal-card-title">记录饮食</text>
        </view>

        <!-- 餐次 Tab：图标 + 名称 / 已记录 · 未记录（不显示千卡） -->
        <view class="meal-tabs" role="tablist" aria-label="餐次">
          <view
            v-for="m in mealTypes"
            :key="m.value"
            class="meal-tab"
            :class="{ on: mealForm.meal_type === m.value }"
            role="tab"
            :aria-selected="mealForm.meal_type === m.value"
            @click="switchMeal(m.value)"
          >
            <view class="mt-line">
              <AppIcon :name="m.icon" size="36" :variant="m.variant" />
              <text class="mt-name">{{ m.label }}</text>
            </view>
            <text class="mt-state" :class="{ done: mealHas(m.value) }">
              {{ mealHas(m.value) ? "已记录" : "未记录" }}
            </text>
          </view>
        </view>

        <!-- 当前餐次标题 + 总热量（热量只在这里出现一次） -->
        <view class="meal-cur">
          <view class="meal-cur-name">
            <view class="meal-cur-dot" />
            <text class="meal-cur-title">{{ mealLabel(mealForm.meal_type) }}</text>
          </view>
          <text class="meal-cur-kcal num" :class="{ none: !mealKcal(mealForm.meal_type) }">
            {{ mealKcal(mealForm.meal_type) ? `${mealKcal(mealForm.meal_type)} 千卡` : "未记录" }}
          </text>
        </view>

        <!-- 当前餐次详情：食物列表 / 空态 + 添加按钮 -->
        <view v-if="curMealFoods.length" class="mf-list">
          <view class="mf-row" v-for="f in curMealFoods" :key="f.id">
            <text class="mf-name ellipsis">{{ f.title }}</text>
            <text class="mf-g num">{{ f.amount_g ? `${f.amount_g}g` : "--" }}</text>
            <text class="mf-kcal num">{{ f.calories != null ? `${Math.round(f.calories)} 千卡` : "未计热量" }}</text>
          </view>
        </view>
        <view v-else class="meal-empty">
          <text class="me-t">这一餐还没有记录</text>
          <text class="me-s">添加食物，或使用智能记录</text>
          <!-- 未记录时给一条捷径：把上一次同餐次整份复制过来（无历史时点击 toast 提示） -->
          <view class="meal-copy hit" @click="copyLast">
            <text>{{ copyText }}</text>
          </view>
        </view>

        <!-- 唯一主操作：进入食物选择二级页（常吃/日常/自定义，多选） -->
        <view class="meal-add" @click="openFoodSelect('daily')">
          <text>＋ 添加{{ mealLabel(mealForm.meal_type) }}</text>
        </view>

        <!-- 智能入口：AI识别 | 一句话记录（点击从底部弹出弹层） -->
        <view class="meal-entries">
          <view class="entry" @click="openSheet('photo')">
            <view class="entry-ico e-ai">
              <AppIcon name="sparkles" size="30" variant="brand" />
            </view>
            <view class="entry-copy">
              <text class="entry-t">AI识别</text>
              <text class="entry-s">拍照识别这一餐</text>
            </view>
          </view>
          <view class="entry-sep" />
          <view class="entry" @click="openSheet('quick')">
            <view class="entry-ico e-quick">
              <AppIcon name="edit" size="30" variant="brand" />
            </view>
            <view class="entry-copy">
              <text class="entry-t">一句话记录</text>
              <text class="entry-s">描述你吃了什么</text>
            </view>
          </view>
        </view>
      </view>

      <!-- 底部弹层：AI识别 / 一句话记录（mealType 跟随当前 Tab；写法与首页饮水弹层一致） -->
      <template v-if="sheet !== 'none'">
        <view class="sheet-mask" @click="closeSheet" @touchmove.stop="noop" />
        <view class="sheet" @click.stop @touchmove.stop="noop">
          <view class="sheet-grab" />
          <view class="sheet-head">
            <text class="sheet-title">{{ sheetTitle }}</text>
            <view class="sheet-close hit" aria-label="关闭" @click="closeSheet">
              <text>×</text>
            </view>
          </view>

          <!-- AI 识别：拍照 / 相册（业务组件原样复用） -->
          <block v-if="sheet === 'photo'">
            <FoodPhotoRecorder
              :record-date="curDate"
              :meal-type="mealForm.meal_type"
              auto-open
              @saved="onPhotoSaved"
            />
          </block>

          <!-- 一句话记录：描述 → AI 解析 → 确认记录 -->
          <block v-else>
            <textarea
              class="sheet-textarea"
              v-model="mealForm.title"
              maxlength="200"
              placeholder="例如：两个鸡蛋，一杯牛奶"
              placeholder-class="sheet-ph"
              :maxlength="200"
              auto-height
            />
            <text class="sheet-note">热量可不填，AI 会帮你估算这一餐的热量与份量</text>

            <view class="kb-items" v-if="estimateItems.length">
              <view class="kb-item" v-for="(it, idx) in estimateItems" :key="idx">
                <text class="kbi-name ellipsis">{{ it.name }}</text>
                <text class="kbi-amt">{{ it.amount_g }}g · {{ itemKcal(it) }} 千卡</text>
              </view>
              <text class="kb-note">AI 按常见份量估算，可以直接改上面的数字</text>
            </view>

            <button
              class="sheet-btn"
              :class="{ busy: estimating }"
              :disabled="estimating"
              @click="estimateQuick"
            >
              {{ estimating ? "解析中…" : "✨ AI 解析" }}
            </button>
            <button
              v-if="estimateItems.length || mealForm.calories"
              class="sheet-btn save"
              @click="saveMeal"
            >
              记录这一餐
            </button>
          </block>
        </view>
      </template>
    </view>

    <!-- ③ AI 饮食评分：评分 / 营养状态 / AI 分析（数据变化自动刷新） -->
    <DietScoreCard
      :result="dietScoreResult"
      :has-records="mealList.length > 0"
      :date-label="scoreDateLabel"
      :refreshing="scoreRefreshing"
      @refresh="reanalyzeScore"
    />

    <!-- ============ 运动 ============ -->
    <view v-show="current === 2" class="panel">
      <view class="card">
        <view class="card-head">
          <view class="head-l">
            <text class="head-dot c-blue" />
            <text class="card-title">记录运动</text>
          </view>
        </view>

        <view class="field">
          <text class="label">搜索运动</text>
          <input
            class="input"
            v-model="exKeyword"
            placeholder="如 跑步、跳绳、paobu"
            @input="onSearchExercise"
          />
        </view>

        <view class="chip-wrap" v-if="exResults.length">
          <view
            class="chip"
            :class="{ on: exForm.item_id === e.id }"
            v-for="e in exResults"
            :key="e.id"
            @click="pickExercise(e)"
          >
            <text>{{ e.name }}</text>
            <text class="chip-met" v-if="exForm.item_id === e.id">{{ e.met_value }} MET</text>
          </view>
        </view>

        <view class="field" v-if="exForm.item_id">
          <text class="label">时长（分钟）</text>
          <view class="input-wrap">
            <input class="input big-input" type="number" v-model="exForm.duration_min" />
            <text class="unit-suffix">min</text>
          </view>
          <view class="estimate" v-if="exEstimate">
            <view class="est-ico"><AppIcon name="flame" size="42" variant="amber" /></view>
            <text class="est-main">预计消耗 {{ exEstimate }} 千卡</text>
            <text class="est-sub">按 MET {{ pickedMet }} 与你的体重估算</text>
          </view>
        </view>

        <block v-else>
          <view class="divider-line">
            <text class="dl-text">或手动填写</text>
          </view>
          <view class="field-row">
            <view class="field flex1">
              <text class="label">运动名称</text>
              <input class="input" v-model="exForm.name" placeholder="如 快走" />
            </view>
            <view class="field flex1">
              <text class="label">时长（分钟）</text>
              <input class="input" type="number" v-model="exForm.duration_min" placeholder="30" />
            </view>
          </view>
        </block>

        <view class="field">
          <text class="label">强度</text>
          <view class="intensity-row">
            <view
              v-for="s in intensities"
              :key="s.value"
              class="intensity"
              :class="{ on: exForm.intensity === s.value }"
              @click="exForm.intensity = s.value"
            >
              <view class="int-dot" :class="'i' + s.value" v-if="exForm.intensity === s.value" />
              <text>{{ s.label }}</text>
            </view>
          </view>
        </view>

        <button class="btn" @click="saveExercise">记录运动</button>
      </view>

      <view class="card" v-if="exList.length">
        <view class="card-head">
          <view class="head-l">
            <text class="head-dot c-blue" />
            <text class="card-title">今天的运动</text>
          </view>
          <text class="sum-tag">{{ exList.length }} 条</text>
        </view>
        <view class="row" v-for="e in exList" :key="e.id">
          <view class="ex-ico"><AppIcon name="run" size="34" variant="blue" /></view>
          <text class="row-main">{{ e.name }}</text>
          <view class="row-kcal" v-if="e.calories != null">
            <text class="rk-num">{{ e.calories }}</text>
            <text class="rk-unit"> 千卡</text>
          </view>
          <text class="row-dur">{{ e.duration_min }}min</text>
          <text class="del" @click="delExercise(e.id)">删除</text>
        </view>
      </view>
    </view>

    <!-- 日历弹层（页面级）：体重/饮食/运动 tab 的日期选择共用 -->
    <view v-if="calOpen" class="cal-mask" @click="calOpen = false" @touchmove.stop.prevent="calNoop">
      <view class="cal-panel" @click.stop>
        <view class="cal-head">
          <view class="cal-nav hit" aria-label="上个月" @click="shiftCalMonth(-1)">
            <AppIcon name="chevron-left" size="34" />
          </view>
          <text class="cal-month">{{ calYear }}年{{ calMonth }}月</text>
          <view class="cal-nav hit" aria-label="下个月" @click="shiftCalMonth(1)">
            <AppIcon name="chevron-right" size="34" />
          </view>
        </view>
        <view class="cal-week-row">
          <text v-for="w in ['一', '二', '三', '四', '五', '六', '日']" :key="w" class="cal-w">{{ w }}</text>
        </view>
        <view class="cal-grid">
          <view
            v-for="(d, i) in calCells"
            :key="i"
            class="cal-cell"
            :class="{ sel: d === curDate, today: d === todayStr, off: !d || d > todayStr }"
            @click="pickCalDate(d)"
          >
            <text class="cal-d">{{ d ? Number(d.slice(8, 10)) : "" }}</text>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watch, nextTick, getCurrentInstance } from "vue";
import { onShow } from "@dcloudio/uni-app";
import { foodApi, recordApi, statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { syncTabBar, setTabBarHidden } from "@/utils/tabbar";
import { today, addDays, monthGrid, shiftMonth } from "@/utils/date";
import { consumeIntent } from "@/utils/record-intent";
import {
  WEIGHT_UNIT_JIN,
  formatWeight,
  isJin,
  weightFromKg,
  weightToKg,
  weightUnit,
  weightUnitLabel,
} from "@/utils/weight-unit";
import AppIcon from "@/components/AppIcon.vue";
import FoodPhotoRecorder from "@/components/FoodPhotoRecorder.vue";
import DietScoreCard from "@/components/DietScoreCard.vue";
import { calculateDietScore, getExpectedDayProgress } from "@/utils/dietScore";

const user = useUserStore();
const tabs = ["体重", "饮食", "运动"];
const current = ref(0);
const curDate = ref(today());

const isToday = computed(() => curDate.value === today());

// ---- 记录日期面板（v8 设计稿） ----
const todayStr = today(); // 页面生命周期内"今天"固定即可（tabBar 页保活，跨天由 onShow 重进触发）
const dateMainText = computed(() => {
  const [, m, d] = curDate.value.split("-");
  return `${Number(m)}月${Number(d)}日`;
});
// ---- 日历弹层：点击日期文字弹出，月历快速选日 ----
const calOpen = ref(false);
const calYear = ref(0);
const calMonth = ref(0);
const calCells = computed(() => monthGrid(calYear.value, calMonth.value));
function openCal() {
  // 以当前查看日期所在月为初始月份
  calYear.value = Number(curDate.value.slice(0, 4));
  calMonth.value = Number(curDate.value.slice(5, 7));
  calOpen.value = true;
}
function shiftCalMonth(delta) {
  const r = shiftMonth(calYear.value, calMonth.value, delta);
  calYear.value = r.year;
  calMonth.value = r.month;
}
function pickCalDate(d) {
  if (!d) return;
  if (d > todayStr) {
    uni.showToast({ title: "只能补记今天之前的日子", icon: "none" });
    return;
  }
  calOpen.value = false;
  if (d === curDate.value) return;
  curDate.value = d;
  loadDay();
}
// 弹层打开时挡住滚动穿透
function calNoop() {}

function shiftDay(n) {
  const next = addDays(curDate.value, n);
  if (next > today()) {
    // 原来 return 前毫无反馈，右箭头点了像坏了
    uni.showToast({ title: "只能补记今天之前的日子", icon: "none" });
    return;
  }
  curDate.value = next;
  loadDay();
}

// ---------------- 体重 ----------------
const weightForm = ref({ weight_kg: "", body_fat: "", waist_cm: "", note: "" });
const weightList = ref([]);   // 最近 10 条（新 → 旧），供"最近记录"列表
const allWeights = ref([]);   // 全部历史（升序），供趋势折线与摘要
const savingWeight = ref(false);
const existingWeightKg = ref(null); // 当前查看日期已有的记录（kg），null = 无

// 记录页是 tabBar 页面，会被保活。用户带着未提交数字去「我的」切换单位后，
// 同步换算草稿，避免原来的 65.5 公斤被误当成 65.5 斤保存。
watch(weightUnit, (next, previous) => {
  const value = Number(weightForm.value.weight_kg);
  if (!weightForm.value.weight_kg || !Number.isFinite(value) || next === previous) return;
  const converted = next === WEIGHT_UNIT_JIN ? value * 2 : value / 2;
  weightForm.value.weight_kg = String(Number(converted.toFixed(2)));
});

// 后端 schemas/record.py：weight_kg gt=0, le=400。保存前兜底校验（输入框已移除，尺子值恒合法）
function weightErrText(raw) {
  if (raw === "" || raw == null) return "请先选择体重";
  const w = weightToKg(raw);
  if (!Number.isFinite(w) || w <= 0 || w > 400) return "请填 0 到 400 之间的数字";
  return "";
}

// 当前查看日期是否已有记录（有 → 保存按钮显示「更新体重记录」）
const hasDayRecord = computed(() => existingWeightKg.value != null);
// 用户是否改动了已记录的值（改了 → 仍按「保存体重记录」提示）
const isWeightEdited = computed(() => {
  if (existingWeightKg.value == null) return false;
  const v = weightToKg(weightForm.value.weight_kg);
  if (!Number.isFinite(v)) return false;
  return Math.abs(v - existingWeightKg.value) >= 0.05;
});

// 大数字体重（显示单位下的字符串，空时占位 --）
const weightDisplay = computed(() => {
  const v = Number(weightForm.value.weight_kg);
  return Number.isFinite(v) && v > 0 ? v.toFixed(1) : "--";
});

// 点击大数字直接键入体重；非法/清空时还原基准值
const weightEditing = ref(false);
function startWeightEdit() {
  weightEditing.value = true;
}
function endWeightEdit() {
  if (!weightEditing.value) return;
  weightEditing.value = false;
  const kg = weightToKg(weightForm.value.weight_kg);
  if (!Number.isFinite(kg) || kg <= 0 || kg > 400) {
    resetWeightForm();
    uni.showToast({ title: "已还原基准值", icon: "none" });
  }
  // 尺子由 watch(weight_kg) 自动吸附到新值
}
/** 还原到基准值：当天已有记录 → 最近一次记录 → 65kg */
function resetWeightForm() {
  weightForm.value.weight_kg = String(Number(rulerBaseValue().toFixed(1)));
}
// 取消本次修改（仅改动过已记录值时出现）
function cancelWeightEdit() {
  resetWeightForm();
  uni.showToast({ title: "已还原", icon: "none" });
}

// 趋势数据（升序）。X 轴是「第几次记录」，不是日期：
// 一天记一次和隔一周记一次都是往前走一格，看的是減重轨迹，不是日历。
// 与趋势页/首页统一口径：按记录条数取最近 7 条。
const TREND_MAX = 7;
const trendPoints = computed(() =>
  (allWeights.value || [])
    .map((r) => ({ date: r.record_date, kg: Number(r.weight_kg) }))
    .slice(-TREND_MAX)
);
const trendDelta = computed(() => {
  const pts = trendPoints.value;
  if (pts.length < 2) return { tone: "flat", text: "再记一条见变化" };
  // 跟上一条记录比，不跟首条比；箭头 + 数值
  const d = pts[pts.length - 1].kg - pts[pts.length - 2].kg;
  if (Math.abs(d) < 0.05) return { tone: "flat", text: "持平" };
  const shown = Math.abs(weightFromKg(d)).toFixed(1);
  return d < 0
    ? { tone: "down", text: `▼ ${shown} ${weightUnitLabel.value}` }
    : { tone: "up", text: `▲ ${shown} ${weightUnitLabel.value}` };
});
// 对比基准那条记录的日期（MM/DD）
const trendDeltaPrev = computed(() => {
  const pts = trendPoints.value;
  return pts.length >= 2 ? pts[pts.length - 2].date.slice(5).replace("-", "/") : "";
});
const trendAria = computed(() => {
  const pts = trendPoints.value;
  if (pts.length < 2) return "体重趋势：数据不足";
  return `最近 ${pts.length} 次记录，体重从 ${formatWeight(pts[0].kg)} 到 ${formatWeight(pts[pts.length - 1].kg)} ${weightUnitLabel.value}`;
});
// 每条记录一个日期刻度（MM/DD），绘制在 canvas 内与数据点同 xs 对齐

// BMI：复用后端 /stats/body 的四维指标（含 latest + 中国标准分级），拉取失败安静降级
const bodyStats = ref(null);
const trendBmi = computed(() => {
  const m = (bodyStats.value?.metrics || []).find((x) => x.key === "bmi");
  if (!m || m.latest == null) return null;
  return { value: Number(m.latest).toFixed(1), level: m.level || "" };
});
// BMI 刻度条（健康档案同款，取值窗口 15-32，越界贴边）
const BMI_SCALE_MIN = 15;
const BMI_SCALE_MAX = 32;
const bmiCursorLeft = computed(() => {
  const v = trendBmi.value ? Number(trendBmi.value.value) : NaN;
  if (!Number.isFinite(v)) return "0%";
  const ratio =
    (Math.min(Math.max(v, BMI_SCALE_MIN), BMI_SCALE_MAX) - BMI_SCALE_MIN) /
    (BMI_SCALE_MAX - BMI_SCALE_MIN);
  return `${(ratio * 100).toFixed(1)}%`;
});
// BMI 标题颜色跟随分级：正常绿 / 超重·偏瘦黄 / 肥胖红
const bmiTone = computed(() => {
  const l = trendBmi.value?.level || "";
  if (l === "肥胖") return "bad";
  if (l === "超重" || l === "偏瘦") return "warn";
  if (l === "正常") return "good";
  return "";
});

// 最近记录行的文案
function histDate(iso) {
  const [, m, d] = iso.split("-");
  return `${Number(m)}月${Number(d)}日`;
}
function histTime(w) {
  const t = (w.created_at || "").slice(11, 16);
  return t ? `${t} 记录` : "—";
}

function goTrend() {
  uni.switchTab({ url: "/pages/trend/trend" });
}

// ---------------- 体重刻度尺（左右滑动选值，设计稿 v8） ----------------
// 交互：拖动 1:1 跟手 → 松手吸附到最近刻度（ease-out）。
// 刻度尺不设上下限：min 只是索引 0 的锚点，左右都可以一直滑，
// 数值跟手实时写回 weightForm，大数字、趋势摘要、保存逻辑全部复用原有链路。
const RULER_TICK_W = 8; // 刻度间距（css px），与设计稿一致
const RULER_MIN_VAL = 0.1; // 刻度尺下限：不低于 0.1，无上限
const rulerCfg = computed(() =>
  isJin.value
    ? { min: 80, step: 0.2 }  // 每 10 小格 = 2 斤 = 1kg，主刻度标签每 2 斤一个
    : { min: 40, step: 0.1 }  // 每 10 小格 = 1kg
);
// 下限对应的最小刻度索引（斤模式下 0.1 不在刻度网格上，向上取到 0.2）
const rulerMinIdx = computed(() => Math.ceil(rulerValToIdx(RULER_MIN_VAL)));
const rulerDragging = ref(false);
let rulerCtx = null;
let rulerCanvasNode = null;
let rulerW = 0;
let rulerH = 0;
let rulerPos = 0;            // 当前滚动位置（刻度索引，浮点，可负）
let rulerTouchStartX = 0;
let rulerTouchStartPos = 0;
let rulerAnimToken = 0;
let rulerAnimating = false;  // 吸附动画进行中：外部 watch 不再反向驱动

function rulerIdxToVal(i) {
  return Number((rulerCfg.value.min + i * rulerCfg.value.step).toFixed(1));
}
function rulerValToIdx(v) {
  return (v - rulerCfg.value.min) / rulerCfg.value.step;
}
/** 表单为空时的基准值：当天已有记录 → 最近一条 → 65kg */
function rulerBaseValue() {
  const kg =
    existingWeightKg.value != null
      ? existingWeightKg.value
      : allWeights.value && allWeights.value.length
        ? Number(allWeights.value[allWeights.value.length - 1].weight_kg)
        : 65;
  return isJin.value ? kg * 2 : kg;
}

function initRuler() {
  if (rulerCtx || current.value !== 0) return;
  const expected = ++rulerAnimToken;
  uni
    .createSelectorQuery()
    .in(instance.proxy)
    .select("#wruler")
    .fields({ node: true, size: true })
    .exec((res) => {
      const item = res && res[0];
      if (!item || !item.node || expected !== rulerAnimToken) return;
      rulerCanvasNode = item.node;
      rulerW = item.width;
      rulerH = item.height || 54;
      rulerCanvasNode.width = rulerW * dpr;
      rulerCanvasNode.height = rulerH * dpr;
      rulerCtx = rulerCanvasNode.getContext("2d");
      syncRulerFromForm();
    });
}

/** 表单值 → 尺子位置（输入框打字 / 切日期回填 / 切单位后都从这里归位） */
function syncRulerFromForm() {
  if (!rulerCtx) return;
  const raw = Number(weightForm.value.weight_kg);
  const v = Number.isFinite(raw) && raw > 0 ? raw : rulerBaseValue();
  rulerPos = Math.max(rulerMinIdx.value, rulerValToIdx(v));
  drawRuler();
}

/** 尺子 → 表单值（round 到最近刻度；相同字符串赋值不会触发 Vue 更新） */
function applyRulerValue() {
  const idx = Math.max(rulerMinIdx.value, Math.round(rulerPos));
  weightForm.value.weight_kg = String(rulerIdxToVal(idx));
}

// 输入框打字时尺子跟着走；拖动/吸附动画自己写的值不回环
watch(
  () => weightForm.value.weight_kg,
  (raw) => {
    if (!rulerCtx || rulerDragging.value || rulerAnimating) return;
    const v = Number(raw);
    if (!Number.isFinite(v) || v <= 0) return;
    const idx = Math.max(rulerMinIdx.value, Math.round(rulerValToIdx(v)));
    if (Math.abs(idx - rulerPos) < 0.5) return;
    animateRulerTo(idx);
  }
);
// 切换单位（斤/公斤）：量程整体变了，按表单当前值重新定位
watch(rulerCfg, () => {
  if (!rulerCtx) return;
  syncRulerFromForm();
});

function onRulerTouchStart(e) {
  if (!rulerCtx) return;
  stopRulerAnim();
  rulerDragging.value = true;
  rulerAnimating = false;
  rulerTouchStartX = e.touches && e.touches[0] ? e.touches[0].clientX : 0;
  rulerTouchStartPos = rulerPos;
}

function onRulerTouchMove(e) {
  if (!rulerDragging.value || !e.touches || !e.touches[0]) return;
  const dx = e.touches[0].clientX - rulerTouchStartX;
  // 左滑（dx<0）索引增大 = 数值变大；只有下限 0.1，向上无边界
  rulerPos = Math.max(rulerMinIdx.value, rulerTouchStartPos + -dx / RULER_TICK_W);
  applyRulerValue();
  drawRuler();
}

function onRulerTouchEnd() {
  if (!rulerDragging.value) return;
  rulerDragging.value = false;
  // 吸附到最近刻度（不低于下限）
  animateRulerTo(Math.max(rulerMinIdx.value, Math.round(rulerPos)));
}

function stopRulerAnim() {
  rulerAnimToken += 1;
  rulerAnimating = false;
}

function animateRulerTo(target) {
  if (!rulerCtx || !rulerCanvasNode) return;
  stopRulerAnim();
  const from = rulerPos;
  const dist = target - from;
  if (Math.abs(dist) < 0.01) {
    rulerPos = target;
    applyRulerValue();
    drawRuler();
    return;
  }
  rulerAnimating = true;
  const token = rulerAnimToken;
  const start = Date.now();
  const dur = 260;
  const stepFn = () => {
    if (token !== rulerAnimToken) return;
    const p = Math.min(1, (Date.now() - start) / dur);
    const ease = 1 - Math.pow(1 - p, 3); // easeOutCubic
    rulerPos = from + dist * ease;
    applyRulerValue();
    drawRuler();
    if (p < 1) {
      rulerCanvasNode.requestAnimationFrame(stepFn);
    } else {
      rulerAnimating = false;
    }
  };
  rulerCanvasNode.requestAnimationFrame(stepFn);
}

function drawRuler() {
  if (!rulerCtx) return;
  const ctx = rulerCtx;
  const d = dpr;
  const W = rulerW * d;
  const H = rulerH * d;
  const cx = W / 2;
  const tickW = RULER_TICK_W * d;
  ctx.clearRect(0, 0, W, H);
  const { min, step } = rulerCfg.value;
  // 上向无边界、下限 0.1：可见范围内的刻度全画，但不越过下限索引
  const first = Math.max(rulerMinIdx.value, Math.floor(rulerPos - cx / tickW - 1));
  const last = Math.ceil(rulerPos + cx / tickW + 1);
  // 刻度贴底但与数字拉开距离：基线抬高、数字下移，中间留出明确空隙
  const baseY = H - 20 * d;
  // 左右各留 12px 内边距：首尾刻度不顶着胶囊边框，视觉上更透气
  const insetX = 12 * d;
  ctx.textAlign = "center";
  ctx.font = `700 ${11 * d}px sans-serif`;
  for (let i = first; i <= last; i++) {
    const x = cx + (i - rulerPos) * tickW;
    if (x < insetX || x > W - insetX) continue;
    const major = i % 10 === 0;
    const mid = i % 5 === 0;
    const tw = (major ? 2 : 1) * d;
    const th = (major ? 21 : mid ? 15 : 10) * d;
    ctx.fillStyle = major ? "rgba(49,93,80,0.38)" : "rgba(49,93,80,0.23)";
    ctx.fillRect(x - tw / 2, baseY - th, tw, th);
    if (major) {
      ctx.fillStyle = "#83908a";
      ctx.fillText(String(Number((min + i * step).toFixed(1))), x, H - 6 * d);
    }
  }
  // 中央指示针：mock 规格 2×34px、top 7px、胶囊形 + 4px 同色光晕
  const iy = 7 * d;
  const ih = 34 * d;
  const iw = 2 * d;
  ctx.fillStyle = "rgba(49,93,80,0.08)";
  ctx.fillRect(cx - iw / 2 - 4 * d, iy - 4 * d, iw + 8 * d, ih + 8 * d);
  ctx.fillStyle = "#315d50";
  if (typeof ctx.roundRect === "function") {
    ctx.beginPath();
    ctx.roundRect(cx - iw / 2, iy, iw, ih, iw / 2);
    ctx.fill();
  } else {
    ctx.fillRect(cx - iw / 2, iy, iw, ih);
  }
}

// 切到某天时回填当天已有记录（后端本就按日期覆盖，前端把事实摆出来）。
// 没有记录的日子按设计稿预填基准值：上一次记录 → 65kg，大数字不再空着。
function fillExistingWeight() {
  const rec = (allWeights.value || []).find((w) => w.record_date === curDate.value);
  existingWeightKg.value = rec ? Number(rec.weight_kg) : null;
  if (rec) {
    weightForm.value.weight_kg = String(
      isJin.value ? Number((Number(rec.weight_kg) * 2).toFixed(1)) : Number(rec.weight_kg)
    );
    weightForm.value.body_fat = rec.body_fat != null ? String(rec.body_fat) : "";
    weightForm.value.waist_cm = rec.waist_cm != null ? String(rec.waist_cm) : "";
    weightForm.value.note = rec.note || "";
  } else {
    const baseKg =
      allWeights.value && allWeights.value.length
        ? Number(allWeights.value[allWeights.value.length - 1].weight_kg)
        : 65;
    weightForm.value = {
      weight_kg: String(isJin.value ? Number((baseKg * 2).toFixed(1)) : baseKg),
      body_fat: "",
      waist_cm: "",
      note: "",
    };
  }
}

async function saveWeight() {
  const err = weightErrText(weightForm.value.weight_kg);
  if (err) return uni.showToast({ title: err, icon: "none" });
  const w = weightToKg(weightForm.value.weight_kg);
  savingWeight.value = true;
  try {
    const payload = {
      record_date: curDate.value,
      weight_kg: w,
      note: weightForm.value.note || "",
    };
    if (weightForm.value.body_fat) payload.body_fat = Number(weightForm.value.body_fat);
    if (weightForm.value.waist_cm) payload.waist_cm = Number(weightForm.value.waist_cm);

    await recordApi.addWeight(payload);
    uni.showToast({ title: "已记录", icon: "success" });
    loadDay(); // 重新回填 → 卡头状态胶囊变「HH:MM 已记录」，趋势/历史同步刷新
  } finally {
    savingWeight.value = false;
  }
}

async function delWeight(id) {
  await recordApi.delWeight(id);
  loadDay();
}

function confirmDelWeight(w) {
  uni.showModal({
    title: "删除这条记录？",
    content: `${w.record_date.slice(5).replace("-", "/")} ${formatWeight(w.weight_kg)} ${weightUnitLabel.value}，删除后不可恢复`,
    confirmText: "删除",
    confirmColor: "#D04538",
    success: (r) => {
      if (r.confirm) delWeight(w.id);
    },
  });
}

// ---------------- 饮食 ----------------
// icon/variant 与下方 mt1~mt4 配色一一对应：早=琥珀 / 午=品牌绿 / 晚=蓝 / 加餐=中性
const mealTypes = [
  { value: 1, label: "早餐", short: "早", icon: "meal-sunrise", variant: "amber" },
  { value: 2, label: "午餐", short: "午", icon: "meal-sun", variant: "brand" },
  { value: 3, label: "晚餐", short: "晚", icon: "meal-moon", variant: "blue" },
  { value: 4, label: "加餐", short: "加", icon: "meal-cookie", variant: "default" },
];
const sheet = ref("none"); // none=无弹层 / photo=AI识别 / quick=一句话记录
const sheetTitle = computed(() =>
  sheet.value === "photo"
    ? `AI 识别${mealLabel(mealForm.value.meal_type)}`
    : `一句话记录${mealLabel(mealForm.value.meal_type)}`
);
function openSheet(mode) {
  sheet.value = mode;
  // 自定义 TabBar（custom: true）不响应 uni.hideTabBar，须直接改组件 hidden（同首页饮水弹层）
  setTabBarHidden(true);
}
function closeSheet() {
  if (sheet.value === "none") return;
  sheet.value = "none";
  setTabBarHidden(false);
}
function noop() {}
const mealForm = ref({ meal_type: 2, title: "", calories: "" });
const mealList = ref([]);

/** 当前餐次的食物行（真实数据，来自当天 listMeal） */
const curMealFoods = computed(() =>
  mealList.value.filter((m) => m.meal_type === mealForm.value.meal_type)
);

/** Tab 的「已记录 / 未记录」：该餐次有没有食物行 */
function mealHas(v) {
  return mealList.value.some((m) => m.meal_type === v);
}

/** 切换当前餐次：Tab、添加按钮、AI识别、一句话记录全部跟随它 */
function switchMeal(v) {
  mealForm.value.meal_type = v;
  loadLastMeal();
}

/** 某餐次已记热量合计 */
function mealKcal(v) {
  const sum = mealList.value
    .filter((m) => m.meal_type === v)
    .reduce((t, m) => t + (m.calories != null ? Number(m.calories) : 0), 0);
  return Math.round(sum);
}

// 从二级页返回时 onShow 会重置日期，补记场景要把日期留住
const keepDateOnShow = ref(false);

/**
 * 打开统一的「选择食物」二级页。
 * @param {string} tab favorite=常吃 / daily=日常 / custom=自定义，决定默认 Tab
 */
function openFoodSelect(tab) {
  keepDateOnShow.value = true;
  uni.navigateTo({
    url: `/pages/record/food-select?tab=${tab}&meal=${mealForm.value.meal_type}&date=${curDate.value}`,
  });
}

// ---------------- 今日热量 Hero（口径对齐首页「今日能量」） ----------------
const daySummary = ref(null); // statsApi.summary 的预算等字段，失败不阻塞
// 已摄入：直接汇总当天各餐热量（保存/删除后即时联动，不等接口）
const dietIntake = computed(() =>
  Math.round(mealList.value.reduce((t, m) => t + (m.calories != null ? Number(m.calories) : 0), 0))
);
const dietBudget = computed(() =>
  daySummary.value?.budget_kcal != null ? Math.round(daySummary.value.budget_kcal) : null
);
const dietOver = computed(() => !!dietBudget.value && dietIntake.value > dietBudget.value);
// 弧心「剩余」= 预算 − 摄入（超量显示负数）；无预算时 null 显示 --
const dietRemain = computed(() => {
  if (!dietBudget.value) return null;
  const rest = dietBudget.value - dietIntake.value;
  return rest >= 0 ? rest : `超 ${Math.abs(rest)}`;
});
// 消耗：当日运动消耗（summary 接口），无数据按 0
const dietBurn = computed(() => Math.round(daySummary.value?.burn_kcal ?? 0));
// 开口弧进度：可见弧为 240°（占整周 66.67%），摄入占比 f → --p = f × 66.67%（封顶满弧）
const arcConic = computed(() => {
  if (!dietBudget.value) return "0%";
  const f = Math.min(dietIntake.value / dietBudget.value, 1);
  return `${(f * 66.67).toFixed(2)}%`;
});
// 三大营养素：实际量取 summary（protein/carbs/fat，克），
// 目标按每日预算 × 标准减脂供能比现算（蛋白 25% / 碳水 45% / 脂肪 30%；蛋白碳水 4 kcal/g、脂肪 9 kcal/g）
const dietMacros = computed(() => {
  const s = daySummary.value || {};
  const b = dietBudget.value;
  const t = b
    ? {
        carbs: Math.round((b * 0.45) / 4),
        protein: Math.round((b * 0.25) / 4),
        fat: Math.round((b * 0.3) / 9),
      }
    : null;
  const mk = (label, key, color, target) => {
    const v = Math.round(Number(s[key] ?? 0));
    const pct = target ? Math.round((v / target) * 100) : 0;
    return {
      label,
      v,
      t: target || null,
      pct: Math.min(pct, 100),          // 圆环填充封顶
      pctText: target ? pct : "--",     // 文字显示真实占比
      color,
    };
  };
  return [
    mk("碳水", "carbs", "#0f8a60", t?.carbs),
    mk("蛋白质", "protein", "#a8620a", t?.protein),
    mk("脂肪", "fat", "#1187c0", t?.fat),
  ];
});

// ---------------- AI 饮食评分（本地规则，随记录数据自动刷新） ----------------
const scoreRefreshing = ref(false);
const scoreDateLabel = computed(() => {
  if (curDate.value === today()) return "今日";
  const [, m, d] = curDate.value.split("-");
  return `${Number(m)}月${Number(d)}日`;
});
const dietScoreResult = computed(() => {
  if (!mealList.value.length) return null;
  const s = daySummary.value || {};
  const b = dietBudget.value;
  // 非今天按「全天结束」评分；今天按当前时间 + 已记录餐次推算预期进度
  const isToday = curDate.value === today();
  const dayProgress = isToday
    ? getExpectedDayProgress(
        new Date(),
        [...new Set(mealList.value.map((m) => m.meal_type))]
      )
    : 1;
  return calculateDietScore({
    kcal: dietIntake.value,
    kcalTarget: b || 0,
    carbs: Math.round(Number(s.carbs ?? 0)),
    carbTarget: b ? Math.round((b * 0.45) / 4) : 0,
    protein: Math.round(Number(s.protein ?? 0)),
    proteinTarget: b ? Math.round((b * 0.25) / 4) : 0,
    fat: Math.round(Number(s.fat ?? 0)),
    fatTarget: b ? Math.round((b * 0.3) / 9) : 0,
    foods: mealList.value,
    dayProgress,
  });
});
// 重新分析：当前为本地规则即时计算，这里做轻量反馈；接真 AI 后在此请求接口
function reanalyzeScore() {
  if (scoreRefreshing.value) return;
  scoreRefreshing.value = true;
  setTimeout(() => {
    scoreRefreshing.value = false;
    uni.showToast({ title: "已更新分析", icon: "none" });
  }, 500);
}

// ---------------- 快速记录的热量估算 ----------------
const estimateItems = ref([]);        // AI 拆出的食物明细，仅作展示
const estimating = ref(false);
const aiEstimateAvailable = ref(true); // 后端未配 AI 时置 false，隐藏入口
const kcalFromAI = ref(false);         // 数字来自 AI 且未被手改，保存时才标「估算」

function itemKcal(item) {
  return Math.round((Number(item.amount_g) * Number(item.calories_per_100g)) / 100);
}

async function estimateQuick() {
  if (estimating.value) return;
  const text = mealForm.value.title.trim();
  if (!text) return uni.showToast({ title: "先写吃了什么", icon: "none" });
  estimating.value = true;
  try {
    const res = await foodApi.estimateText(text);
    const items = res.items || [];
    if (!items.length) return uni.showToast({ title: "没看懂这餐吃了什么", icon: "none" });
    estimateItems.value = items;
    mealForm.value.calories = String(items.reduce((n, it) => n + itemKcal(it), 0));
    kcalFromAI.value = true;
  } catch (err) {
    // 具体原因（未开通 / 超时 / 服务不可用）由请求层统一提示，这里只处理入口收敛
    if (/暂未开通/.test(err.message || "")) aiEstimateAvailable.value = false;
  } finally {
    estimating.value = false;
  }
}

// 菜名变了，之前的估算就不再对应，清掉避免留下对不上的明细
watch(
  () => mealForm.value.title,
  () => {
    if (!estimateItems.value.length) return;
    estimateItems.value = [];
    if (kcalFromAI.value) {
      mealForm.value.calories = "";
      kcalFromAI.value = false;
    }
  }
);

function resetQuickMeal() {
  mealForm.value.title = "";
  mealForm.value.calories = "";
  estimateItems.value = [];
  kcalFromAI.value = false;
}

async function saveMeal() {
  const payload = { record_date: curDate.value, meal_type: mealForm.value.meal_type };
  if (sheet.value === "quick") {
    if (!mealForm.value.title.trim())
      return uni.showToast({ title: "写点什么吧", icon: "none" });
    payload.title = mealForm.value.title.trim();
    // 热量选填：填了就得是个合法数字，不能把 NaN / 超界值丢给后端
    const raw = String(mealForm.value.calories).trim();
    if (raw) {
      const kcal = Number(raw);
      if (!Number.isFinite(kcal) || kcal <= 0 || kcal > 20000)
        return uni.showToast({ title: "热量填 1~20000 的数字", icon: "none" });
      payload.calories = Math.round(kcal * 10) / 10;
      if (kcalFromAI.value) payload.note = "AI 估算 · 热量为估算值";
    }
  } else {
    // 拍照模式由 FoodPhotoRecorder 自己保存；这里不该被触发
    return uni.showToast({ title: "请在拍照卡片里保存", icon: "none" });
  }
  await recordApi.addMeal(payload);
  uni.showToast({ title: "已记录", icon: "success" });
  resetQuickMeal();
  closeSheet(); // 回到餐次详情，Tab 立即显示「已记录」+ 食物列表
  loadDay();
}

/** 取餐次配置；meal_type 异常时兜底到早餐，避免模板里取 .icon 报错 */
function mealMeta(v) {
  return mealTypes.find((i) => i.value === v) || mealTypes[0];
}

function mealLabel(v) {
  return mealMeta(v).label;
}

// ---------------- 复制上一餐 ----------------
const lastMealInfo = ref(null);
const copying = ref(false);

const copyText = computed(() => {
  const info = lastMealInfo.value;
  if (!info || !info.from_date) return "复制上一餐";
  const [, m, d] = info.from_date.split("-");
  return `复制 ${Number(m)}月${Number(d)}日 ${mealLabel(mealForm.value.meal_type)}`;
});

async function loadLastMeal() {
  try {
    lastMealInfo.value = await recordApi.lastMeal(mealForm.value.meal_type, curDate.value);
  } catch {
    lastMealInfo.value = null;
  }
}

async function copyLast() {
  if (copying.value) return;
  if (!lastMealInfo.value || !lastMealInfo.value.from_date) {
    return uni.showToast({ title: "这一餐还没有历史记录", icon: "none" });
  }
  copying.value = true;
  try {
    const r = await recordApi.copyLastMeal(mealForm.value.meal_type, curDate.value);
    if (!r.copied) return uni.showToast({ title: "没有可复制的内容", icon: "none" });
    uni.showToast({ title: `已复制 ${r.copied} 条`, icon: "success" });
    loadDay();
  } catch {
    uni.showToast({ title: "复制失败", icon: "none" });
  } finally {
    copying.value = false;
  }
}

// 餐次选择 tab 已移除：按当前时间自动推断默认餐次（10 点前早餐 / 14 点前午餐 / 21 点前晚餐 / 其余加餐）
function guessMealType() {
  const h = new Date().getHours();
  if (h < 10) return 1;
  if (h < 14) return 2;
  if (h < 21) return 3;
  return 4;
}
mealForm.value.meal_type = guessMealType();

// ---------------- 运动 ----------------
const exKeyword = ref("");
const exResults = ref([]);
const exList = ref([]);
const exForm = ref({ item_id: null, name: "", duration_min: 30, intensity: 2 });
const intensities = [
  { value: 1, label: "轻松" },
  { value: 2, label: "适中" },
  { value: 3, label: "吃力" },
];
const pickedMet = ref(null);
const exEstimate = ref(null);
let exTimer = null;

function onSearchExercise() {
  clearTimeout(exTimer);
  exTimer = setTimeout(async () => {
    try {
      const res = await foodApi.exercises({ keyword: exKeyword.value });
      exResults.value = res || [];
    } catch (e) {
      exResults.value = [];
    }
  }, 300);
}

function pickExercise(e) {
  exForm.value.item_id = e.id;
  exForm.value.name = e.name;
  pickedMet.value = e.met_value;
  calcEstimate();
}

async function calcEstimate() {
  if (!exForm.value.item_id || !exForm.value.duration_min) {
    exEstimate.value = null;
    return;
  }
  try {
    const s = await statsApi.summary(curDate.value);
    const w = s.weight_kg || 60;
    exEstimate.value = Math.round(
      (Number(pickedMet.value) * w * Number(exForm.value.duration_min)) / 60
    );
  } catch (e) {
    exEstimate.value = null;
  }
}

async function saveExercise() {
  const payload = {
    record_date: curDate.value,
    duration_min: Number(exForm.value.duration_min) || 0,
    intensity: exForm.value.intensity,
    name: exForm.value.name || "",
  };
  if (exForm.value.item_id) payload.item_id = exForm.value.item_id;
  if (!payload.name && !payload.item_id)
    return uni.showToast({ title: "选一个运动或填名称", icon: "none" });

  await recordApi.addExercise(payload);
  uni.showToast({ title: "已记录", icon: "success" });
  exForm.value = { item_id: null, name: "", duration_min: 30, intensity: 2 };
  exKeyword.value = "";
  exResults.value = [];
  exEstimate.value = null;
  loadDay();
}

async function delExercise(id) {
  await recordApi.delExercise(id);
  loadDay();
}

// ---------------- 载入 ----------------
function onPhotoSaved(date) {
  curDate.value = date;
  closeSheet(); // 保存完关弹层，Tab 状态随 loadDay 实时更新
  loadDay();
}

async function loadDay() {
  try {
    await user.ensureLogin();
    const d = curDate.value;
    const [w, m, e, body, sum] = await Promise.all([
      // 曲线按「记录次数」画，不是按天/周/月，所以要把全部历史都拉回来，
      // 只取最近 30 天会把更早的记录悄悄丢掉（看起来像数据没了）
      recordApi.listWeight({ start: "2000-01-01", end: today() }),
      recordApi.listMeal(d),
      recordApi.listExercise(d),
      // BMI 等四维指标；失败不拖垮整个加载，趋势卡里显示 --
      statsApi.body(90).catch(() => null),
      // 当日预算（今日热量 Hero 用）；失败只降级为不显示预算环
      statsApi.summary(d).catch(() => null),
    ]);
    // 统一按日期升序，不依赖接口返回顺序
    const asc = (w || []).slice().sort((a, b) => (a.record_date < b.record_date ? -1 : 1));
    allWeights.value = asc;
    weightList.value = asc.slice().reverse().slice(0, 10);
    bodyStats.value = body;
    mealList.value = m || [];
    daySummary.value = sum;
    exList.value = e || [];
    fillExistingWeight();
    loadLastMeal(); // 日期变了，「复制上一餐」的来源也要跟着换
    if (current.value === 0) nextTick(renderWeightCurve);
  } catch (err) {
    // 之前这里静默吞掉，请求失败时页面假装没数据，用户只会觉得「记录丢了」
    console.error("loadDay 失败：", err);
    uni.showToast({ title: "数据加载失败，请返回重进", icon: "none", duration: 2500 });
  }
}

// 体重曲线：canvas 2d 手绘，与首页 Hero 图同一套手法（平滑贝塞尔曲线 + 渐变面积 + 端点强调）。
const instance = getCurrentInstance();
const dpr = uni.getSystemInfoSync().pixelRatio || 2;
let curveToken = 0; // 防止旧画布回调重画（v-if 重建 / 快速切 tab）

// 记录页绿色系配色（canvas 读不到 CSS 变量，写字面量）
const CURVE_STROKE = "#416B5B";
const CURVE_END = "#274D42";
const CURVE_HALO = "rgba(65, 107, 91, 0.16)";
const CURVE_FILL_TOP = "rgba(65, 107, 91, 0.16)";
const CURVE_FILL_BOTTOM = "rgba(65, 107, 91, 0)";

function renderWeightCurve() {
  curveToken += 1;
  const pts = trendPoints.value;
  if (current.value !== 0 || !pts.length) return;
  const expectedToken = curveToken;
  nextTick(() => {
    const q = uni.createSelectorQuery().in(instance.proxy);
    q.select("#wtrend").fields({ node: true, size: true });
    q.exec((res) => {
      const f = res && res[0];
      if (!f || !f.node || !f.width || expectedToken !== curveToken) return;
      if (!trendPoints.value.length) return;

      const w = f.width;
      const h = f.height || 140;
      const node = f.node;
      node.width = w * dpr;
      node.height = h * dpr;
      const ctx = node.getContext("2d");
      ctx.scale(dpr, dpr);

      // 图表跟随显示单位（公斤/斤），与大数字口径一致
      const vals = pts.map((p) => (isJin.value ? Number(p.kg) * 2 : Number(p.kg)));
      const dates = pts.map((p) => (p.date || "").slice(5).replace("-", "/"));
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

      // 轴/刻度配色：中性灰，深浅主题都可读
      const AXIS = "rgba(127, 127, 127, 0.42)";
      const LABEL = "#8a948e";

      // 2. x 轴线（日期所在底线；左侧竖轴去掉，更干净）
      ctx.strokeStyle = AXIS;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(padLeft, axisY + 0.5);
      ctx.lineTo(w - padRight, axisY + 0.5);
      ctx.stroke();

      // 平滑曲线：相邻两点中点作控制点的三次贝塞尔（首页同款手法）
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
        grad.addColorStop(0, CURVE_FILL_TOP);
        grad.addColorStop(1, CURVE_FILL_BOTTOM);
        ctx.fillStyle = grad;
        ctx.fill();
      }

      // 4. 描边曲线（1 点时跳过）
      if (n > 1) {
        tracePath();
        ctx.strokeStyle = CURVE_STROKE;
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
          ctx.fillStyle = CURVE_HALO;
          ctx.fill();
        }
        ctx.beginPath();
        ctx.arc(xs[i], ys[i], isLast ? 3.5 : 3, 0, Math.PI * 2);
        ctx.fillStyle = isLast ? CURVE_END : CURVE_STROKE;
        ctx.fill();

        // 数值标签（末点强调色）
        ctx.font = isLast ? "bold 12px sans-serif" : "11px sans-serif";
        ctx.textBaseline = "bottom";
        ctx.fillStyle = isLast ? CURVE_END : "#5f6f67";
        ctx.fillText(vals[i].toFixed(1), xs[i], ys[i] - 7);

        // 日期刻度
        ctx.font = "10px sans-serif";
        ctx.textBaseline = "top";
        ctx.fillStyle = LABEL;
        ctx.fillText(dates[i], xs[i], axisY + 6);
      }
    });
  });
}

// v-if 互斥：切回体重 tab 时 canvas 节点是新建的，必须重画
watch(current, (i) => {
  if (i === 0) {
    nextTick(() => {
      initRuler();
      renderWeightCurve();
    });
  } else {
    // 切走后节点销毁，旧 context 作废，回来时重新初始化
    rulerCtx = null;
    rulerCanvasNode = null;
  }
});

// 切换单位：体重曲线的数值口径跟着变，重画（BMI 刻度条与单位无关）
watch(isJin, () => {
  if (current.value === 0) nextTick(renderWeightCurve);
});

onShow(() => {
  syncTabBar("pages/record/record");
  // 补记：从减肥日历带着「日期 + 记录类型」进来时，日期必须停在目标日，不能是今天
  const intent = consumeIntent();
  if (intent) {
    if (intent.date) curDate.value = intent.date;
    if (intent.tab != null) current.value = Number(intent.tab);
  } else {
    const tab = uni.getStorageSync("record_tab");
    if (tab !== "") {
      current.value = Number(tab);
      uni.removeStorageSync("record_tab");
    }
    // 从「选择食物」二级页返回时不要把补记日期冲掉
    if (!keepDateOnShow.value) curDate.value = today();
  }
  keepDateOnShow.value = false;
  loadDay();
  if (current.value === 0) nextTick(initRuler);
});
</script>

<style scoped lang="scss">
.photo-record-note {
  display: block;
  font-size: 22rpx;
  color: var(--ink-3);
  margin-top: 4rpx;
}
.page {
  min-height: 100vh;
  padding: 24rpx 0 calc(140rpx + env(safe-area-inset-bottom));
  background: var(--bg);
  box-sizing: border-box;
}

/* ============ 体重 tab（v8 设计稿：记录卡 + 趋势卡 + 历史列表 · 稿内绿色系配色） ============ */
/* 记录体重卡：白色底（稿内绿色渐变改为白，绿色只留在按钮/徽标等点缀上） */
.wc-card {
  margin: 36rpx var(--pad-x) 0;
  padding: 31rpx;
  border-radius: 56rpx;
  background: #ffffff;
  border: 1rpx solid rgba(23, 34, 30, 0.055);
  box-shadow: 0 32rpx 84rpx rgba(29, 44, 38, 0.06);
}
.wc-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 18rpx;
}
.wc-title-wrap {
  display: flex;
  align-items: center;
  gap: 12rpx;
  min-width: 0;
}
.wc-title {
  font-size: 30rpx;
  font-weight: 800;
  letter-spacing: -1rpx;
  color: #17221e;
}

/* 大数字体重（weight-display） */
.w-display {
  margin-top: 56rpx;
  display: flex;
  justify-content: center;
  align-items: flex-end;
  gap: 11rpx;
}
.w-num {
  font-size: 106rpx;
  line-height: 0.9;
  letter-spacing: -5rpx;
  font-weight: 800;
  color: #17221e;
  font-variant-numeric: tabular-nums;
  transition: transform var(--d-base) var(--e-out);
  &.dragging {
    transform: scale(1.02);
  }
}
/* 点击数字后的键入态：同字号输入框，底部绿色下划线提示可编辑 */
.w-num-edit {
  width: 340rpx;
  height: 100rpx;
  text-align: center;
  font-size: 88rpx;
  font-weight: 800;
  letter-spacing: -4rpx;
  color: #17221e;
  border-bottom: 4rpx solid rgba(49, 93, 80, 0.3);
  background: transparent;
  font-variant-numeric: tabular-nums;
}
.w-unit {
  font-size: 30rpx;
  font-weight: 800;
  color: #697a72;
}

/* 刻度尺（v8：胶囊槽；卡片改白底后用浅灰绿凹槽） */
.ruler-wrap {
  position: relative;
  margin-top: 56rpx;
  height: 140rpx;
  border-radius: 38rpx;
  background: #f4f6f4;
  border: 1rpx solid rgba(49, 93, 80, 0.08);
  overflow: hidden;
}
.ruler-canvas {
  width: 100%;
  height: 100%;
  display: block;
}
.ruler-help {
  display: block;
  margin-top: 18rpx;
  text-align: center;
  font-size: 20rpx;
  font-weight: 700;
  color: #798680;
  transition: color var(--d-fast) var(--e-out);
}

/* 保存 / 取消 行（卡内，按稿） */
.wc-actions {
  display: flex;
  gap: 16rpx;
  margin-top: 27rpx;
}
.wc-cancel {
  width: 176rpx;
  height: 86rpx;
  border-radius: 29rpx;
  background: #ffffff;
  border: 1rpx solid rgba(49, 93, 80, 0.18);
  color: #527363;
  font-size: 24rpx;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
}
.wc-cancel-hover {
  background: #edf4f0;
}
.wc-save {
  flex: 1;
  min-width: 0;
  height: 86rpx;
  border-radius: 29rpx;
  background: #274d42;
  color: #ffffff;
  font-size: 28rpx;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 20rpx 40rpx rgba(39, 77, 66, 0.15);
}
.wc-save-hover {
  opacity: 0.92;
  transform: scale(0.99);
}

/* 区块标题（section-title） */
.sec-title {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin: 42rpx calc(var(--pad-x) + 6rpx) 20rpx;
}
.st-title-row {
  display: flex;
  align-items: center;
  gap: 10rpx;
}
.st-b {
  font-size: 30rpx;
  font-weight: 800;
  color: #17221e;
}
.st-s {
  font-size: 18rpx;
  font-weight: 700;
  color: #76817a;
}

/* 趋势卡（trend-card）：白底，标题+图标进卡内 */
.trend-card-v8 {
  margin: 36rpx var(--pad-x) 0;
  padding: 27rpx 25rpx 22rpx;
  border-radius: 47rpx;
  background: #ffffff;
  border: 1rpx solid rgba(23, 34, 30, 0.055);
  box-shadow: 0 22rpx 62rpx rgba(29, 44, 38, 0.045);
}
.trend-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.trend-title-row {
  display: flex;
  align-items: center;
  gap: 10rpx;
}
.trend-title {
  font-size: 30rpx;
  font-weight: 800;
  color: #17221e;
}
/* 变化胶囊：文案化表达（轻了/重了/持平），浅色底 + 同系深色字 */
.delta-chip {
  flex-shrink: 0;
  padding: 8rpx 24rpx;
  border-radius: 999rpx;
  font-size: 24rpx;
  font-weight: 800;
  letter-spacing: -0.5rpx;
  background: rgba(23, 34, 30, 0.06);
  color: #586b62;
}
.delta-chip.down {
  background: rgba(65, 107, 91, 0.14);
  color: #2f7a55;
}
.delta-chip.up {
  background: rgba(155, 110, 88, 0.16);
  color: #9b6e58;
}
/* 双迷你图：体重（柱+均线）/ BMI（平滑面积线），各自独立量程 */
.mini-block {
  margin-top: 22rpx;
}
.bmi-block {
  margin-top: 52rpx;
}
.mini-label {
  display: block;
  margin-bottom: 6rpx;
  font-size: 25rpx;
  font-weight: 800;
  color: #527363;
}
/* BMI 标题颜色跟随分级 */
.mini-label.good {
  color: #2f7a55;
}
.mini-label.warn {
  color: #c08a2d;
}
.mini-label.bad {
  color: #c4694f;
}
.mini-chart {
  position: relative;
  height: 280rpx;
}
/* BMI 刻度条（健康档案同款短版）：偏瘦/正常/超重/肥胖 四段渐变轨道 */
.bmi-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
}
.bmi-hint {
  font-size: 22rpx;
  font-weight: 700;
  color: #8a958f;
}
.bmi-bar {
  position: relative;
  height: 14rpx;
  border-radius: 999rpx;
  background: linear-gradient(
    90deg,
    #6c9bd1 0 20.6%,
    #416b5b 20.6% 52.9%,
    #d9a05b 52.9% 76.5%,
    #c4694f 76.5% 100%
  );
}
.bmi-cursor {
  position: absolute;
  top: -7rpx;
  width: 8rpx;
  height: 28rpx;
  margin-left: -4rpx;
  border-radius: 999rpx;
  background: #17221e;
  box-shadow: 0 0 0 4rpx #ffffff;
}
.bmi-marks {
  display: flex;
  justify-content: space-between;
  margin-top: 16rpx;
  font-size: 22rpx;
  font-weight: 700;
  color: #76817a;
}
.tc-empty {
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 40rpx;
  text-align: center;
  font-size: 20rpx;
  color: #7e8983;
}
.trend-canvas {
  width: 100%;
  height: 100%;
  display: block;
}

/* 最近记录列表（history-list） */
.hist-list {
  margin: 0 var(--pad-x);
  overflow: hidden;
  border-radius: 44rpx;
  background: #ffffff;
  border: 1rpx solid rgba(23, 34, 30, 0.055);
  box-shadow: 0 22rpx 62rpx rgba(29, 44, 38, 0.045);
}
.hist-row {
  min-height: 107rpx;
  padding: 18rpx 22rpx;
  display: grid;
  grid-template-columns: 70rpx minmax(0, 1fr) auto 60rpx;
  gap: 18rpx;
  align-items: center;
  border-bottom: 1rpx solid rgba(23, 34, 30, 0.06);
  &:last-child {
    border-bottom: 0;
  }
}
.hi-icon {
  width: 70rpx;
  height: 70rpx;
  border-radius: 24rpx;
  background: #eef4f0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.hi-date {
  display: block;
  font-size: 26rpx;
  font-weight: 700;
  color: #22302a;
}
.hi-time {
  display: block;
  margin-top: 6rpx;
  font-size: 21rpx;
  font-weight: 600;
  color: #818b85;
}
.hi-right {
  text-align: right;
}
.hi-val {
  display: block;
  font-size: 30rpx;
  font-weight: 800;
  color: #31473e;
}
.hi-del {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 60rpx;
}

/* 日历弹层（点击日期文字弹出，月历快速选日） */
.cal-mask {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 200;
  background: rgba(15, 23, 20, 0.46);
  display: flex;
  align-items: center;
  justify-content: center;
}
.cal-panel {
  width: 650rpx;
  background: #ffffff;
  border-radius: 44rpx;
  padding: 32rpx 26rpx 24rpx;
  box-shadow: 0 30rpx 80rpx rgba(29, 44, 38, 0.22);
}
.cal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.cal-nav {
  width: 64rpx;
  height: 64rpx;
  border-radius: 20rpx;
  background: #f3f4ef;
  display: flex;
  align-items: center;
  justify-content: center;
}
.cal-month {
  font-size: 30rpx;
  font-weight: 800;
  color: #21322a;
}
.cal-week-row {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  margin-top: 26rpx;
}
.cal-w {
  text-align: center;
  font-size: 24rpx;
  font-weight: 800;
  color: #6d7a74;
}
.cal-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  row-gap: 12rpx;
  margin-top: 12rpx;
}
.cal-cell {
  height: 84rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  &:active {
    background: #eef4f0;
  }
}
/* 选中圈画在数字上（60rpx 小圆），而不是整个格子 */
.cal-d {
  width: 60rpx;
  height: 60rpx;
  line-height: 60rpx;
  border-radius: 50%;
  text-align: center;
  font-size: 27rpx;
  font-weight: 700;
  color: #3a4363;
  font-variant-numeric: tabular-nums;
}
.cal-cell.off {
  opacity: 0.3;
}
/* 今天：绿色描边圆圈 + 加粗绿字（与选中态的实心圆区分） */
.cal-cell.today .cal-d {
  color: #274d42;
  font-weight: 800;
  border: 3rpx solid #274d42;
  box-sizing: border-box;
}
.cal-cell.sel .cal-d {
  background: #274d42;
  color: #ffffff;
  font-weight: 800;
  border: 3rpx solid #274d42;
  box-sizing: border-box;
}

/* ============ 分段切换（sticky 吸顶，为表单省高度） ============ */
.tabs {
  display: flex;
  margin: 0 var(--pad-x);
  background: var(--card);
  border: 1rpx solid var(--line);
  border-radius: var(--r-pill);
  padding: 8rpx;
  box-shadow: var(--shadow-card);
  position: sticky;
  top: 0;
  z-index: 10;
}
.tab {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 76rpx;
  font-size: 30rpx;
  font-weight: 500;
  color: var(--ink-3);
  border-radius: var(--r-pill);
  transition: all var(--d-base) var(--e-out);
  &.on {
    background: #274d42;
    color: var(--on-brand);
    font-weight: 600;
    box-shadow: 0 16rpx 36rpx rgba(39, 77, 66, 0.18);
  }
}

/* ============ 日期条（胶囊：实心三角箭头 + 中间日期，点击弹日历） ============ */
.date-bar {
  display: flex;
  justify-content: center;
  padding: 16rpx var(--pad-x) 4rpx;
}
.date-pill {
  display: flex;
  align-items: center;
  gap: 24rpx;
  background: var(--card);
  border: 1rpx solid var(--line);
  border-radius: var(--r-pill);
  padding: 10rpx 20rpx;
  box-shadow: var(--shadow-card);
}
.date-pill-txt {
  min-width: 220rpx;
  text-align: center;
  font-size: 30rpx;
  font-weight: 650;
  color: var(--ink);
}
/* 实心三角箭头（纯 CSS，免切图） */
.tri {
  width: 0;
  height: 0;
  border-top: 11rpx solid transparent;
  border-bottom: 11rpx solid transparent;
}
.tri-left {
  border-right: 14rpx solid var(--ink-2);
}
.tri-right {
  border-left: 14rpx solid var(--ink-2);
}
.d-arrow {
  width: 64rpx;
  height: 64rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  &:active {
    background: var(--surface-2);
  }
  &.dim {
    opacity: 0.35;
  }
}

/* ============ 卡片 ============ */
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
}
.card-title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--ink);
  letter-spacing: -0.4rpx;
}
.tip-inline {
  font-size: 22rpx;
  color: var(--ink-3);
}
.sum-tag {
  font-size: 22rpx;
  color: var(--brand-deep);
  background: var(--brand-tint);
  padding: 6rpx 16rpx;
  border-radius: var(--r-pill);
}

/* ============ 表单 ============ */
.field {
  margin-bottom: 24rpx;
  &.big {
    margin-bottom: 24rpx;
  }
}
.field-row {
  display: flex;
  gap: 20rpx;
}
.flex1 {
  flex: 1;
  min-width: 0;
}
.label {
  display: block;
  font-size: 27rpx;
  font-weight: 600;
  color: var(--ink-2);
  margin-bottom: 12rpx;
}
.input-wrap {
  position: relative;
}
.input {
  height: 92rpx;
  width: 100%;
  background: var(--card);
  border: 1rpx solid var(--line-strong);
  border-radius: var(--r-md);
  padding: 0 24rpx;
  font-size: 30rpx;
  color: var(--ink);
  box-sizing: border-box;
  transition: border-color var(--d-fast) var(--e-out);
  &:focus { border-color: var(--brand); }
}
/* 大录入框：一屏唯一的视觉重心 */
.big-input {
  height: 112rpx;
  font-size: 48rpx;
  font-weight: 700;
  letter-spacing: -1rpx;
  font-variant-numeric: tabular-nums;
}
.unit-suffix {
  position: absolute;
  right: 24rpx;
  top: 50%;
  transform: translateY(-50%);
  font-size: 28rpx;
  color: var(--ink-3);
  font-weight: 500;
}
.big-input ~ .unit-suffix {
  font-size: 32rpx;
}

/* ============ 主按钮 ============ */
.btn {
  width: 100%;
  height: 100rpx;
  border-radius: var(--r-pill);
  background: var(--grad-brand);
  color: var(--on-brand);
  font-size: 32rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 12rpx;
  box-shadow: var(--shadow-btn);
}
button.btn {
  line-height: 1.2;
}
.hint {
  display: block;
  text-align: center;
  font-size: 22rpx;
  color: var(--ink-3);
  margin-top: 20rpx;
}

/* ============ 历史行 ============ */
.row {
  display: flex;
  align-items: center;
  padding: 16rpx 0;
  &:not(:last-child) {
    border-bottom: 1rpx solid var(--line);
  }
}
.row-date {
  width: 110rpx;
  flex-shrink: 0;
  .rd-main {
    display: block;
    font-size: 26rpx;
    font-weight: 600;
    color: var(--ink);
    font-variant-numeric: tabular-nums;
  }
  .rd-sub {
    display: block;
    font-size: 18rpx;
    color: var(--ink-3);
    margin-top: 4rpx;
    font-variant-numeric: tabular-nums;
  }
}
.row-main {
  font-size: 28rpx;
  color: var(--ink);
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.rm-num {
  font-size: 32rpx;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.rm-unit {
  font-size: 22rpx;
  color: var(--ink-3);
}
.chip {
  font-size: 18rpx;
  padding: 4rpx 12rpx;
  border-radius: var(--r-pill);
  margin-left: 12rpx;
  flex-shrink: 0;
  &.blue {
    color: var(--blue);
    background: var(--blue-tint);
  }
  &.green {
    color: var(--brand);
    background: var(--brand-tint);
  }
}
/* 删除：32px 图标块 + 隐形热区，避免与数值挤在一行误触 */
.del {
  font-size: 22rpx;
  font-weight: 600;
  color: var(--red);
  background: var(--red-tint);
  width: 64rpx;
  height: 64rpx;
  border-radius: var(--r-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-left: 12rpx;
  position: relative;
  &::after { content: ""; position: absolute; inset: -12rpx; }
}
.row-kcal {
  text-align: right;
  flex-shrink: 0;
  margin-right: 8rpx;
  .rk-num {
    font-size: 28rpx;
    font-weight: 600;
    color: var(--brand);
    font-variant-numeric: tabular-nums;
  }
  .rk-unit {
    font-size: 20rpx;
    color: var(--ink-3);
  }
  &.none {
    font-size: 20rpx;
    color: var(--amber);
  }
}
.row-dur {
  font-size: 20rpx;
  color: var(--ink-3);
  background: var(--surface-2);
  padding: 6rpx 12rpx;
  border-radius: var(--r-pill);
  margin-right: 6rpx;
  flex-shrink: 0;
  font-variant-numeric: tabular-nums;
}
.ex-ico {
  width: 60rpx;
  height: 60rpx;
  background: var(--blue-tint);
  border-radius: 18rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 30rpx;
  margin-right: 16rpx;
  flex-shrink: 0;
}

/* ============ 饮食面板：青绿主题（对齐首页/体重页主视觉） ============ */
/* 局部重映射品牌令牌，面板内所有 var(--brand*) 自动转青绿，撤出只改这一处 */
.panel-diet {
  --brand: #0c6e4d;
  --brand-fill: #0f8a60;
  --brand-deep: #0a5540;
  --brand-tint: #e2f3ea;
  --grad-brand: linear-gradient(135deg, #16a06f 0%, #0a5540 100%);
  --shadow-btn: 0 10rpx 24rpx rgba(15, 122, 74, 0.24);

  /* 卡片骨架与体重卡 wc-card 对齐：同上边距 / 圆角 / 内边距 / 描边 / 投影 */
  .card {
    margin-top: 36rpx;
    border-radius: 56rpx;
    padding: 31rpx;
    border-color: rgba(23, 34, 30, 0.055);
    box-shadow: 0 32rpx 84rpx rgba(29, 44, 38, 0.06);
  }
}

/* —— ① 饮食摄入 Hero —— */
.diet-hero {
  padding-bottom: 24rpx;
}
/* 标题行：与体重卡 wc-head 同规格（30rpx / 800）；右侧放日期胶囊 */
.diet-hero .hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12rpx;
}
.diet-hero .head-l {
  display: flex;
  align-items: center;
  gap: 10rpx;
}
.diet-hero .card-title {
  font-size: 30rpx;
  font-weight: 800;
  letter-spacing: -1rpx;
}
/* 卡片头侧边的小号日期胶囊（体重/饮食卡共用） */
.date-pill.sm {
  gap: 10rpx;
  padding: 6rpx 12rpx;
}
.date-pill.sm .date-pill-txt {
  min-width: 140rpx;
  font-size: 25rpx;
  font-weight: 700;
}
.date-pill.sm .d-arrow {
  width: 40rpx;
  height: 40rpx;
}
.date-pill.sm .tri {
  border-top-width: 8rpx;
  border-bottom-width: 8rpx;
}
.date-pill.sm .tri-left {
  border-right-width: 10rpx;
}
.date-pill.sm .tri-right {
  border-left-width: 10rpx;
}
/* 半圆弧仪表：两侧摄入/消耗，中间弧形进度 */
.arc-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12rpx;
  margin-top: 20rpx;
}
.arc-side {
  min-width: 150rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4rpx;
}
.as-num {
  font-size: 44rpx;
  font-weight: 800;
  color: var(--ink);
  letter-spacing: -1rpx;
}
.as-label {
  font-size: 20rpx;
  color: var(--ink-3);
  font-weight: 600;
}
/* 开口圆弧仪表：240° 弧 + 底部 120° 开口（不封口），--p 为进度对应的锥形占比 */
.arc-gauge {
  --arc-color: #0f8a60;
  width: 280rpx;
  height: 280rpx;
  border-radius: 50%;
  background: conic-gradient(
    from 240deg,
    var(--arc-color) var(--p),
    var(--surface-2) var(--p, 0%) 66.67%,
    transparent 66.67%
  );
  position: relative;
  flex-shrink: 0;
  &.over {
    --arc-color: #ce7226;
  }
}
.arc-hole {
  position: absolute;
  inset: 26rpx;
  background: var(--card);
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2rpx;
}
.arc-rest-label {
  font-size: 22rpx;
  color: var(--ink-3);
  font-weight: 600;
}
.arc-rest {
  font-size: 50rpx;
  font-weight: 800;
  color: var(--ink);
  line-height: 1.15;
}
.arc-sub {
  font-size: 20rpx;
  color: var(--ink-4);
  font-weight: 600;
  margin-top: 6rpx;
}
/* 三大营养素（碳水/蛋白质/脂肪）：竖排居中第一版 */
.macro-row {
  margin-top: 22rpx;
  display: flex;
}
.macro-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
}
.macro-ring {
  width: 108rpx;
  height: 108rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.macro-hole {
  width: 82rpx;
  height: 82rpx;
  border-radius: 50%;
  background: var(--card);
  display: flex;
  align-items: center;
  justify-content: center;
}
.mr-pct {
  font-size: 24rpx;
  font-weight: 800;
  color: var(--ink);
  line-height: 1;
}
.macro-name {
  font-size: 23rpx;
  font-weight: 700;
  color: var(--ink-2);
}
.macro-val {
  font-size: 21rpx;
  color: var(--ink-3);
  font-weight: 600;
}

/* ============ 餐次卡：Tab + 当前餐次详情，一张完整白卡（无连接桥） ============ */
/* 卡头「记录饮食」 */
.meal-card-head {
  display: flex;
  align-items: center;
  gap: 10rpx;
  margin-bottom: 22rpx;
}
.meal-card-title {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.4rpx;
}
.meal-card {
  overflow: hidden;
}
/* Tab 区：浅灰底 + 白色选中项，类似系统 Segmented Control */
.meal-tabs {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 6rpx;
  padding: 6rpx;
  background: #f4f6f7;
  border-radius: 30rpx;
}
.meal-tab {
  position: relative;
  min-width: 0;
  min-height: 118rpx;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: 24rpx;
  background: transparent;
  transition: background var(--d-fast) var(--e-out), box-shadow var(--d-fast) var(--e-out);
  &.on {
    background: #ffffff;
    box-shadow: 0 4rpx 12rpx rgba(25, 45, 55, 0.06);
  }
}
.mt-line {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6rpx;
  min-width: 0;
}
.mt-name {
  font-size: 27rpx;
  font-weight: 600;
  color: #667181;
  line-height: 1.2;
  white-space: nowrap;
}
.meal-tab.on .mt-name {
  color: #176f56;
  font-weight: 700;
}
/* 第二行只表达「已记录 / 未记录」，热量不放这里 */
.mt-state {
  margin-top: 4rpx;
  font-size: 21rpx;
  font-weight: 600;
  color: #a0a8b3;
  line-height: 1.2;
  white-space: nowrap;
  &.done {
    color: #41846f;
  }
}
.meal-tab.on .mt-state {
  color: #347f68;
}
/* 当前餐次标题 + 总热量 pill */
.meal-cur {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-top: 36rpx;
}
.meal-cur-name {
  display: flex;
  align-items: center;
  gap: 10rpx;
  min-width: 0;
}
.meal-cur-dot {
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  background: #16805f;
  flex: none;
}
.meal-cur-title {
  font-size: 31rpx;
  font-weight: 700;
  color: var(--ink);
  white-space: nowrap;
}
.meal-cur-kcal {
  flex: none;
  font-size: 23rpx;
  font-weight: 700;
  color: #23765e;
  background: #eaf5f1;
  padding: 8rpx 20rpx;
  border-radius: var(--r-pill);
  font-variant-numeric: tabular-nums;
  &.none {
    color: #939ca8;
    background: #f2f5f6;
  }
}

/* 食物列表：一个大浅灰圆角容器 + 行间细分割线（不单卡） */
.mf-list {
  margin-top: 20rpx;
  background: #f7f9fa;
  border-radius: 20rpx;
  padding: 6rpx 24rpx;
}
.mf-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 20rpx 0;
  & + .mf-row {
    border-top: 1rpx solid #eef1f2;
  }
}
.mf-name {
  flex: 1;
  min-width: 0;
  font-size: 26rpx;
  font-weight: 600;
  color: var(--ink);
}
.mf-g {
  flex: none;
  min-width: 90rpx;
  text-align: right;
  font-size: 22rpx;
  font-weight: 500;
  color: #a0a8b3;
  font-variant-numeric: tabular-nums;
}
.mf-kcal {
  flex: none;
  min-width: 130rpx;
  text-align: right;
  font-size: 24rpx;
  font-weight: 600;
  color: #5a6a75;
  font-variant-numeric: tabular-nums;
}

/* 空态：轻量，不高、不放插画 */
.meal-empty {
  margin-top: 20rpx;
  min-height: 190rpx;
  background: #f8fafb;
  border-radius: 20rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
}
.me-t {
  font-size: 26rpx;
  font-weight: 600;
  color: #667181;
}
.me-s {
  font-size: 22rpx;
  color: #a0a8b3;
}
/* 空餐次的捷径：一键复制上一次同餐次 */
.meal-copy {
  margin-top: 20rpx;
  padding: 14rpx 34rpx;
  border-radius: var(--r-pill);
  background: #ffffff;
  border: 1rpx solid #d9e8e2;
  color: #17745a;
  font-size: 24rpx;
  font-weight: 600;
  transition: opacity var(--d-fast) var(--e-out);
  &:active {
    opacity: 0.7;
  }
}

/* 唯一主操作：浅绿轻量按钮，进入食物选择二级页 */
.meal-add {
  margin-top: 20rpx;
  height: 86rpx;
  border-radius: var(--r-pill);
  background: #e7f4ef;
  color: #17745a;
  font-size: 28rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: opacity var(--d-fast) var(--e-out);
  &:active {
    opacity: 0.85;
  }
}

/* 智能入口：AI识别 | 一句话记录，低视觉权重 */
.meal-entries {
  display: flex;
  align-items: stretch;
  margin-top: 8rpx;
}
.entry {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12rpx;
  padding: 16rpx 0;
  transition: opacity var(--d-fast) var(--e-out);
  &:active {
    opacity: 0.65;
  }
  &.on .entry-t {
    color: #176f56;
  }
}
.entry-sep {
  flex: none;
  width: 1rpx;
  background: #eef1f2;
  margin: 12rpx 0;
}
.entry-ico {
  width: 52rpx;
  height: 52rpx;
  border-radius: 16rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
  &.e-ai {
    background: #eaf3fb;
  }
  &.e-quick {
    background: #e9f4ef;
  }
}
.entry-copy {
  display: flex;
  flex-direction: column;
  gap: 2rpx;
  min-width: 0;
}
.entry-t {
  font-size: 26rpx;
  font-weight: 600;
  color: var(--ink-2);
  white-space: nowrap;
}
.entry-s {
  font-size: 20rpx;
  color: #a0a8b3;
  white-space: nowrap;
}

/* ============ 底部弹层：AI识别 / 一句话记录 ============ */
/* 写法对齐首页「饮水设置」弹层：页面层天然盖住自定义 TabBar，遮罩挡穿透 */
.sheet-mask {
  position: fixed;
  inset: 0;
  z-index: 98;
  background: rgba(13, 24, 21, 0.4);
  animation: sheet-fade var(--d-fast) var(--e-out);
}
.sheet {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 99;
  background: #ffffff;
  border-radius: 40rpx 40rpx 0 0;
  padding: 16rpx 32rpx calc(40rpx + env(safe-area-inset-bottom));
  box-shadow: 0 -18rpx 55rpx rgba(22, 33, 29, 0.17);
  max-height: 84vh;
  overflow-y: auto;
  box-sizing: border-box;
  animation: sheet-up var(--d-base) var(--e-out);
}
@keyframes sheet-fade {
  from { opacity: 0; }
  to { opacity: 1; }
}
@keyframes sheet-up {
  from { transform: translateY(100%); }
  to { transform: translateY(0); }
}
.sheet-grab {
  width: 72rpx;
  height: 8rpx;
  border-radius: 4rpx;
  background: #e8ecef;
  margin: 4rpx auto 16rpx;
}
.sheet-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20rpx;
}
.sheet-title {
  font-size: 32rpx;
  font-weight: 700;
  color: var(--ink);
}
.sheet-close {
  width: 52rpx;
  height: 52rpx;
  border-radius: 50%;
  background: #f2f5f6;
  color: #9aa3ae;
  font-size: 34rpx;
  line-height: 50rpx;
  text-align: center;
  flex: none;
}
.sheet-textarea {
  width: 100%;
  min-height: 180rpx;
  box-sizing: border-box;
  background: #f7f9fa;
  border-radius: 20rpx;
  padding: 22rpx 24rpx;
  font-size: 28rpx;
  color: var(--ink);
  line-height: 1.5;
}
.sheet-ph {
  color: #a0a8b3;
}
.sheet-note {
  display: block;
  margin: 14rpx 4rpx 0;
  font-size: 22rpx;
  color: #a0a8b3;
}
.sheet .kb-items {
  margin-top: 20rpx;
}
.sheet-btn {
  width: 100%;
  height: 92rpx;
  margin-top: 24rpx;
  border-radius: var(--r-pill);
  background: #17745a;
  color: #ffffff;
  font-size: 30rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: opacity var(--d-fast) var(--e-out);
  &.busy {
    opacity: 0.55;
  }
  &[disabled] {
    opacity: 0.55;
  }
  &.save {
    margin-top: 16rpx;
    background: #e7f4ef;
    color: #17745a;
  }
}

.chip {
  display: inline-flex;
  align-items: center;
  gap: 10rpx;
  position: relative;
  background: var(--surface-2);
  border-radius: var(--r-pill);
  padding: 14rpx 40rpx 14rpx 26rpx;
  max-width: 340rpx;
  transition: transform var(--d-fast) var(--e-out);
}
.chip:active {
  transform: scale(0.94);
}
.chip-name {
  font-size: 27rpx;
  font-weight: 650;
  color: var(--ink);
  max-width: 190rpx;
}
.chip-kcal {
  font-size: 21rpx;
  color: var(--ink-4);
  font-weight: 600;
}
.favorite-mark {
  position: absolute;
  top: -8rpx;
  right: -2rpx;
  opacity: 0.9;
}

.kb-items {
  margin-top: 16rpx;
  padding: 16rpx 20rpx;
  border-radius: var(--r-md);
  background: var(--surface-2);
}
.kb-item {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 20rpx;
  padding: 6rpx 0;
}
.kbi-name {
  flex: 1;
  font-size: 25rpx;
  color: var(--ink-2);
}
.kbi-amt {
  flex-shrink: 0;
  font-size: 24rpx;
  color: var(--ink-3);
  font-variant-numeric: tabular-nums;
}
.kb-note {
  display: block;
  margin-top: 10rpx;
  font-size: 21rpx;
  color: var(--ink-3);
}

/* ============ 食物搜索结果 ============ */
.food-list {
  max-height: 460rpx;
  overflow-y: auto;
  margin-bottom: 20rpx;
}
.food-item {
  display: flex;
  align-items: center;
  padding: 20rpx 24rpx;
  border-radius: var(--r-md);
  background: var(--surface-2);
  margin-bottom: 12rpx;
  border: 1rpx solid transparent;
  &.picked {
    background: var(--brand-tint);
    border-color: var(--brand);
  }
}
.food-main {
  flex: 1;
  min-width: 0;
}
.food-name {
  display: block;
  font-size: 28rpx;
  font-weight: 500;
  color: var(--ink);
}
.food-cat {
  font-size: 20rpx;
  color: var(--ink-3);
  margin-top: 4rpx;
  display: block;
}
.food-kcal {
  flex-shrink: 0;
  .fk-num {
    font-size: 26rpx;
    font-weight: 600;
    color: var(--ink-2);
  }
  .fk-unit {
    font-size: 20rpx;
    color: var(--ink-3);
  }
}
.food-check {
  width: 40rpx;
  height: 40rpx;
  border-radius: 50%;
  background: var(--grad-brand);
  color: var(--on-brand);
  font-size: 24rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-left: 16rpx;
  flex-shrink: 0;
}
/* 收藏星标：小热区但可点，选中变琥珀色 */
.fav-btn {
  width: 56rpx;
  height: 56rpx;
  margin-left: 8rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.amount-box {
  background: var(--surface-2);
  border-radius: var(--r-md);
  padding: 24rpx;
  margin-bottom: 20rpx;
}
.amount-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16rpx;
}
.amount-name {
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink);
}
.amount-density {
  flex-shrink: 0;
  font-size: 22rpx;
  color: var(--ink-3);
}
.macro-line {
  display: block;
  margin-top: 6rpx;
  font-size: 21rpx;
  color: var(--ink-3);
}
/* 一屏唯一的重心：大数字 + 下划线，跟常见记食 App 的手感一致 */
.qty-input {
  width: 100%;
  height: 112rpx;
  margin-top: 12rpx;
  padding: 0;
  text-align: center;
  font-size: 56rpx;
  font-weight: 700;
  letter-spacing: -1rpx;
  color: var(--ink);
  background: transparent;
  border-bottom: 2rpx solid var(--line-strong);
  font-variant-numeric: tabular-nums;
}
.qty-ph {
  font-size: 40rpx;
  font-weight: 400;
  color: var(--ink-3);
}
.unit-row {
  display: flex;
  gap: 10rpx;
  margin-top: 24rpx;
}
.unit-chip {
  flex: 1;
  min-width: 0;
  padding: 14rpx 4rpx;
  text-align: center;
  font-size: 24rpx;
  color: var(--ink-3);
  background: var(--card);
  border: 1rpx solid var(--line-strong);
  border-radius: var(--r-md);
  transition: all var(--d-fast) var(--e-out);
  &.on {
    background: var(--brand-tint);
    border-color: var(--brand);
    color: var(--brand-deep);
    font-weight: 600;
  }
}
.amount-eq {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16rpx;
  margin-top: 18rpx;
  .ae-sub {
    font-size: 22rpx;
    color: var(--ink-3);
  }
  .ae-right {
    flex-shrink: 0;
  }
  .ae-num {
    font-size: 32rpx;
    font-weight: 700;
    color: var(--brand-deep);
    font-variant-numeric: tabular-nums;
  }
  .ae-unit {
    font-size: 20rpx;
    color: var(--ink-3);
  }
}

/* ============ 运动 ============ */
.chip-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-bottom: 24rpx;
}
.chip {
  display: flex;
  align-items: center;
  padding: 16rpx 24rpx;
  background: var(--surface-2);
  border-radius: var(--r-pill);
  font-size: 26rpx;
  color: var(--ink-2);
  border: 1rpx solid transparent;
  &.on {
    background: var(--brand-tint);
    color: var(--brand-deep);
    border-color: var(--brand);
    font-weight: 600;
  }
}
.chip-met {
  font-size: 18rpx;
  color: var(--brand);
  margin-left: 8rpx;
  background: var(--card);
  padding: 4rpx 12rpx;
  border-radius: var(--r-pill);
}
.estimate {
  display: flex;
  flex-direction: column;
  align-items: center;
  background: var(--brand-tint);
  border-radius: var(--r-md);
  padding: 24rpx;
  margin-top: 16rpx;
  .est-ico {
    display: flex;
    justify-content: center;
    margin-bottom: 8rpx;
  }
  .est-main {
    font-size: 30rpx;
    font-weight: 600;
    color: var(--brand-deep);
  }
  .est-sub {
    font-size: 20rpx;
    color: var(--ink-3);
    margin-top: 6rpx;
  }
}
.divider-line {
  display: flex;
  align-items: center;
  margin: 6rpx 0 24rpx;
  .dl-text {
    font-size: 22rpx;
    color: var(--ink-3);
    padding: 0 20rpx;
  }
  &::before,
  &::after {
    content: "";
    flex: 1;
    height: 1rpx;
    background: var(--line);
  }
}
.intensity-row {
  display: flex;
  gap: 12rpx;
}
.intensity {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20rpx 0;
  border-radius: var(--r-md);
  background: var(--surface-2);
  font-size: 26rpx;
  color: var(--ink-2);
  &.on {
    background: var(--brand-tint);
    color: var(--brand-deep);
    font-weight: 600;
  }
}
</style>
