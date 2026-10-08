<template>
<page-meta background-text-style="dark" background-color="#F7F9F8" background-color-top="#F7F9F8" background-color-bottom="#F7F9F8" page-style="background-color:#F7F9F8"><navigation-bar title="我的健康档案" front-color="#000000" background-color="#F7F9F8" /></page-meta>
  <view class="page">
    <!-- ============ 档案摘要：BMI 为主数字 ============ -->
    <view class="card hero-card">
      <view class="card-head">
        <view class="head-l">
          <AppIcon name="heartbeat" size="40" color="var(--icon-neutral)" />
          <text class="card-title">健康档案</text>
        </view>
        <text class="pill" :class="summaryTone">{{ summaryText }}</text>
      </view>

      <view class="bmi-row" v-if="bmi != null">
        <view class="bmi-main">
          <text class="bmi-num num" :style="{ color: bmiColor(bmi) }">{{ bmi }}</text>
          <text class="bmi-tag">BMI</text>
        </view>
        <view class="bmi-side">
          <text class="bmi-lvl" :class="bmiToneClass" :style="{ color: bmiColor(bmi) }">{{ bmiLevel || "--" }}</text>
          <text class="bmi-note">{{ bmiNote }}</text>
        </view>
      </view>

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
        <view class="empty-ico"><AppIcon name="heartbeat" size="64" /></view>
        <text class="empty-text">还差一点就能出档案</text>
        <text class="empty-sub">{{ emptyReason }}</text>
        <button class="link-btn" @click="goInfo">去补全资料</button>
      </view>

      <view class="hero-foot" v-if="updatedText">
        <text class="hf-t">最近更新</text>
        <text class="hf-v num">{{ updatedText }}</text>
      </view>
    </view>

    <!-- ============ 四项体型指标 ============ -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-green" />
          <text class="card-title">体型指标</text>
        </view>
        <text class="head-hint">近 {{ BODY_DAYS }} 天</text>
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

    <!-- ============ 体重轨迹（近 12 次记录） ============ -->
    <view class="card" v-if="bars.length">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-blue" />
          <text class="card-title">体重轨迹</text>
        </view>
        <text class="head-hint">近 {{ bars.length }} 次记录</text>
      </view>
      <view class="bars">
        <view class="bar-col" v-for="(b, i) in bars" :key="b.date">
          <view class="bar-wrap">
            <view
              class="bar-fill"
              :class="{ last: i === bars.length - 1 }"
              :style="{ height: b.h + 'rpx' }"
            />
          </view>
        </view>
      </view>
      <view class="bar-ends">
        <text class="num">{{ bars[0].text }}</text>
        <text class="bar-unit">{{ weightUnitLabel }}</text>
        <text class="num">{{ bars[bars.length - 1].text }}</text>
      </view>
      <text class="bar-dates">{{ bars[0].dateText }} → {{ bars[bars.length - 1].dateText }}</text>
    </view>

    <!-- ============ 基础资料 & 代谢 ============ -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-amber" />
          <text class="card-title">基础资料</text>
        </view>
        <view class="edit-entry hit" @click="goInfo">
          <text class="ee-t">编辑</text>
          <AppIcon name="chevron-right" size="28" />
        </view>
      </view>
      <view class="kv" v-for="k in basicRows" :key="k.k">
        <text class="k">{{ k.k }}</text>
        <text class="v num">{{ k.v }}</text>
      </view>
    </view>

    <view class="card" v-if="plan && plan.daily_budget != null">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-green" />
          <text class="card-title">能量代谢</text>
        </view>
        <view class="edit-entry hit" @click="goPlan">
          <text class="ee-t">测算过程</text>
          <AppIcon name="chevron-right" size="28" />
        </view>
      </view>
      <view class="plan-grid">
        <view class="plan-item">
          <text class="pv num">{{ num(plan.bmr) }}</text>
          <text class="pl">基础代谢 BMR</text>
        </view>
        <view class="plan-sep" />
        <view class="plan-item">
          <text class="pv num">{{ num(plan.tdee) }}</text>
          <text class="pl">日常消耗 TDEE</text>
        </view>
        <view class="plan-sep" />
        <view class="plan-item hl">
          <text class="pv num">{{ num(plan.daily_budget) }}</text>
          <text class="pl">建议摄入</text>
        </view>
      </view>
    </view>

    <!-- ============ 记录概览 ============ -->
    <view class="card" v-if="overview">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-blue" />
          <text class="card-title">记录概览</text>
        </view>
      </view>
      <view class="stat-grid">
        <view class="stat">
          <text class="sv num">{{ overview.recorded_days || 0 }}</text>
          <text class="sl">累计记录（天）</text>
        </view>
        <view class="stat">
          <text class="sv num hl">{{ overview.streak_days || 0 }}</text>
          <text class="sl">连续记录（天）</text>
        </view>
        <view class="stat">
          <text class="sv num" :class="lostCls">{{ lostText }}</text>
          <text class="sl">累计变化（{{ weightUnitLabel }}）</text>
        </view>
      </view>
    </view>

    <!-- ============ 健康提示 ============ -->
    <view class="card" v-if="tips.length">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-green" />
          <text class="card-title">健康提示</text>
        </view>
      </view>
      <view class="tip" v-for="(t, i) in tips" :key="i" :class="t.tone">
        <view class="tip-ico"><AppIcon :name="t.icon" size="32" :variant="t.iconVariant" /></view>
        <view class="tip-body">
          <text class="tip-t">{{ t.title }}</text>
          <text class="tip-d">{{ t.desc }}</text>
        </view>
        <text class="tip-act" v-if="t.act" @click.stop="open(t)">{{ t.act }}</text>
      </view>
      <text class="tip-foot">以上为通用参考区间，不构成医疗建议</text>
    </view>

    <view class="actions">
      <button class="act-btn ghost" @click="goInfo">修改资料</button>
      <button class="act-btn" @click="goRecord">记一次体重</button>
    </view>

    <view class="loading" v-if="loading">加载中…</view>
    <view class="safearea" />
  </view>
</template>

<script setup>
import { bmiColor } from "@/styles/tokens";
import { computed, ref } from "vue";
import { onShow } from "@dcloudio/uni-app";
import { authApi, statsApi } from "@/api";
import { useUserStore } from "@/store/user";
import { formatWeight, weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import { niceDate } from "@/utils/date";
import AppIcon from "@/components/AppIcon.vue";

// 档案看长期变化，取一年窗口；后端上限 3650 天，这里不需要那么长
const BODY_DAYS = 365;
// BMI 刻度条取值范围：低于 15 / 高于 32 都贴边，避免指针跑出轨道
const SCALE_MIN = 15;
const SCALE_MAX = 32;
const ACTIVITY_LABELS = ["久坐少动", "轻度活动", "中度活动", "高活动量", "运动员级"];

const user = useUserStore();
const loading = ref(true);
const profile = ref(null);
const goal = ref(null);
const plan = ref(null);
const overview = ref(null);
const metrics = ref([]);

/** 取后端四维指标（weight / bmi / body_fat / waist）中的某一项 */
function metricOf(key) {
  return metrics.value.find((m) => m.key === key) || null;
}

const weightMetric = computed(() => metricOf("weight"));
const bmiMetric = computed(() => metricOf("bmi"));
const fatMetric = computed(() => metricOf("body_fat"));
const waistMetric = computed(() => metricOf("waist"));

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
  const b = bmiMetric.value;
  const f = fatMetric.value;
  const s = waistMetric.value;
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
      foot: w?.points?.length ? `近 ${w.points.length} 次记录` : "记一次就有",
    },
    {
      key: "bmi",
      label: "BMI",
      hasData: !!(b && b.latest != null),
      value: b && b.latest != null ? b.latest.toFixed(1) : "需身高",
      unit: "",
      level: b?.level || "",
      tone: b?.tone || "",
      change: changeText(b, false),
      cls: changeCls(b?.change),
      foot: b?.latest != null ? "身高体重自动算" : "补全身高后计算",
    },
    {
      key: "body_fat",
      label: "体脂率",
      hasData: !!(f && f.latest != null),
      value: f && f.latest != null ? f.latest.toFixed(1) : "未记录",
      unit: "%",
      level: f?.level || "",
      tone: f?.tone || "",
      change: changeText(f, false),
      cls: changeCls(f?.change),
      foot: f?.latest != null ? `近 ${f.points.length} 次记录` : "记体重时顺手填",
    },
    {
      key: "waist",
      label: "腰围",
      hasData: !!(s && s.latest != null),
      value: s && s.latest != null ? s.latest.toFixed(1) : "未记录",
      unit: "cm",
      level: s?.level || "",
      tone: s?.tone || "",
      change: changeText(s, false),
      cls: changeCls(s?.change),
      foot: s?.latest != null ? `近 ${s.points.length} 次记录` : "记体重时顺手填",
    },
  ];
});

/** 四张指标卡两两一行：模板按行渲染，保证任何 webview 下都是稳定两列 */
const cardRows = computed(() => [
  cards.value.slice(0, 2),
  cards.value.slice(2, 4),
]);

/** 体重轨迹：近 12 次记录画柱状，高度按区间最值归一（最低留 20rpx 可见） */
const bars = computed(() => {
  const w = weightMetric.value;
  const pts = (w?.points || []).slice(-12);
  if (pts.length < 2) return [];
  const vals = pts.map((p) => p.value);
  const min = Math.min(...vals);
  const max = Math.max(...vals);
  const span = max - min || 1;
  return pts.map((p) => ({
    date: p.date,
    dateText: niceDate(p.date),
    text: formatWeight(p.value),
    h: Math.round(20 + ((p.value - min) / span) * 80),
  }));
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

/** 综合结论：取各指标里最差的一档 */
const summaryTone = computed(() => {
  const tones = [
    bmiToneClass.value === "good" ? "good" : bmiToneClass.value,
    fatMetric.value?.tone,
    waistMetric.value?.tone,
  ].filter((t) => t && t !== "good");
  if (!bmi.value) return "n";
  if (tones.includes("bad")) return "bad";
  if (tones.includes("warn")) return "warn";
  return "good";
});
const summaryText = computed(() => {
  if (!bmi.value) return "待完善";
  return { good: "状态良好", warn: "需要关注", bad: "建议改善", n: "待完善" }[summaryTone.value];
});

const basicRows = computed(() => {
  const p = profile.value || {};
  const g = goal.value;
  const rows = [
    { k: "性别", v: p.gender === 2 ? "女" : p.gender === 1 ? "男" : "未填写" },
    { k: "年龄", v: p.birthday ? `${ageText(p.birthday)} 岁` : "未填写" },
    { k: "身高", v: p.height_cm ? `${p.height_cm} cm` : "未填写" },
    { k: "活动量", v: ACTIVITY_LABELS[(p.activity_level || 1) - 1] || "未填写" },
  ];
  if (g && g.target_weight) {
    rows.push({ k: "起始体重", v: g.start_weight ? `${formatWeight(g.start_weight)} ${weightUnitLabel.value}` : "未填写" });
    rows.push({ k: "目标体重", v: `${formatWeight(g.target_weight)} ${weightUnitLabel.value}` });
    rows.push({
      k: "每日缺口",
      v: Number(g.daily_deficit) > 0 ? `${g.daily_deficit} 千卡` : "维持当前体重",
    });
  }
  return rows;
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
        act: "调整",
        to: "/pages/profile/goal",
      });
    }
  }
  const f = fatMetric.value;
  if (f && f.latest != null) {
    out.push({
      tone: f.tone || "good",
      icon: "bulb",
      iconVariant: "amber",
      title: `体脂率 ${Number(f.latest).toFixed(1)}%（${f.level || "--"}）`,
      desc:
        f.tone === "good"
          ? "体脂处于参考区间内，别只看体重，肌肉量同样重要。"
          : "体脂偏高时体重可能不动但围度在变，建议同时记录腰围。",
    });
  }
  const s = waistMetric.value;
  if (s && s.latest != null) {
    const std = p.gender === 1 ? "男 ≥90cm" : "女 ≥85cm";
    out.push({
      tone: s.tone || "good",
      icon: "bulb",
      iconVariant: "amber",
      title: `腰围 ${Number(s.latest).toFixed(1)}cm（${s.level || "--"}）`,
      desc:
        s.tone === "good"
          ? `低于中心性肥胖标准（${std}），继续保持。`
          : `已接近或超过中心性肥胖标准（${std}），优先减内脏脂肪。`,
    });
  }
  // 缺什么补什么：只提示没记过的项，避免每次都念一遍
  const missing = [];
  if (!p.height_cm) missing.push("身高");
  if (!(f && f.latest != null)) missing.push("体脂率");
  if (!(s && s.latest != null)) missing.push("腰围");
  if (missing.length) {
    out.push({
      tone: "n",
      icon: "edit",
      iconVariant: "brand",
      title: `还缺 ${missing.join("、")}`,
      desc: missing.includes("身高")
        ? "补全身高后自动计算 BMI，热量预算也更准。"
        : "记体重时顺手填上，档案和趋势会更完整。",
      act: missing.includes("身高") ? "去填写" : "去记录",
      to: missing.includes("身高") ? "/pages/profile/info" : "/pages/record/record",
    });
  }
  return out;
});

function ageText(birthday) {
  const b = new Date(birthday);
  const t = new Date();
  let age = t.getFullYear() - b.getFullYear();
  if (
    t.getMonth() + 1 < b.getMonth() + 1 ||
    (t.getMonth() + 1 === b.getMonth() + 1 && t.getDate() < b.getDate())
  ) {
    age -= 1;
  }
  return String(Math.max(age, 0));
}

function onCell(c) {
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
  background: var(--bg);
  padding: var(--gap-card) 0 64rpx;
}
.card {
  background: var(--card);
  border: 1rpx solid var(--line);
  border-radius: var(--r-card);
  padding: var(--pad-card);
  margin: 0 var(--pad-x) var(--gap-card);
  box-shadow: var(--shadow-card);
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
  gap: 12rpx;
}
.card-title {
  font-size: 32rpx;
  font-weight: 600;
  color: var(--ink);
  letter-spacing: -0.4rpx;
}
.head-dot {
  width: 14rpx;
  height: 14rpx;
  border-radius: 50%;
  &.c-green { background: var(--brand); }
  &.c-blue { background: var(--blue); }
  &.c-amber { background: var(--amber); }
}
.head-hint {
  font-size: 21rpx;
  color: var(--ink-3);
  flex-shrink: 0;
}
.num { font-variant-numeric: tabular-nums; }

/* 状态 pill：good 绿 / warn 琥珀 / bad 红 / n 中性 */
.pill {
  font-size: 21rpx;
  font-weight: 700;
  padding: 6rpx 18rpx;
  border-radius: var(--r-pill);
  flex-shrink: 0;
  &.good { color: var(--brand); background: var(--brand-tint); }
  &.warn { color: var(--amber); background: var(--amber-tint); }
  &.bad { color: var(--red); background: var(--red-tint); }
  &.n { color: var(--ink-3); background: var(--surface-2); }
}

/* ============ BMI 主区 ============ */
.bmi-row {
  display: flex;
  align-items: baseline;
  gap: 24rpx;
}
.bmi-main {
  display: flex;
  align-items: baseline;
  gap: 10rpx;
}
.bmi-num {
  font-size: 80rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -3rpx;
  line-height: 1.05;
}
.bmi-tag {
  font-size: 24rpx;
  font-weight: 700;
  color: var(--ink-3);
}
.bmi-side {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 6rpx;
}
.bmi-lvl {
  font-size: 30rpx;
  font-weight: 700;
  &.good { color: var(--brand); }
  &.warn { color: var(--amber); }
  &.bad { color: var(--red); }
}
.bmi-note {
  font-size: 21rpx;
  color: var(--ink-3);
  text-align: right;
}
.scale {
  margin-top: 28rpx;
}
.scale-bar {
  position: relative;
  height: 14rpx;
  border-radius: var(--r-pill);
  overflow: visible;
  background: linear-gradient(
    90deg,
    var(--color-bmi-low) 0 20.6%,
    var(--color-bmi-normal) 20.6% 52.9%,
    var(--color-bmi-high) 52.9% 76.5%,
    var(--color-bmi-obese) 76.5% 100%
  );
}
.scale-fill { height: 100%; }
.scale-cursor {
  position: absolute;
  top: -7rpx;
  width: 8rpx;
  height: 28rpx;
  margin-left: -4rpx;
  border-radius: var(--r-pill);
  background: var(--ink);
  box-shadow: 0 0 0 4rpx var(--card);
}
.scale-marks {
  display: flex;
  justify-content: space-between;
  margin-top: 14rpx;
  font-size: 19rpx;
  color: var(--ink-3);
}
.scale-hint {
  display: block;
  margin-top: 8rpx;
  font-size: 19rpx;
  color: var(--ink-3);
  text-align: center;
}
.hero-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 24rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid var(--line);
  .hf-t { font-size: 22rpx; color: var(--ink-3); }
  .hf-v { font-size: 24rpx; font-weight: 600; color: var(--ink-2); }
}
.empty {
  text-align: center;
  padding: 20rpx 0 8rpx;
  .empty-ico { display: flex; justify-content: center; margin-bottom: 16rpx; }
  .empty-text { display: block; font-size: 28rpx; font-weight: 600; color: var(--ink-2); }
  .empty-sub { display: block; font-size: 22rpx; color: var(--ink-3); margin-top: 8rpx; }
}
.link-btn {
  margin-top: 24rpx;
  padding: 0 48rpx;
  height: 80rpx;
  line-height: 80rpx;
  border-radius: var(--r-pill);
  background: var(--grad-brand);
  color: var(--on-brand);
  font-size: 28rpx;
  font-weight: 700;
  box-shadow: var(--shadow-btn);
  &::after { display: none; }
}

/* ============ 指标网格（两列，按行渲染） ============ */
.grid-row {
  display: flex;
  gap: 16rpx;
  & + .grid-row {
    margin-top: 16rpx;
  }
}
.cell {
  flex: 1;
  min-width: 0;
  box-sizing: border-box;
  padding: 20rpx 22rpx;
  border-radius: var(--r-md);
  background: var(--surface-2);
  &.blank {
    /* 空槽用虚线描边：一眼看出「这里还空着、可以点」 */
    background: transparent;
    border: 1rpx dashed var(--line-strong);
  }
  /* 走 hover-class，部分 webview 不响应 :active */
  &.cell-hover { opacity: 0.72; }
}
.cell-hd {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8rpx;
  /* 固定标题行高：有没有分级徽标，两列的数字基线都对齐 */
  min-height: 36rpx;
}
.cell-l {
  font-size: 22rpx;
  color: var(--ink-3);
}
.lvl {
  font-size: 19rpx;
  font-weight: 700;
  padding: 2rpx 12rpx;
  border-radius: var(--r-pill);
  flex-shrink: 0;
  &.good { color: var(--brand); background: var(--brand-tint); }
  &.warn { color: var(--amber); background: var(--amber-tint); }
  &.bad { color: var(--red); background: var(--red-tint); }
}
.cell-line {
  display: flex;
  align-items: baseline;
  gap: 6rpx;
  margin-top: 10rpx;
}
.cell-num {
  font-size: 44rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -1.5rpx;
  line-height: 1.1;
  /* 未记录：弱化成提示文案，别让「未记录」三个字比真数据还抢眼 */
  &.unset {
    font-size: 30rpx;
    letter-spacing: 0;
    color: var(--ink-3);
    font-weight: 500;
  }
}
.cell-unit {
  font-size: 21rpx;
  color: var(--ink-3);
  font-weight: 500;
}
.cell-chg {
  display: block;
  margin-top: 6rpx;
  font-size: 21rpx;
  font-weight: 600;
  color: var(--ink-3);
  &.g { color: var(--brand); }
  &.r { color: var(--red); }
}
.cell-foot {
  display: block;
  margin-top: 4rpx;
  font-size: 19rpx;
  color: var(--ink-3);
}

/* ============ 体重轨迹柱状 ============ */
.bars {
  display: flex;
  align-items: flex-end;
  gap: 8rpx;
  height: 120rpx;
}
.bar-col {
  flex: 1;
  min-width: 0;
  height: 100%;
  display: flex;
  align-items: flex-end;
}
.bar-wrap {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: flex-end;
}
.bar-fill {
  width: 100%;
  border-radius: 6rpx;
  background: var(--brand-tint);
  &.last { background: var(--brand); }
}
.bar-ends {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-top: 16rpx;
  font-size: 24rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.bar-unit {
  font-size: 20rpx;
  color: var(--ink-3);
  font-weight: 400;
}
.bar-dates {
  display: block;
  margin-top: 6rpx;
  font-size: 20rpx;
  color: var(--ink-3);
  text-align: center;
}

/* ============ 资料 / 代谢 ============ */
.edit-entry {
  display: flex;
  align-items: center;
  gap: 2rpx;
  .ee-t { font-size: 22rpx; color: var(--brand); font-weight: 600; }
}
.kv {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16rpx 0;
  border-bottom: 1rpx solid var(--line);
  .k { font-size: 26rpx; color: var(--ink-2); }
  .v { font-size: 28rpx; font-weight: 600; color: var(--ink); }
}
.plan-grid {
  display: flex;
  align-items: stretch;
}
.plan-item {
  flex: 1;
  text-align: center;
  display: flex;
  flex-direction: column;
  justify-content: center;
  .pv { font-size: 36rpx; font-weight: 700; color: var(--ink); }
  .pl { font-size: 20rpx; color: var(--ink-3); margin-top: 8rpx; }
  &.hl {
    background: var(--surface-2);
    border-radius: var(--r-md);
    padding: 16rpx 8rpx;
    .pv { color: var(--ink); }
    .pl { color: var(--ink); font-weight: 500; }
  }
}
.plan-sep {
  width: 1rpx;
  margin: 8rpx 16rpx;
  background: var(--line);
}

/* ============ 记录概览 ============ */
.stat-grid {
  display: flex;
}
.stat {
  flex: 1;
  text-align: center;
  .sv {
    display: block;
    font-size: 44rpx;
    font-weight: 700;
    color: var(--ink);
    &.hl { color: var(--ink); }
    &.up { color: var(--up); }
  }
  .sl {
    display: block;
    font-size: 20rpx;
    color: var(--ink-3);
    margin-top: 8rpx;
  }
}

/* ============ 健康提示 ============ */
.tip {
  display: flex;
  align-items: flex-start;
  gap: 16rpx;
  padding: 20rpx;
  border-radius: var(--r-md);
  background: var(--surface-2);
  margin-bottom: 16rpx;
  &:last-of-type { margin-bottom: 0; }
  &.good { background: var(--good-tint); }
  &.warn { background: var(--amber-tint); }
  &.bad { background: var(--red-tint); }
}
.tip-ico {
  flex-shrink: 0;
  margin-top: 2rpx;
}
.tip-body {
  flex: 1;
  min-width: 0;
}
.tip-t {
  display: block;
  font-size: 26rpx;
  font-weight: 600;
  color: var(--ink);
}
.tip-d {
  display: block;
  margin-top: 6rpx;
  font-size: 22rpx;
  color: var(--ink-2);
  line-height: 1.6;
}
.tip-act {
  flex-shrink: 0;
  align-self: center;
  font-size: 22rpx;
  font-weight: 600;
  color: var(--brand);
  padding: 8rpx 20rpx;
  border-radius: var(--r-pill);
  background: var(--card);
}
.tip-foot {
  display: block;
  margin-top: 20rpx;
  font-size: 20rpx;
  color: var(--ink-3);
  text-align: center;
}

/* ============ 底部 ============ */
.actions {
  display: flex;
  gap: 16rpx;
  margin: 0 var(--pad-x);
}
.act-btn {
  flex: 1;
  margin: 0;
  height: 88rpx;
  line-height: 88rpx;
  border-radius: var(--r-pill);
  background: var(--grad-brand);
  color: var(--on-brand);
  font-size: 29rpx;
  font-weight: 700;
  box-shadow: var(--shadow-btn);
  &::after { display: none; }
  &.ghost {
    background: var(--surface-2);
    color: var(--ink-2);
    box-shadow: none;
    border: 1rpx solid var(--line);
  }
}
.loading {
  margin-top: 24rpx;
  text-align: center;
  font-size: 22rpx;
  color: var(--ink-3);
}
.safearea {
  height: 24rpx;
}
</style>
