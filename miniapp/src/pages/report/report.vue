<template>
  <page-meta background-text-style="dark" background-color="#F5F7F6" background-color-top="#E8F6F0" background-color-bottom="#F5F7F6" page-style="background-color:#F5F7F6;">
    <navigation-bar title="我的周报" front-color="#000000" background-color="#E8F6F0" />
  </page-meta>

  <view class="page">
    <view class="week-switcher-wrap">
      <view class="week-switcher">
        <button class="week-arrow" :disabled="offset >= MAX_OFFSET" aria-label="查看上一周" @click="turn(1)"><AppIcon name="chevron-left" size="26" color="#4B5853" /></button>
        <text class="week-range num">{{ report ? report.date_range_text : "加载中…" }}</text>
        <button class="week-arrow" :disabled="offset <= 0" aria-label="查看下一周" @click="turn(-1)"><AppIcon name="chevron-right" size="26" color="#4B5853" /></button>
      </view>
    </view>

    <template v-if="report && report.has_data">
      <view class="hero-card">
        <view class="hero-head">
          <view class="hero-left">
            <view class="head-l">
              <view class="icon-badge weight"><AppIcon name="scale" size="32" color="#31A47C" /></view>
              <text class="hero-title">体重趋势</text>
            </view>
            <view class="trend-note" :class="trendTone">
              <AppIcon :name="trendIcon" size="24" :color="trendIconColor" />
              <text>{{ trendSummary }}</text>
            </view>
          </view>
          <view class="current" v-if="hasWeight">
            <text class="current-label">当前体重</text>
            <view class="current-val"><text class="current-num num">{{ latestWeightText }}</text><text class="current-unit">{{ weightUnitLabel }}</text></view>
          </view>
        </view>

        <view class="chart-wrap" v-if="hasWeight">
          <template v-if="canDrawCurve">
            <canvas type="2d" id="trendChart" class="trend-chart" />
            <view class="chart-axis"><text v-for="d in WEEK_DAYS" :key="d">{{ d }}</text></view>
          </template>
          <template v-else>
            <view class="trend-visual" :class="trendClass" v-if="m.start_weight != null && m.end_weight != null">
              <view class="grid-line grid-a" /><view class="grid-line grid-b" /><view class="trend-segment" /><view class="trend-dot dot-start" /><view class="trend-dot dot-end" />
            </view>
            <view class="chart-axis"><text v-for="d in WEEK_DAYS" :key="d">{{ d }}</text></view>
          </template>
        </view>
        <view class="empty-trend" v-else><AppIcon name="scale" size="44" color="var(--ink-3)" /><text>本周还没有体重记录</text></view>

        <view class="brief-row" v-if="hasWeight">
          <view class="brief-item">
            <text class="brief-label">周初体重</text>
            <view class="brief-val"><text class="brief-value num">{{ startWeightText }}</text><text class="brief-unit">{{ weightUnitLabel }}</text></view>
          </view>
          <view class="brief-item">
            <text class="brief-label">{{ changeBriefLabel }}</text>
            <view class="weekly-change" :class="trendTone">
              <AppIcon v-if="m.change != null" :name="trendIcon" size="26" :color="trendIconColor" />
              <text class="brief-value num">{{ changeValueText }}</text><text class="brief-unit">{{ weightUnitLabel }}</text>
            </view>
          </view>
        </view>

        <view class="goal-progress" v-if="hasGoalProgress">
          <view class="goal-head"><text>目标 {{ targetWeightText }} {{ weightUnitLabel }}</text><text class="goal-pct num">已完成 {{ goalProgress }}%</text></view>
          <view class="progress-track"><view class="progress-fill" :style="{ width: goalProgress + '%' }" /></view>
        </view>
      </view>

      <view class="section">
        <view class="section-head"><text class="section-title">本周数据</text><text class="section-note">4 项核心记录</text></view>
        <view class="stats-grid">
          <view class="stats-row" v-for="(row, ri) in statRows" :key="ri">
            <view class="stat-card" v-for="item in row" :key="item.label">
              <view class="stat-icon" :class="'tone-' + item.tone"><AppIcon :name="item.icon" size="36" :color="item.color" /></view>
              <text class="stat-label">{{ item.label }}</text>
              <view class="stat-value"><text class="stat-num num">{{ item.value }}</text><text class="stat-unit">{{ item.unit }}</text></view>
            </view>
          </view>
        </view>
      </view>

      <view class="section">
        <view class="section-head"><text class="section-title">AI 周总结</text><text class="section-note">一眼看懂</text></view>
        <view class="ai-card">
          <view class="ai-top">
            <view class="ai-badge"><AppIcon name="sparkles" size="32" color="#31A47C" /></view>
            <view class="ai-title-wrap"><text class="ai-title">{{ aiTitle }}</text><text class="ai-sub">根据本周体重、饮食、运动和步数综合生成</text></view>
          </view>
          <text class="ai-summary">{{ aiSummary }}</text>
          <view class="tag-list"><text class="tag" :class="tag.tone" v-for="tag in aiTags" :key="tag.text">{{ tag.text }}</text></view>
        </view>
      </view>

      <view class="action-row">
        <button class="action-btn primary" hover-class="btn-hover" :disabled="busy" @click="shareImage">分享周报</button>
        <button class="action-btn ghost" hover-class="btn-hover" :disabled="busy" @click="saveImage">保存相册</button>
      </view>
    </template>

    <view class="empty" v-else-if="report">
      <view class="empty-icon"><AppIcon name="calendar-week" size="48" color="#31A47C" /></view>
      <text class="empty-t">这一周还没有记录</text><text class="empty-s">先记一笔体重、饮食或运动，下周就能看到周报</text>
    </view>
    <view class="loading-state" v-else>正在整理本周记录…</view>
    <canvas type="2d" id="shareCanvas" canvas-id="shareCanvas" class="share-canvas" />
  </view>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, ref } from "vue";
import { onLoad, onShareAppMessage } from "@dcloudio/uni-app";
import { weeklyApi } from "@/api";
import { useUserStore } from "@/store/user";
import { CARD_W, buildLayout, drawCard } from "@/utils/share-card";
import { formatWeight, weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
const instance = getCurrentInstance();
const report = ref(null);
const offset = ref(0);
const busy = ref(false);
const cardPath = ref("");
const MAX_OFFSET = 8;

const m = computed(() => report.value?.metrics || {});
const hasWeight = computed(() => m.value.start_weight != null || m.value.end_weight != null);
const startWeightText = computed(() => formatWeight(m.value.start_weight));
const endWeightText = computed(() => formatWeight(m.value.end_weight));
const latestWeightText = computed(() => formatWeight(m.value.end_weight ?? m.value.start_weight));

const changeValueText = computed(() => {
  const c = m.value.change;
  if (c == null) return latestWeightText.value;
  return Math.abs(weightFromKg(c)).toFixed(1);
});
const changeTitle = computed(() => {
  const c = m.value.change;
  if (c == null) return "本周最新体重";
  if (Math.abs(c) < 0.05) return "与周初相比";
  return c < 0 ? "比周初轻了" : "比周初重了";
});
const deltaText = computed(() => {
  const c = m.value.change;
  if (c == null) return "";
  if (Math.abs(c) < 0.05) return "基本持平";
  const n = Math.abs(weightFromKg(c)).toFixed(1);
  return `${c < 0 ? "↓" : "↑"} ${n} ${weightUnitLabel.value}`;
});
const trendTone = computed(() => {
  const c = m.value.change;
  if (c == null || Math.abs(c) < 0.05) return "neutral";
  return c < 0 ? "good" : "warn";
});
const trendClass = computed(() => {
  const c = m.value.change;
  if (c == null || Math.abs(c) < 0.05) return "flat";
  return c < 0 ? "down" : "up";
});
const trendText = computed(() => {
  const c = m.value.change;
  if (c == null) return "本周暂无变化";
  if (Math.abs(c) < 0.05) return "本周基本持平";
  return `本周 ${c < 0 ? "-" : "+"}${Math.abs(weightFromKg(c)).toFixed(1)} ${weightUnitLabel.value}`;
});

const trendIcon = computed(() => (Number(m.value.change || 0) > 0.05 ? "trend-up" : "trend-down"));
const trendIconColor = computed(() => (Number(m.value.change || 0) > 0.05 ? "var(--danger)" : "var(--brand)"));
const trendSummary = computed(() => {
  const c = m.value.change;
  if (c == null) return hasWeight.value ? "本周称重次数还不够" : "记录体重后查看趋势";
  if (Math.abs(c) < 0.05) return "这一周体重整体平稳";
  return c < 0 ? "这一周体重整体下降" : "这一周体重有所上升";
});
const changeBriefLabel = computed(() => {
  const c = m.value.change;
  if (c == null) return "本周变化";
  if (Math.abs(c) < 0.05) return "本周持平";
  return c < 0 ? "本周减少" : "本周增加";
});

const statusText = computed(() => {
  const c = m.value.change;
  if (c != null && c < -0.05) return "状态不错";
  if (c != null && c > 0.05) return "继续调整";
  if ((m.value.record_days || 0) >= 5) return "记录不错";
  return "保持节奏";
});
const statusTone = computed(() => {
  const c = m.value.change;
  if (c != null && c > 0.05) return "warn";
  return "good";
});

const targetWeightText = computed(() => formatWeight(user.goal?.target_weight));
const goalProgress = computed(() => {
  const g = user.goal;
  const current = m.value.end_weight ?? m.value.start_weight;
  if (!g || g.start_weight == null || g.target_weight == null || current == null) return 0;
  const start = Number(g.start_weight);
  const target = Number(g.target_weight);
  const now = Number(current);
  if (![start, target, now].every(Number.isFinite) || Math.abs(target - start) < 0.01) return 0;
  const raw = target < start
    ? (start - now) / (start - target)
    : (now - start) / (target - start);
  return Math.max(0, Math.min(100, Math.round(raw * 100)));
});
const hasGoalProgress = computed(
  () => user.goal?.target_weight != null && user.goal?.start_weight != null && (m.value.end_weight != null || m.value.start_weight != null)
);

const coreStats = computed(() => {
  const x = m.value;
  return [
    {
      label: "日均摄入",
      value: Number(x.avg_intake || 0).toLocaleString(),
      unit: "kcal",
      icon: "rice-bowl",
      color: "var(--color-food)",
      tone: "food",
    },
    {
      label: "运动时长",
      value: Number(x.exercise_min || 0).toLocaleString(),
      unit: "分钟",
      icon: "run",
      color: "var(--color-exercise)",
      tone: "sport",
    },
    {
      label: "日均步数",
      value: Number(x.avg_steps || 0).toLocaleString(),
      unit: "步",
      icon: "walk",
      color: "var(--color-exercise)",
      tone: "step",
    },
    {
      label: "日均饮水",
      value: Number(x.avg_water_ml || 0).toLocaleString(),
      unit: "ml",
      icon: "drop",
      color: "var(--color-water)",
      tone: "water",
    },
  ];
});

/** 两两成行：安卓 webview 上 calc(50%-Xrpx)+flex-wrap 掉单列，多列网格统一按行渲染 */
const statRows = computed(() => {
  const rows = [];
  for (let i = 0; i < coreStats.value.length; i += 2) {
    rows.push(coreStats.value.slice(i, i + 2));
  }
  return rows;
});

const summaryItems = computed(() => {
  const x = m.value;
  const foodDays = Number(x.budget_hit_days || 0);
  const exerciseCount = Number(x.exercise_count || 0);
  const avgSteps = Number(x.avg_steps || 0);
  return [
    {
      title: "饮食",
      icon: "rice-bowl",
      color: "var(--icon-food)",
      desc: foodDays > 0 ? `达标 ${foodDays} 天` : (x.avg_intake ? "已有记录" : "待记录"),
      tone: foodDays >= 4 ? "good" : "mid",
    },
    {
      title: "运动",
      icon: "run",
      color: "var(--icon-exercise)",
      desc: exerciseCount ? `完成 ${exerciseCount} 次` : "本周未记录",
      tone: exerciseCount >= 3 ? "good" : "mid",
    },
    {
      title: "步数",
      icon: "walk",
      color: "var(--icon-exercise)",
      desc: avgSteps ? `日均 ${Math.round(avgSteps).toLocaleString()}` : "待同步",
      tone: avgSteps >= 8000 ? "good" : "mid",
    },
  ];
});

const summaryNote = computed(() => {
  const r = report.value;
  if (!r) return "";
  const text = (r.improvements && r.improvements[0]) || (r.highlights && r.highlights[0]) || "继续保持记录，稳定的节奏比短期波动更重要。";
  return text;
});
const goalItems = computed(() => (report.value?.next_goals || []).slice(0, 3));

const aiTitle = computed(() => {
  const c = m.value.change;
  if (c != null && c < -0.05) return "整体节奏稳定，减重方向正确";
  if (c != null && c > 0.05) return "本周略有波动，继续调整节奏";
  if ((m.value.record_days || 0) >= 5) return "记录保持稳定，继续积累变化";
  return "先保持记录，再逐步调整节奏";
});
const aiSummary = computed(() => {
  const r = report.value || {};
  const parts = [...(r.highlights || []), ...(r.improvements || [])].filter(Boolean).slice(0, 3);
  if (!parts.length) return "继续保持记录，稳定的节奏比短期波动更重要。";
  return parts.map((item) => String(item).replace(/[。；;]+$/, "")).join("；") + "。";
});
const aiTags = computed(() => {
  const x = m.value;
  return [
    { text: Number(x.budget_hit_days || 0) >= 4 ? "饮食稳定" : "饮食待调整", tone: "green" },
    { text: Number(x.exercise_count || 0) >= 3 ? "运动达标" : "运动待加强", tone: "blue" },
    { text: Number(x.avg_steps || 0) >= 8000 ? "步数达标" : "步数待提升", tone: "orange" },
  ];
});

/* ---------------- 体重走势曲线（真实每日数据） ---------------- */
const WEEK_DAYS = ["一", "二", "三", "四", "五", "六", "日"];
const trendChartToken = ref(0);

const weightPoints = computed(() => report.value?.weight_points || []);
const canDrawCurve = computed(() => weightPoints.value.length >= 2);

/** "YYYY-MM-DD" → 周一=0 … 周日=6；本地时区构造，避免 UTC 偏移 */
function weekdayOf(dateStr) {
  const [y, mo, d] = String(dateStr).split("-").map(Number);
  return (new Date(y, mo - 1, d).getDay() + 6) % 7;
}

/**
 * 体重走势：平滑贝塞尔曲线 + 渐变面积，x 按星期几落位（缺天只是点稀疏，不伪造）。
 * 手法与首页体重卡同款（相邻两点中点作控制点）；颜色与 --color-weight 同源。
 */
function drawTrendChart() {
  const pts = weightPoints.value;
  if (pts.length < 2) return;
  const token = ++trendChartToken.value;
  uni
    .createSelectorQuery()
    .select("#trendChart")
    .fields({ node: true, size: true })
    .exec((res) => {
      const f = res && res[0];
      if (!f || !f.node || !f.width) return;
      if (token !== trendChartToken.value || !canDrawCurve.value) return;

      const node = f.node;
      const w = f.width;
      const h = f.height || 112;
      const dpr = uni.getSystemInfoSync().pixelRatio || 2;
      node.width = w * dpr;
      node.height = h * dpr;
      const ctx = node.getContext("2d");
      ctx.scale(dpr, dpr);

      const STROKE = "#43A889"; // = tokens --color-weight
      const GRID = "#EFF2F0";
      const padX = 8;
      const padTop = 12;
      const plotW = w - padX * 2;
      const plotH = h - padTop - 10;

      const vals = pts.map((p) => weightFromKg(p.kg));
      const xs = pts.map((p) => padX + (plotW * weekdayOf(p.date)) / 6);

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
      const ys = vals.map((v) => padTop + ((max - v) / (max - min)) * plotH);

      const n = vals.length;

      // 两根横向虚线网格
      ctx.strokeStyle = "#E9EFEC";
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 3]);
      for (const gy of [h * 0.3, h * 0.66]) {
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.lineTo(w, gy);
        ctx.stroke();
      }
      ctx.setLineDash([]);

      const tracePath = () => {
        ctx.beginPath();
        ctx.moveTo(xs[0], ys[0]);
        for (let i = 1; i < n; i++) {
          const mx = (xs[i - 1] + xs[i]) / 2;
          ctx.bezierCurveTo(mx, ys[i - 1], mx, ys[i], xs[i], ys[i]);
        }
      };

      // 渐变面积（填到画布底）
      tracePath();
      ctx.lineTo(xs[n - 1], h);
      ctx.lineTo(xs[0], h);
      ctx.closePath();
      const grad = ctx.createLinearGradient(0, padTop, 0, h);
      grad.addColorStop(0, "rgba(49, 164, 124, 0.22)");
      grad.addColorStop(1, "rgba(49, 164, 124, 0)");
      ctx.fillStyle = grad;
      ctx.fill();

      // 描边曲线
      tracePath();
      ctx.strokeStyle = STROKE;
      ctx.lineWidth = 2.6;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.stroke();

      // 数据点：白底绿描边，最新点带柔和光晕
      for (let i = 0; i < n; i++) {
        if (i === n - 1) {
          ctx.beginPath();
          ctx.arc(xs[i], ys[i], 7, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(49, 164, 124, 0.18)";
          ctx.fill();
        }
        ctx.beginPath();
        ctx.arc(xs[i], ys[i], i === n - 1 ? 4 : 3.5, 0, Math.PI * 2);
        ctx.fillStyle = "#fff";
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = STROKE;
        ctx.stroke();
      }
    });
}

async function load() {
  cardPath.value = "";
  try {
    const profileTask = user.goal ? Promise.resolve() : user.loadProfile();
    const [weekly] = await Promise.all([weeklyApi.report(offset.value), profileTask]);
    report.value = weekly;
    nextTick(() => drawTrendChart());
  } catch {
    uni.showToast({ title: "周报加载失败", icon: "none" });
  }
  if (!user.avatarDataUri) await user.loadAvatarData();
}

function turn(delta) {
  if (busy.value) return;
  const next = offset.value + delta;
  if (next < 0 || next > MAX_OFFSET) return;
  offset.value = next;
  load();
}

function getCanvasNode() {
  return new Promise((resolve, reject) => {
    uni
      .createSelectorQuery()
      .in(instance.proxy)
      .select("#shareCanvas")
      .fields({ node: true, size: true })
      .exec((res) => {
        const info = res && res[0];
        if (!info || !info.node) {
          reject(new Error("当前环境不支持绘图"));
          return;
        }
        resolve(info.node);
      });
  });
}

/**
 * 头像 data URI → 本地临时文件 → canvas image。
 * canvas 不能直接画 base64，必须先落盘；任何一步失败都返回 null，降级成不画头像。
 */
function loadAvatarImage(canvas) {
  return new Promise((resolve) => {
    const dataUri = user.avatarDataUri || "";
    if (!dataUri.startsWith("data:image/")) return resolve(null);
    try {
      const base64 = dataUri.replace(/^data:image\/\w+;base64,/, "");
      const root =
        (typeof wx !== "undefined" && wx.env && wx.env.USER_DATA_PATH) || "";
      if (!root) return resolve(null);
      const filePath = `${root}/share_avatar.png`;
      uni.getFileSystemManager().writeFile({
        filePath,
        data: base64,
        encoding: "base64",
        success: () => {
          const img = canvas.createImage();
          img.onload = () => resolve(img);
          img.onerror = () => resolve(null);
          img.src = filePath;
        },
        fail: () => resolve(null),
      });
    } catch {
      resolve(null);
    }
  });
}

/** 把周报画到离屏 canvas，导出临时文件路径 */
async function renderCard() {
  await nextTick();
  const canvas = await getCanvasNode();
  const ctx = canvas.getContext("2d");
  // 海报统一 2 倍分辨率，避免高 DPR 设备生成过大图片导致导出失败。
  const dpr = 2;

  if (!user.avatarDataUri) await user.loadAvatarData();
  const avatarImg = await loadAvatarImage(canvas);

  // 先用足够高的画布量出布局；改 canvas 尺寸会重置变换，定稿后要重新 scale
  canvas.width = CARD_W * dpr;
  canvas.height = 1400 * dpr;
  ctx.scale(dpr, dpr);
  const layout = buildLayout(ctx, report.value, !!avatarImg, user.goal);

  canvas.width = CARD_W * dpr;
  canvas.height = Math.ceil(layout.height) * dpr;
  ctx.scale(dpr, dpr);
  drawCard(ctx, report.value, layout, avatarImg);
  await new Promise((resolve) => canvas.requestAnimationFrame(resolve));

  return new Promise((resolve, reject) => {
    // 微信 Canvas 2D 使用原生 canvas 节点导出，避免适配层按旧 canvas-id 处理。
    const api = typeof wx !== "undefined" && wx.canvasToTempFilePath ? wx : uni;
    api.canvasToTempFilePath({
      canvas,
      x: 0,
      y: 0,
      width: canvas.width,
      height: canvas.height,
      destWidth: canvas.width,
      destHeight: canvas.height,
      fileType: "png",
      success: (r) => r.tempFilePath ? resolve(r.tempFilePath) : reject(new Error("未生成图片文件")),
      fail: reject,
    });
  });
}

function ensureAlbumPrivacy() {
  return new Promise((resolve, reject) => {
    // 使用微信官方隐私授权弹窗；已同意时直接成功，不自行缓存同意状态。
    if (typeof wx === "undefined" || typeof wx.requirePrivacyAuthorize !== "function") {
      resolve();
      return;
    }
    wx.requirePrivacyAuthorize({ success: resolve, fail: reject });
  });
}

function saveToAlbum(filePath) {
  return new Promise((resolve, reject) => {
    const api = typeof wx !== "undefined" && wx.saveImageToPhotosAlbum ? wx : uni;
    api.saveImageToPhotosAlbum({ filePath, success: resolve, fail: reject });
  });
}

/** 调起微信原生图片菜单（发送给朋友 / 保存到相册 / 收藏…） */
function openShareMenu(filePath) {
  return new Promise((resolve, reject) => {
    const api = typeof wx !== "undefined" && wx.showShareImageMenu ? wx : uni;
    if (typeof api.showShareImageMenu !== "function") {
      reject(new Error("unsupported showShareImageMenu"));
      return;
    }
    api.showShareImageMenu({ path: filePath, success: resolve, fail: reject });
  });
}

/** 同一份周报只画一次：分享和保存共用这张图 */
async function ensureCardPath() {
  if (cardPath.value) {
    const valid = await new Promise((resolve) => uni.getImageInfo({
      src: cardPath.value, success: () => resolve(true), fail: () => resolve(false),
    }));
    if (valid) return cardPath.value;
    cardPath.value = "";
  }
  uni.showLoading({ title: "生成中…", mask: true });
  try {
    cardPath.value = await renderCard();
    return cardPath.value;
  } finally {
    uni.hideLoading();
  }
}

function onAlbumDenied() {
  uni.showModal({
    title: "需要相册权限",
    content: "请允许「保存到相册」，才能把周报存进手机",
    confirmText: "去设置",
    success: (r) => r.confirm && uni.openSetting({
      success: (setting) => {
        if (setting.authSetting?.["scope.writePhotosAlbum"]) saveImage();
      },
    }),
  });
}

async function shareImage() {
  if (busy.value || !report.value) return;
  busy.value = true;
  let stage = "generate";
  try {
    const filePath = await ensureCardPath();
    stage = "share";
    await openShareMenu(filePath);
  } catch (e) {
    const msg = String((e && e.errMsg) || e || "");
    if (/cancel/i.test(msg)) return;
    console.error("[周报海报] 分享失败", { stage, errMsg: msg, error: e });
    uni.showToast({ title: stage === "generate" ? "周报图片生成失败，请重试" : "图片分享暂不可用，请在微信真机重试", icon: "none" });
  } finally {
    busy.value = false;
  }
}

async function saveImage() {
  if (busy.value || !report.value) return;
  busy.value = true;
  let stage = "privacy";
  try {
    await ensureAlbumPrivacy();
    stage = "generate";
    const filePath = await ensureCardPath();
    stage = "album";
    await saveToAlbum(filePath);
    uni.showToast({ title: "已保存到相册", icon: "success" });
  } catch (e) {
    const msg = String((e && e.errMsg) || e || "");
    console.error("[周报海报] 保存失败", { stage, errMsg: msg, error: e });
    if (/cancel/i.test(msg)) return;
    if (/api scope.*declared|privacy api banned|not declared.*privacy/i.test(msg)) {
      uni.showModal({ title: "相册保存暂未开通", content: "小程序尚未完成相册保存的隐私声明，请联系开发者处理。", showCancel: false });
    } else if (stage === "privacy") {
      uni.showToast({ title: "需同意隐私保护指引后才能保存", icon: "none" });
    } else if (stage === "generate") {
      uni.showToast({ title: "周报图片生成失败，请重试", icon: "none" });
    } else if (/privacy|privacyauthorization|api scope.*declared/i.test(msg)) {
      uni.showModal({ title: "需要隐私授权", content: "请重新点击保存，同意微信展示的隐私保护指引后再保存。", showCancel: false });
    } else if (/auth|deny|authorize|permission/i.test(msg)) {
      onAlbumDenied();
    } else {
      uni.showToast({ title: "保存相册失败，请重试", icon: "none" });
    }
  } finally {
    busy.value = false;
  }
}

onLoad(() => load());

onShareAppMessage(() => ({
  title: `我的减肥周报 ${report.value?.date_range_text || ""}`,
  path: "/pages/report/report",
}));

</script>

<style scoped>
.page {
  min-height: 100vh;
  min-height: 100dvh;
  padding: 14rpx 28rpx calc(52rpx + env(safe-area-inset-bottom));
  background: linear-gradient(180deg, #e8f6f0 0%, #f1f8f5 200rpx, #f5f7f6 420rpx);
  box-sizing: border-box;
}
.num { font-variant-numeric: tabular-nums; }
.week-switcher-wrap {
  display: flex;
  justify-content: center;
  margin-bottom: 24rpx;
}
.week-switcher {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 16rpx;
  padding: 8rpx 10rpx;
  border-radius: 999rpx;
  background: rgba(255, 255, 255, 0.88);
  border: 1rpx solid rgba(255, 255, 255, 0.95);
  box-shadow: 0 6rpx 20rpx rgba(24, 33, 30, 0.045);
}
.week-arrow {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 52rpx;
  height: 52rpx;
  margin: 0;
  padding: 0;
  flex-shrink: 0;
  border-radius: 50%;
  background: #f2f6f4;
}
.week-arrow::after { border: none; }
.week-arrow[disabled] { opacity: 0.32; }
.week-range { font-size: 26rpx; line-height: 1.3; font-weight: 700; color: var(--ink); padding: 0 8rpx; }

.hero-card,
.ai-card {
  background: #ffffff;
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  border-radius: 32rpx;
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);
}
.hero-card { padding: 28rpx; }
.hero-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20rpx;
  margin-bottom: 20rpx;
}
.hero-left { min-width: 0; flex: 1; }
.head-l {
  display: flex;
  align-items: center;
  gap: 14rpx;
  margin-bottom: 10rpx;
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
.icon-badge.weight {
  background: linear-gradient(145deg, #e9f9f3 0%, #d2f2e6 100%);
  border: 1rpx solid rgba(49, 164, 124, 0.16);
}
.hero-title { font-size: 30rpx; line-height: 1.3; font-weight: 700; color: var(--ink); }
.trend-note { display: flex; align-items: center; gap: 6rpx; font-size: 23rpx; font-weight: 500; color: var(--ink-2); }
.trend-note.good { color: #248866; }
.trend-note.warn { color: #d6554e; }
.current { flex-shrink: 0; text-align: right; }
.current-label { display: block; margin-bottom: 6rpx; font-size: 22rpx; color: var(--ink-3); }
.current-val { display: flex; align-items: baseline; justify-content: flex-end; gap: 4rpx; }
.current-num { font-size: 52rpx; line-height: 1; font-weight: 800; letter-spacing: -1.5rpx; color: var(--ink); }
.current-unit { font-size: 24rpx; font-weight: 600; color: var(--ink-2); }

.chart-wrap { margin-bottom: 12rpx; }
.trend-chart { display: block; width: 100%; height: 268rpx; }
.chart-axis { display: flex; justify-content: space-between; margin-top: -4rpx; padding: 0 4rpx; font-size: 22rpx; color: var(--ink-3); }

.brief-row { display: flex; gap: 16rpx; margin-top: 22rpx; margin-bottom: 22rpx; }
.brief-item {
  flex: 1;
  min-width: 0;
  padding: 20rpx 22rpx;
  border: 1rpx solid rgba(24, 33, 30, 0.025);
  border-radius: 24rpx;
  background: #f6f9f8;
}
.brief-label { display: block; margin-bottom: 10rpx; font-size: 22rpx; color: var(--ink-3); }
.brief-val { display: flex; align-items: baseline; gap: 6rpx; }
.brief-value { font-size: 36rpx; line-height: 1.15; font-weight: 800; color: var(--ink); letter-spacing: -0.5rpx; }
.brief-unit { font-size: 22rpx; font-weight: 500; color: var(--ink-3); }
.weekly-change { display: flex; align-items: baseline; gap: 4rpx; }
.weekly-change.good .brief-value,
.weekly-change.good .brief-unit { color: #248866; }
.weekly-change.warn .brief-value,
.weekly-change.warn .brief-unit { color: #d6554e; }

.goal-progress { margin-top: 4rpx; }
.goal-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 14rpx; font-size: 23rpx; color: var(--ink-2); }
.goal-pct { color: #248866; font-weight: 600; }
.progress-track { height: 12rpx; overflow: hidden; border-radius: 999rpx; background: #edf2f0; }
.progress-fill { height: 100%; border-radius: 999rpx; background: linear-gradient(90deg, #35b488 0%, #278e6b 100%); }
.empty-trend { height: 220rpx; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 14rpx; color: var(--ink-3); font-size: 24rpx; }

.section { margin-top: 28rpx; }
.section-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16rpx; padding: 0 6rpx; }
.section-title { font-size: 30rpx; font-weight: 700; color: var(--ink); }
.section-note { font-size: 22rpx; color: var(--ink-3); }

.stats-row { display: flex; gap: 18rpx; }
.stats-row + .stats-row { margin-top: 18rpx; }
.stat-card {
  flex: 1;
  min-width: 0;
  min-height: 196rpx;
  padding: 26rpx 20rpx 24rpx;
  border-radius: 28rpx;
  background: #ffffff;
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045), 0 2rpx 6rpx rgba(24, 33, 30, 0.02);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
}
.stat-icon {
  width: 64rpx;
  height: 64rpx;
  border-radius: 20rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-bottom: 14rpx;
  box-shadow: inset 0 2rpx 4rpx rgba(255, 255, 255, 0.85);
}
.stat-icon.tone-food {
  background: linear-gradient(145deg, #fff5eb 0%, #ffe6ce 100%);
  border: 1rpx solid rgba(232, 139, 58, 0.16);
}
.stat-icon.tone-sport {
  background: linear-gradient(145deg, #eef5ff 0%, #dceaff 100%);
  border: 1rpx solid rgba(74, 140, 232, 0.16);
}
.stat-icon.tone-step {
  background: linear-gradient(145deg, #eef4ff 0%, #dce7ff 100%);
  border: 1rpx solid rgba(74, 140, 232, 0.16);
}
.stat-icon.tone-water {
  background: linear-gradient(145deg, #eaf9fc 0%, #d2f1f8 100%);
  border: 1rpx solid rgba(46, 174, 204, 0.16);
}
.stat-label { margin-bottom: 8rpx; font-size: 24rpx; font-weight: 600; color: var(--ink-2); }
.stat-value { display: flex; align-items: baseline; flex-wrap: wrap; justify-content: center; gap: 6rpx; }
.stat-num { font-size: 42rpx; line-height: 1.15; font-weight: 800; letter-spacing: -0.8rpx; color: var(--ink); overflow-wrap: anywhere; }
.stat-unit { font-size: 22rpx; font-weight: 500; color: var(--ink-3); }

.ai-card {
  padding: 28rpx;
  background: linear-gradient(155deg, #f2fbf7 0%, #ffffff 58%);
  border-color: rgba(49, 164, 124, 0.12);
}
.ai-top { display: flex; align-items: center; gap: 16rpx; margin-bottom: 20rpx; }
.ai-badge {
  width: 60rpx;
  height: 60rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border-radius: 18rpx;
  background: linear-gradient(145deg, #e9f9f3 0%, #d2f2e6 100%);
  border: 1rpx solid rgba(49, 164, 124, 0.16);
  box-shadow: inset 0 2rpx 4rpx rgba(255, 255, 255, 0.85);
}
.ai-title-wrap { flex: 1; min-width: 0; }
.ai-title { display: block; margin-bottom: 4rpx; font-size: 28rpx; line-height: 1.4; font-weight: 700; color: var(--ink); }
.ai-sub { display: block; font-size: 22rpx; line-height: 1.45; color: var(--ink-3); }
.ai-summary {
  display: block;
  margin-bottom: 20rpx;
  padding: 22rpx 24rpx;
  border: 1rpx solid rgba(49, 164, 124, 0.1);
  border-radius: 24rpx;
  background: rgba(255, 255, 255, 0.86);
  font-size: 25rpx;
  line-height: 1.7;
  color: #355047;
}
.tag-list { display: flex; flex-wrap: wrap; gap: 12rpx; }
.tag { padding: 10rpx 20rpx; border-radius: 999rpx; font-size: 23rpx; font-weight: 600; }
.tag.green { color: #248866; background: #e8f7f1; }
.tag.blue { color: #3975cf; background: #eef5ff; }
.tag.orange { color: #d07b28; background: #fff3e4; }

.action-row { display: flex; gap: 18rpx; margin-top: 32rpx; }
.action-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1;
  height: 92rpx;
  margin: 0;
  padding: 0;
  border-radius: 999rpx;
  font-size: 28rpx;
  font-weight: 700;
  line-height: 1;
}
.action-btn::after { border: none; }
.action-btn.primary {
  color: #ffffff;
  background: linear-gradient(135deg, #35b488 0%, #278e6b 100%);
  box-shadow: 0 10rpx 24rpx rgba(49, 164, 124, 0.3);
}
.action-btn.ghost {
  color: #248866;
  background: #ffffff;
  border: 1.5rpx solid rgba(49, 164, 124, 0.25);
  box-shadow: 0 6rpx 18rpx rgba(24, 33, 30, 0.04);
}
.action-btn[disabled] { opacity: 0.5; }
.btn-hover { transform: scale(0.99); opacity: 0.9; }

.empty {
  margin-top: 56rpx;
  padding: 56rpx 32rpx;
  border-radius: 32rpx;
  background: #ffffff;
  border: 1rpx solid rgba(24, 33, 30, 0.035);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  box-shadow: 0 8rpx 28rpx rgba(24, 33, 30, 0.045);
}
.empty-icon {
  width: 104rpx;
  height: 104rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 22rpx;
  border-radius: 50%;
  background: linear-gradient(145deg, #e9f9f3 0%, #d2f2e6 100%);
}
.empty-t { font-size: 30rpx; font-weight: 700; color: var(--ink); }
.empty-s { margin-top: 10rpx; font-size: 24rpx; line-height: 1.65; color: var(--ink-3); }
.loading-state { padding: 100rpx 0; text-align: center; font-size: 25rpx; color: var(--ink-3); }

.trend-visual { height: 240rpx; position: relative; overflow: hidden; }
.grid-line { position: absolute; left: 0; right: 0; height: 1rpx; background: #edf2f0; }
.grid-a { top: 72rpx; } .grid-b { top: 160rpx; }
.trend-segment { position: absolute; left: 40rpx; right: 40rpx; height: 6rpx; border-radius: 999rpx; background: var(--color-weight); transform-origin: left center; }
.trend-dot { position: absolute; width: 16rpx; height: 16rpx; border: 4rpx solid var(--color-weight); background: #ffffff; border-radius: 50%; box-sizing: border-box; z-index: 2; }
.trend-visual.down .trend-segment { top: 68rpx; transform: rotate(8deg); } .trend-visual.down .dot-start { left: 34rpx; top: 62rpx; } .trend-visual.down .dot-end { right: 34rpx; top: 138rpx; }
.trend-visual.up .trend-segment { top: 146rpx; transform: rotate(-8deg); } .trend-visual.up .dot-start { left: 34rpx; top: 140rpx; } .trend-visual.up .dot-end { right: 34rpx; top: 68rpx; }
.trend-visual.flat .trend-segment { top: 110rpx; } .trend-visual.flat .dot-start { left: 34rpx; top: 104rpx; } .trend-visual.flat .dot-end { right: 34rpx; top: 104rpx; }

@media (max-width: 360px) {
  .hero-card { padding: 24rpx; }
  .current-num { font-size: 46rpx; }
  .stat-card { padding: 22rpx 16rpx; }
  .stat-num { font-size: 36rpx; }
  .ai-title { font-size: 26rpx; }
}
.share-canvas { position: fixed; left: -9999rpx; top: 0; width: 375px; height: 1400px; }
</style>
