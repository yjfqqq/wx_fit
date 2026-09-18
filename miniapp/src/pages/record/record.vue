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

    <!-- 日期切换 -->
    <view class="date-bar">
      <view class="d-arrow" @click="shiftDay(-1)">
        <AppIcon name="chevron-left" size="36" />
      </view>
      <view class="date-text">
        <text class="d-main">{{ dateText }}</text>
        <text class="d-sub">{{ dateFull }}</text>
      </view>
      <view class="d-arrow" :class="{ dim: isToday }" @click="shiftDay(1)">
        <AppIcon name="chevron-right" size="36" />
      </view>
    </view>

    <!-- ============ 体重（v8/v9 定稿：步进 + 对比 + 趋势 + 折叠） ============ -->
    <view v-if="current === 0" class="panel panel-weight">
      <view class="card">
        <view class="card-head">
          <view class="head-l">
            <text class="card-title">{{ isToday ? "今日体重" : dateText + "体重" }}</text>
          </view>
          <text class="card-note">单位：我的 → 设置</text>
        </view>

        <!-- 大输入 + ±0.1 步进 -->
        <view class="wrow">
          <view class="stepper">
            <view class="step hit" hover-class="step-hover" aria-label="减少 0.1 公斤" @click="stepWeight(-1)">
              <AppIcon name="minus" size="30" variant="brand" />
            </view>
          </view>
          <view class="winput-wrap" :class="{ focus: weightFocused, err: !!weightErr }">
            <input
              class="winput"
              type="digit"
              inputmode="decimal"
              v-model="weightForm.weight_kg"
              :placeholder="weightPlaceholder"
              aria-label="体重"
              @focus="weightFocused = true"
              @blur="weightFocused = false"
            />
            <text class="wunit" v-if="weightForm.weight_kg">{{ weightUnitLabel }}</text>
          </view>
          <view class="stepper">
            <view class="step hit" hover-class="step-hover" aria-label="增加 0.1 公斤" @click="stepWeight(1)">
              <AppIcon name="plus" size="30" variant="brand" />
            </view>
          </view>
        </view>
        <text class="field-err" v-if="weightErr">{{ weightErr }}</text>

        <!-- 对比行：较上次 / 当天已记 -->
        <view class="delta-line" v-if="hasDayRecord && !isWeightEdited">
          <view class="delta-l">
            <text class="pill g">已记</text>
            <text class="delta-note">{{ dayRecordText }}，保存将覆盖这一条</text>
          </view>
          <text class="delta-r num">本周已记 {{ weekWeightCount }} 天</text>
        </view>
        <view class="delta-line" v-else>
          <view class="delta-l" v-if="prevWeightRec">
            <text>较 {{ prevWeightRec.record_date.slice(5).replace("-", "/") }}</text>
            <template v-if="inputDelta">
              <view class="delta" :class="inputDelta.cls">
                <view class="arw" v-if="inputDelta.cls !== 'flat'" />
                <text>{{ inputDelta.text }}</text>
              </view>
            </template>
            <text v-else class="delta-note">{{ formatWeight(prevWeightRec.weight_kg) }} {{ weightUnitLabel }}</text>
          </view>
          <text class="delta-r num">本周已记 {{ weekWeightCount }} 天</text>
        </view>

        <!-- 趋势：按「记录次数」画的迷你折线（点击进趋势页看完整版） -->
        <view class="trend-block" v-if="trendPoints.length" @click="goTrend">
          <view class="trend-head">
            <text class="trend-t">{{ trendRangeLabel }}</text>
            <view class="trend-tap">
              <text>详情</text>
              <AppIcon name="chevron-right" size="22" />
            </view>
          </view>
          <canvas id="wtrend" type="2d" class="trend-canvas" role="img" :aria-label="trendAria"></canvas>
          <view class="trend-foot">
            <text class="tf-l">
              区间 <text class="tf-delta" :class="trendDelta.cls">{{ trendDelta.text }}</text> · 最低 {{ trendMinText }}
            </text>
            <text class="tf-r num">{{ trendPoints.length }} 次记录</text>
          </view>
        </view>
        <view class="trend-block" v-else @click="goTrend">
          <view class="empty-trend">记录一次体重，这里就会出现你的第一条曲线</view>
        </view>

        <!-- 更多指标（折叠） -->
        <view class="fold" hover-class="fold-press" role="button" :aria-expanded="showMore ? 'true' : 'false'" @click="showMore = !showMore">
          <text class="fold-txt">更多指标</text>
          <view class="fold-sub" :class="{ ghost: !hasMoreValues }">
            <text>{{ moreSummary }}</text>
            <view class="rot-wrap" :class="{ rot: showMore }">
              <AppIcon name="chevron-down" size="24" />
            </view>
          </view>
        </view>
        <view class="fold-body" v-if="showMore">
          <view class="field-row">
            <view class="field flex1">
              <text class="label">体脂率 %</text>
              <input class="input" type="digit" v-model="weightForm.body_fat" placeholder="--" />
            </view>
            <view class="field flex1">
              <text class="label">腰围 cm</text>
              <input class="input" type="digit" v-model="weightForm.waist_cm" placeholder="--" />
            </view>
          </view>
          <view class="field">
            <text class="label">备注</text>
            <input class="input" v-model="weightForm.note" placeholder="今天状态如何" />
          </view>
        </view>

        <!-- 最近记录（折叠，删除需二次确认） -->
        <view class="fold" v-if="weightList.length" role="button" :aria-expanded="showRecent ? 'true' : 'false'" @click="showRecent = !showRecent">
          <text class="fold-txt">最近记录</text>
          <view class="fold-sub">
            <text>{{ weightList.length }} 条 · 上次 {{ lastRecordLabel }}</text>
            <view class="rot-wrap" :class="{ rot: showRecent }">
              <AppIcon name="chevron-down" size="24" />
            </view>
          </view>
        </view>
        <view class="rec-list" v-if="showRecent && weightList.length">
          <view class="rec" v-for="w in weightList" :key="w.id">
            <text class="rec-date num">{{ w.record_date.slice(5).replace("-", "/") }}</text>
            <text class="rec-main rec-dim">
              <template v-if="w.body_fat || w.waist_cm">
                <text v-if="w.body_fat">体脂 {{ w.body_fat }}%</text>
                <text v-if="w.body_fat && w.waist_cm"> · </text>
                <text v-if="w.waist_cm">腰围 {{ w.waist_cm }}cm</text>
              </template>
              <text v-else>—</text>
            </text>
            <text class="rec-num num">{{ formatWeight(w.weight_kg) }}<text class="rec-unit"> {{ weightUnitLabel }}</text></text>
            <view class="rec-del hit" aria-label="删除这条记录" @click="confirmDelWeight(w)">
              <AppIcon name="trash" size="30" variant="danger" />
            </view>
          </view>
        </view>
      </view>

      <!-- 吸底行动条（仅体重 tab；输入聚焦时收窄） -->
      <view class="action-bar" :class="{ compact: weightFocused }">
        <button
          class="ab-btn block"
          :disabled="savingWeight || !!weightErr"
          @click="saveWeight"
        >{{ savingWeight ? "保存中…" : hasDayRecord && !isWeightEdited ? "更新体重" : "保存体重" }}</button>
      </view>
    </view>

    <!-- ============ 饮食 ============ -->
    <view v-show="current === 1" class="panel">
      <view class="card">
        <view class="card-head">
          <view class="head-l">
            <text class="head-dot c-amber" />
            <text class="card-title">记录饮食</text>
          </view>
        </view>

        <!-- 餐次 -->
        <view class="meal-tabs">
          <view
            v-for="m in mealTypes"
            :key="m.value"
            class="meal-tab"
            :class="{ on: mealForm.meal_type === m.value }"
            @click="switchMeal(m.value)"
          >
            <view class="meal-ico" :class="'mt' + m.value">
              <AppIcon :name="m.icon" size="34" :variant="m.variant" />
            </view>
            <text class="meal-name">{{ m.label }}</text>
          </view>
        </view>

        <FoodPhotoRecorder :record-date="curDate" :meal-type="mealForm.meal_type" @saved="onPhotoSaved" />

        <!-- 常吃食物：点一下直接记到当前餐次，长按取消收藏 -->
        <view class="quick" v-if="quickFoods.length">
          <view class="quick-head">
            <text class="quick-title">常吃</text>
            <text class="quick-tip">点一下记到{{ mealLabel(mealForm.meal_type) }} · 长按取消收藏</text>
          </view>
          <scroll-view scroll-x class="quick-scroll">
            <view class="quick-chips">
              <view
                v-for="q in quickFoods"
                :key="q.source + ':' + q.ref_id"
                class="chip"
                @click="quickAdd(q)"
                @longpress="onChipLongPress(q)"
              >
                <view class="favorite-mark" v-if="q.favorite_id"><AppIcon name="star" size="24" variant="amber" /></view>
                <text class="chip-name ellipsis">{{ q.name }}</text>
                <text class="chip-kcal">{{ q.amount_g }}g · {{ q.calories }} 千卡</text>
              </view>
            </view>
          </scroll-view>
        </view>

        <!-- 两种录入模式 -->
        <view class="mode-switch">
          <view
            class="mode"
            :class="{ on: mealMode === 'quick' }"
            @click="mealMode = 'quick'"
          >
            <view class="mode-content"><AppIcon name="bolt" size="30" /><text>快速记录</text></view>
          </view>
          <view
            class="mode"
            :class="{ on: mealMode === 'search' }"
            @click="mealMode = 'search'"
          >
            <view class="mode-content"><AppIcon name="search" size="30" /><text>查食物库</text></view>
          </view>
        </view>

        <block v-if="mealMode === 'quick'">
          <view class="field">
            <text class="label">吃了什么</text>
            <input
              class="input"
              v-model="mealForm.title"
              maxlength="64"
              placeholder="例如 午饭 麻辣烫"
            />
          </view>

          <!-- 热量：可手填，也可让 AI 按菜名估算 -->
          <view class="field">
            <view class="label-row">
              <text class="label">这餐热量</text>
              <view
                v-if="aiEstimateAvailable"
                class="kb-act hit"
                :class="{ busy: estimating }"
                @click="estimateQuick"
              >
                <AppIcon name="sparkles" size="26" variant="brand" />
                <text class="kb-act-txt">{{ estimating ? "估算中…" : estimateItems.length ? "重新估算" : "AI 估算" }}</text>
              </view>
            </view>
            <view class="input-wrap">
              <input
                class="input kcal-input"
                type="digit"
                maxlength="6"
                v-model="mealForm.calories"
                placeholder="选填，如 650"
                @input="onCaloriesInput"
              />
              <text class="unit-suffix">千卡</text>
            </view>
            <view class="kb-items" v-if="estimateItems.length">
              <view class="kb-item" v-for="(it, idx) in estimateItems" :key="idx">
                <text class="kbi-name ellipsis">{{ it.name }}</text>
                <text class="kbi-amt">{{ it.amount_g }}g · {{ itemKcal(it) }} 千卡</text>
              </view>
              <text class="kb-note">AI 按常见份量估算，可以直接改上面的数字</text>
            </view>
          </view>

          <text class="tip">不填热量也能记,先记下来最重要</text>
        </block>

        <block v-else>
          <view class="field">
            <text class="label">搜索食物</text>
            <input
              class="input"
              v-model="keyword"
              placeholder="名称或拼音首字母,如 jxr"
              @input="onSearch"
            />
          </view>

          <view class="food-list" v-if="foodResults.length">
            <view
              class="food-item"
              :class="{ picked: pickedFood && pickedFood.id === f.id && !f.is_custom === !pickedFood.is_custom }"
              v-for="f in foodResults"
              :key="(f.is_custom ? 'c' : 's') + f.id"
              @click="pickFood(f)"
            >
              <view class="food-main">
                <text class="food-name">{{ f.name }}</text>
                <text class="food-cat">{{ f.category }} · 1{{ f.common_unit }} ≈ {{ f.unit_weight_g }}g</text>
              </view>
              <view class="food-kcal">
                <text class="fk-num">{{ f.calories_per_100g }}</text>
                <text class="fk-unit"> 千卡/100g</text>
              </view>
              <view class="fav-btn" :class="{ on: isFav(f) }" @click.stop="toggleFav(f)">
                <AppIcon name="star" size="34" :variant="isFav(f) ? 'amber' : 'default'" />
              </view>
              <view class="food-check" v-if="pickedFood && pickedFood.id === f.id && !f.is_custom === !pickedFood.is_custom">
                <AppIcon name="check" size="26" variant="white" />
              </view>
            </view>
          </view>
          <text class="tip" v-else-if="keyword">
            没找到,可以
            <text class="link" @click="goCustom">自己加一个</text>
          </text>

          <view class="amount-box" v-if="pickedFood">
            <view class="amount-head">
              <text class="amount-name">{{ pickedFood.name }}</text>
              <text class="amount-density">{{ pickedFood.calories_per_100g }} 千卡/100g</text>
            </view>
            <text class="macro-line" v-if="pickedMacroText">{{ pickedMacroText }}</text>

            <input
              class="qty-input"
              type="digit"
              v-model="amountInput"
              placeholder="1"
              placeholder-class="qty-ph"
            />

            <!-- 克永远兜底；其余是这份食物的量词 × 小/中/大 -->
            <view class="unit-row">
              <view
                v-for="u in unitOptions"
                :key="u.key"
                class="unit-chip"
                :class="{ on: unitKey === u.key }"
                @click="pickUnit(u.key)"
              >
                {{ u.label }}
              </view>
            </view>

            <view class="amount-eq">
              <text class="ae-sub">{{ amountText }}</text>
              <view class="ae-right">
                <text class="ae-num">≈ {{ kcalText }}</text>
                <text class="ae-unit"> 千卡</text>
              </view>
            </view>
          </view>
        </block>

        <view class="meal-actions">
          <button
            class="btn btn-ghost copy-btn"
            :disabled="copying || !lastMealInfo || !lastMealInfo.from_date"
            @click="copyLast"
          >
            <text class="action-label">{{ copyText }}</text>
          </button>
          <button class="btn btn-primary save-btn" @click="saveMeal">
            <text class="action-label">记录这一餐</text>
          </button>
        </view>
      </view>

      <view class="card" v-if="mealList.length">
        <view class="card-head">
          <view class="head-l">
            <text class="head-dot c-amber" />
            <text class="card-title">今天吃了</text>
          </view>
          <text class="sum-tag">{{ mealList.length }} 条</text>
        </view>
        <view class="row" v-for="m in mealList" :key="m.id">
          <view class="meal-badge" :class="'mt' + m.meal_type">
            <AppIcon :name="mealMeta(m.meal_type).icon" size="22" :variant="mealMeta(m.meal_type).variant" />
            <text>{{ mealLabel(m.meal_type) }}</text>
          </view>
          <view class="row-main">
            <text>{{ m.title }}</text>
            <text v-if="estimateNote(m)" class="photo-record-note">{{ estimateNote(m) }}</text>
          </view>
          <view class="row-kcal" v-if="m.calories != null">
            <text class="rk-num">{{ m.calories }}</text>
            <text class="rk-unit"> 千卡</text>
          </view>
          <text class="row-kcal none" v-else>未计热量</text>
          <text class="del" @click="delMeal(m.id)">删除</text>
        </view>
      </view>
    </view>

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
  </view>
</template>

<script setup>
import { ref, computed, watch, nextTick, getCurrentInstance } from "vue";
import { onShow } from "@dcloudio/uni-app";
import uCharts from "@qiun/ucharts";
import { foodApi, recordApi, statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { syncTabBar } from "@/utils/tabbar";
import { today, niceDate, addDays } from "@/utils/date";
import { consumeIntent } from "@/utils/record-intent";
import {
  GRAM_KEY,
  gramsOfUnit,
  quantityAfterSwitch,
  roundGrams,
  totalGramsOf,
  unitLabelOf,
  unitOptionsOf,
} from "@/utils/portion-unit";
import {
  WEIGHT_UNIT_JIN,
  formatWeight,
  isJin,
  weightToKg,
  weightUnit,
  weightUnitLabel,
} from "@/utils/weight-unit";
import AppIcon from "@/components/AppIcon.vue";
import FoodPhotoRecorder from "@/components/FoodPhotoRecorder.vue";

const user = useUserStore();
const tabs = ["体重", "饮食", "运动"];
const current = ref(0);
const curDate = ref(today());

const isToday = computed(() => curDate.value === today());
const dateText = computed(() => niceDate(curDate.value));
const dateFull = computed(() => {
  const [y, m, d] = curDate.value.split("-");
  return `${y}年${Number(m)}月${Number(d)}日`;
});
const weightPlaceholder = computed(() => (isJin.value ? "例如 131" : "例如 65.5"));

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
const weightList = ref([]);   // 最近 10 条（新 → 旧），供"最近记录"折叠行
const allWeights = ref([]);   // 全部历史（升序），供趋势折线与"较上次"
const showMore = ref(false);
const showRecent = ref(false);
const weightFocused = ref(false);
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

// 后端 schemas/record.py：weight_kg gt=0, le=400。空值不报错（还没填）。
const weightErr = computed(() => {
  const raw = weightForm.value.weight_kg;
  if (raw === "" || raw == null) return "";
  const w = weightToKg(raw);
  if (!Number.isFinite(w) || w <= 0 || w > 400) return "请填 0 到 400 之间的数字";
  return "";
});

// 当前查看日期是否已有记录（有 → 更新态）
const hasDayRecord = computed(() => existingWeightKg.value != null);
const dayRecordText = computed(() =>
  `${dateText.value}已记 ${formatWeight(existingWeightKg.value)} ${weightUnitLabel.value}`
);
// 用户是否改动了已记录的值（改了 → 按"较上次"重新对比）
const isWeightEdited = computed(() => {
  if (existingWeightKg.value == null) return false;
  const v = weightToKg(weightForm.value.weight_kg);
  if (!Number.isFinite(v)) return false;
  return Math.abs(v - existingWeightKg.value) >= 0.05;
});

// 上一次记录（严格早于当前查看日期的最近一条）
const prevWeightRec = computed(() =>
  (weightList.value || []).find((w) => w.record_date < curDate.value) || null
);
const lastRecordLabel = computed(() => {
  const first = weightList.value && weightList.value[0];
  return first ? first.record_date.slice(5).replace("-", "/") : "--";
});
const weekWeightCount = computed(() => {
  const d = today();
  const sevenAgo = addDays(d, -6);
  return (allWeights.value || []).filter((w) => w.record_date >= sevenAgo && w.record_date <= d).length;
});

// 输入值相对上一次的变化（随输入实时更新）
const inputDelta = computed(() => {
  const prev = prevWeightRec.value;
  const v = weightToKg(weightForm.value.weight_kg);
  if (!prev || !Number.isFinite(v)) return null;
  const d = v - Number(prev.weight_kg);
  if (Math.abs(d) < 0.05) return { cls: "flat", text: "持平" };
  const shown = Math.abs(weightFromKg(d)).toFixed(1);
  return d < 0 ? { cls: "down", text: shown } : { cls: "up", text: shown };
});

// 趋势数据（升序）。X 轴是「第几次记录」，不是日期：
// 一天记一次和隔一周记一次都是往前走一格，看的是減重轨迹，不是日历。
// 只画最近 TREND_MAX 次，再多是 160rpx 高度的迷你图也塞不下。
const TREND_MAX = 20;
const trendPoints = computed(() =>
  (allWeights.value || [])
    .map((r) => ({ date: r.record_date, kg: Number(r.weight_kg) }))
    .slice(-TREND_MAX)
);
const trendDelta = computed(() => {
  const pts = trendPoints.value;
  if (pts.length < 2) return { cls: "flat", text: "—" };
  const d = pts[pts.length - 1].kg - pts[0].kg;
  if (Math.abs(d) < 0.05) return { cls: "flat", text: "持平" };
  const shown = Math.abs(weightFromKg(d)).toFixed(1);
  return d < 0 ? { cls: "down", text: "−" + shown } : { cls: "up", text: "+" + shown };
});
const trendMinText = computed(() => {
  const pts = trendPoints.value;
  if (!pts.length) return "--";
  const min = Math.min(...pts.map((p) => p.kg));
  return `${formatWeight(min)} ${weightUnitLabel.value}`;
});
const trendAria = computed(() => {
  const pts = trendPoints.value;
  if (pts.length < 2) return "体重趋势：数据不足";
  return `最近 ${pts.length} 次记录，体重从 ${formatWeight(pts[0].kg)} 到 ${formatWeight(pts[pts.length - 1].kg)} ${weightUnitLabel.value}`;
});
// 图头只给起止日期（点位按次数排，标题就不能写「近 N 天」）
const trendRangeLabel = computed(() => {
  const pts = trendPoints.value;
  if (!pts.length) return "暂无记录";
  if (pts.length === 1) return `第 1 次 · ${pts[0].date.slice(5).replace("-", "/")}`;
  const a = pts[0].date.slice(5).replace("-", "/");
  const b = pts[pts.length - 1].date.slice(5).replace("-", "/");
  return `${a} – ${b}`;
});

function goTrend() {
  uni.switchTab({ url: "/pages/trend/trend" });
}

// ±0.1 公斤步进（斤单位下即 0.2 斤）；基值优先当前输入，其次最近一次记录
function stepWeight(dir) {
  if (savingWeight.value) return;
  const fromInput = weightToKg(weightForm.value.weight_kg);
  const base = Number.isFinite(fromInput) && fromInput > 0
    ? fromInput
    : existingWeightKg.value != null
      ? existingWeightKg.value
      : allWeights.value && allWeights.value.length
        ? Number(allWeights.value[allWeights.value.length - 1].weight_kg)
        : 60;
  let next = Math.round((base + dir * 0.1) * 10) / 10;
  next = Math.min(400, Math.max(0.1, next));
  weightForm.value.weight_kg = String(isJin.value ? Number((next * 2).toFixed(1)) : next);
}

// 切到某天时回填当天已有记录（后端本就按日期覆盖，前端把事实摆出来）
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
    showMore.value = !!(rec.body_fat || rec.waist_cm || rec.note);
  } else {
    weightForm.value = { weight_kg: "", body_fat: "", waist_cm: "", note: "" };
    showMore.value = false;
  }
}

const moreSummary = computed(() => {
  const f = weightForm.value;
  const parts = [];
  if (f.body_fat) parts.push(`体脂 ${f.body_fat}%`);
  if (f.waist_cm) parts.push(`腰围 ${f.waist_cm}cm`);
  if (f.note) parts.push("有备注");
  return parts.length ? parts.join(" · ") : "+ 体脂 · 腰围 · 备注";
});

async function saveWeight() {
  const w = weightToKg(weightForm.value.weight_kg);
  if (!w || w <= 0) return uni.showToast({ title: "请输入体重", icon: "none" });
  if (w > 400) return uni.showToast({ title: "请填 0 到 400 之间的数字", icon: "none" });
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
    showRecent.value = true; // 让用户看到刚记的那条
    loadDay();               // 重新回填 → 自动进入"更新"态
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
const mealMode = ref("quick");
const mealForm = ref({ meal_type: 2, title: "", calories: "" });
const keyword = ref("");
const foodResults = ref([]);
const pickedFood = ref(null);
const amountInput = ref("1");
// 当前选中的计量单位：g 或 小/中/大（对应 pickedFood.unit_sizes）
const unitKey = ref("中");
const mealList = ref([]);
let searchTimer = null;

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

/** 手改数字 = 不再算 AI 估算，免得明明是自己填的还标「估算」 */
function onCaloriesInput() {
  kcalFromAI.value = false;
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

/** 列表里的来源备注：拍照带克数，AI 估算只需标明是估算值 */
function estimateNote(m) {
  const note = m.note || "";
  if (note.startsWith("拍照识别")) return `拍照估算 · ${m.amount_g}g`;
  if (note.startsWith("AI 估算")) return "AI 估算 · 热量为估算值";
  return "";
}

// 常见份量：单位为 g 时是「克数」，否则是「份数」，乘 gramsPerUnit 得到克数
const unitOptions = computed(() => unitOptionsOf(pickedFood.value));

const gramsPerUnit = computed(() =>
  gramsOfUnit(unitOptions.value, unitKey.value, Number(pickedFood.value?.unit_weight_g) || 1)
);

const totalGrams = computed(() =>
  totalGramsOf(
    unitOptions.value,
    unitKey.value,
    amountInput.value,
    Number(pickedFood.value?.unit_weight_g) || 1
  )
);

const computedKcal = computed(() => {
  if (!pickedFood.value) return 0;
  return Math.round((Number(pickedFood.value.calories_per_100g) * totalGrams.value) / 100);
});

// 清空输入框时别显示「≈ 0 千卡」，那看着像算错了
const kcalText = computed(() =>
  Number(amountInput.value || 0) && pickedFood.value ? String(computedKcal.value) : "—"
);

const amountText = computed(() => {
  if (!Number(amountInput.value || 0)) return "填个数看看";
  const grams = `${roundGrams(totalGrams.value)}g`;
  if (unitKey.value === GRAM_KEY) return grams;
  const label = unitLabelOf(unitOptions.value, unitKey.value);
  return `${amountInput.value} ${label} = ${grams}`;
});

/** 营养素是「每 100g」的固定值，不随份量变，所以单独一行说明 */
const pickedMacroText = computed(() => {
  const f = pickedFood.value;
  if (!f) return "";
  const protein = Number(f.protein) || 0;
  const fat = Number(f.fat) || 0;
  const carbs = Number(f.carbs) || 0;
  if (!protein && !fat && !carbs) return "";
  return `每 100g：蛋白质 ${protein}g · 脂肪 ${fat}g · 碳水 ${carbs}g`;
});

/** 换单位：量词之间只换档位（数量不变），只有跨到「克」才折算克数 */
function pickUnit(key) {
  if (key === unitKey.value || !pickedFood.value) return;
  const next = quantityAfterSwitch({
    options: unitOptions.value,
    from: unitKey.value,
    to: key,
    qty: amountInput.value,
    fallbackGrams: Number(pickedFood.value.unit_weight_g) || 1,
  });
  unitKey.value = key;
  amountInput.value = next || "1";
}

function onSearch() {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(async () => {
    if (!keyword.value.trim()) {
      foodResults.value = [];
      return;
    }
    try {
      const res = await foodApi.search({ keyword: keyword.value, size: 20 });
      foodResults.value = res.items || [];
    } catch (e) {
      foodResults.value = [];
    }
  }, 300);
}

function pickFood(f) {
  pickedFood.value = f;
  amountInput.value = "1";
  unitKey.value = "中";
}

async function saveMeal() {
  const payload = { record_date: curDate.value, meal_type: mealForm.value.meal_type };
  if (mealMode.value === "quick") {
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
    if (!pickedFood.value) return uni.showToast({ title: "先选个食物", icon: "none" });
    const grams = roundGrams(totalGrams.value);
    if (!grams || grams <= 0)
      return uni.showToast({ title: "填一下吃了多少", icon: "none" });
    if (grams > 5000)
      return uni.showToast({ title: "份量超出上限，检查一下数字", icon: "none" });
    payload.food_id = pickedFood.value.id;
    // 系统食物和自定义食物是两张表，必须告诉后端 food_id 指哪张
    payload.food_source = pickedFood.value.is_custom ? "custom" : "system";
    // 不管用户按克还是按份填，入库统一折算成克
    payload.amount_g = grams;
  }
  await recordApi.addMeal(payload);
  uni.showToast({ title: "已记录", icon: "success" });
  resetQuickMeal();
  pickedFood.value = null;
  keyword.value = "";
  foodResults.value = [];
  loadDay();
}

async function delMeal(id) {
  await recordApi.delMeal(id);
  loadDay();
}

/** 取餐次配置；meal_type 异常时兜底到早餐，避免模板里取 .icon 报错 */
function mealMeta(v) {
  return mealTypes.find((i) => i.value === v) || mealTypes[0];
}

function mealLabel(v) {
  return mealMeta(v).label;
}

function goCustom() {
  uni.navigateTo({ url: "/pages/record/food-custom" });
}

// ---------------- 常吃 / 收藏 ----------------
const quickFoods = ref([]);
const favKeys = ref(new Set());
const recordingKey = ref("");

const favKeyOf = (source, id) => `${source}:${id}`;

async function loadQuick() {
  try {
    const list = (await foodApi.quick({ limit: 12 })) || [];
    quickFoods.value = list;
    favKeys.value = new Set(list.filter((x) => x.favorite_id).map((x) => favKeyOf(x.source, x.ref_id)));
  } catch {
    /* 常吃区加载失败不阻塞记录 */
  }
}

/** 一键记录：按常用份量直接记到当前餐次 */
async function quickAdd(q) {
  if (recordingKey.value) return;
  recordingKey.value = favKeyOf(q.source, q.ref_id);
  try {
    await recordApi.addMeal({
      record_date: curDate.value,
      meal_type: mealForm.value.meal_type,
      title: q.name,
      food_id: q.ref_id,
      food_source: q.source,
      amount_g: q.amount_g,
    });
    uni.showToast({ title: `已记 ${q.name}`, icon: "none" });
    loadDay();
    loadQuick(); // 刷新使用次数排序
  } catch {
    uni.showToast({ title: "记录失败", icon: "none" });
  } finally {
    recordingKey.value = "";
  }
}

function onChipLongPress(q) {
  if (!q.favorite_id) {
    return uni.showToast({ title: "高频项由记录自动生成", icon: "none" });
  }
  uni.showModal({
    title: "取消收藏？",
    content: q.name,
    success: async (r) => {
      if (!r.confirm) return;
      await foodApi.delFavorite(q.favorite_id);
      loadQuick();
    },
  });
}

function isFav(f) {
  return favKeys.value.has(favKeyOf(f.is_custom ? "custom" : "system", f.id));
}

async function toggleFav(f) {
  try {
    const source = f.is_custom ? "custom" : "system";
    const key = favKeyOf(source, f.id);
    const hit = quickFoods.value.find((x) => favKeyOf(x.source, x.ref_id) === key);
    if (hit && hit.favorite_id) {
      await foodApi.delFavorite(hit.favorite_id);
      uni.showToast({ title: "已取消收藏", icon: "none" });
    } else {
      await foodApi.addFavorite({
        source,
        ref_id: f.id,
        name: f.name,
        // 记的是「一份」不是 100g：收藏后一键记录要落一整碗牛肉面 400g，不能写死成 100g
        amount_g: Number(f.unit_weight_g) || 100,
        calories_per_100g: Number(f.calories_per_100g) || 0,
        unit_name: f.common_unit || "克",
        unit_weight_g: Number(f.unit_weight_g) || 100,
      });
      uni.showToast({ title: "已收藏，可在常吃区一键记录", icon: "none" });
    }
    loadQuick();
  } catch {
    uni.showToast({ title: "操作失败", icon: "none" });
  }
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

function switchMeal(v) {
  mealForm.value.meal_type = v;
  loadLastMeal();
}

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
  loadDay();
}

async function loadDay() {
  try {
    await user.ensureLogin();
    const d = curDate.value;
    const [w, m, e] = await Promise.all([
      // 曲线按「记录次数」画，不是按天/周/月，所以要把全部历史都拉回来，
      // 只取最近 30 天会把更早的记录悄悄丢掉（看起来像数据没了）
      recordApi.listWeight({ start: "2000-01-01", end: today() }),
      recordApi.listMeal(d),
      recordApi.listExercise(d),
    ]);
    // 统一按日期升序，不依赖接口返回顺序
    const asc = (w || []).slice().sort((a, b) => (a.record_date < b.record_date ? -1 : 1));
    allWeights.value = asc;
    weightList.value = asc.slice().reverse().slice(0, 10);
    mealList.value = m || [];
    exList.value = e || [];
    fillExistingWeight();
    loadLastMeal(); // 日期变了，「复制上一餐」的来源也要跟着换
    if (current.value === 0) nextTick(drawWeightTrend);
  } catch (err) {
    // 之前这里静默吞掉，请求失败时页面假装没数据，用户只会觉得「记录丢了」
    console.error("loadDay 失败：", err);
    uni.showToast({ title: "数据加载失败，请返回重进", icon: "none", duration: 2500 });
  }
}

// uCharts 仍需微信 Canvas 2D 节点，但折线、坐标轴、数据点全部交给 uCharts 画，
// 不在这里手写 ctx —— 与趋势页（trend.vue）保持同一套渲染方式。
const instance = getCurrentInstance();
const dpr = uni.getSystemInfoSync().pixelRatio || 2;
// v4「晨蓝」色板，跟 trend.vue / App.vue 令牌同源；canvas 读不到 CSS 变量所以写字面量
const TREND_LINE = "#3B49B8";
const miniChart = ref(null); // uCharts 实例
let miniCtx = null;
let miniWidthPx = 0;
let miniHeightPx = 80;
let miniToken = 0; // 防止旧画布回调建图（v-if 重建 / 快速切 tab）

// 只有一条记录时给左右各补一个空槽：uCharts 是按类目等分横向空间的，
// 单个类目会被挤到边缘，补空槽后这个点才能落在正中（趋势页同款处理）。
function centerSparse(categories, series) {
  if (categories.length !== 1) return { categories, series };
  return {
    categories: ["", ...categories, ""],
    series: series.map((s) => ({ ...s, data: [null, ...s.data, null] })),
  };
}

// 坐标轴都关掉：迷你图只有 160rpx 高，留网格和刻度字会糊成一团，
// 具体数值在下面 trend-foot 那行用文字给出。
function buildMiniOpts(categories, series, range) {
  const shown = centerSparse(categories, series);
  return {
    type: "area",
    context: miniCtx,
    width: miniWidthPx * dpr,
    height: miniHeightPx * dpr,
    pixelRatio: dpr,
    canvas2d: true,
    categories: shown.categories,
    series: shown.series.map((s) => ({ ...s, color: TREND_LINE, connectNulls: false })),
    animation: true,
    duration: 350,
    background: "#FFFFFF",
    color: [TREND_LINE],
    dataLabel: false,
    // 上 14 给最高的点留呼吸；左右各 8 保证贴边的数据点不被裁掉半个
    padding: [14, 8, 4, 8],
    legend: { show: false },
    enableScroll: false,
    // 坐标轴只是不显示，量程仍要显式给：单点时 hi==lo，让 uCharts 自己算会退化
    // （所有点压在同一条线上），这里按 ±pad 撑开，点才有居中的落点
    xAxis: { disabled: true, disableGrid: true, boundaryGap: "justify" },
    yAxis: {
      disabled: true,
      disableGrid: true,
      data: [{ min: range.min, max: range.max }],
      min: range.min,
      max: range.max,
    },
    extra: {
      area: {
        type: "curve",
        opacity: 0.28,
        gradient: true,
        addLine: false, // 只留面积 + 数据点，跟趋势页一个风格
        activeType: "hollow",
      },
      tooltip: { showCategory: true, showArrow: false, bgColor: "#FFFFFF", fontColor: "#141A33" },
    },
  };
}

function destroyMiniChart() {
  miniToken += 1;
  if (miniChart.value && typeof miniChart.value.stopAnimation === "function") {
    miniChart.value.stopAnimation();
  }
  if (miniCtx && miniWidthPx && miniHeightPx) {
    miniCtx.clearRect(0, 0, miniWidthPx * dpr, miniHeightPx * dpr);
  }
  miniChart.value = null;
  miniCtx = null;
  miniWidthPx = 0;
  miniHeightPx = 0;
}

function drawWeightTrend() {
  const pts = trendPoints.value;
  destroyMiniChart();
  if (current.value !== 0 || pts.length < 1) return;
  const expected = miniToken;
  // 类目就是「第几次」：uCharts 按类目等分横向空间，正好等于按次数排点位
  const categories = pts.map((_, i) => `第${i + 1}次`);
  const series = [
    { name: "体重", pointShape: "circle", data: pts.map((p) => Number(p.kg)) },
  ];
  // 量程自己算：上下各留至少 0.3 的余量，单点时不会贴着画布边缘
  const kgs = pts.map((p) => Number(p.kg)).filter((v) => Number.isFinite(v));
  const lo = Math.min(...kgs);
  const hi = Math.max(...kgs);
  const pad = Math.max(0.3, (hi - lo) * 0.18);
  const range = {
    min: Number((lo - pad).toFixed(2)),
    max: Number((hi + pad).toFixed(2)),
  };
  uni
    .createSelectorQuery()
    .in(instance.proxy)
    .select("#wtrend")
    .fields({ node: true, size: true })
    .exec((res) => {
      const item = res && res[0];
      // 节点是异步返回的，等它回来时可能已经切走 / 重画过，token 对不上就丢弃
      if (!item || !item.node || !item.width || expected !== miniToken) return;
      miniWidthPx = item.width;
      miniHeightPx = item.height || 80;
      const node = item.node;
      node.width = miniWidthPx * dpr;
      node.height = miniHeightPx * dpr;
      miniCtx = node.getContext("2d");
      miniChart.value = new uCharts(buildMiniOpts(categories, series, range));
    });
}

// v-if 互斥：切回体重 tab 时 canvas 节点是新建的，必须重画
watch(current, (i) => {
  if (i === 0) nextTick(drawWeightTrend);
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
    curDate.value = today();
  }
  loadDay();
  loadQuick();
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
/* 体重 tab 有吸底行动条，给页面留出高度（条高约 150rpx，留 180 即可，
   留太多会让短内容页也能滚出一大截空白） */
.panel-weight {
  padding-bottom: 180rpx;
}

/* ============ 体重 tab（v8/v9） ============ */
.wrow {
  display: flex;
  align-items: center;
  gap: 20rpx;
}
.step-hover { background: var(--brand-tint); border-radius: 16rpx; }
.fold-press { background: var(--surface-2); }
.winput-wrap {
  flex: 1;
  min-width: 0;
  height: 112rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  border: 1rpx solid var(--line-strong);
  border-radius: var(--r-md);
  background: var(--card);
  transition: border-color var(--d-fast) var(--e-out), box-shadow var(--d-fast) var(--e-out);
  &.focus {
    border-color: var(--brand-fill);
    box-shadow: 0 0 0 6rpx rgba(74, 91, 214, 0.12);
  }
  &.err {
    border-color: var(--red-fill);
    box-shadow: 0 0 0 6rpx rgba(208, 69, 56, 0.1);
  }
}
.winput {
  width: 220rpx;
  min-height: 80rpx;
  text-align: center;
  font-size: 52rpx;
  font-weight: 700;
  letter-spacing: -1rpx;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.wunit {
  font-size: 26rpx;
  font-weight: 600;
  color: var(--ink-3);
}

/* 对比行 */
.delta-line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-top: 20rpx;
  font-size: 24rpx;
  color: var(--ink-3);
  min-height: 40rpx;
}
.delta-l {
  display: flex;
  align-items: center;
  gap: 8rpx;
  min-width: 0;
  flex-wrap: wrap;
}
.delta-note { color: var(--ink-3); }
.delta-r { flex: none; color: var(--ink-4); font-size: 22rpx; }
.delta {
  display: inline-flex;
  align-items: center;
  gap: 6rpx;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  &.down { color: var(--down); }
  &.up { color: var(--red); }
  &.flat { color: var(--ink-3); font-weight: 600; }
  .arw {
    width: 0;
    height: 0;
    border-left: 9rpx solid transparent;
    border-right: 9rpx solid transparent;
    flex: none;
  }
  &.down .arw { border-top: 12rpx solid currentColor; }
  &.up .arw { border-bottom: 12rpx solid currentColor; }
}

/* 趋势区 */
.trend-block {
  margin-top: 24rpx;
  border-top: 1rpx solid var(--line);
  padding-top: 24rpx;
}
.trend-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 12rpx;
}
.trend-t {
  font-size: 24rpx;
  font-weight: 600;
  color: var(--ink-3);
}
.trend-tap {
  display: flex;
  align-items: center;
  gap: 4rpx;
  font-size: 22rpx;
  color: var(--brand);
}
.trend-canvas {
  width: 100%;
  height: 160rpx;
  display: block;
}
.trend-foot {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-top: 16rpx;
  font-size: 23rpx;
  color: var(--ink-3);
}
.tf-l b,
.tf-delta {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  &.down { color: var(--down); }
  &.up { color: var(--red); }
  &.flat { color: var(--ink-3); }
}
.tf-r { font-size: 22rpx; color: var(--ink-4); }
.empty-trend {
  height: 160rpx;
  border-radius: var(--r-md);
  background: var(--surface-2);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 23rpx;
  color: var(--ink-4);
}

/* 折叠行箭头旋转 */
.rot-wrap {
  display: flex;
  align-items: center;
  transition: transform var(--d-base) var(--e-out);
  &.rot { transform: rotate(180deg); }
}

/* 最近记录 */
.rec-list { padding-bottom: 4rpx; }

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
    background: var(--grad-brand);
    color: var(--on-brand);
    font-weight: 600;
    box-shadow: var(--shadow-btn);
  }
}

/* ============ 日期条（压成单行，为表单让出高度） ============ */
.date-bar {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 32rpx;
  padding: 20rpx var(--pad-x) 4rpx;
}
.d-arrow {
  width: 72rpx;
  height: 72rpx;
  border-radius: 50%;
  background: var(--card);
  border: 1rpx solid var(--line);
  display: flex;
  align-items: center;
  justify-content: center;
  &.dim { opacity: 0.35; }
}
.date-text {
  min-width: 320rpx;
  text-align: center;
  .d-main {
    display: block;
    font-size: 32rpx;
    font-weight: 650;
    color: var(--ink);
  }
  .d-sub {
    display: block;
    font-size: 21rpx;
    color: var(--ink-3);
    margin-top: 4rpx;
    font-variant-numeric: tabular-nums;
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
  font-size: 24rpx;
  font-weight: 500;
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

/* ============ 餐次选择 ============ */
.meal-tabs {
  display: flex;
  gap: 12rpx;
  margin-bottom: 24rpx;
}
.meal-tab {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16rpx 0 16rpx;
  border-radius: var(--r-md);
  background: var(--surface-2);
  transition: all var(--d-fast) var(--e-out);
  &.on {
    background: var(--card);
    box-shadow: inset 0 0 0 2rpx var(--brand);
  }
  .meal-ico {
    width: 56rpx;
    height: 56rpx;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 26rpx;
    font-weight: 700;
    margin-bottom: 8rpx;
    /* 餐次用浅底 + 深字，保证对比度（白字压浅橙只有 2.5:1） */
    &.mt1 { color: var(--amber); background: var(--amber-tint); }
    &.mt2 { color: var(--brand); background: var(--brand-tint); }
    &.mt3 { color: var(--blue);  background: var(--blue-tint); }
    &.mt4 { color: var(--ink-3); background: var(--surface-2); }
  }
  .meal-name {
    font-size: 22rpx;
    color: var(--ink-2);
  }
  &.on .meal-name {
    color: var(--brand);
    font-weight: 600;
  }
}
.meal-badge {
  display: flex;
  align-items: center;
  gap: 8rpx;
  font-size: 20rpx;
  font-weight: 600;
  padding: 6rpx 14rpx;
  border-radius: var(--r-pill);
  margin-right: 16rpx;
  flex-shrink: 0;
  &.mt1 { color: var(--amber); background: var(--amber-tint); }
  &.mt2 { color: var(--brand); background: var(--brand-tint); }
  &.mt3 { color: var(--blue);  background: var(--blue-tint); }
  &.mt4 { color: var(--ink-3); background: var(--surface-2); }
}

/* ============ 常吃快捷区 ============ */
.quick {
  margin-bottom: 24rpx;
}
.quick-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 14rpx;
}
.quick-title {
  font-size: 25rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.quick-tip {
  font-size: 20rpx;
  color: var(--ink-3);
}
.quick-scroll {
  width: 100%;
  white-space: nowrap;
}
.quick-chips {
  display: inline-flex;
  gap: 12rpx;
  padding: 4rpx 2rpx 8rpx;
}
.chip {
  display: inline-flex;
  flex-direction: column;
  align-items: flex-start;
  position: relative;
  background: var(--brand-tint);
  border-radius: var(--r-md);
  padding: 14rpx 40rpx 14rpx 20rpx;
  max-width: 260rpx;
  transition: transform var(--d-fast) var(--e-out);
}
.chip:active {
  transform: scale(0.94);
}
.chip-name {
  font-size: 26rpx;
  font-weight: 600;
  color: var(--brand-deep);
  max-width: 200rpx;
}
.chip-kcal {
  font-size: 20rpx;
  color: var(--ink-3);
  margin-top: 4rpx;
}
.favorite-mark {
  position: absolute;
  top: 8rpx;
  right: 12rpx;
}

/* 一键记录 / 复制上一餐 双按钮 */
.meal-actions {
  display: flex;
  gap: 16rpx;
  margin-top: 12rpx;
  .btn {
    width: auto;
    min-width: 0;
    height: 100rpx;
    margin-top: 0;
    padding: 0 20rpx;
    line-height: 1.2;
  }
}
.copy-btn {
  flex: 1;
  background: transparent;
  color: var(--ink-2);
  border: 1rpx solid var(--line-strong);
  box-shadow: none;
  font-size: 26rpx;
}
.save-btn {
  flex: 1.4;
  background: var(--grad-brand);
  color: var(--on-brand);
  border-color: transparent;
  box-shadow: var(--shadow-btn);
}
.action-label {
  display: block;
  width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 1.2;
}

/* ============ 模式切换 ============ */
.mode-switch {
  display: flex;
  background: var(--surface-2);
  border-radius: var(--r-pill);
  padding: 8rpx;
  margin-bottom: 24rpx;
}
.mode {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16rpx 0;
  font-size: 27rpx;
  color: var(--ink-3);
  border-radius: var(--r-pill);
  transition: all var(--d-fast) var(--e-out);
  &.on {
    background: var(--card);
    color: var(--brand);
    font-weight: 600;
    box-shadow: var(--shadow-card);
  }
}
.mode-content {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
}
.tip {
  font-size: 22rpx;
  color: var(--ink-3);
  display: block;
  margin: -8rpx 0 20rpx;
}
.link {
  color: var(--brand-deep);
  font-weight: 500;
}

/* ============ 快速记录·热量估算 ============ */
.label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12rpx;
  .label {
    margin-bottom: 0;
  }
}
.kb-act {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6rpx;
  min-height: 64rpx;
  padding: 0 22rpx;
  border-radius: var(--r-pill);
  background: var(--brand-tint);
  transition: opacity var(--d-fast) var(--e-out);
  &:active {
    opacity: 0.6;
  }
  &.busy {
    opacity: 0.5;
  }
}
.kb-act-txt {
  font-size: 24rpx;
  font-weight: 600;
  color: var(--brand);
}
/* 右侧有「千卡」后缀，输入区要给它让位 */
.kcal-input {
  padding-right: 130rpx;
  font-variant-numeric: tabular-nums;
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
