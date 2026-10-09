<template>
  <page-meta
    background-text-style="dark"
    background-color="#F7F9F8"
    background-color-top="#F7F9F8"
    background-color-bottom="#F7F9F8"
    page-style="background-color:#F7F9F8"
  >
    <navigation-bar title="我的周报" front-color="#000000" background-color="#F7F9F8" />
  </page-meta>

  <view class="page">
    <!-- 周区间 -->
    <view class="week-switcher">
      <view class="week-arrow hit" :class="{ off: offset >= MAX_OFFSET }" @click="turn(1)">
        <AppIcon name="chevron-left" size="30" />
      </view>
      <view class="week-copy">
        <text class="week-range">{{ report ? report.date_range_text : "加载中…" }}</text>
        <text class="week-meta" v-if="report">{{ weekLabel }} · 已记录 {{ m.record_days || 0 }} 天</text>
      </view>
      <view class="week-arrow hit" :class="{ off: offset <= 0 }" @click="turn(-1)">
        <AppIcon name="chevron-right" size="30" />
      </view>
    </view>

    <template v-if="report && report.has_data">
      <!-- 本周结果 -->
      <view class="result-card">
        <view class="result-top">
          <text class="result-label">本周变化</text>
          <text class="status-chip" :class="statusTone">{{ statusText }}</text>
        </view>

        <view class="result-main" v-if="hasWeight">
          <view class="result-change">
            <text class="result-hint">{{ changeTitle }}</text>
            <view class="change-value">
              <text class="change-num num">{{ changeValueText }}</text>
              <text class="change-unit">{{ weightUnitLabel }}</text>
            </view>
          </view>
          <view class="current-weight" v-if="m.change != null">
            <text>当前体重</text>
            <view>
              <text class="current-num num">{{ latestWeightText }}</text>
              <text class="current-unit">{{ weightUnitLabel }}</text>
            </view>
          </view>
        </view>
        <view class="result-main record-result" v-else>
          <view class="result-change">
            <text class="result-hint">本周完成记录</text>
            <view class="change-value">
              <text class="change-num num">{{ m.record_days || 0 }}</text>
              <text class="change-unit">天</text>
            </view>
          </view>
          <view class="current-weight">
            <text>继续保持</text>
            <view><text class="current-note">稳定记录就是进步</text></view>
          </view>
        </view>

        <view class="goal-progress" v-if="hasGoalProgress">
          <view class="goal-head">
            <text>目标 {{ targetWeightText }} {{ weightUnitLabel }}</text>
            <text>{{ goalProgress }}%</text>
          </view>
          <view class="progress-track">
            <view class="progress-fill" :style="{ width: goalProgress + '%' }" />
          </view>
        </view>
        <view class="no-weight-note" v-else-if="!hasWeight">本周还没有体重记录</view>
      </view>

      <!-- 四项核心数据 -->
      <view class="section">
        <view class="section-head">
          <text class="section-title">本周数据</text>
          <text class="section-sub">4 项核心记录</text>
        </view>
        <view class="stats-grid">
          <view class="stats-row" v-for="(row, ri) in statRows" :key="'stat-row-' + ri">
            <view class="stat-card" :class="s.tone" v-for="s in row" :key="s.label">
              <view class="stat-head">
                <view class="stat-icon">
                  <AppIcon :name="s.icon" size="30" :color="s.color" />
                </view>
                <text class="stat-label">{{ s.label }}</text>
              </view>
              <view class="stat-value">
                <text class="stat-num num">{{ s.value }}</text>
                <text class="stat-unit">{{ s.unit }}</text>
              </view>
            </view>
          </view>
        </view>
      </view>

      <!-- 体重趋势：weight_points 是真实每日记录，曲线按星期几落位；周内 <2 次称重退回两点斜线 -->
      <view class="section" v-if="hasWeight">
        <view class="section-head">
          <text class="section-title">体重走势</text>
          <text class="section-sub" :class="trendTone">{{ trendText }}</text>
        </view>
        <view class="trend-card">
          <view class="trend-card-top">
            <view>
              <text class="trend-big num">{{ endWeightText }}</text>
              <text class="trend-unit">{{ weightUnitLabel }}</text>
            </view>
            <view class="trend-chip" :class="trendTone" v-if="deltaText">{{ deltaText }}</view>
          </view>

          <template v-if="canDrawCurve">
            <canvas type="2d" id="trendChart" class="trend-chart" />
            <view class="chart-axis">
              <text
                v-for="(d, i) in WEEK_DAYS"
                :key="d"
                class="axis-t"
                :style="{ left: `calc(16rpx + (100% - 32rpx) * ${i} / 6)` }"
              >{{ d }}</text>
            </view>
          </template>
          <!-- 周内不足两次称重画不了曲线：退回「周初→最新」两点斜线 -->
          <template v-else>
            <view class="trend-visual" :class="trendClass" v-if="m.start_weight != null && m.end_weight != null">
              <view class="grid-line grid-a" />
              <view class="grid-line grid-b" />
              <view class="trend-segment" />
              <view class="trend-dot dot-start" />
              <view class="trend-dot dot-end" />
            </view>
            <view class="trend-labels" v-if="m.start_weight != null && m.end_weight != null">
              <view>
                <text>周初</text>
                <text class="num">{{ startWeightText }}</text>
              </view>
              <view class="right">
                <text>最新</text>
                <text class="num">{{ endWeightText }}</text>
              </view>
            </view>
          </template>
        </view>
      </view>

      <!-- 本周小结 -->
      <view class="section">
        <view class="section-head compact">
          <text class="section-title">本周小结</text>
        </view>
        <view class="summary-card">
          <view class="summary-grid">
            <view class="summary-item" :class="s.tone" v-for="s in summaryItems" :key="s.title">
              <text class="summary-title">{{ s.title }}</text>
              <text class="summary-desc">{{ s.desc }}</text>
            </view>
          </view>
          <text class="summary-note" v-if="summaryNote">{{ summaryNote }}</text>
        </view>
      </view>

      <!-- 下周目标 -->
      <view class="section" v-if="goalItems.length">
        <view class="section-head">
          <text class="section-title">下周目标</text>
          <text class="section-sub">只做 {{ goalItems.length }} 件事</text>
        </view>
        <view class="goals-card">
          <view class="goal-row" v-for="(g, i) in goalItems" :key="'goal-' + i">
            <view class="goal-check" />
            <text class="goal-copy">{{ g }}</text>
            <text class="goal-index">{{ i + 1 }}</text>
          </view>
        </view>
      </view>

      <!-- 操作 -->
      <view class="action-wrap">
        <view class="share-btn hit" @click="shareImage">{{ busy ? "生成中…" : "分享本周成果" }}</view>
        <view class="save-link hit" @click="saveImage">保存图片到相册</view>
      </view>
      <view class="disclaimer">数据仅用于个人健康管理参考</view>
    </template>

    <view class="empty" v-else-if="report">
      <view class="empty-icon"><AppIcon name="calendar-week" size="42" color="var(--brand)" /></view>
      <text class="empty-t">这一周还没有记录</text>
      <text class="empty-s">先记一笔体重、饮食或运动，下周就能看到周报</text>
    </view>

    <!-- 离屏画布：分享/保存图片时使用 -->
    <canvas type="2d" id="shareCanvas" canvas-id="shareCanvas" class="share-canvas" />
  </view>
</template>

<script setup>
import { computed, nextTick, ref } from "vue";
import { onLoad, onShareAppMessage } from "@dcloudio/uni-app";
import { weeklyApi } from "@/api";
import { useUserStore } from "@/store/user";
import { CARD_W, buildLayout, drawCard } from "@/utils/share-card";
import { formatWeight, weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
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

const weekLabel = computed(() => (offset.value === 0 ? "本周" : `${offset.value} 周前`));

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
      color: "#7B8FF2",
      tone: "step",
    },
    {
      label: "记录天数",
      value: Number(x.record_days || 0),
      unit: "天",
      icon: "calendar-week",
      color: "var(--brand)",
      tone: "record",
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
      title: `饮食 ${foodDays >= 4 ? "✓" : "·"}`,
      desc: foodDays > 0 ? `达标 ${foodDays} 天` : (x.avg_intake ? "已有记录" : "待记录"),
      tone: foodDays >= 4 ? "good" : "mid",
    },
    {
      title: `运动 ${exerciseCount >= 3 ? "✓" : "·"}`,
      desc: exerciseCount ? `完成 ${exerciseCount} 次` : "本周未记录",
      tone: exerciseCount >= 3 ? "good" : "mid",
    },
    {
      title: `步数 ${avgSteps >= 8000 ? "✓" : "↑"}`,
      desc: avgSteps ? `日均 ${Math.round(avgSteps).toLocaleString()}` : "待同步",
      tone: avgSteps >= 8000 ? "good" : "mid",
    },
  ];
});

const summaryNote = computed(() => {
  const r = report.value;
  if (!r) return "";
  const text = (r.improvements && r.improvements[0]) || (r.highlights && r.highlights[0]) || "继续保持记录，稳定的节奏比短期波动更重要。";
  return text.length > 42 ? `${text.slice(0, 42)}…` : text;
});
const goalItems = computed(() => (report.value?.next_goals || []).slice(0, 3));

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

      // 两根横向网格线
      ctx.strokeStyle = GRID;
      ctx.lineWidth = 1;
      for (const gy of [h * 0.3, h * 0.66]) {
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.lineTo(w, gy);
        ctx.stroke();
      }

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
      grad.addColorStop(0, "rgba(67, 168, 137, 0.22)");
      grad.addColorStop(1, "rgba(67, 168, 137, 0)");
      ctx.fillStyle = grad;
      ctx.fill();

      // 描边曲线
      tracePath();
      ctx.strokeStyle = STROKE;
      ctx.lineWidth = 3;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.stroke();

      // 数据点：白底绿描边（设计稿同款）
      for (let i = 0; i < n; i++) {
        ctx.beginPath();
        ctx.arc(xs[i], ys[i], 3.5, 0, Math.PI * 2);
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
  const next = offset.value + delta;
  if (next < 0 || next > MAX_OFFSET) return;
  offset.value = next;
  load();
}

function getCanvasNode() {
  return new Promise((resolve, reject) => {
    uni
      .createSelectorQuery()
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
      });
      const img = canvas.createImage();
      img.onload = () => resolve(img);
      img.onerror = () => resolve(null);
      img.src = filePath;
    } catch {
      resolve(null);
    }
  });
}

/**
 * canvas 加载包内静态图片，双通道兜底：
 * 1) createImage 直接吃包内绝对路径（微信 canvas 2d 支持，最快）
 * 2) uni.getImageInfo 换临时路径再喂给 canvas（部分机型/平台上面的不行）
 * 全失败返回 null，由 drawCard 侧的矢量图标兜底。
 */
function loadCanvasImage(canvas, src) {
  return new Promise((resolve) => {
    const finish = (img) => resolve(img && img.width ? img : null);
    const viaGetImageInfo = () => {
      uni.getImageInfo({
        src,
        success: ({ path }) => {
          try {
            const img = canvas.createImage();
            img.onload = () => finish(img);
            img.onerror = () => resolve(null);
            img.src = path;
          } catch {
            resolve(null);
          }
        },
        fail: () => resolve(null),
      });
    };
    try {
      const img = canvas.createImage();
      img.onload = () => finish(img);
      img.onerror = viaGetImageInfo;
      img.src = src;
    } catch {
      viaGetImageInfo();
    }
  });
}

/** 把周报画到离屏 canvas，导出临时文件路径 */
async function renderCard() {
  const canvas = await getCanvasNode();
  const ctx = canvas.getContext("2d");
  const dpr = uni.getSystemInfoSync().pixelRatio || 2;

  if (!user.avatarDataUri) await user.loadAvatarData();
  const avatarImg = await loadAvatarImage(canvas);
  const [good, warn, goal, arrow, cal, flame, run, bolt] = await Promise.all([
    loadCanvasImage(canvas, "/static/icons/trophy_white.png"),
    loadCanvasImage(canvas, "/static/icons/alert-triangle_white.png"),
    loadCanvasImage(canvas, "/static/icons/target_white.png"),
    loadCanvasImage(canvas, "/static/icons/arrow-right_default.png"),
    loadCanvasImage(canvas, "/static/icons/calendar-week_brand.png"),
    loadCanvasImage(canvas, "/static/icons/flame_amber.png"),
    loadCanvasImage(canvas, "/static/icons/run_blue.png"),
    loadCanvasImage(canvas, "/static/icons/bolt_default.png"),
  ]);
  const icons = {
    arrow,
    "calendar-week": cal,
    flame,
    run,
    bolt,
    // 点评块图标走 _white 后缀，落在实心彩色圆上
    trophy_white: good,
    "alert-triangle_white": warn,
    target_white: goal,
  };

  // 先用足够高的画布量出布局；改 canvas 尺寸会重置变换，定稿后要重新 scale
  canvas.width = CARD_W * dpr;
  canvas.height = 1400 * dpr;
  ctx.scale(dpr, dpr);
  const layout = buildLayout(ctx, report.value, !!avatarImg);

  canvas.width = CARD_W * dpr;
  canvas.height = Math.ceil(layout.height) * dpr;
  ctx.scale(dpr, dpr);
  drawCard(ctx, report.value, layout, avatarImg, icons);

  return new Promise((resolve, reject) => {
    uni.canvasToTempFilePath({
      canvas,
      x: 0,
      y: 0,
      width: canvas.width,
      height: canvas.height,
      destWidth: canvas.width,
      destHeight: canvas.height,
      fileType: "png",
      success: (r) => resolve(r.tempFilePath),
      fail: reject,
    });
  });
}

function saveToAlbum(filePath) {
  return new Promise((resolve, reject) => {
    uni.saveImageToPhotosAlbum({ filePath, success: resolve, fail: reject });
  });
}

/** 调起微信原生图片菜单（发送给朋友 / 保存到相册 / 收藏…） */
function openShareMenu(filePath) {
  return new Promise((resolve, reject) => {
    if (typeof uni.showShareImageMenu !== "function") {
      reject(new Error("unsupported showShareImageMenu"));
      return;
    }
    uni.showShareImageMenu({ path: filePath, success: resolve, fail: reject });
  });
}

/** 同一份周报只画一次：分享和保存共用这张图 */
async function ensureCardPath() {
  if (cardPath.value) return cardPath.value;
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
    success: (r) => r.confirm && uni.openSetting(),
  });
}

async function shareImage() {
  if (busy.value || !report.value) return;
  busy.value = true;
  try {
    const filePath = await ensureCardPath();
    await openShareMenu(filePath);
  } catch (e) {
    const msg = String((e && e.errMsg) || e || "");
    if (msg.includes("unsupported") || msg.includes("is not a function")) {
      // 基础库太老没有这个入口，退化成直接存相册
      try {
        await saveToAlbum(await ensureCardPath());
        uni.showToast({ title: "已保存到相册", icon: "success" });
      } catch (e2) {
        const m2 = String((e2 && e2.errMsg) || e2 || "");
        if (m2.includes("auth") || m2.includes("deny") || m2.includes("authorize")) {
          onAlbumDenied();
        } else if (!m2.includes("cancel")) {
          uni.showToast({ title: "生成失败，请重试", icon: "none" });
        }
      }
    } else if (!msg.includes("cancel")) {
      uni.showToast({ title: "生成失败，请重试", icon: "none" });
    }
  } finally {
    busy.value = false;
  }
}

async function saveImage() {
  if (busy.value || !report.value) return;
  busy.value = true;
  try {
    await saveToAlbum(await ensureCardPath());
    uni.showToast({ title: "已保存到相册", icon: "success" });
  } catch (e) {
    const msg = String((e && e.errMsg) || e || "");
    if (msg.includes("auth") || msg.includes("deny") || msg.includes("authorize")) {
      onAlbumDenied();
    } else if (!msg.includes("cancel")) {
      uni.showToast({ title: "保存失败，请重试", icon: "none" });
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
  padding: 18rpx 0 52rpx;
  background: var(--bg);
  box-sizing: border-box;
}

/* 周切换 */
.week-switcher {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 0 var(--pad-x) 28rpx;
}
.week-arrow {
  width: 72rpx;
  height: 72rpx;
  border-radius: 24rpx;
  background: var(--card);
  border: 1rpx solid var(--line);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--ink-2);
  box-shadow: 0 4rpx 16rpx var(--color-text-alpha-0-045);
}
.week-arrow.off { opacity: .35; }
.week-copy { flex: 1; text-align: center; padding: 0 16rpx; }
.week-range { display: block; font-size: 29rpx; font-weight: 700; color: var(--ink); }
.week-meta { display: block; margin-top: 4rpx; font-size: 21rpx; color: var(--ink-3); }

/* 顶部结果卡 */
.result-card {
  position: relative;
  overflow: hidden;
  margin: 0 var(--pad-x);
  padding: 36rpx 36rpx 32rpx;
  border-radius: 48rpx;
  background: linear-gradient(145deg, var(--card) 0%, #F9FDFC 62%, var(--brand-tint) 100%);
  border: 1rpx solid #E3ECE8;
  box-shadow: 0 12rpx 36rpx var(--color-text-alpha-0-05);
}
.result-card::after {
  content: "";
  position: absolute;
  width: 300rpx;
  height: 300rpx;
  right: -150rpx;
  top: -170rpx;
  border-radius: 50%;
  background: var(--color-primary-alpha-0-12);
}
.result-top, .result-main, .goal-progress, .no-weight-note { position: relative; z-index: 1; }
.result-top { display: flex; align-items: center; justify-content: space-between; }
.result-label { font-size: 24rpx; color: var(--ink-3); }
.status-chip {
  font-size: 21rpx;
  font-weight: 700;
  padding: 8rpx 16rpx;
  border-radius: var(--r-pill);
}
.status-chip.good { color: var(--brand-deep); background: var(--brand-tint); }
.status-chip.warn { color: #C77D35; background: var(--amber-tint); }
.result-main { display: flex; align-items: flex-end; justify-content: space-between; margin-top: 20rpx; }
.result-hint { display: block; font-size: 25rpx; color: var(--ink-3); margin-bottom: 2rpx; }
.change-value { display: flex; align-items: baseline; }
.change-num { font-size: 78rpx; line-height: 1.08; font-weight: 750; letter-spacing: -3rpx; color: var(--brand); }
.change-unit { margin-left: 7rpx; font-size: 25rpx; font-weight: 600; color: var(--ink-3); }
.current-weight { text-align: right; padding-bottom: 8rpx; }
.current-weight > text { display: block; font-size: 21rpx; color: var(--ink-3); }
.current-weight > view { margin-top: 4rpx; display: flex; align-items: baseline; justify-content: flex-end; }
.current-num { font-size: 38rpx; font-weight: 700; color: var(--ink); }
.current-unit { margin-left: 5rpx; font-size: 20rpx; color: var(--ink-3); }
.current-note { font-size: 22rpx; font-weight: 600; color: var(--ink-2); }
.goal-progress { margin-top: 28rpx; }
.goal-head { display: flex; justify-content: space-between; font-size: 20rpx; color: var(--ink-3); }
.progress-track { height: 12rpx; margin-top: 10rpx; background: #E5ECE8; border-radius: var(--r-pill); overflow: hidden; }
.progress-fill { height: 100%; min-width: 0; border-radius: inherit; background: var(--brand); }
.no-weight-note { margin-top: 20rpx; font-size: 23rpx; color: var(--ink-3); }

/* 通用分区 */
.section { margin-top: 36rpx; }
.section-head {
  margin: 0 calc(var(--pad-x) + 4rpx) 16rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.section-head.compact { justify-content: flex-start; }
.section-title { font-size: 31rpx; font-weight: 750; color: var(--ink); letter-spacing: -.5rpx; }
.section-sub { font-size: 21rpx; color: var(--ink-3); }
.section-sub.good { color: var(--brand); }
.section-sub.warn { color: #C77D35; }

/* 四项数据：按行 slice + flex:1（安卓 webview 上 calc(50%-Xrpx)+flex-wrap 会掉单列） */
.stats-grid { margin: 0 var(--pad-x); }
.stats-row { display: flex; gap: 16rpx; }
.stats-row + .stats-row { margin-top: 16rpx; }
.stat-card {
  flex: 1;
  min-width: 0;
  padding: 26rpx;
  border-radius: 32rpx;
  background: var(--card);
  border: 1rpx solid var(--line);
  box-shadow: 0 4rpx 18rpx var(--color-text-alpha-0-045);
}
.stat-head { display: flex; align-items: center; gap: 14rpx; }
.stat-icon { width: 54rpx; height: 54rpx; border-radius: 18rpx; display: flex; align-items: center; justify-content: center; }
.stat-card.food .stat-icon { background: var(--color-food-soft); }
.stat-card.sport .stat-icon { background: var(--color-exercise-soft); }
.stat-card.step .stat-icon { background: #F0F2FF; }
.stat-card.record .stat-icon { background: var(--brand-tint); }
.stat-label { font-size: 22rpx; color: var(--ink-3); }
.stat-value { display: flex; align-items: baseline; margin-top: 20rpx; min-width: 0; }
.stat-num { font-size: 40rpx; font-weight: 750; color: var(--ink); letter-spacing: -1rpx; }
.stat-unit { margin-left: 5rpx; font-size: 19rpx; color: var(--ink-3); }

/* 体重走势 */
.trend-card {
  margin: 0 var(--pad-x);
  padding: 28rpx 28rpx 24rpx;
  border-radius: 40rpx;
  background: var(--card);
  border: 1rpx solid var(--line);
  box-shadow: 0 8rpx 28rpx var(--color-text-alpha-0-05);
}
.trend-card-top { display: flex; align-items: flex-end; justify-content: space-between; }
.trend-big { font-size: 46rpx; line-height: 1; font-weight: 750; color: var(--ink); }
.trend-unit { margin-left: 5rpx; font-size: 20rpx; color: var(--ink-3); }
.trend-chip { font-size: 20rpx; font-weight: 700; padding: 8rpx 14rpx; border-radius: var(--r-pill); }
.trend-chip.good { color: var(--brand-deep); background: var(--brand-tint); }
.trend-chip.warn { color: #C77D35; background: var(--amber-tint); }
.trend-chip.neutral { color: var(--ink-3); background: var(--surface-2); }
/* 走势曲线画布 + 星期轴（112px ≈ 设计稿曲线高度） */
.trend-chart { display: block; width: 100%; height: 224rpx; margin-top: 16rpx; }
.chart-axis { position: relative; height: 32rpx; margin-top: 2rpx; }
.axis-t { position: absolute; top: 2rpx; transform: translateX(-50%); font-size: 18rpx; color: #9AA39F; }
.trend-visual { height: 138rpx; margin-top: 18rpx; position: relative; overflow: hidden; }
.grid-line { position: absolute; left: 0; right: 0; height: 1rpx; background: var(--line); }
.grid-a { top: 42rpx; }
.grid-b { top: 94rpx; }
.trend-segment {
  position: absolute;
  left: 34rpx;
  right: 34rpx;
  height: 5rpx;
  border-radius: var(--r-pill);
  background: var(--color-weight);
  transform-origin: left center;
}
.trend-dot { position: absolute; width: 14rpx; height: 14rpx; border: 4rpx solid var(--color-weight); background: var(--card); border-radius: 50%; box-sizing: border-box; z-index: 2; }
.trend-visual.down .trend-segment { top: 34rpx; transform: rotate(8deg); }
.trend-visual.down .dot-start { left: 28rpx; top: 29rpx; }
.trend-visual.down .dot-end { right: 28rpx; top: 85rpx; }
.trend-visual.up .trend-segment { top: 91rpx; transform: rotate(-8deg); }
.trend-visual.up .dot-start { left: 28rpx; top: 86rpx; }
.trend-visual.up .dot-end { right: 28rpx; top: 30rpx; }
.trend-visual.flat .trend-segment { top: 66rpx; transform: none; }
.trend-visual.flat .dot-start { left: 28rpx; top: 61rpx; }
.trend-visual.flat .dot-end { right: 28rpx; top: 61rpx; }
.trend-labels { display: flex; justify-content: space-between; margin-top: -2rpx; }
.trend-labels > view { display: flex; flex-direction: column; gap: 2rpx; font-size: 19rpx; color: var(--ink-3); }
.trend-labels .right { text-align: right; }
.trend-labels .num { font-size: 22rpx; font-weight: 650; color: var(--ink-2); }

/* 小结 */
.summary-card {
  margin: 0 var(--pad-x);
  padding: 24rpx;
  border-radius: 36rpx;
  background: var(--card);
  border: 1rpx solid var(--line);
}
.summary-grid { display: flex; gap: 12rpx; }
.summary-item { flex: 1; min-width: 0; padding: 20rpx 8rpx; text-align: center; border-radius: 24rpx; background: var(--surface-2); }
.summary-title { display: block; font-size: 24rpx; font-weight: 700; color: var(--ink-2); }
.summary-item.good .summary-title { color: var(--brand-deep); }
.summary-item.mid .summary-title { color: #C77D35; }
.summary-desc { display: block; margin-top: 5rpx; font-size: 18rpx; color: var(--ink-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.summary-note { display: block; margin-top: 18rpx; padding: 18rpx 20rpx; border-radius: 22rpx; background: var(--brand-tint-50); color: #4B6259; font-size: 22rpx; line-height: 1.5; }

/* 下周目标 */
.goals-card { margin: 0 var(--pad-x); padding: 4rpx 28rpx; border-radius: 36rpx; background: var(--card); border: 1rpx solid var(--line); }
.goal-row { min-height: 94rpx; display: flex; align-items: center; gap: 18rpx; }
.goal-row + .goal-row { border-top: 1rpx solid var(--line); }
.goal-check { width: 34rpx; height: 34rpx; border: 3rpx solid var(--line-strong); border-radius: 11rpx; box-sizing: border-box; flex-shrink: 0; }
.goal-copy { flex: 1; font-size: 25rpx; font-weight: 600; color: var(--ink-2); line-height: 1.4; }
.goal-index { min-width: 44rpx; height: 38rpx; padding: 0 8rpx; border-radius: 13rpx; background: var(--brand-tint); color: var(--brand-deep); font-size: 20rpx; font-weight: 700; display: flex; align-items: center; justify-content: center; box-sizing: border-box; }

/* 操作 */
.action-wrap { margin: 36rpx var(--pad-x) 0; }
.share-btn { height: 94rpx; border-radius: 28rpx; background: var(--brand); color: var(--on-brand); font-size: 28rpx; font-weight: 700; display: flex; align-items: center; justify-content: center; box-shadow: var(--shadow-btn); }
.save-link { height: 70rpx; display: flex; align-items: center; justify-content: center; font-size: 23rpx; color: var(--ink-3); }
.disclaimer { margin-top: 8rpx; text-align: center; color: var(--ink-4); font-size: 19rpx; }

/* 空态 */
.empty { margin: 80rpx var(--pad-x) 0; display: flex; flex-direction: column; align-items: center; text-align: center; }
.empty-icon { width: 92rpx; height: 92rpx; border-radius: 30rpx; background: var(--brand-tint); display: flex; align-items: center; justify-content: center; margin-bottom: 22rpx; }
.empty-t { font-size: 30rpx; font-weight: 700; color: var(--ink-2); }
.empty-s { margin-top: 10rpx; font-size: 23rpx; color: var(--ink-3); line-height: 1.5; }

.share-canvas { position: fixed; left: -9999rpx; top: 0; width: 375px; height: 1400px; }
</style>
