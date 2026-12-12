<template>
<page-meta :page-style="pageStyle" background-text-style="dark" background-color="#F5F7F6" background-color-top="#E8F6F0" background-color-bottom="#F5F7F6"><navigation-bar title="记录" front-color="#000000" background-color="#E8F6F0" /></page-meta>
  <view class="page">
    <!-- ============ 分段切换（运动选择弹层打开时隐藏，与饮食 AI 识别弹层行为一致） ============ -->
    <view class="tabs" :style="[exSheet !== 'none' ? 'visibility: hidden' : '', { '--record-tab-color': current === 1 ? 'var(--color-food)' : current === 2 ? 'var(--color-exercise)' : 'var(--color-primary)', '--record-tab-soft': current === 1 ? 'var(--color-food-soft)' : current === 2 ? 'var(--color-exercise-soft)' : 'var(--color-primary-pale)' }]" role="tablist" aria-label="记录类型">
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

    <!-- 日期胶囊：三个 tab 均收进各自卡头（体重/饮食侧挂，运动在「今日消耗」卡头） -->

    <!-- ============ 体重（按 v8 设计稿全量重写：选日期 → 选体重 → 保存 → 趋势/历史） ============ -->
    <view v-if="current === 0" class="panel">
      <!-- 记录体重卡 -->
      <view class="wc-card">
        <view class="wc-head">
          <view class="wc-title-wrap">
            <view class="icon-badge weight-bg">
              <AppIcon name="scale" size="32" color="var(--icon-weight)" />
            </view>
            <text class="wc-title">记录体重</text>
          </view>
          <!-- 日期胶囊（侧边）：箭头切日，点日期弹日历 -->
          <view class="date-pill sm">
            <view class="d-arrow hit" aria-label="前一天" @click="shiftDay(-1)">
              <AppIcon name="chevron-left" size="24" color="var(--ink-2)" />
            </view>
            <text class="date-pill-txt num" @click="openCal">{{ dateMainText }}</text>
            <view class="d-arrow hit" :class="{ dim: isToday }" aria-label="后一天" @click="shiftDay(1)">
              <AppIcon name="chevron-right" size="24" color="var(--ink-2)" />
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
            :value="weightDraft"
            confirm-type="done"
            aria-label="输入体重"
            @input="onWeightInput"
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
            <text>{{ weightBtnLabel }}</text>
          </view>
        </view>

      </view>

      <!-- 体重趋势：标题+图标+变化胶囊进卡内 -->
      <view class="trend-card-v8">
        <view class="trend-head">
          <view class="trend-title-row">
            <view class="icon-badge weight-bg">
              <AppIcon name="chart-line" size="32" color="var(--icon-weight)" />
            </view>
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
            <text class="mini-label" :class="bmiTone" :style="{ color: bmiColor(trendBmi.value) }">BMI {{ trendBmi.value }}（{{ trendBmi.level || "--" }}）</text>
            <text class="bmi-hint">中国成人标准 18.5 / 24 / 28</text>
          </view>
          <view class="bmi-bar"><view class="bmi-cursor" :style="{ left: bmiCursorLeft, backgroundColor: bmiColor(trendBmi.value) }" /></view>
          <view class="bmi-marks"><text>偏瘦</text><text>正常</text><text>超重</text><text>肥胖</text></view>
        </view>
      </view>

      <!-- 最近记录：卡内标题 + 缩进分割线列表，对齐首页「今日打卡」 -->
      <view v-if="weightList.length" class="hist-card">
        <view class="hist-head">
          <view class="st-title-row">
            <view class="icon-badge weight-bg">
              <AppIcon name="history" size="32" color="var(--icon-weight)" />
            </view>
            <text class="st-b">最近记录</text>
          </view>
          <text class="hist-count num">近 {{ Math.min(weightList.length, 5) }} 条</text>
        </view>
        <view class="hist-list">
          <view v-for="w in weightList.slice(0, 5)" :key="w.id" class="hist-row">
            <view class="hi-icon">
              <AppIcon name="calendar" size="36" color="var(--icon-weight)" />
            </view>
            <view class="hi-copy">
              <text class="hi-date">{{ histDate(w.record_date) }}{{ w.record_date === todayStr ? " · 今天" : "" }}</text>
              <text class="hi-time">{{ histTime(w) }}</text>
            </view>
            <view class="hi-right">
              <text class="hi-val num">{{ formatWeight(w.weight_kg) }}</text>
              <text class="hi-unit">{{ weightUnitLabel }}</text>
            </view>
            <view class="hi-del hit" aria-label="删除这条记录" @click="confirmDelWeight(w)">
              <AppIcon name="trash" size="28" variant="danger" />
            </view>
          </view>
        </view>
      </view>
    </view>

    <!-- ============ 饮食 ============ -->
    <!-- 本面板局部把品牌色重映射为青绿系，与首页/体重页主视觉统一 -->
    <view v-show="current === 1" class="panel panel-diet">
      <!-- ① 饮食摄入 Hero：大数字 + 预算进度环 + 四餐占比，口径对齐首页「今日能量」 -->
      <view class="card diet-hero">
        <view class="hero-top">
          <view class="head-l">
            <view class="icon-badge food-bg">
              <AppIcon name="tools-kitchen-2" size="32" color="var(--icon-food)" />
            </view>
            <text class="card-title">饮食摄入</text>
          </view>
          <!-- 日期胶囊（侧边）：与体重卡同款 -->
          <view class="date-pill sm">
            <view class="d-arrow hit" aria-label="前一天" @click="shiftDay(-1)">
              <AppIcon name="chevron-left" size="24" color="var(--ink-2)" />
            </view>
            <text class="date-pill-txt num" @click="openCal">{{ dateMainText }}</text>
            <view class="d-arrow hit" :class="{ dim: isToday }" aria-label="后一天" @click="shiftDay(1)">
              <AppIcon name="chevron-right" size="24" color="var(--ink-2)" />
            </view>
          </view>
        </view>
        <!-- 半圆弧仪表：card 正中，两侧 = 摄入 / 消耗 -->
        <view class="arc-row">
          <view class="arc-side">
            <text class="as-label">饮食摄入</text>
            <text class="as-num num">{{ dispIntake }}</text>
          </view>
          <view class="arc-gauge" :class="{ over: dietOver }" :style="{ '--p': dispArcPct + '%' }">
            <view class="arc-hole">
              <text class="arc-rest-label">还可摄入</text>
              <text class="arc-rest num">{{ dispRemain ?? "--" }}</text>
              <text class="arc-sub num">预算 {{ dietBudget ?? "--" }}</text>
            </view>
          </view>
          <view class="arc-side">
            <text class="as-label">运动消耗</text>
            <text class="as-num num">{{ dispBurn }}</text>
          </view>
        </view>

        <!-- 三大营养素：圆环占比 + 克数（切换日期时跟随滚动） -->
        <view class="macro-row">
          <view class="macro-item" v-for="m in dispMacros" :key="m.label">
            <view
              class="macro-ring"
              :style="{ background: `conic-gradient(${m.color} ${m.ringPct}%, var(--color-line) 0)` }"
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
          <view class="icon-badge food-bg">
            <AppIcon name="flame" size="32" color="var(--icon-food)" />
          </view>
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
              <AppIcon :name="m.icon" size="30" :variant="m.variant" />
              <text class="mt-name">{{ m.label }}</text>
            </view>
          </view>
        </view>

        <!-- 当前餐次详情：食物列表（行尾可删除）/ 空态 + 添加按钮 -->
        <view v-if="curMealFoods.length" class="mf-list">
          <view class="mf-row" v-for="f in curMealFoods" :key="f.id">
            <text class="mf-name ellipsis">{{ f.title }}</text>
            <text class="mf-g num">{{ f.amount_g ? `${f.amount_g}g` : "--" }}</text>
            <text class="mf-kcal num">{{ f.calories != null ? `${Math.round(f.calories)} 千卡` : "未计热量" }}</text>
            <view class="mf-del hit" aria-label="删除这条食物" @click="confirmDelMeal(f)">
              <AppIcon name="trash" size="28" variant="danger" />
            </view>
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
        <view class="meal-add" hover-class="meal-add-hover" @click="openFoodSelect('daily')">
          <AppIcon name="plus" size="26" color="var(--brand-600)" />
          <text>添加{{ mealLabel(mealForm.meal_type) }}</text>
        </view>

        <!-- 快速入口：拍照识别 | 快速记录（双胶囊柔色快捷卡） -->
        <view class="meal-entries">
          <view class="entry entry-ai" hover-class="entry-hover" @click="openSheet('photo')">
            <view class="entry-ico ai-ico">
              <AppIcon name="sparkles" size="30" color="var(--icon-ai)" />
            </view>
            <text class="entry-t">拍照识别</text>
          </view>
          <view class="entry entry-quick" hover-class="entry-hover" @click="openSheet('quick')">
            <view class="entry-ico quick-ico">
              <AppIcon name="edit" size="30" color="var(--brand-600)" />
            </view>
            <text class="entry-t">快速记录</text>
          </view>
        </view>
      </view>

      <!-- 底部弹层：AI识别 / 一句话记录（mealType 跟随当前 Tab；写法与首页饮水弹层一致） -->
      <template v-if="sheet !== 'none'">
        <view class="sheet-mask" @click="closeSheet" @touchmove.stop="noop" />
        <!-- sheet 本体不能加 catchtouchmove（会锁死内部 scroll-view 的滚动）；
             防页面穿透只靠遮罩上的 catchtouchmove -->
        <view class="sheet" @click.stop>
          <view class="sheet-grab" />
          <view class="sheet-head">
            <text class="sheet-title">{{ sheetTitle }}</text>
            <view class="sheet-close hit" aria-label="关闭" @click="closeSheet">
              <text>×</text>
            </view>
          </view>

          <!-- 内容包 scroll-view：识别结果多时在弹层内滚动，不截断 -->
          <scroll-view scroll-y class="sheet-body">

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
          </scroll-view>
        </view>
      </template>
    </view>

    <!-- ③ AI 饮食评分：只在饮食 tab 显示（评分 / 营养状态 / AI 分析） -->
    <DietScoreCard
      v-if="current === 1"
      :result="dietScoreResult"
      :has-records="mealList.length > 0"
      :date-label="scoreDateLabel"
      :refreshing="scoreRefreshing"
      @refresh="reanalyzeScore"
    />

    <!-- ============ 运动（v5 重构：今日消耗 → 记录运动 → 今天的运动） ============ -->
    <view v-show="current === 2" class="panel panel-exercise">
      <!-- ① 运动消耗：大数字 + 统计瓦片（近 7 天柱条挪到面板底部单独展示） -->
      <view class="card ex-hero">
        <view class="card-head">
          <view class="head-l ex-hero-head">
            <view class="icon-badge exercise-bg">
              <AppIcon name="run" size="32" color="var(--icon-exercise)" />
            </view>
            <text class="card-title">运动消耗</text>
          </view>
          <!-- 日期胶囊（侧边）：与体重/饮食卡同款 -->
          <view class="date-pill sm">
            <view class="d-arrow hit" aria-label="前一天" @click="shiftDay(-1)">
              <AppIcon name="chevron-left" size="24" color="var(--ink-2)" />
            </view>
            <text class="date-pill-txt num" @click="openCal">{{ dateMainText }}</text>
            <view class="d-arrow hit" :class="{ dim: isToday }" aria-label="后一天" @click="shiftDay(1)">
              <AppIcon name="chevron-right" size="24" color="var(--ink-2)" />
            </view>
          </view>
        </view>

        <view class="burn-big">
          <view class="burn-num">
            <view class="bn-row">
              <text class="bn-num num">{{ exDayBurn }}</text>
              <text class="bn-unit">千卡</text>
            </view>
          </view>
          <view class="tiles-stat">
            <view class="tile-stat">
              <text class="tv num">{{ exDayDuration }}<text class="u"> 分</text></text>
              <text class="tl">时长</text>
            </view>
            <view class="tile-stat">
              <text class="tv num">{{ exItemCount }}<text class="u"> 项</text></text>
              <text class="tl">项目</text>
            </view>
          </view>
        </view>

        <!-- 汇总提示行：微信步数已并入当日消耗 -->
        <view class="ex-note">
          <text class="ex-note-t">{{ exNoteText }}</text>
          <text class="ex-note-n num">{{ exItemCount }} 项</text>
        </view>

        <!-- 今天的运动（含微信步数）：并入运动消耗卡 -->
        <view class="ex-today" v-if="exItemCount">
          <!-- 微信步数：自动计入，不可删除 -->
          <view class="ex-row" v-if="exSteps">
            <view class="ex-ico">
              <AppIcon name="shoe" size="38" color="var(--icon-exercise)" />
            </view>
            <view class="ex-copy">
              <text class="ex-name">微信步数</text>
              <text class="ex-dur">{{ exSteps }} 步 · {{ exStepsKm }} 公里</text>
            </view>
            <text class="ex-kcal num">{{ exStepsKcal }} 千卡</text>
          </view>
          <view class="ex-row" v-for="e in exList" :key="e.id">
            <view class="ex-ico">
              <AppIcon :name="exIconOf(e.name)" size="38" color="var(--icon-exercise)" />
            </view>
            <view class="ex-copy">
              <text class="ex-name">{{ e.name }}</text>
              <text class="ex-dur">{{ e.duration_min }} 分钟</text>
            </view>
            <text class="ex-kcal num" v-if="e.calories != null">{{ e.calories }} 千卡</text>
            <view class="ex-del hit" aria-label="删除这条运动" @click="delExercise(e.id)">
              <AppIcon name="trash" size="28" variant="danger" />
            </view>
          </view>
        </view>
      </view>

      <!-- ② 记录运动：运动瓦片 → 时长大数字 → 估算 → 保存 -->
      <view class="card ex-form-card">
        <view class="card-head">
          <view class="head-l ex-hero-head">
            <view class="icon-badge exercise-bg">
              <AppIcon name="barbell" size="32" color="var(--icon-exercise)" />
            </view>
            <text class="card-title">记录运动</text>
          </view>
        </view>

        <!-- 运动选择：我的运动横滑大瓦（选中=浅蓝底细描边），「全部」竖钮固定右缘 -->
        <view class="tile-strip">
          <view class="tile-wrap">
            <scroll-view
              scroll-x
              class="tile-scroll"
              :show-scrollbar="false"
              :scroll-into-view="exScrollInto"
              scroll-with-animation
            >
              <view class="tile-scroll-inner">
                <view
                  v-for="it in exTiles"
                  :id="'tile' + it.id"
                  :key="'t' + it.id"
                  class="tile"
                  :class="{ on: exForm.item_id === it.id }"
                  hover-class="tile-hover"
                  :aria-label="`选择${it.name}`"
                  @click="pickExercise(it)"
                >
                  <AppIcon :name="exIconOf(it.name)" size="42" :color="exForm.item_id === it.id ? 'var(--icon-exercise)' : 'var(--ink-2)'" />
                  <text class="t">{{ it.name }}</text>
                </view>
              </view>
            </scroll-view>
          </view>
          <view class="more-btn hit" aria-label="全部运动" @click="openExPicker">
            <AppIcon name="search" size="28" color="var(--icon-exercise)" />
            <text class="t">全部</text>
          </view>
        </view>

        <!-- 时长 × 消耗：双栏并排，时长为「− 数字 +」横排步进，无背景色 -->
        <view class="duo">
          <view class="cell">
            <text class="cap">运动时长</text>
            <view class="row">
              <view class="step-btn hit" aria-label="减少 5 分钟" @click="stepDur(-1)">
                <AppIcon name="minus" size="24" variant="default" />
              </view>
              <input
                class="n num"
                type="number"
                :value="durShown"
                aria-label="运动时长（分钟）"
                @input="onDurInput"
              />
              <view class="step-btn hit" aria-label="增加 5 分钟" @click="stepDur(1)">
                <AppIcon name="plus" size="24" variant="default" />
              </view>
            </view>
            <text class="unit-b">分钟</text>
          </view>
          <view class="cell kcal">
            <text class="cap">预计消耗</text>
            <view class="big">
              <input
                class="n num"
                type="number"
                :value="kcalDisp"
                placeholder="0"
                placeholder-class="kcal-ph"
                aria-label="预计消耗千卡，手动填写"
                @input="onKcalInput"
              />
            </view>
            <text class="unit-b">千卡</text>
          </view>
        </view>

        <view class="cta hit" hover-class="cta-hover" aria-label="保存运动记录" @click="saveExercise">
          <text>记录运动</text>
        </view>
      </view>

      <!-- ③ 每日消耗：近 7 天柱条图（带 Y 轴刻度与网格线） -->
      <view class="card ex-week-card">
        <view class="card-head">
          <view class="head-l ex-hero-head">
            <view class="icon-badge exercise-bg">
              <AppIcon name="calendar-stats" size="32" color="var(--icon-exercise)" />
            </view>
            <text class="card-title">每日消耗</text>
          </view>
        </view>
        <view class="week-panel">
          <view class="chart-row">
            <view class="y-axis">
              <text class="y-unit">千卡</text>
              <view class="y-ticks">
                <text class="y-tick num" v-for="(t, i) in yTicks" :key="i">{{ t }}</text>
              </view>
            </view>
            <view class="plot">
              <view class="plot-bars">
                <view
                  class="grid-line"
                  v-for="i in 6"
                  :key="'g' + i"
                  :style="{ bottom: (i - 1) * 20 + '%' }"
                />
                <view class="week">
                  <view
                    v-for="d in exWeek"
                    :key="d.date"
                    class="wb"
                    :class="{ today: d.isToday, empty: !d.kcal }"
                  >
                    <text class="kv num" :class="{ zero: !d.kcal }">{{ d.kcal }}</text>
                    <view class="bar" :style="{ height: d.barH + 'rpx' }" />
                  </view>
                </view>
              </view>
              <view class="wb-days">
                <text v-for="d in exWeek" :key="d.date" class="dl" :class="{ today: d.isToday }">{{ d.label }}</text>
              </view>
            </view>
          </view>
        </view>
      </view>

      <!-- 底部弹层：选择运动类别 / 管理我的运动（写法与饮食弹层一致） -->
      <template v-if="exSheet !== 'none'">
        <view class="sheet-mask" @click="closeExSheet" @touchmove.stop="noop" />
        <view class="sheet sheet-ex" @click.stop>
          <view class="sheet-grab" />

          <!-- 选择运动类别：搜索 → 我的运动 + 库内分类分组 -->
          <block v-if="exSheet === 'picker'">
            <view class="sheet-head">
              <text class="sheet-title">选择运动类别</text>
              <view class="sheet-close hit" aria-label="关闭" @click="closeExSheet"><text>×</text></view>
            </view>
            <view class="ex-search">
              <AppIcon name="search" size="28" variant="default" />
              <input
                class="ex-search-input"
                v-model="exKeyword"
                placeholder="搜索运动，如 跑步、跳绳"
                placeholder-class="ex-search-ph"
                confirm-type="search"
                @input="onSearchExercise"
              />
            </view>

            <!-- 内容包 scroll-view：运动类别多时在弹层内滚动，手势不穿透到主页面 -->
            <scroll-view scroll-y class="sheet-body sheet-ex-body">
            <!-- 搜索态：平铺结果 -->
            <block v-if="exKeyword">
              <view class="picker-grid" style="margin-top: 20rpx">
                <view
                  v-for="e in exResults.slice(0, 12)"
                  :key="'r' + e.id"
                  class="picker-tile"
                  :class="{ on: exForm.item_id === e.id }"
                  hover-class="picker-hover"
                  @click="onPickFromPicker(e)"
                >
                  <AppIcon :name="exIconOf(e.name)" size="44" :variant="exForm.item_id === e.id ? 'cyan' : 'default'" />
                  <text class="nm">{{ e.name }}</text>
                </view>
              </view>
              <view class="ex-empty" v-if="!exResults.length">
                <text>没找到「{{ exKeyword }}」，试试别的关键词</text>
              </view>
            </block>

            <!-- 分组态：我的运动 + 库内分类 -->
            <block v-else>
              <view class="fav-group-head">
                <text class="fg-title">我的运动</text>
                <view class="fav-manage hit" aria-label="管理我的运动" @click="openExManage">
                  <AppIcon name="edit" size="26" variant="default" />
                  <text>管理</text>
                </view>
              </view>
              <view class="picker-grid">
                <view
                  v-for="it in exFavItems"
                  :key="'p' + it.id"
                  class="picker-tile"
                  :class="{ on: exForm.item_id === it.id }"
                  hover-class="picker-hover"
                  @click="onPickFromPicker(it)"
                >
                  <AppIcon :name="exIconOf(it.name)" size="44" :variant="exForm.item_id === it.id ? 'cyan' : 'default'" />
                  <text class="nm">{{ it.name }}</text>
                </view>
              </view>
              <block v-for="g in exOtherGroups" :key="'pg' + g.name">
                <view class="fav-group-head"><text class="fg-title">{{ g.name }}</text></view>
                <view class="picker-grid">
                  <view
                    v-for="it in g.items"
                    :key="'pgi' + it.id"
                    class="picker-tile"
                    :class="{ on: exForm.item_id === it.id }"
                    hover-class="picker-hover"
                    @click="onPickFromPicker(it)"
                  >
                    <AppIcon :name="exIconOf(it.name)" size="44" :variant="exForm.item_id === it.id ? 'cyan' : 'default'" />
                    <text class="nm">{{ it.name }}</text>
                  </view>
                </view>
              </block>
            </block>
            </scroll-view>
          </block>

          <!-- 管理我的运动：− 移除 / ＋ 添加 / 长按拖拽排序（确认后生效） -->
          <block v-else>
            <view class="sheet-head">
              <text class="sh-cancel hit" @click="cancelExManage">取消</text>
              <text class="sheet-title">管理我的运动</text>
              <text class="sh-confirm hit" @click="confirmExManage">确认</text>
            </view>
            <scroll-view scroll-y class="sheet-body sheet-ex-body">
            <view class="fav-group-head">
              <text class="fg-title">我的运动</text>
              <text class="fg-hint">按住拖拽调整顺序</text>
            </view>
            <view
              class="picker-grid"
              @touchmove.stop.prevent="onFavTouchMove"
              @touchend="onFavTouchEnd"
              @touchcancel="onFavTouchEnd"
            >
              <view
                v-for="(it, i) in exFavItems"
                :key="'f' + it.id"
                class="picker-tile fav-tile"
                :class="{ on: exForm.item_id === it.id, dragging: dragIndex === i }"
                @longpress="onFavLongPress(i)"
                @click="favRemove(it.id)"
              >
                <view class="fav-badge minus" aria-label="从我的运动移除"><text>−</text></view>
                <AppIcon :name="exIconOf(it.name)" size="44" variant="default" />
                <text class="nm">{{ it.name }}</text>
              </view>
            </view>
            <block v-for="g in exOtherGroups" :key="'mg' + g.name">
              <view class="fav-group-head"><text class="fg-title">{{ g.name }}</text></view>
              <view class="picker-grid">
                <view
                  v-for="it in g.items"
                  :key="'mgi' + it.id"
                  class="picker-tile"
                  hover-class="picker-hover"
                  @click="favAdd(it.id)"
                >
                  <view class="fav-badge plus" aria-label="添加到我的运动"><text>＋</text></view>
                  <AppIcon :name="exIconOf(it.name)" size="44" variant="default" />
                  <text class="nm">{{ it.name }}</text>
                </view>
              </view>
            </block>
            </scroll-view>
          </block>
        </view>
      </template>
    </view>

    <!-- 日历弹层（页面级）：体重/饮食/运动三态差异化打卡日历 -->
    <view v-if="calOpen" class="cal-mask" @click="calOpen = false" @touchmove.stop.prevent="calNoop">
      <view class="cal-panel" :class="'mode-' + current" @click.stop>
        <view class="cal-head">
          <view class="cal-nav hit" aria-label="上个月" @click="shiftCalMonth(-1)">
            <AppIcon name="chevron-left" size="30" color="var(--ink-2)" />
          </view>
          <view class="cal-month-wrap">
            <text class="cal-month num">{{ calYear }}年{{ calMonth }}月</text>
            <text v-if="!isToday" class="cal-today-btn hit" @click="jumpCalToday">回今天</text>
          </view>
          <view class="cal-nav hit" aria-label="下个月" @click="shiftCalMonth(1)">
            <AppIcon name="chevron-right" size="30" color="var(--ink-2)" />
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
            :class="[
              {
                sel: !!d && d === curDate,
                today: !!d && d === todayStr,
                off: !d || d > todayStr,
                empty: !d,
              },
              current === 0 && d && calWeightMap[d] ? 'has-w w-' + calWeightMap[d].trend : '',
              current === 1 && d && calDietMap[d] ? (calDietMap[d].over ? 'has-diet diet-over' : 'has-diet') : '',
              current === 2 && d && calExMap[d] ? 'has-ex' : '',
            ]"
            @click="pickCalDate(d)"
          >
            <template v-if="d">
              <!-- ① 体重日历：圆角色块 + 日期 + 当日真实体重值（按升降方向着色） -->
              <template v-if="current === 0">
                <text class="cal-day-num num">{{ Number(d.slice(8, 10)) }}</text>
                <text v-if="calWeightMap[d]" class="cal-sub-val num">{{ calWeightMap[d].text }}</text>
                <text v-else-if="d === todayStr" class="cal-sub-today">今天</text>
              </template>

              <!-- ② 饮食日历：热量预算双色进度环 + 当日摄入千卡数 -->
              <template v-else-if="current === 1">
                <view
                  v-if="calDietMap[d]"
                  class="cal-ring"
                  :style="{
                    background: d === curDate
                      ? `conic-gradient(#FFFFFF ${calDietMap[d].pct}%, rgba(255, 255, 255, 0.28) 0)`
                      : `conic-gradient(${calDietMap[d].over ? '#E56A63' : '#31A47C'} ${calDietMap[d].pct}%, #E7ECEA 0)`,
                  }"
                >
                  <view class="cal-ring-hole" :class="{ sel: d === curDate, over: calDietMap[d].over }">
                    <text class="cal-ring-num num">{{ Number(d.slice(8, 10)) }}</text>
                  </view>
                </view>
                <text v-else class="cal-day-num num">{{ Number(d.slice(8, 10)) }}</text>
                <text v-if="calDietMap[d]" class="cal-sub-val num" :class="{ over: calDietMap[d].over }">
                  {{ calDietMap[d].intake }}
                </text>
                <text v-else-if="d === todayStr" class="cal-sub-today">今天</text>
              </template>

              <!-- ③ 运动日历：天蓝圆角打卡格 + 具体运动项目图标 -->
              <template v-else>
                <text class="cal-day-num num">{{ Number(d.slice(8, 10)) }}</text>
                <view v-if="calExMap[d]" class="cal-ex-mark">
                  <AppIcon
                    :name="calExMap[d].icon"
                    size="24"
                    :color="d === curDate ? 'var(--on-brand)' : 'var(--icon-exercise)'"
                  />
                  <text v-if="calExMap[d].count > 1" class="cal-ex-plus">+</text>
                </view>
                <text v-else-if="d === todayStr" class="cal-sub-today">今天</text>
              </template>
            </template>
          </view>
        </view>

        <!-- 底部统计 + 图例 -->
        <view class="cal-foot">
          <text class="cal-stat num">
            {{ current === 2 ? "本月运动" : "本月已记" }} <text class="cal-stat-num">{{ calMonthCount }}</text> 天
          </text>

          <view v-if="current === 0" class="cal-legend">
            <view class="cl-item"><view class="cl-dot w-down" /><text>下降</text></view>
            <view class="cl-item"><view class="cl-dot w-flat" /><text>已记</text></view>
            <view class="cl-item"><view class="cl-dot w-up" /><text>上升</text></view>
          </view>
          <view v-else-if="current === 1" class="cal-legend">
            <view class="cl-item"><view class="cl-ring ok" /><text>预算内</text></view>
            <view class="cl-item"><view class="cl-ring over" /><text>超预算</text></view>
          </view>
          <view v-else class="cal-legend">
            <view class="cl-item"><view class="cl-box ex" /><text>已运动打卡</text></view>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watch, watchEffect, nextTick, getCurrentInstance } from "vue";
import { onShow } from "@dcloudio/uni-app";
import { authApi, foodApi, recordApi, statsApi } from "@/api";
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
import T, { bmiColor, alpha } from "@/styles/tokens";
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
  if (current.value === 1) loadCalDiet(); // 饮食 tab：拉当月摄入/预算，画能量环
  if (current.value === 2) loadCalEx(); // 运动 tab：拉当月运动状态
}
function shiftCalMonth(delta) {
  const r = shiftMonth(calYear.value, calMonth.value, delta);
  calYear.value = r.year;
  calMonth.value = r.month;
  if (current.value === 1) loadCalDiet();
  if (current.value === 2) loadCalEx();
}
// 饮食日历能量环数据：date -> { pct, over, intake }（摄入/当日预算，封顶 100%）
const calDietMap = ref({});
async function loadCalDiet() {
  try {
    const res = await statsApi.calendar(calYear.value, calMonth.value, false);
    const map = {};
    (res?.days || []).forEach((d) => {
      if (!d.has_meal) return; // 没记过饮食的日子不画环
      const target = Number(d.calorie_target) || 0;
      const intake = Number(d.intake_kcal) || 0;
      map[d.date] = {
        pct: target ? Math.min((intake / target) * 100, 100) : 0,
        over: !!target && intake > target,
        intake: Math.round(intake),
      };
    });
    calDietMap.value = map;
  } catch (e) {
    calDietMap.value = {}; // 拉失败就退化为纯数字日历，不阻塞选日期
  }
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
function jumpCalToday() {
  calOpen.value = false;
  if (curDate.value === todayStr) return;
  curDate.value = todayStr;
  loadDay();
}
// 运动日历状态：date -> { icon, count }。用的是运动记录表，微信步数不计入
const calExMap = ref({});
async function loadCalEx() {
  try {
    const res = await statsApi.calendar(calYear.value, calMonth.value, false);
    const map = {};
    (res?.days || []).forEach((d) => {
      if (!d.exercise) return;
      const names = d.exercise_names || [];
      map[d.date] = {
        icon: names.length ? exIconOf(names[0]) : "barbell",
        count: names.length || 1,
      };
    });
    calExMap.value = map;
  } catch (e) {
    calExMap.value = {}; // 拉失败退化为纯数字日历
  }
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
let goalPrefilled = false; // 本次会话只拉一次目标：新用户第一次的默认体重用「设定目标时的当前体重」
// 体重日历数据：date -> { text, trend }（展示换算后的真实体重 + 相对前一条的升降色标）
const calWeightMap = computed(() => {
  const map = {};
  let prevKg = null;
  (allWeights.value || []).forEach((w) => {
    const d = (w.record_date || "").slice(0, 10);
    if (!d || w.weight_kg == null) return;
    const kg = Number(w.weight_kg);
    let trend = "flat";
    if (prevKg != null) {
      const diff = kg - prevKg;
      if (diff < -0.04) trend = "down";
      else if (diff > 0.04) trend = "up";
    }
    map[d] = {
      text: formatWeight(kg),
      trend,
    };
    prevKg = kg;
  });
  return map;
});
// 当前日历所在月的已记录天数统计
const calMonthCount = computed(() => {
  const prefix = `${calYear.value}-${String(calMonth.value).padStart(2, "0")}-`;
  const src =
    current.value === 0
      ? calWeightMap.value
      : current.value === 1
        ? calDietMap.value
        : calExMap.value;
  return Object.keys(src || {}).filter((k) => k.startsWith(prefix)).length;
});

// 记录页是 tabBar 页面，会被保活。用户带着未提交数字去「我的」切换单位后，
// 同步换算草稿，避免原来的 65.5 公斤被误当成 65.5 斤保存。
watch(weightUnit, (next, previous) => {
  const value = Number(weightForm.value.weight_kg);
  if (!weightForm.value.weight_kg || !Number.isFinite(value) || next === previous) return;
  const converted = next === WEIGHT_UNIT_JIN ? value * 2 : value / 2;
  weightForm.value.weight_kg = String(Number(converted.toFixed(2)));
});

// 后端 schemas/record.py：weight_kg gt=0, le=400。保存前仍需校验。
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

// 编辑时只改草稿；确认后提交，非法/清空时保留原体重。
const weightEditing = ref(false);
const weightDraft = ref("");
function startWeightEdit() {
  stopRulerAnim();
  rulerDragging.value = false;
  weightDraft.value = weightDisplay.value === "--" ? "" : weightDisplay.value;
  weightEditing.value = true;
}
function onWeightInput(e) {
  const raw = String(e.detail.value || "");
  const normalized = raw.replace(/[０-９]/g, (c) => String(c.charCodeAt(0) - 0xff10))
    .replace(/[。．]/g, ".").replace(/[^0-9.]/g, "");
  const [integer, ...decimals] = normalized.split(".");
  let clean = integer.replace(/^0+(?=\d)/, "").slice(0, 3);
  if (decimals.length) clean = (clean || "0") + "." + decimals.join("").slice(0, 1);
  // 同一合法值后输入字母时也强制刷新原生 input，避免只更新 JS 而残留字母。
  weightDraft.value = raw;
  if (clean !== raw) nextTick(() => {
    if (weightDraft.value === raw) weightDraft.value = clean;
  });
  return clean;
}
function endWeightEdit() {
  if (!weightEditing.value) return true;
  weightEditing.value = false;
  const kg = weightToKg(weightDraft.value);
  if (!Number.isFinite(kg) || kg <= 0 || kg > 400) {
    uni.showToast({ title: `请输入大于 0、不超过 ${isJin.value ? 800 : 400} ${weightUnitLabel.value}的体重`, icon: "none" });
    return false;
  }
  weightFormSyncing = false;
  weightForm.value.weight_kg = String(Number(Number(weightDraft.value).toFixed(1)));
  return true;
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
  // 趋势已不是 tab 页（tab 换成了 AI 助手），改普通页面跳转
  uni.navigateTo({ url: "/pages/trend/trend" });
}

// ---------------- 体重刻度尺（左右滑动选值，设计稿 v8） ----------------
// 交互：意图判定（横向死区 + 纵向让位）→ 拖动带阻尼跟手 → 松手吸附到最近刻度（ease-out）。
// 刻度尺不设上下限：min 只是索引 0 的锚点，左右都可以一直滑，
// 数值跟手实时写回 weightForm，大数字、趋势摘要、保存逻辑全部复用原有链路。
const RULER_TICK_W = 8; // 刻度间距（css px），与设计稿一致
const RULER_DRAG_PX = 12; // 拖动灵敏度：手指每走 12px 才走一格（略带阻尼，降低误触改值幅度）
const RULER_DEAD_ZONE = 10; // 意图死区（px）：横向移动不足该值视为误触，不改值
const RULER_MIN_VAL = 0.1; // 刻度尺下限：不低于 0.1，无上限
const rulerCfg = computed(() =>
  isJin.value
    ? { min: 80, step: 0.1 }  // 每 10 小格 = 1 斤，主刻度标签每 1 斤一个
    : { min: 40, step: 0.1 }  // 每 10 小格 = 1kg
);
// 下限对应的最小刻度索引（0.1 可能不在刻度网格上，向上取到最近的刻度）
const rulerMinIdx = computed(() => Math.ceil(rulerValToIdx(RULER_MIN_VAL)));
const rulerDragging = ref(false);
let rulerCtx = null;
let rulerCanvasNode = null;
let rulerW = 0;
let rulerH = 0;
let rulerPos = 0;            // 当前滚动位置（刻度索引，浮点，可负）
let rulerTouchStartX = 0;
let rulerTouchStartY = 0;
let rulerTouchStartPos = 0;
let rulerIntent = 0;         // 0=未判定，1=横向拖动，2=纵向滚动（让位页面）
let rulerAnimToken = 0;
let rulerAnimating = false;  // 吸附动画进行中：外部 watch 不再反向驱动

function rulerIdxToVal(i) {
  return Number((rulerCfg.value.min + i * rulerCfg.value.step).toFixed(1));
}
function rulerValToIdx(v) {
  return (v - rulerCfg.value.min) / rulerCfg.value.step;
}
/** 表单为空时的基准值：当天已有记录 → 最近一条 → 65kg */
// 没有任何体重记录时的兜底基准：优先用「设定目标时的当前体重（初始体重）」，最后才是 65kg
function goalStartKg() {
  const g = user.goal;
  return g && g.start_weight != null ? Number(g.start_weight) : null;
}
function rulerBaseValue() {
  const kg =
    existingWeightKg.value != null
      ? existingWeightKg.value
      : allWeights.value && allWeights.value.length
        ? Number(allWeights.value[allWeights.value.length - 1].weight_kg)
        : goalStartKg() != null
          ? goalStartKg()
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

// 编辑草稿不驱动尺子；确认后的体重值只驱动位置，不被动画中间值反写。
// weightFormSyncing：程序性回填（切日期/进页面）标记——尺子直接落位不播动画，
// 否则从首页切回来会先显示旧值、接口回来又滑动到今天，看着像数据跳变
let weightFormSyncing = false;
watch(
  () => weightForm.value.weight_kg,
  (raw) => {
    if (!rulerCtx || weightEditing.value || rulerDragging.value) return;
    const v = Number(raw);
    if (!Number.isFinite(v) || v <= 0) return;
    stopRulerAnim();
    const idx = Math.max(rulerMinIdx.value, Math.round(rulerValToIdx(v)));
    if (Math.abs(idx - rulerPos) < 0.5) return;
    if (weightFormSyncing || Math.abs(idx - rulerPos) > 20) {
      weightFormSyncing = false;
      rulerPos = idx;
      drawRuler();
      return;
    }
    animateRulerTo(idx, false);
  }
);
// 切换单位（斤/公斤）：量程整体变了，按表单当前值重新定位
watch(rulerCfg, () => {
  if (!rulerCtx) return;
  syncRulerFromForm();
});

// 保存按钮文案：拖动刻度尺期间冻结（松手吸附定稿后才切换），
// 避免滑动途中反复跨过当天已有记录的值时「保存↔更新」来回翻转、页面看着发抖。
const weightBtnLabel = ref("保存体重");
watchEffect(() => {
  if (savingWeight.value) {
    weightBtnLabel.value = "保存中…";
    return;
  }
  if (rulerDragging.value) return; // 拖动中冻结
  weightBtnLabel.value =
    hasDayRecord.value && !isWeightEdited.value ? "更新体重" : "保存体重";
});

function onRulerTouchStart(e) {
  if (weightEditing.value) return;
  if (!rulerCtx) return;
  weightFormSyncing = false; // 用户拖动不算程序性回填，恢复吸附动画
  stopRulerAnim();
  rulerDragging.value = true;
  rulerAnimating = false;
  rulerIntent = 0;
  rulerTouchStartX = e.touches && e.touches[0] ? e.touches[0].clientX : 0;
  rulerTouchStartY = e.touches && e.touches[0] ? e.touches[0].clientY : 0;
  rulerTouchStartPos = rulerPos;
}

function onRulerTouchMove(e) {
  if (!rulerDragging.value || !e.touches || !e.touches[0]) return;
  const dx = e.touches[0].clientX - rulerTouchStartX;
  const dy = e.touches[0].clientY - rulerTouchStartY;
  // 意图判定：先冲出死区的方向才算数。纵向 = 用户在滚动页面，尺子立即让位，
  // 之后的横向抖动不再改值（修复「滚动页面时蹭到尺子改了体重」）。
  if (!rulerIntent) {
    if (Math.abs(dy) > Math.abs(dx) && Math.abs(dy) >= RULER_DEAD_ZONE) {
      rulerIntent = 2;
      rulerDragging.value = false;
      return;
    }
    if (Math.abs(dx) < RULER_DEAD_ZONE) return; // 死区内一动不动：轻碰不改值
    rulerIntent = 1;
  } else if (rulerIntent === 2) {
    return;
  }
  // 扣掉死区后按灵敏度换算（左滑 dx<0 索引增大 = 数值变大；只有下限 0.1，向上无边界）
  const eff = Math.abs(dx) - RULER_DEAD_ZONE;
  rulerPos = Math.max(
    rulerMinIdx.value,
    rulerTouchStartPos + (-Math.sign(dx) * eff) / RULER_DRAG_PX
  );
  applyRulerValue();
  drawRuler();
}

function onRulerTouchEnd() {
  rulerIntent = 0;
  if (!rulerDragging.value) return;
  rulerDragging.value = false;
  // 吸附到最近刻度（不低于下限）
  animateRulerTo(Math.max(rulerMinIdx.value, Math.round(rulerPos)));
}

function stopRulerAnim() {
  rulerAnimToken += 1;
  rulerAnimating = false;
}

function animateRulerTo(target, syncForm = true) {
  if (!rulerCtx || !rulerCanvasNode) return;
  stopRulerAnim();
  const from = rulerPos;
  const dist = target - from;
  if (Math.abs(dist) < 0.01) {
    rulerPos = target;
    if (syncForm) applyRulerValue();
    drawRuler();
    return;
  }
  rulerAnimating = true;
  const token = rulerAnimToken;
  const start = Date.now();
  const dur = 160;
  const stepFn = () => {
    if (token !== rulerAnimToken) return;
    const p = Math.min(1, (Date.now() - start) / dur);
    const ease = 1 - Math.pow(1 - p, 3); // easeOutCubic
    rulerPos = from + dist * ease;
    drawRuler();
    if (p < 1) {
      rulerCanvasNode.requestAnimationFrame(stepFn);
    } else {
      rulerPos = target;
      if (syncForm) applyRulerValue();
      drawRuler();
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
    ctx.fillStyle = major ? alpha(T.brand600, 0.38) : alpha(T.brand600, 0.23);
    ctx.fillRect(x - tw / 2, baseY - th, tw, th);
    if (major) {
      ctx.fillStyle = T.ink3;
      ctx.fillText(String(Number((min + i * step).toFixed(1))), x, H - 6 * d);
    }
  }
  // 中央指示针：mock 规格 2×34px、top 7px、胶囊形 + 4px 同色光晕
  const iy = 7 * d;
  const ih = 34 * d;
  const iw = 2 * d;
  ctx.fillStyle = alpha(T.brand600, 0.08);
  ctx.fillRect(cx - iw / 2 - 4 * d, iy - 4 * d, iw + 8 * d, ih + 8 * d);
  ctx.fillStyle = T.brand600;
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
// source 可传本地缓存（进页面时同步回填用），不传则用刚拉取的 allWeights。
function fillExistingWeight(source) {
  const list = source != null ? source : allWeights.value;
  const rec = (list || []).find((w) => w.record_date === curDate.value);
  existingWeightKg.value = rec ? Number(rec.weight_kg) : null;
  if (rec) {
    syncWeightFormValue(
      String(isJin.value ? Number((Number(rec.weight_kg) * 2).toFixed(1)) : Number(rec.weight_kg))
    );
    weightForm.value.body_fat = rec.body_fat != null ? String(rec.body_fat) : "";
    weightForm.value.waist_cm = rec.waist_cm != null ? String(rec.waist_cm) : "";
    weightForm.value.note = rec.note || "";
  } else {
    const baseKg =
      list && list.length
        ? Number(list[list.length - 1].weight_kg)
        : goalStartKg() != null
          ? goalStartKg()
          : 65;
    const val = String(isJin.value ? Number((baseKg * 2).toFixed(1)) : baseKg);
    weightFormSyncing = weightForm.value.weight_kg !== val;
    weightForm.value = {
      ...weightForm.value,
      weight_kg: val,
      body_fat: "",
      waist_cm: "",
      note: "",
    };
  }
}

// ---- 体重本地缓存：让「切到记录页」第一帧就是今天的真实体重 ----
// 接口链路慢，内存里的 allWeights 冷启动又是空的；落一份到 storage，
// 进页面同步读出来回填，接口回来再覆盖。存最近 90 条足够覆盖「今天 + 基准值」。
const WEIGHT_CACHE_KEY = "fit_weight_recent";
function cacheWeightRecords(asc) {
  try {
    uni.setStorageSync(
      WEIGHT_CACHE_KEY,
      (asc || []).slice(-90).map((w) => ({
        record_date: w.record_date,
        weight_kg: w.weight_kg,
        body_fat: w.body_fat,
        waist_cm: w.waist_cm,
        note: w.note,
      }))
    );
  } catch (e) {
    /* 存储失败只影响下次进页的首显速度 */
  }
}
function readWeightCache() {
  try {
    return uni.getStorageSync(WEIGHT_CACHE_KEY) || [];
  } catch (e) {
    return [];
  }
}

/** 程序性写入体重（值相同不写，避免触发尺子重绘/动画） */
function syncWeightFormValue(val) {
  if (weightForm.value.weight_kg === val) return;
  weightFormSyncing = true;
  weightForm.value.weight_kg = val;
}

async function saveWeight() {
  if (savingWeight.value) return;
  if (weightEditing.value && !endWeightEdit()) return;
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
  } catch (e) {
    // request.js 已 toast 过具体原因；这里兜一层，避免「点了没反应」
    console.error("保存体重失败", e);
  } finally {
    savingWeight.value = false;
  }
}

async function delWeight(id) {
  try {
    await recordApi.delWeight(id);
    loadDay();
  } catch (e) {
    console.error("删除体重失败", e);
  }
}

function confirmDelWeight(w) {
  uni.showModal({
    title: "删除这条记录？",
    content: `${w.record_date.slice(5).replace("-", "/")} ${formatWeight(w.weight_kg)} ${weightUnitLabel.value}，删除后不可恢复`,
    confirmText: "删除",
    confirmColor: T.danger,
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
const sheet = ref("none"); // none=无弹层 / photo=拍照识别 / quick=快速记录
// 弹层/日历打开时锁住页面本体滚动（overflow:hidden），防止在弹窗里滑动时穿透到主页面。
// 三个弹层都要列全：饮食 sheet、运动 exSheet、日历 calOpen，漏一个那个弹层就会穿透。
const pageStyle = computed(() =>
  sheet.value !== "none" || exSheet.value !== "none" || calOpen.value
    ? "background-color:#F7F9F8; overflow:hidden;"
    : "background-color:#F7F9F8"
);
const sheetTitle = computed(() =>
  sheet.value === "photo"
    ? `拍照识别${mealLabel(mealForm.value.meal_type)}`
    : `快速记录${mealLabel(mealForm.value.meal_type)}`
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

/** 切换当前餐次：Tab、添加按钮、AI识别、一句话记录全部跟随它 */
function switchMeal(v) {
  mealForm.value.meal_type = v;
  loadLastMeal();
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
// 消耗：当日运动消耗（summary 接口），无数据按 0
const dietBurn = computed(() => Math.round(daySummary.value?.burn_kcal ?? 0));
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
    mk("碳水", "carbs", T.carb, t?.carbs),
    mk("蛋白质", "protein", T.protein, t?.protein),
    mk("脂肪", "fat", T.fat, t?.fat),
  ];
});

// ---------------- Hero 动效：数字滚动 + 弧线/圆环跟进 ----------------
// 切日期或改记录时，摄入/消耗/剩余/占比从当前值补间到新值（ease-out，约 600ms），
// 逻辑层 setTimeout 逐帧驱动，不依赖 CSS @property（小程序 webview 兼容性参差）。
const dispIntake = ref(0);
const dispBurn = ref(0);
const dispArcPct = ref(0); // 可见弧 240° 封顶 = 66.67%
const dispMacros = ref([]); // { label, color, t, v, ringPct, realPct }
let dietAnimToken = 0;

function tweenDiet() {
  const token = ++dietAnimToken;
  const macros = dietMacros.value;
  const targets = macros.map((m) => ({
    label: m.label,
    color: m.color,
    t: m.t,
    v: m.v,
    ring: m.pct,
    real: m.t ? Number(m.pctText) || 0 : 0,
  }));
  const fromMacros =
    dispMacros.value.length === targets.length
      ? dispMacros.value.map((m) => ({ v: m.v, ring: m.ringPct, real: m.realPct }))
      : targets.map(() => ({ v: 0, ring: 0, real: 0 }));
  const from = {
    intake: dispIntake.value,
    burn: dispBurn.value,
    arcPct: dispArcPct.value,
  };
  const to = {
    intake: dietIntake.value,
    burn: dietBurn.value,
    arcPct: dietBudget.value
      ? Math.min(dietIntake.value / dietBudget.value, 1) * 66.67
      : 0,
  };
  const dur = 600;
  const t0 = Date.now();
  const step = () => {
    if (token !== dietAnimToken) return;
    const t = Math.min(1, (Date.now() - t0) / dur);
    const e = 1 - Math.pow(1 - t, 3);
    dispIntake.value = Math.round(from.intake + (to.intake - from.intake) * e);
    dispBurn.value = Math.round(from.burn + (to.burn - from.burn) * e);
    dispArcPct.value = from.arcPct + (to.arcPct - from.arcPct) * e;
    dispMacros.value = targets.map((tg, i) => {
      const f = fromMacros[i];
      return {
        label: tg.label,
        color: tg.color,
        t: tg.t,
        v: Math.round(f.v + (tg.v - f.v) * e),
        ringPct: f.ring + (tg.ring - f.ring) * e,
        realPct: f.real + (tg.real - f.real) * e,
        pctText: tg.t ? `${Math.round(f.real + (tg.real - f.real) * e)}` : "--",
      };
    });
    if (t < 1) setTimeout(step, 16);
  };
  step();
}

// 剩余 = 预算 − 滚动中的摄入（超量显示负数语义与静态版一致）
const dispRemain = computed(() => {
  if (!dietBudget.value) return null;
  const rest = Math.round(dietBudget.value - dispIntake.value);
  return rest >= 0 ? rest : `超 ${Math.abs(rest)}`;
});

watch([dietIntake, dietBurn, dietBudget, daySummary, dietMacros], tweenDiet);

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

    // AI 拆分出了明细 → 逐条入库（酸奶/馒头/鸡蛋各自一条，和食物库记录同样展示），
    // 营养素按每100克 × 克数折算，不再存成一整句标题的单条记录
    if (estimateItems.value.length && kcalFromAI.value) {
      const ratio = (it) => (Number(it.amount_g) || 0) / 100;
      const items = estimateItems.value.map((it) => ({
        record_date: curDate.value,
        meal_type: mealForm.value.meal_type,
        title: it.name,
        amount_g: Number(it.amount_g) || null,
        calories: itemKcal(it),
        protein: Math.round((Number(it.protein) || 0) * ratio(it) * 10) / 10,
        carbs: Math.round((Number(it.carbs) || 0) * ratio(it) * 10) / 10,
        fat: Math.round((Number(it.fat) || 0) * ratio(it) * 10) / 10,
      }));
      await Promise.all(items.map((it) => recordApi.addMeal(it)));
      uni.showToast({ title: `已记录 ${items.length} 项`, icon: "success" });
      resetQuickMeal();
      closeSheet();
      loadDay();
      return;
    }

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

// 删除当前餐次里的一条食物（后端会重算当日汇总）
function confirmDelMeal(f) {
  uni.showModal({
    title: "删除这条食物？",
    content: `${f.title}，删除后不可恢复`,
    confirmText: "删除",
    confirmColor: T.danger,
    success: (r) => {
      if (!r.confirm) return;
      recordApi
        .delMeal(f.id)
        .then(() => {
          uni.showToast({ title: "已删除", icon: "none" });
          loadDay();
        })
        .catch(() => uni.showToast({ title: "删除失败", icon: "none" }));
    },
  });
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

// ---------------- 运动（v5 重构：瓦片选择 + 步进时长 + 近 7 天柱条） ----------------
const exList = ref([]);
const exForm = ref({ item_id: null, name: "", duration_min: 30 });
const pickedMet = ref(null);

// 常用运动（我的运动）：本地持久化的 id 列表（顺序即瓦片顺序）。
// 首次使用按 DEFAULT_FAV_NAMES 取默认五样；跨设备同步待后端有偏好存储后迁移。
// 默认名与 server/app/db/seed_data.py 的运动名一致，匹配不到的会跳过。
const FAV_KEY = "wx_ex_favorites_v2";
const DEFAULT_FAV_NAMES = ["跳绳", "跑步机", "走路(慢)", "骑行(休闲)", "跑步(慢)"];
const exFavIds = ref([]);
function saveExFavs() {
  try { uni.setStorageSync(FAV_KEY, exFavIds.value); } catch (e) { /* 存储失败静默，本次会话内仍生效 */ }
}
function loadExFavs() {
  try {
    const raw = uni.getStorageSync(FAV_KEY);
    if (Array.isArray(raw) && raw.length) {
      exFavIds.value = raw.slice();
      return;
    }
  } catch (e) { /* 读不到按首次处理 */ }
  const byName = new Map(exCommon.value.map((it) => [it.name, it.id]));
  const ids = DEFAULT_FAV_NAMES.map((n) => byName.get(n)).filter(Boolean);
  exFavIds.value = ids.length ? ids : exCommon.value.slice(0, 5).map((it) => it.id);
  saveExFavs();
}

// 运动库全量（/exercises 空 keyword 按 sort_weight 返回全部），供选择类别弹层分组
const exCommon = ref([]);
let exCommonLoaded = false;
async function ensureExCommon() {
  if (exCommonLoaded) return;
  exCommonLoaded = true;
  try {
    exCommon.value = (await foodApi.exercises({ keyword: "" })) || [];
    loadExFavs();
  } catch (e) {
    exCommonLoaded = false;
  }
}

// 按运动名映射 Tabler 图标；未匹配的落到 activity
function exIconOf(name) {
  const n = String(name || "");
  if (/跑/.test(n)) return "run";
  if (/走|步/.test(n)) return "walk";
  if (/游/.test(n)) return "swimming";
  if (/骑|单车|自行车/.test(n)) return "bike";
  return "activity";
}

// 横滑大瓦：我的运动全部展示（可滑动）；从弹层选中、不在常用里的运动拼接在最后
const exTiles = computed(() => {
  const byId = new Map(exCommon.value.map((it) => [it.id, it]));
  const tiles = exFavIds.value.map((id) => byId.get(id)).filter(Boolean);
  const pickedId = exForm.value.item_id;
  if (pickedId && !tiles.some((t) => t.id === pickedId)) {
    const picked = byId.get(pickedId);
    if (picked) tiles.push(picked);
  }
  return tiles;
});
// scroll-into-view 目标：选中的非常用运动（拼接在队尾）的瓦片 id
const exScrollInto = ref("");

// ---- 选择类别 / 管理 弹层 ----
const exSheet = ref("none"); // none | picker | manage
const exFavDraft = ref([]); // 管理模式下的草稿顺序，确认才生效
// 弹层内搜索（300ms 防抖）
const exKeyword = ref("");
const exResults = ref([]);
let exTimer = null;
function onSearchExercise() {
  clearTimeout(exTimer);
  exTimer = setTimeout(async () => {
    try {
      exResults.value = (await foodApi.exercises({ keyword: exKeyword.value })) || [];
    } catch (e) {
      exResults.value = [];
    }
  }, 300);
}
function openExPicker() {
  exSheet.value = "picker";
  // 弹层全屏浮层，同样要把自定义 TabBar 藏起来（uni.hideTabBar 无效）
  setTabBarHidden(true);
}
function closeExSheet() {
  exSheet.value = "none";
  exKeyword.value = "";
  exResults.value = [];
  setTabBarHidden(false);
}
function openExManage() {
  exFavDraft.value = exFavIds.value.slice();
  exSheet.value = "manage";
}
function cancelExManage() {
  exSheet.value = "picker";
}
function confirmExManage() {
  exFavIds.value = exFavDraft.value.slice();
  saveExFavs();
  exSheet.value = "picker";
}
function favRemove(id) {
  exFavDraft.value = exFavDraft.value.filter((x) => x !== id);
}
function favAdd(id) {
  if (!exFavDraft.value.includes(id)) exFavDraft.value.push(id);
}

// 管理模式：长按瓦片进入拖拽，touchmove 按落点换位
const dragIndex = ref(-1);
let favRects = [];
function queryFavRects() {
  nextTick(() => {
    uni
      .createSelectorQuery()
      .in(instance.proxy)
      .selectAll(".fav-tile")
      .boundingClientRect((rs) => { favRects = rs || []; })
      .exec();
  });
}
function onFavLongPress(i) {
  dragIndex.value = i;
  queryFavRects();
  if (uni.vibrateShort) uni.vibrateShort({ type: "light" });
}
function onFavTouchMove(e) {
  if (dragIndex.value < 0 || !favRects.length) return;
  const t = e.touches && e.touches[0];
  if (!t) return;
  const idx = favRects.findIndex(
    (r) => t.clientX >= r.left && t.clientX <= r.right && t.clientY >= r.top && t.clientY <= r.bottom
  );
  if (idx < 0 || idx === dragIndex.value) return;
  const arr = exFavDraft.value.slice();
  const [moved] = arr.splice(dragIndex.value, 1);
  arr.splice(idx, 0, moved);
  exFavDraft.value = arr;
  dragIndex.value = idx;
  queryFavRects();
}
function onFavTouchEnd() {
  dragIndex.value = -1;
}

// 弹层里的分组：我的运动 + 库内其余分类（按库内出现顺序）
const exFavItems = computed(() => {
  const byId = new Map(exCommon.value.map((it) => [it.id, it]));
  const ids = exSheet.value === "manage" ? exFavDraft.value : exFavIds.value;
  return ids.map((id) => byId.get(id)).filter(Boolean);
});
const exOtherGroups = computed(() => {
  const favSet = new Set(exSheet.value === "manage" ? exFavDraft.value : exFavIds.value);
  const order = [];
  const map = new Map();
  for (const it of exCommon.value) {
    const c = it.category || "其他";
    if (favSet.has(it.id)) continue;
    if (!map.has(c)) { map.set(c, []); order.push(c); }
    map.get(c).push(it);
  }
  return order.map((c) => ({ name: c, items: map.get(c) }));
});

function pickExercise(e) {
  exForm.value.item_id = e.id;
  exForm.value.name = e.name;
  pickedMet.value = e.met_value;
  exKcalManual.value = null; // 换运动 → 重新自动估算
  // 选中的运动不在常用里（拼接在队尾）时，自动滚到最后让它露出来
  if (!exFavIds.value.includes(e.id)) {
    exScrollInto.value = "";
    nextTick(() => { exScrollInto.value = "tile" + e.id; });
  } else {
    exScrollInto.value = "";
  }
}

function onPickFromPicker(it) {
  pickExercise(it);
  closeExSheet();
}

// 预计消耗：默认本地自动估算（MET × 体重 × 时长，与后端 estimate_exercise_calories
// 同公式、同体重口径），手动填过就用 手填值；换运动 / 改时长后回到自动估算
const exKcalManual = ref(null);
const exKcalShown = computed(() => {
  if (exKcalManual.value != null) return exKcalManual.value;
  return exKcalEstimate.value > 0 ? exKcalEstimate.value : "";
});
// 估算用体重：当天 → 最近一次 → 60kg（与后端 _weight_kg_for_calc 一致）
const exEstimateWeightKg = computed(() => {
  if (existingWeightKg.value != null) return Number(existingWeightKg.value);
  const list = allWeights.value || [];
  return list.length ? Number(list[list.length - 1].weight_kg) : 60;
});
const exKcalEstimate = computed(() => {
  const met = Number(pickedMet.value);
  const dur = Number(exForm.value.duration_min) || 0;
  if (!met || !dur) return 0;
  return Math.round((met * exEstimateWeightKg.value * dur) / 60);
});
// —— 数字动效：数值变化时滚动过渡（300ms ease-out、16ms 一帧），打字直给不滚动 ——
function tweenNumber(from, to, onTick) {
  const t0 = Date.now();
  const state = { timer: null };
  const stepFn = () => {
    const p = Math.min(1, (Date.now() - t0) / 300);
    const ease = 1 - Math.pow(1 - p, 3);
    onTick(Math.round(from + (to - from) * ease));
    if (p < 1) state.timer = setTimeout(stepFn, 16);
  };
  stepFn();
  return () => {
    if (state.timer) clearTimeout(state.timer);
    state.timer = null;
  };
}
const durShown = ref("30"); // 时长输入框的显示值（动效过渡）
const kcalDisp = ref(""); // 消耗输入框的显示值（动效过渡）
const durTweenBox = { t: null };
const kcalTweenBox = { t: null };
function setNumDisplay(holderRef, tweenBox, v, animate) {
  if (tweenBox.t) {
    tweenBox.t();
    tweenBox.t = null;
  }
  if (v === "" || v == null) {
    holderRef.value = "";
    return;
  }
  if (!animate) {
    holderRef.value = String(v);
    return;
  }
  const from = Number(holderRef.value) || 0;
  tweenBox.t = tweenNumber(from, Number(v), (n) => {
    holderRef.value = String(n);
  });
}
function onDurInput(e) {
  const raw = e.detail ? e.detail.value : "";
  exForm.value.duration_min = raw === "" ? "" : Number(raw);
}
// 时长变了 → 手填值作废回到自动估算；显示值跟随（步进按钮来的变化带滚动动效）
let durViaStep = false;
watch(
  () => exForm.value.duration_min,
  (to) => {
    exKcalManual.value = null;
    setNumDisplay(durShown, durTweenBox, to === "" || to == null ? "" : Number(to) || 0, durViaStep);
    durViaStep = false;
  }
);
// 估算 / 手填变化 → 驱动消耗显示值：打字直给，估算与「还原自动」走滚动
watch(exKcalEstimate, () => {
  if (exKcalManual.value == null) setNumDisplay(kcalDisp, kcalTweenBox, exKcalShown.value, true);
});
watch(exKcalManual, (m) => {
  setNumDisplay(kcalDisp, kcalTweenBox, m != null ? m : exKcalShown.value, m == null);
});
function onKcalInput(e) {
  const v = e.detail ? e.detail.value : e.target && e.target.value;
  exKcalManual.value = v === "" || v == null ? null : Number(v);
}

function stepDur(delta) {
  let v = (Number(exForm.value.duration_min) || 0) + delta * 5;
  if (v < 5) v = 5;
  if (v > 480) v = 480;
  durViaStep = true;
  exForm.value.duration_min = v;
}

async function saveExercise() {
  const payload = {
    record_date: curDate.value,
    duration_min: Number(exForm.value.duration_min) || 0,
    intensity: 2, // 强度选择已从界面移除，后端默认「适中」
    name: exForm.value.name || "",
  };
  if (exForm.value.item_id) payload.item_id = exForm.value.item_id;
  // 保存值 = 界面所见值：手填优先，否则带本地估算（与后端同公式），所见即所存
  const kcal =
    exKcalManual.value != null && exKcalManual.value > 0
      ? Number(exKcalManual.value)
      : exKcalEstimate.value > 0
        ? exKcalEstimate.value
        : null;
  if (kcal != null) payload.calories = kcal;
  if (!payload.name && !payload.item_id)
    return uni.showToast({ title: "选一个运动或填名称", icon: "none" });

  await recordApi.addExercise(payload);
  uni.showToast({ title: "已记录", icon: "success" });
  exForm.value = { item_id: null, name: "", duration_min: 30 };
  pickedMet.value = null; // 保存完清空，预计消耗回到空态，不会残留上一项的估算
  exKcalManual.value = null;
  exScrollInto.value = "";
  loadDay();
}

async function delExercise(id) {
  await recordApi.delExercise(id);
  loadDay();
}

// ---- 微信步数：作为一条「运动项」并入当日消耗（步数×0.04 千卡，与首页步数卡同口径） ----
const exSteps = ref(null); // 查看日期的步数，null = 无数据/未同步
const exStepsList = ref([]); // 近 7 天步数记录，柱条图每天都要并入口数消耗
async function loadExSteps() {
  try {
    const list = (await recordApi.listSteps(7)) || [];
    exStepsList.value = list;
    const cur = list.find((x) => x.record_date === curDate.value);
    exSteps.value = cur ? Number(cur.steps) || 0 : null;
  } catch (e) {
    exStepsList.value = [];
    exSteps.value = null; // 静默降级：步数卡不阻塞运动面板
  }
}
const exStepsKcalByDate = computed(() => {
  const map = {};
  (exStepsList.value || []).forEach((x) => {
    const d = String(x.record_date || "").slice(0, 10);
    if (d) map[d] = Math.round((Number(x.steps) || 0) * 0.04);
  });
  return map;
});
const exStepsKcal = computed(() => (exSteps.value ? Math.round(exSteps.value * 0.04) : 0));
const exStepsKm = computed(() =>
  exSteps.value ? ((exSteps.value * 0.7) / 1000).toFixed(1) : "0.0"
);
const exItemCount = computed(() => exList.value.length + (exSteps.value ? 1 : 0));
const exNoteText = computed(() => {
  if (!exItemCount.value)
    return isToday.value ? "还没有运动记录，去下面挑一项动起来吧" : "当日没有运动记录";
  return exSteps.value
    ? `已包含微信步数 ${exSteps.value} 步，热量会自动统计。`
    : "已记录运动，热量会自动统计。";
});

// ---- 近 7 天消耗柱条：burn_kcal 即每日运动消耗（summary 服务口径），周末端已有序列接口 ----
// Y 轴固定 200 千卡一档、上限 1000，柱高按同一口径缩放（超出按满格处理）
const Y_MAX = 1000;
const Y_STEP = 200;
const PLOT_H = 200; // 柱条绘图区高度（rpx），上方留白给数值标签
const exWeekRaw = ref([]);
const exWeek = computed(() => {
  const byDate = new Map(exWeekRaw.value.map((p) => [p.date, Math.round(p.burn || 0)]));
  const days = [];
  for (let i = 6; i >= 0; i--) {
    const ds = addDays(todayStr, -i);
    const wd = new Date(ds.replace(/-/g, "/")).getDay();
    // 每一栏都并入微信步数消耗（步数表存了近 31 天）。之前只并今天，
    // 「昨天只走路没记运动」的日子柱条就是空的——看起来像数据丢了
    const kcal = (byDate.get(ds) || 0) + (exStepsKcalByDate.value[ds] || 0);
    days.push({ date: ds, label: `周${"日一二三四五六"[wd]}`, kcal, isToday: i === 0 });
  }
  days.forEach((d) => {
    d.barH =
      d.kcal > 0
        ? Math.max(Math.round((Math.min(d.kcal, Y_MAX) / Y_MAX) * PLOT_H), 20)
        : 10;
  });
  return days;
});
const yTicks = computed(() => {
  const ticks = [];
  for (let v = Y_MAX; v >= 0; v -= Y_STEP) ticks.push(v);
  return ticks;
});
const exWeekDays = computed(() => exWeek.value.filter((d) => d.kcal > 0).length);
const exWeekKcal = computed(() => exWeek.value.reduce((s, d) => s + d.kcal, 0));

// 当日汇总（跟随查看日期）：大数字 = 运动记录消耗 + 微信步数消耗
const exDayBurn = computed(() =>
  exList.value.reduce((s, e) => s + (Number(e.calories) || 0), 0) + exStepsKcal.value
);
const exDayDuration = computed(() =>
  exList.value.reduce((s, e) => s + (Number(e.duration_min) || 0), 0)
);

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
    const [w, m, e, body, sum, wk] = await Promise.all([
      // 曲线按「记录次数」画，不是按天/周/月，所以要把全部历史都拉回来，
      // 只取最近 30 天会把更早的记录悄悄丢掉（看起来像数据没了）
      recordApi.listWeight({ start: "2000-01-01", end: today() }),
      recordApi.listMeal(d),
      recordApi.listExercise(d),
      // BMI 等四维指标；失败不拖垮整个加载，趋势卡里显示 --
      statsApi.body(90).catch(() => null),
      // 当日预算（今日热量 Hero 用）；失败只降级为不显示预算环
      statsApi.summary(d).catch(() => null),
      // 近 7 天运动消耗序列（运动 tab 柱条）；失败只降级为空柱
      statsApi.calories(7).catch(() => []),
    ]);
    // 统一按日期升序，不依赖接口返回顺序
    const asc = (w || []).slice().sort((a, b) => (a.record_date < b.record_date ? -1 : 1));
    allWeights.value = asc;
    cacheWeightRecords(asc); // 落一份到本地，下次进页首帧直接用今天的真实体重
    weightList.value = asc.slice().reverse().slice(0, 10);
    bodyStats.value = body;
    mealList.value = m || [];
    daySummary.value = sum;
    exList.value = e || [];
    exWeekRaw.value = wk || [];
    loadExSteps(); // 微信步数并入运动项；不阻塞首屏，失败静默
    ensureExCommon(); // 常用运动瓦片（不阻塞首屏，失败下次再补）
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

// Canvas 从共享 Token 读取 Fresh Mint 体重趋势颜色。
const CURVE_STROKE = T.brand600;
const CURVE_END = T.brand700;
const CURVE_HALO = alpha(T.brand600, 0.16);
const CURVE_FILL_TOP = alpha(T.brand600, 0.16);
const CURVE_FILL_BOTTOM = alpha(T.brand600, 0);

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
      const AXIS = T.grid;
      const LABEL = T.ink3;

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

        // 数值标签（末点强调色）；末点右对齐贴点画，避免超出画布被裁切
        ctx.font = isLast ? "bold 10px sans-serif" : "9px sans-serif";
        ctx.textBaseline = "bottom";
        ctx.fillStyle = isLast ? CURVE_END : T.ink2;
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
  // 先用本地缓存把表单/刻度尺对齐到查看日（通常是今天）：
  // 第一帧就是今天的真实体重，不等接口、也不会先闪「上一次留的旧值」。
  // 缓存为空（新设备/新用户）时不预填，交给 loadDay 的接口结果。
  const cachedWeights = readWeightCache();
  if (cachedWeights.length) fillExistingWeight(cachedWeights);
  loadDay();
  if (current.value === 0) nextTick(initRuler);
  // 新用户还没记过体重：把「设定目标时的当前体重」拉回来当第一次的默认值（只补一次）
  if (!goalPrefilled && !allWeights.value.length && !existingWeightKg.value && !user.goal) {
    goalPrefilled = true;
    authApi
      .getGoal()
      .then((g) => {
        user.goal = g;
        if (!allWeights.value.length && !existingWeightKg.value) fillExistingWeight();
      })
      .catch(() => {});
  }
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
  --rec-r: 32rpx;
  --rec-r-inner: 22rpx;
  --rec-gap: 24rpx;
  --rec-pad-x: 28rpx;
  --rec-pad: 28rpx;
  --rec-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);

  min-height: 100vh;
  padding: 14rpx 0 calc(156rpx + env(safe-area-inset-bottom));
  background: linear-gradient(180deg, #e8f6f0 0%, #f1f8f5 200rpx, #f5f7f6 420rpx);
  box-sizing: border-box;
}

/* 卡片标题统一双色微渐变图标徽章（与首页 100% 同源） */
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
}

/* ============ 体重 tab（对齐首页 32rpx 精致白卡 + 6 级字阶） ============ */
.wc-card {
  margin: var(--rec-gap) var(--rec-pad-x) 0;
  padding: 30rpx var(--rec-pad);
  border-radius: var(--rec-r);
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  box-shadow: var(--rec-shadow);
}
.wc-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16rpx;
}
.wc-title-wrap {
  display: flex;
  align-items: center;
  gap: 12rpx;
  min-width: 0;
}
.wc-title {
  font-size: 30rpx;
  font-weight: 700;
  letter-spacing: -0.2rpx;
  color: var(--ink);
}

/* 大数字体重（收束到 74rpx，精致克制不臃肿） */
.w-display {
  margin-top: 38rpx;
  display: flex;
  justify-content: center;
  align-items: baseline;
  gap: 10rpx;
}
.w-num {
  font-size: 74rpx;
  line-height: 1;
  letter-spacing: -2rpx;
  font-weight: 800;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
  transition: transform var(--d-base) var(--e-out);
  &.dragging {
    transform: scale(1.02);
  }
}
/* 点击数字后的键入态：同字号输入框，底部绿色下划线提示可编辑 */
.w-num-edit {
  width: 300rpx;
  height: 86rpx;
  text-align: center;
  font-size: 70rpx;
  font-weight: 800;
  letter-spacing: -2rpx;
  color: var(--ink);
  border-bottom: 3rpx solid var(--color-primary-alpha-0-3);
  background: transparent;
  font-variant-numeric: tabular-nums;
}
.w-unit {
  font-size: 26rpx;
  font-weight: 500;
  color: var(--ink-3);
}

/* 刻度尺 */
.ruler-wrap {
  position: relative;
  margin-top: 36rpx;
  height: 136rpx;
  border-radius: var(--rec-r-inner);
  background: #f4f7f6;
  border: 1rpx solid rgba(49, 164, 124, 0.1);
  overflow: hidden;
}
.ruler-canvas {
  width: 100%;
  height: 100%;
  display: block;
}
.ruler-help {
  display: block;
  margin-top: 14rpx;
  text-align: center;
  font-size: 22rpx;
  font-weight: 400;
  color: var(--ink-3);
  transition: color var(--d-fast) var(--e-out);
}

/* 保存 / 取消 行 */
.wc-actions {
  display: flex;
  gap: 16rpx;
  margin-top: 28rpx;
}
.wc-cancel {
  width: 172rpx;
  height: 86rpx;
  border-radius: 24rpx;
  background: #f4f7f6;
  border: 1rpx solid rgba(24, 33, 30, 0.06);
  color: var(--ink-2);
  font-size: 26rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
}
.wc-cancel-hover {
  background: var(--line);
}
.wc-save {
  flex: 1;
  min-width: 0;
  height: 86rpx;
  border-radius: 24rpx;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: var(--on-brand);
  font-size: 28rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 12rpx 26rpx rgba(49, 164, 124, 0.24);
}
.wc-save-hover {
  opacity: 0.9;
  transform: scale(0.985);
}

/* 区块标题 */
.sec-title {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin: var(--rec-gap) var(--rec-pad-x) 18rpx;
}
.st-title-row {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.st-b {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
}
.st-s {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
}

/* 趋势卡（trend-card） */
.trend-card-v8 {
  margin: var(--rec-gap) var(--rec-pad-x) 0;
  padding: var(--rec-pad);
  border-radius: var(--rec-r);
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  box-shadow: var(--rec-shadow);
}
.trend-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.trend-title-row {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.trend-title {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
}
/* 变化胶囊 */
.delta-chip {
  flex-shrink: 0;
  padding: 6rpx 18rpx;
  border-radius: 999rpx;
  font-size: 22rpx;
  font-weight: 600;
  background: var(--color-surface-soft);
  color: var(--ink-2);
}
.delta-chip.down {
  background: var(--color-primary-soft);
  color: var(--brand-700);
}
.delta-chip.up {
  background: var(--color-surface-soft);
  color: var(--ink-3);
}
.mini-block {
  margin-top: 22rpx;
}
.bmi-block {
  margin-top: 34rpx;
  padding-top: 26rpx;
  border-top: 1rpx solid var(--line);
}
.mini-label {
  display: block;
  margin-bottom: 10rpx;
  font-size: 24rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.mini-label.good {
  color: var(--brand-600);
}
.mini-label.warn {
  color: var(--icon-warn);
}
.mini-label.bad {
  color: var(--icon-danger);
}
.mini-chart {
  position: relative;
  height: 256rpx;
}
.bmi-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12rpx;
}
.bmi-hint {
  font-size: 22rpx;
  font-weight: 400;
  color: var(--ink-3);
}
.bmi-bar {
  position: relative;
  margin-top: 12rpx;
  height: 12rpx;
  border-radius: 999rpx;
  background: linear-gradient(
    90deg,
    var(--color-bmi-low) 0 20.6%,
    var(--color-bmi-normal) 20.6% 52.9%,
    var(--color-bmi-high) 52.9% 76.5%,
    var(--color-bmi-obese) 76.5% 100%
  );
}
.bmi-cursor {
  position: absolute;
  top: -7rpx;
  width: 8rpx;
  height: 26rpx;
  margin-left: -4rpx;
  border-radius: 999rpx;
  background: var(--ink);
  box-shadow: 0 0 0 4rpx var(--surface);
}
.bmi-marks {
  display: flex;
  justify-content: space-between;
  margin-top: 14rpx;
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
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
  font-size: 24rpx;
  color: var(--ink-3);
}
.trend-canvas {
  width: 100%;
  height: 100%;
  display: block;
}

/* 最近记录卡（对齐首页「今日打卡」白卡结构） */
.hist-card {
  margin: var(--rec-gap) var(--rec-pad-x) 0;
  padding: var(--rec-pad) var(--rec-pad) 12rpx;
  border-radius: var(--rec-r);
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  box-shadow: var(--rec-shadow);
}
.hist-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 14rpx;
}
.hist-count {
  font-size: 22rpx;
  font-weight: 600;
  color: var(--ink-3);
  background: var(--color-surface-soft);
  padding: 6rpx 16rpx;
  border-radius: var(--r-pill);
}
.hist-list {
  display: flex;
  flex-direction: column;
}
.hist-row {
  padding: 18rpx 0;
  display: grid;
  grid-template-columns: 72rpx minmax(0, 1fr) auto 56rpx;
  gap: 18rpx;
  align-items: center;
  position: relative;
  &::after {
    content: "";
    position: absolute;
    left: 90rpx;
    right: 0;
    bottom: 0;
    height: 1rpx;
    background: var(--line);
  }
  &:last-child::after {
    display: none;
  }
}
.hi-icon {
  width: 72rpx;
  height: 72rpx;
  border-radius: 22rpx;
  background: linear-gradient(145deg, #dff6ec 0%, #f1fbf7 100%);
  border: 1rpx solid rgba(49, 164, 124, 0.14);
  box-sizing: border-box;
  display: flex;
  align-items: center;
  justify-content: center;
}
.hi-date {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink);
  line-height: 1.35;
}
.hi-time {
  display: block;
  margin-top: 4rpx;
  font-size: 23rpx;
  font-weight: 400;
  color: var(--ink-3);
}
.hi-right {
  display: flex;
  align-items: baseline;
  gap: 4rpx;
  text-align: right;
}
.hi-val {
  font-size: 32rpx;
  font-weight: 700;
  color: var(--ink);
}
.hi-unit {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
}
.hi-del {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  background: #fdf4f4;
}

/* ============ 日历弹层（体重/饮食/运动 三态专属打卡视图） ============ */
.cal-mask {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 200;
  background: var(--color-text-alpha-0-46);
  display: flex;
  align-items: center;
  justify-content: center;
  animation: sheet-fade var(--d-fast) var(--e-out);
}
.cal-panel {
  width: 670rpx;
  background: var(--surface);
  border-radius: var(--rec-r);
  padding: 28rpx 24rpx 24rpx;
  box-sizing: border-box;
  box-shadow: 0 24rpx 64rpx rgba(24, 33, 30, 0.22);
}
.cal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 4rpx;
}
.cal-nav {
  width: 60rpx;
  height: 60rpx;
  border-radius: 50%;
  background: #f4f7f6;
  display: flex;
  align-items: center;
  justify-content: center;
  &:active {
    background: var(--line);
  }
}
.cal-month-wrap {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.cal-month {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
}
.cal-today-btn {
  font-size: 22rpx;
  font-weight: 600;
  color: var(--brand-700);
  background: var(--color-primary-pale);
  padding: 4rpx 14rpx;
  border-radius: var(--r-pill);
}
.cal-week-row {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  margin-top: 24rpx;
}
.cal-w {
  text-align: center;
  font-size: 23rpx;
  font-weight: 600;
  color: var(--ink-3);
}
.cal-grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 8rpx;
  margin-top: 14rpx;
}
.cal-cell {
  height: 98rpx;
  border-radius: 20rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4rpx;
  box-sizing: border-box;
  border: 2rpx solid transparent;
  transition: background var(--d-fast) var(--e-out), transform var(--d-fast) var(--e-out);
  &:active:not(.empty):not(.off) {
    transform: scale(0.95);
  }
}
.cal-cell.off {
  opacity: 0.3;
}
.cal-day-num {
  font-size: 26rpx;
  font-weight: 700;
  line-height: 1.1;
  color: var(--ink-2);
}
.cal-sub-val {
  font-size: 19rpx;
  line-height: 1;
  font-weight: 600;
  color: var(--ink-3);
  white-space: nowrap;
}
.cal-sub-today {
  font-size: 18rpx;
  line-height: 1;
  font-weight: 600;
  color: var(--brand-600);
}

/* ---- ① 体重日历：按升降方向柔和着色 ---- */
.cal-cell.has-w.w-down {
  background: #e6f7f0;
}
.cal-cell.has-w.w-down .cal-day-num,
.cal-cell.has-w.w-down .cal-sub-val {
  color: #218361;
}
.cal-cell.has-w.w-flat {
  background: #f1f5f3;
}
.cal-cell.has-w.w-flat .cal-day-num {
  color: var(--ink);
}
.cal-cell.has-w.w-flat .cal-sub-val {
  color: var(--ink-2);
}
.cal-cell.has-w.w-up {
  background: #fdf1ef;
}
.cal-cell.has-w.w-up .cal-day-num {
  color: var(--ink);
}
.cal-cell.has-w.w-up .cal-sub-val {
  color: #d6635c;
}

/* ---- ② 饮食日历：热量进度环 + 摄入千卡 ---- */
.cal-cell.has-diet {
  background: #f8fbfa;
}
.cal-cell.has-diet.diet-over {
  background: #fef7f6;
}
.cal-ring {
  width: 54rpx;
  height: 54rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.cal-ring-hole {
  width: 44rpx;
  height: 44rpx;
  border-radius: 50%;
  background: var(--surface);
  display: flex;
  align-items: center;
  justify-content: center;
  &.sel {
    background: #f29254;
  }
  &.sel.over {
    background: #e56a63;
  }
}
.cal-ring-num {
  font-size: 22rpx;
  font-weight: 700;
  color: var(--ink);
}
.cal-ring-hole.sel .cal-ring-num {
  color: var(--on-brand);
  font-weight: 800;
}
.cal-sub-val.over {
  color: var(--icon-danger);
}

/* ---- ③ 运动日历：天蓝打卡格 + 运动图标 ---- */
.cal-cell.has-ex {
  background: linear-gradient(145deg, #e7f1fe 0%, #f4f9ff 100%);
  border-color: rgba(98, 157, 242, 0.22);
}
.cal-cell.has-ex .cal-day-num {
  color: #2f6fd4;
}
.cal-ex-mark {
  display: flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
}
.cal-ex-plus {
  font-size: 18rpx;
  font-weight: 800;
  color: var(--icon-exercise);
  margin-left: 1rpx;
}

/* ---- 今日描边态（未选中） ---- */
.cal-cell.today:not(.sel) {
  border-color: var(--brand-600);
}
.cal-panel.mode-1 .cal-cell.today:not(.sel) {
  border-color: var(--icon-food);
}
.cal-panel.mode-1 .cal-sub-today {
  color: var(--icon-food);
}
.cal-panel.mode-2 .cal-cell.today:not(.sel) {
  border-color: var(--icon-exercise);
}
.cal-panel.mode-2 .cal-sub-today {
  color: var(--icon-exercise);
}

/* ---- 选中态（三态统一：单层实色圆角格 + 纯白前景，杜绝多层套框） ---- */
.cal-panel.mode-0 .cal-cell.sel {
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  border-color: transparent;
  box-shadow: 0 8rpx 20rpx rgba(49, 164, 124, 0.32);
}
.cal-panel.mode-0 .cal-cell.sel .cal-day-num,
.cal-panel.mode-0 .cal-cell.sel .cal-sub-val,
.cal-panel.mode-0 .cal-cell.sel .cal-sub-today {
  color: var(--on-brand);
}
.cal-panel.mode-1 .cal-cell.sel {
  background: #f29254;
  border-color: transparent;
  box-shadow: 0 8rpx 20rpx rgba(245, 155, 97, 0.36);
}
.cal-panel.mode-1 .cal-cell.sel.diet-over {
  background: #e56a63;
  box-shadow: 0 8rpx 20rpx rgba(229, 106, 99, 0.34);
}
.cal-panel.mode-1 .cal-cell.sel .cal-day-num,
.cal-panel.mode-1 .cal-cell.sel .cal-sub-val,
.cal-panel.mode-1 .cal-cell.sel .cal-sub-val.over,
.cal-panel.mode-1 .cal-cell.sel .cal-sub-today {
  color: var(--on-brand);
}
.cal-panel.mode-2 .cal-cell.sel {
  background: linear-gradient(135deg, #629df2 0%, #447fe0 100%);
  border-color: transparent;
  box-shadow: 0 8rpx 20rpx rgba(98, 157, 242, 0.34);
}
.cal-panel.mode-2 .cal-cell.sel .cal-day-num,
.cal-panel.mode-2 .cal-cell.sel .cal-sub-today,
.cal-panel.mode-2 .cal-cell.sel .cal-ex-plus {
  color: var(--on-brand);
}

/* ---- 日历底部统计 + 图例 ---- */
.cal-foot {
  margin-top: 20rpx;
  padding: 18rpx 6rpx 0;
  border-top: 1rpx solid var(--line);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12rpx;
}
.cal-stat {
  font-size: 23rpx;
  font-weight: 500;
  color: var(--ink-2);
}
.cal-stat-num {
  font-weight: 700;
  color: var(--brand-700);
}
.cal-panel.mode-1 .cal-stat-num {
  color: var(--icon-food);
}
.cal-panel.mode-2 .cal-stat-num {
  color: var(--icon-exercise);
}
.cal-legend {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.cl-item {
  display: inline-flex;
  align-items: center;
  gap: 6rpx;
  font-size: 21rpx;
  color: var(--ink-3);
}
.cl-dot {
  width: 14rpx;
  height: 14rpx;
  border-radius: 50%;
  &.w-down {
    background: #31a47c;
  }
  &.w-flat {
    background: #b9c5c0;
  }
  &.w-up {
    background: #e56a63;
  }
}
.cl-ring {
  width: 16rpx;
  height: 16rpx;
  border-radius: 50%;
  box-sizing: border-box;
  border: 4rpx solid #31a47c;
  &.over {
    border-color: #e56a63;
  }
}
.cl-box {
  width: 16rpx;
  height: 16rpx;
  border-radius: 6rpx;
  &.ex {
    background: #dbeafe;
    border: 2rpx solid #629df2;
    box-sizing: border-box;
  }
}

/* ============ 分段切换（磨砂浮起吸顶胶囊） ============ */
.tabs {
  display: flex;
  margin: 0 var(--rec-pad-x);
  background: rgba(255, 255, 255, 0.88);
  -webkit-backdrop-filter: blur(18px) saturate(160%);
  backdrop-filter: blur(18px) saturate(160%);
  border: 1rpx solid rgba(255, 255, 255, 0.9);
  border-radius: var(--r-pill);
  padding: 8rpx;
  box-shadow: 0 8rpx 24rpx rgba(24, 33, 30, 0.05);
  position: sticky;
  top: 8rpx;
  z-index: 10;
}
.tab {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 72rpx;
  font-size: 28rpx;
  font-weight: 500;
  color: var(--ink-3);
  border-radius: var(--r-pill);
  transition: all var(--d-base) var(--e-out);
  &.on {
    background: var(--record-tab-soft);
    color: var(--record-tab-color);
    font-weight: 700;
    box-shadow: 0 4rpx 14rpx rgba(24, 33, 30, 0.05);
  }
}

/* ============ 日期胶囊（轻量柔底，三 tab 共用） ============ */
.date-pill {
  display: flex;
  align-items: center;
  gap: 16rpx;
  background: #f4f7f6;
  border: 1rpx solid rgba(24, 33, 30, 0.04);
  border-radius: var(--r-pill);
  padding: 6rpx 12rpx;
}
.date-pill-txt {
  min-width: 180rpx;
  text-align: center;
  font-size: 26rpx;
  font-weight: 600;
  color: var(--ink);
}
.d-arrow {
  width: 52rpx;
  height: 52rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  &:active {
    background: var(--line);
  }
  &.dim {
    opacity: 0.3;
  }
}

/* ============ 卡片 ============ */
.card {
  background: var(--card);
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  border-radius: var(--rec-r);
  padding: var(--rec-pad);
  margin: var(--rec-gap) var(--rec-pad-x) 0;
  box-shadow: var(--rec-shadow);
  overflow: hidden;
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 22rpx;
}
.head-l {
  display: flex;
  align-items: center;
  gap: 12rpx;
  min-width: 0;
}
.card-title {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.2rpx;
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

/* ============ 饮食面板：青绿主题（对齐首页/体重页主视觉） ============ */
/* 局部重映射品牌令牌，面板内所有 var(--brand*) 自动转青绿，撤出只改这一处 */
.panel-diet {
  --brand: var(--brand-600);
  --brand-fill: var(--brand-600);
  --brand-deep: var(--brand-700);
  --grad-brand: var(--brand-600);
  --shadow-btn: 0 10rpx 24rpx var(--color-primary-alpha-0-24);

  .card {
    margin-top: var(--rec-gap);
    border-radius: var(--rec-r);
    padding: 30rpx var(--rec-pad);
    border: 1rpx solid rgba(24, 33, 30, 0.035);
    box-shadow: var(--rec-shadow);
  }
}

/* —— ① 饮食摄入 Hero —— */
.diet-hero {
  padding-bottom: 28rpx;
}
.diet-hero .hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12rpx;
}
.diet-hero .head-l {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.diet-hero .card-title {
  font-size: 30rpx;
  font-weight: 700;
  letter-spacing: -0.2rpx;
}
/* 卡片头侧边的小号日期胶囊 */
.date-pill.sm {
  gap: 6rpx;
  padding: 6rpx 10rpx;
}
.date-pill.sm .date-pill-txt {
  min-width: 128rpx;
  font-size: 24rpx;
  font-weight: 600;
}
.date-pill.sm .d-arrow {
  width: 44rpx;
  height: 44rpx;
}

/* 开口圆弧仪表：与首页热量卡字阶对齐 */
.arc-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12rpx;
  margin-top: 32rpx;
  padding: 0 6rpx;
}
.arc-side {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
}
.as-num {
  font-size: 36rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.4rpx;
  line-height: 1.08;
}
.as-label {
  font-size: 24rpx;
  color: var(--ink-3);
  font-weight: 500;
}
/* 开口圆弧仪表：收细描边至 16rpx，更通透现代 */
.arc-gauge {
  --arc-color: var(--color-food);
  width: 240rpx;
  height: 240rpx;
  border-radius: 50%;
  background: conic-gradient(
    from 240deg,
    var(--arc-color) var(--p),
    #eef2f0 var(--p, 0%) 66.67%,
    transparent 66.67%
  );
  position: relative;
  flex-shrink: 0;
  &.over {
    --arc-color: var(--icon-danger);
  }
}
.arc-hole {
  position: absolute;
  inset: 16rpx;
  background: var(--card);
  border-radius: 50%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4rpx;
}
.arc-rest-label {
  font-size: 24rpx;
  color: var(--ink-3);
  font-weight: 500;
}
.arc-rest {
  font-size: 48rpx;
  font-weight: 800;
  color: var(--ink);
  letter-spacing: -1.2rpx;
  line-height: 1.1;
}
.arc-sub {
  font-size: 22rpx;
  color: var(--ink-3);
  font-weight: 500;
  margin-top: 4rpx;
}
/* 三大营养素：轻分割线隔开，圆环更精巧 */
.macro-row {
  margin-top: 24rpx;
  padding-top: 26rpx;
  border-top: 1rpx solid var(--line);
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
  width: 96rpx;
  height: 96rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.macro-hole {
  width: 76rpx;
  height: 76rpx;
  border-radius: 50%;
  background: var(--card);
  display: flex;
  align-items: center;
  justify-content: center;
}
.mr-pct {
  font-size: 23rpx;
  font-weight: 700;
  color: var(--ink);
  line-height: 1;
}
.macro-name {
  font-size: 24rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.macro-val {
  font-size: 22rpx;
  color: var(--ink-3);
  font-weight: 500;
}

/* ============ 餐次卡 ============ */
.meal-card-head {
  display: flex;
  align-items: center;
  gap: 12rpx;
  margin-bottom: 22rpx;
}
.meal-card-title {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -0.2rpx;
}
.meal-card {
  overflow: hidden;
}
.meal-tabs {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 6rpx;
  padding: 6rpx;
  background: #f4f7f6;
  border-radius: 24rpx;
}
.meal-tab {
  position: relative;
  min-width: 0;
  min-height: 82rpx;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: 18rpx;
  background: transparent;
  transition: background var(--d-fast) var(--e-out), box-shadow var(--d-fast) var(--e-out);
  &.on {
    background: var(--surface);
    box-shadow:
      inset 0 0 0 1.5rpx var(--color-primary-alpha-0-2),
      0 4rpx 12rpx rgba(24, 33, 30, 0.06);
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
  font-size: 26rpx;
  font-weight: 500;
  color: var(--ink-3);
  line-height: 1.2;
  white-space: nowrap;
}
.meal-tab.on .mt-name {
  color: var(--ink);
  font-weight: 700;
}
/* 食物列表 */
.mf-list {
  margin-top: 22rpx;
  background: #f6f9f8;
  border-radius: var(--rec-r-inner);
  padding: 6rpx 24rpx;
}
.mf-row {
  display: flex;
  align-items: center;
  gap: 14rpx;
  padding: 20rpx 0;
  & + .mf-row {
    border-top: 1rpx solid var(--line);
  }
}
.mf-name {
  flex: 1;
  min-width: 0;
  font-size: 27rpx;
  font-weight: 600;
  color: var(--ink);
}
.mf-g {
  flex: none;
  min-width: 84rpx;
  text-align: right;
  font-size: 23rpx;
  font-weight: 400;
  color: var(--ink-3);
  font-variant-numeric: tabular-nums;
}
.mf-kcal {
  flex: none;
  min-width: 124rpx;
  text-align: right;
  font-size: 25rpx;
  font-weight: 600;
  color: var(--ink-2);
  font-variant-numeric: tabular-nums;
}
.mf-del {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 54rpx;
  height: 54rpx;
  border-radius: 50%;
  background: #fdf4f4;
  margin-right: -4rpx;
}

/* 空态 */
.meal-empty {
  margin-top: 20rpx;
  min-height: 184rpx;
  padding: 24rpx;
  box-sizing: border-box;
  background: #f6f9f8;
  border-radius: var(--rec-r-inner);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
}
.me-t {
  font-size: 26rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.me-s {
  font-size: 23rpx;
  color: var(--ink-3);
}
.meal-copy {
  margin-top: 14rpx;
  padding: 12rpx 30rpx;
  border-radius: var(--r-pill);
  background: var(--surface);
  border: 1rpx solid rgba(49, 164, 124, 0.2);
  color: var(--brand-600);
  font-size: 24rpx;
  font-weight: 600;
  transition: opacity var(--d-fast) var(--e-out);
  &:active {
    opacity: 0.7;
  }
}

/* 主操作按钮：添加餐次 */
.meal-add {
  margin-top: 22rpx;
  height: 84rpx;
  border-radius: 24rpx;
  background: linear-gradient(135deg, #e2f7ee 0%, #effaf5 100%);
  border: 1rpx solid rgba(49, 164, 124, 0.16);
  color: var(--brand-700);
  font-size: 28rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  transition: opacity var(--d-fast) var(--e-out);
}
.meal-add-hover {
  opacity: 0.84;
  transform: scale(0.985);
}

/* 智能入口：双柔色快捷卡片（拍照识别 / 快速记录） */
.meal-entries {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16rpx;
  margin-top: 20rpx;
}
.entry {
  min-width: 0;
  height: 84rpx;
  border-radius: 22rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12rpx;
  box-sizing: border-box;
  transition: opacity var(--d-fast) var(--e-out);
  &.entry-ai {
    background: linear-gradient(145deg, #f3f0ff 0%, #f9f8ff 100%);
    border: 1rpx solid rgba(139, 124, 246, 0.16);
  }
  &.entry-quick {
    background: #f5f8f7;
    border: 1rpx solid rgba(24, 33, 30, 0.05);
  }
}
.entry-hover {
  opacity: 0.78;
  transform: scale(0.98);
}
.entry-ico {
  width: 48rpx;
  height: 48rpx;
  border-radius: 14rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  &.ai-ico {
    background: rgba(139, 124, 246, 0.12);
  }
  &.quick-ico {
    background: rgba(49, 164, 124, 0.12);
  }
}
.entry-t {
  font-size: 26rpx;
  font-weight: 600;
  color: var(--ink);
  white-space: nowrap;
}

/* ============ 底部弹层：AI识别 / 一句话记录 ============ */
/* 写法对齐首页「饮水设置」弹层：页面层天然盖住自定义 TabBar，遮罩挡穿透 */
.sheet-mask {
  position: fixed;
  inset: 0;
  z-index: 98;
  background: var(--color-text-alpha-0-4);
  animation: sheet-fade var(--d-fast) var(--e-out);
}
.sheet {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 99;
  background: var(--surface);
  border-radius: 40rpx 40rpx 0 0;
  padding: 16rpx 32rpx calc(40rpx + env(safe-area-inset-bottom));
  box-shadow: 0 -18rpx 55rpx var(--color-text-alpha-0-17);
  max-height: 84vh;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  animation: sheet-up var(--d-base) var(--e-out);
}
/* 内容滚动区：给明确的限高（弹层 84vh 减去抓手/标题/内边距），
   scroll-view 有确定的可用高度才会在内部滚动，否则手势会穿透去滚页面 */
.sheet-body {
  flex: 1;
  min-height: 0;
  max-height: calc(84vh - 180rpx);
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
  background: var(--line);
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
  background: var(--bg);
  color: var(--ink-3);
  font-size: 34rpx;
  line-height: 50rpx;
  text-align: center;
  flex: none;
}
.sheet-textarea {
  width: 100%;
  min-height: 180rpx;
  box-sizing: border-box;
  background: var(--surface-2);
  border-radius: 20rpx;
  padding: 22rpx 24rpx;
  font-size: 28rpx;
  color: var(--ink);
  line-height: 1.5;
}
.sheet-ph {
  color: var(--ink-3);
}
.sheet-note {
  display: block;
  margin: 14rpx 4rpx 0;
  font-size: 22rpx;
  color: var(--ink-3);
}
.sheet .kb-items {
  margin-top: 20rpx;
}
.sheet-btn {
  width: 100%;
  height: 92rpx;
  margin-top: 24rpx;
  border-radius: var(--r-pill);
  background: var(--brand-600);
  color: var(--on-brand);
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
    background: var(--brand-tint);
    color: var(--brand-600);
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
  color: var(--ink-3);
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
    color: var(--ink);
    font-variant-numeric: tabular-nums;
  }
  .ae-unit {
    font-size: 20rpx;
    color: var(--ink-3);
  }
}

/* ============================================================
   运动面板 v5
   形状系统：卡 56rpx / 内部模块 24rpx / 胶囊 999rpx / 步进钮正圆
   间距尺度：8 / 16 / 20 / 24 / 28 / 36 / 40
   色彩锁：消耗与千卡只在琥珀语境（am500/am700）；
           交互选中态只在湖青语境（cy400/cy600）
   ============================================================ */
.panel-exercise {
  --cy50: var(--color-exercise-soft);
  --cy150: var(--color-exercise-secondary);
  --cy400: var(--color-exercise);
  --cy500: var(--color-exercise);
  --cy600: var(--color-exercise);
  --am50: var(--icon-food-bg);
  --am500: var(--icon-warn);
  --am700: var(--icon-warn);

  .card {
    margin-top: var(--rec-gap);
    border-radius: var(--rec-r);
    padding: 30rpx var(--rec-pad);
    border: 1rpx solid rgba(24, 33, 30, 0.035);
    box-shadow: var(--rec-shadow);
  }
  .card-title {
    font-size: 30rpx;
    font-weight: 700;
    letter-spacing: -0.2rpx;
  }
}

.panel-exercise .head-l {
  gap: 12rpx;
}
.panel-exercise .ex-hero-head {
  gap: 12rpx;
}
.panel-exercise .list-tag {
  margin-left: auto;
  font-size: 22rpx;
  font-weight: 600;
  color: var(--ink-2);
  background: var(--surface-2);
  border-radius: 999rpx;
  padding: 4rpx 16rpx;
}

/* —— ① 今日消耗 —— */
.burn-big {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin-top: 24rpx;
}
.burn-num {
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}
.bn-row {
  display: flex;
  align-items: baseline;
  gap: 8rpx;
}
.bn-num {
  font-size: 68rpx;
  font-weight: 800;
  letter-spacing: -1.5rpx;
  line-height: 1.02;
  color: var(--ink);
}
.bn-unit {
  font-size: 26rpx;
  font-weight: 500;
  color: var(--ink-3);
}
.tiles-stat {
  display: flex;
  gap: 14rpx;
}
.tile-stat {
  width: 128rpx;
  padding: 16rpx 0 14rpx;
  border-radius: 20rpx;
  background: #f5f8fa;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4rpx;
}
.tile-stat .tv {
  font-size: 32rpx;
  font-weight: 700;
  letter-spacing: -0.5rpx;
}
.tile-stat .tv .u {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
}
.tile-stat .tl {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
}

/* 近 7 天柱条 */
.week-panel {
  position: relative;
  margin-top: 20rpx;
  background: #f6f9fb;
  border-radius: var(--rec-r-inner);
  padding: 48rpx 20rpx 18rpx;
}
.chart-row {
  display: flex;
  gap: 14rpx;
  align-items: flex-start;
}
.y-axis {
  position: relative;
  flex: none;
  width: 64rpx;
  height: 200rpx;
}
.y-unit {
  position: absolute;
  top: -32rpx;
  right: 0;
  font-size: 20rpx;
  font-weight: 500;
  color: var(--ink-3);
  line-height: 1;
}
.y-ticks {
  position: absolute;
  right: 0;
  bottom: 0;
  top: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  align-items: flex-end;
}
.y-tick {
  font-size: 20rpx;
  font-weight: 500;
  color: var(--ink-3);
  line-height: 1;
}
.plot {
  flex: 1;
  min-width: 0;
}
.plot-bars {
  position: relative;
  height: 200rpx;
}
.grid-line {
  position: absolute;
  left: 0;
  right: 0;
  height: 1rpx;
  background: var(--color-text-alpha-0-06);
}
.week {
  position: absolute;
  inset: 0;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
}
.wb {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-end;
  gap: 8rpx;
  width: 80rpx;
  height: 100%;
  border-radius: 16rpx;
}
.wb .kv {
  font-size: 22rpx;
  font-weight: 600;
  color: var(--ink-2);
  line-height: 1;
}
.wb .kv.zero {
  color: var(--color-text-disabled);
  font-weight: 500;
}
.wb .bar {
  width: 40rpx;
  border-radius: 10rpx 10rpx 6rpx 6rpx;
  background: linear-gradient(180deg, var(--cy400), var(--cy150));
}
.wb.today .bar {
  background: linear-gradient(180deg, #4b8ff2, #7fb1f8);
}
.wb.today .kv {
  color: var(--cy600);
  font-weight: 700;
}
.wb.empty .bar {
  background: var(--line);
  border-radius: 6rpx;
}
.wb-days {
  display: flex;
  justify-content: space-between;
  padding: 12rpx 0 0;
}
.wb-days .dl {
  width: 80rpx;
  text-align: center;
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
}
.wb-days .dl.today {
  color: var(--cy600);
  font-weight: 700;
}

/* —— ① 汇总提示行 + 今天的运动 —— */
.ex-note {
  margin-top: 22rpx;
  padding: 16rpx 20rpx;
  border-radius: 18rpx;
  background: #f5f8fa;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
}
.ex-note-t {
  flex: 1;
  min-width: 0;
  font-size: 23rpx;
  color: var(--ink-2);
  line-height: 1.45;
}
.ex-note-n {
  flex: none;
  font-size: 23rpx;
  font-weight: 700;
  color: var(--cy600);
}
.ex-today {
  margin-top: 16rpx;
}
.ex-today .ex-row {
  margin-top: 0;
}

/* —— ② 记录运动：横滑大瓦 —— */
.tile-strip {
  display: flex;
  align-items: stretch;
  gap: 14rpx;
  margin-top: 18rpx;
}
.tile-wrap {
  flex: 1;
  min-width: 0;
  position: relative;
}
.tile-scroll {
  width: 100%;
  white-space: nowrap;
}
.tile-scroll-inner {
  display: inline-flex;
  gap: 14rpx;
  padding: 6rpx 2px;
}
.tile {
  position: relative;
  width: 148rpx;
  height: 152rpx;
  border-radius: 24rpx;
  background: #f5f8fa;
  border: 2rpx solid transparent;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10rpx;
  transition: all var(--d-fast) var(--e-out);
}
.tile-hover {
  opacity: 0.85;
}
.tile .t {
  font-size: 24rpx;
  font-weight: 600;
  color: var(--ink-2);
  max-width: 88%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.tile.on {
  background: linear-gradient(145deg, #e8f2fe 0%, #f5f9ff 100%);
  border-color: var(--cy400);
  box-shadow: 0 6rpx 16rpx rgba(98, 157, 242, 0.14);
}
.tile.on .t {
  color: var(--cy600);
  font-weight: 700;
}
.more-btn {
  flex: none;
  width: 68rpx;
  border-radius: 24rpx;
  border: 2rpx solid rgba(98, 157, 242, 0.25);
  background: #f5f9ff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10rpx;
}
.more-btn .t {
  font-size: 23rpx;
  font-weight: 600;
  color: var(--cy600);
  writing-mode: vertical-rl;
  letter-spacing: 6rpx;
}

/* 时长 × 消耗：双栏并排 */
.duo {
  margin-top: 30rpx;
  padding: 22rpx 0;
  border-radius: var(--rec-r-inner);
  background: #f6f9f8;
  display: flex;
  align-items: stretch;
}
.duo .cell {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10rpx;
  padding: 0 8rpx;
}
.duo .cap {
  font-size: 24rpx;
  font-weight: 500;
  color: var(--ink-3);
}
.duo .big {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
}
.duo .big .n,
.duo .row .n {
  width: 124rpx;
  height: 70rpx;
  box-sizing: border-box;
  text-align: center;
  font-size: 54rpx;
  font-weight: 800;
  letter-spacing: -1.5rpx;
  line-height: 1;
  color: var(--ink);
}
.duo .unit-b {
  display: block;
  text-align: center;
  font-size: 22rpx;
  font-weight: 500;
  line-height: 1;
  color: var(--ink-3);
  margin-top: 2rpx;
}
.duo .kcal .big .n {
  color: var(--ink);
  width: 124rpx;
}
.duo .big .u {
  flex: none;
  font-size: 22rpx;
  font-weight: 500;
  color: var(--ink-3);
}
.duo .kcal-ph {
  color: var(--color-text-disabled);
}
.duo .steps {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.duo .row {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12rpx;
  height: 70rpx;
}
.duo .step-btn {
  flex: none;
  width: 54rpx;
  height: 54rpx;
  border-radius: 50%;
  background: var(--surface);
  border: 1rpx solid rgba(24, 33, 30, 0.08);
  box-shadow: 0 2rpx 6rpx rgba(24, 33, 30, 0.04);
  display: flex;
  align-items: center;
  justify-content: center;
}
.duo .hint {
  font-size: 22rpx;
  font-weight: 500;
  color: var(--color-text-tertiary);
  line-height: 1;
  margin-top: 2rpx;
}
.duo .hint.manual {
  color: var(--ink-2);
  font-weight: 700;
}

/* 主按钮：品牌绿渐变 */
.cta {
  margin-top: 28rpx;
  height: 86rpx;
  border-radius: 24rpx;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  color: var(--on-brand);
  font-size: 28rpx;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 12rpx 26rpx rgba(49, 164, 124, 0.24);
}
.cta-hover {
  opacity: 0.9;
  transform: scale(0.985);
}

/* —— 运动行样式 —— */
.ex-list {
  margin-top: 4rpx;
}
.ex-row {
  display: flex;
  align-items: center;
  gap: 18rpx;
  padding: 20rpx 0;
  position: relative;
}
.ex-row + .ex-row::before {
  content: "";
  position: absolute;
  top: 0;
  left: 94rpx;
  right: 0;
  height: 1rpx;
  background: var(--line);
}
.ex-ico {
  flex: none;
  width: 76rpx;
  height: 76rpx;
  border-radius: 24rpx;
  background: linear-gradient(145deg, #e0edfe 0%, #f2f7ff 100%);
  border: 1rpx solid rgba(98, 157, 242, 0.18);
  box-sizing: border-box;
  display: flex;
  align-items: center;
  justify-content: center;
}
.ex-copy {
  flex: 1;
  min-width: 0;
}
.ex-copy .ex-name {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink);
  line-height: 1.35;
}
.ex-copy .ex-dur {
  display: block;
  font-size: 23rpx;
  font-weight: 400;
  color: var(--ink-3);
  margin-top: 4rpx;
}
.ex-kcal {
  flex: none;
  font-size: 28rpx;
  font-weight: 700;
  color: var(--ink);
}
.ex-del {
  flex: none;
  width: 54rpx;
  height: 54rpx;
  border-radius: 50%;
  background: #fdf4f4;
  display: flex;
  align-items: center;
  justify-content: center;
}

/* —— ④ 弹层：选择运动类别 / 管理我的运动 —— */
.sheet-ex {
  max-height: 88vh;
}
.sheet-ex-body {
  flex: 1;
  min-height: 0;
  max-height: calc(88vh - 240rpx);
}
.ex-search {
  display: flex;
  align-items: center;
  gap: 14rpx;
  background: var(--surface-2);
  border-radius: 22rpx;
  padding: 16rpx 22rpx;
}
.ex-search-input {
  flex: 1;
  min-width: 0;
  height: 50rpx;
  font-size: 26rpx;
  color: var(--ink);
}
.ex-search-ph {
  color: var(--ink-3);
}
.ex-empty {
  padding: 48rpx 0;
  text-align: center;
  font-size: 24rpx;
  font-weight: 500;
  color: var(--ink-3);
}
.fav-group-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 26rpx 4rpx 14rpx;
}
.fg-title {
  font-size: 26rpx;
  font-weight: 700;
  color: var(--ink-2);
}
.fg-hint {
  font-size: 22rpx;
  font-weight: 400;
  color: var(--ink-3);
}
.fav-manage {
  display: flex;
  align-items: center;
  gap: 6rpx;
  font-size: 24rpx;
  font-weight: 600;
  color: var(--cy600);
  background: var(--cy50);
  border-radius: 999rpx;
  padding: 8rpx 20rpx;
}
.picker-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14rpx;
}
.picker-tile {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
  padding: 22rpx 0 18rpx;
  border-radius: 22rpx;
  background: #f5f8fa;
  border: 2rpx solid transparent;
}
.picker-hover {
  opacity: 0.85;
}
.picker-tile .nm {
  font-size: 23rpx;
  font-weight: 600;
  color: var(--ink-2);
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  padding: 0 8rpx;
  box-sizing: border-box;
}
.picker-tile.on {
  background: var(--cy50);
  border-color: var(--cy400);
}
.picker-tile.on .nm {
  color: var(--cy600);
  font-weight: 700;
}
/* 拖拽中的瓦片：放大 + 投影浮起 */
.fav-tile.dragging {
  transform: scale(1.06);
  box-shadow: 0 12rpx 28rpx var(--color-text-alpha-0-16);
  z-index: 2;
}
/* 管理：− 移除（红）/ ＋ 添加（绿），右上角圆徽标 */
.fav-badge {
  position: absolute;
  top: -12rpx;
  right: -12rpx;
  width: 44rpx;
  height: 44rpx;
  border-radius: 50%;
  color: var(--on-brand);
  font-size: 30rpx;
  font-weight: 800;
  line-height: 42rpx;
  text-align: center;
}
.fav-badge.minus {
  background: var(--icon-danger);
}
.fav-badge.plus {
  background: var(--brand-600);
}
/* 管理态卡头：取消 / 确认 */
.sh-cancel {
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.sh-confirm {
  font-size: 28rpx;
  font-weight: 800;
  color: var(--cy600);
}

</style>
