<template>
  <page-meta :background-text-style="theme === 'dark' ? 'light' : 'dark'" :background-color="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :background-color-top="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :background-color-bottom="theme === 'dark' ? '#0E1512' : '#F6F8F7'" :page-style="`background-color:${theme === 'dark' ? '#0E1512' : '#F6F8F7'}`"><navigation-bar title="我的周报" :front-color="theme === 'dark' ? '#ffffff' : '#000000'" :background-color="theme === 'dark' ? '#0E1512' : '#F6F8F7'" /></page-meta>
  <view class="page" :class="{ dark: theme === 'dark' }">
    <!-- ============ 头部：周报区间 + 翻周 ============ -->
    <view class="hero">
      <view class="hero-inner">
        <text class="title">我的减肥周报</text>
        <view class="greet-sub">
          <text class="slogan">{{ report ? report.date_range_text : "加载中…" }}</text>
          <text class="date-chip" v-if="report">{{ weekLabel }}</text>
        </view>
      </view>
      <view class="week-nav">
        <view class="nav-btn hit" :class="{ off: offset >= 8 }" @click="turn(1)">
          <AppIcon name="chevron-left" size="30" />
          <text>上一周</text>
        </view>
        <view class="nav-btn hit" :class="{ off: offset <= 0 }" @click="turn(-1)">
          <text>下一周</text>
          <AppIcon name="chevron-right" size="30" />
        </view>
      </view>
    </view>

    <!-- ============ 体重 & 体型 ============ -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-green" />
          <text class="card-title">{{ hasBody ? "体重 & 体型" : "本周体重" }}</text>
        </view>
        <text class="pill" :class="deltaClass" v-if="deltaText">{{ deltaText }}</text>
      </view>

      <view class="w-line">
        <text class="w-from num">{{ startWeightText }}</text>
        <AppIcon name="arrow-right" size="30" />
        <text class="w-big num">{{ endWeightText }}</text>
        <text class="w-unit">{{ weightUnitLabel }}</text>
      </view>
      <view class="w-note" v-if="!hasWeight">这一周还没有记录体重</view>

      <view class="body-row" v-if="bodyItems.length">
        <view class="body-item" v-for="b in bodyItems" :key="b.label">
          <view class="body-hd">
            <text class="body-l">{{ b.label }}</text>
            <text class="lvl" :class="b.tone" v-if="b.level">{{ b.level }}</text>
          </view>
          <view class="body-line">
            <text class="body-num num">{{ b.value }}</text>
            <text class="body-unit">{{ b.unit }}</text>
            <text class="body-chg" :class="b.cls" v-if="b.chg">{{ b.chg }}</text>
          </view>
        </view>
      </view>
    </view>

    <!-- ============ 本周数据 ============ -->
    <view class="card">
      <view class="card-head">
        <view class="head-l">
          <text class="head-dot c-blue" />
          <text class="card-title">本周数据</text>
        </view>
        <text class="pill n">{{ m.record_days }}/7 天</text>
      </view>
      <view class="stat-grid">
        <view class="stat" v-for="s in stats" :key="s.label">
          <view class="stat-v">
            <text class="num">{{ s.value }}</text>
            <text class="stat-u">{{ s.unit }}</text>
          </view>
          <text class="stat-l">{{ s.label }}</text>
        </view>
      </view>
    </view>

    <!-- ============ 点评 ============ -->
    <view class="card tip-card good" v-if="report && report.highlights.length">
      <view class="tip-head">
        <AppIcon name="trophy" size="32" variant="brand" />
        <text class="tip-title">本周做得最好</text>
      </view>
      <view class="tip" v-for="(t, i) in report.highlights" :key="'h' + i">
        <text class="tip-txt">{{ t }}</text>
      </view>
    </view>

    <view class="card tip-card warn" v-if="report && report.improvements.length">
      <view class="tip-head">
        <AppIcon name="alert-triangle" size="32" variant="amber" />
        <text class="tip-title">可以改进</text>
      </view>
      <view class="tip" v-for="(t, i) in report.improvements" :key="'w' + i">
        <text class="tip-txt">{{ t }}</text>
      </view>
    </view>

    <view class="card tip-card" v-if="report && report.next_goals.length">
      <view class="tip-head">
        <AppIcon name="bulb" size="32" variant="amber" />
        <text class="tip-title">下周目标</text>
      </view>
      <view class="goal-item" v-for="(t, i) in report.next_goals" :key="'g' + i">
        <view class="goal-box">{{ i + 1 }}</view>
        <text class="tip-txt">{{ t }}</text>
      </view>
    </view>

    <view class="empty" v-if="report && !report.has_data">
      <text class="empty-t">这一周还没有记录</text>
      <text class="empty-s">先去首页记一笔，下周就能看到完整周报</text>
    </view>

    <!-- ============ 操作 ============ -->
    <view class="actions">
      <view class="btn btn-primary action-main" @click="shareImage">
        {{ busy ? "生成中…" : "分享周报图片" }}
      </view>
      <view class="btn btn-ghost action-sub" @click="saveImage">
        {{ busy ? "生成中…" : "保存到相册" }}
      </view>
    </view>
    <view class="action-tip">分享菜单里可选「发送给朋友」「保存到相册」「收藏」</view>

    <view class="disclaimer">数据仅来自你本人的记录，不构成医疗建议</view>

    <!-- 离屏画布：只在保存图片时用，不展示给用户 -->
    <canvas type="2d" id="shareCanvas" canvas-id="shareCanvas" class="share-canvas" />
  </view>
</template>

<script setup>
import { computed, ref } from "vue";
import { onLoad, onShareAppMessage, onShow } from "@dcloudio/uni-app";
import { weeklyApi } from "@/api";
import { useUserStore } from "@/store/user";
import { CARD_W, buildLayout, drawCard } from "@/utils/share-card";
import { formatWeight, weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import { applyTheme, theme } from "@/utils/theme";
import AppIcon from "@/components/AppIcon.vue";

const user = useUserStore();
const report = ref(null);
const offset = ref(0);
const busy = ref(false);
const cardPath = ref(""); // 当前周报已生成的图片路径，翻周后作废
const MAX_OFFSET = 8; // 最多往前翻 8 周

const m = computed(() => report.value?.metrics || {});
const hasWeight = computed(
  () => m.value.start_weight != null || m.value.end_weight != null
);
const startWeightText = computed(() =>
  formatWeight(m.value.start_weight)
);
const endWeightText = computed(() =>
  formatWeight(m.value.end_weight)
);
const deltaText = computed(() => {
  const c = m.value.change;
  if (c == null) return "";
  if (Math.abs(c) < 0.05) return "持平";
  return `${c < 0 ? "减少" : "增加"} ${Math.abs(weightFromKg(c)).toFixed(1)} ${weightUnitLabel.value}`;
});
const deltaClass = computed(() => {
  const c = m.value.change;
  if (c == null) return "n";
  if (Math.abs(c) < 0.05) return "n";
  return c < 0 ? "g" : "r";
});

const stats = computed(() => {
  const x = m.value;
  return [
    { value: x.streak_days || 0, unit: "天", label: "连续记录" },
    { value: x.avg_intake || 0, unit: "kcal", label: "平均摄入" },
    { value: x.avg_steps || 0, unit: "步", label: "平均步数" },
    {
      value: x.exercise_count || 0,
      unit: "次",
      label: x.exercise_min ? `运动 ${x.exercise_min} 分钟` : "运动",
    },
  ];
});

const weekLabel = computed(() =>
  offset.value === 0 ? "本周" : `${offset.value} 周前`
);

// 体型行：体脂 / 腰围，后端有才显示（值来自体重记录的附加字段）
function chgText(c, unit) {
  if (c == null || Math.abs(c) < 0.05) return "";
  return `${c < 0 ? "↓" : "↑"} ${Math.abs(c).toFixed(1)}${unit}`;
}
function chgClass(c) {
  if (c == null || Math.abs(c) < 0.05) return "";
  return c < 0 ? "g" : "r";
}
const bodyItems = computed(() => {
  const x = m.value;
  const out = [];
  if (x.body_fat != null) {
    out.push({
      label: "体脂率",
      value: Number(x.body_fat).toFixed(1),
      unit: "%",
      level: x.body_fat_level || "",
      tone: x.body_fat_tone || "",
      chg: chgText(x.body_fat_change, "%"),
      cls: chgClass(x.body_fat_change),
    });
  }
  if (x.waist_cm != null) {
    out.push({
      label: "腰围",
      value: Number(x.waist_cm).toFixed(1),
      unit: "cm",
      level: x.waist_level || "",
      tone: x.waist_tone || "",
      chg: chgText(x.waist_change, "cm"),
      cls: chgClass(x.waist_change),
    });
  }
  return out;
});
const hasBody = computed(() => bodyItems.value.length > 0);

async function load() {
  cardPath.value = ""; // 数据换了，缓存的图要重画
  try {
    report.value = await weeklyApi.report(offset.value);
  } catch {
    uni.showToast({ title: "周报加载失败", icon: "none" });
  }
  // 提前把头像取好，点分享时不用再等一次请求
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
onShow(() => applyTheme());

onShareAppMessage(() => ({
  title: `我的减肥周报 ${report.value?.date_range_text || ""}`,
  path: "/pages/report/report",
}));
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding-bottom: 48rpx;
  background: var(--bg);
  box-sizing: border-box;
}

/* ---------- 头部 ---------- */
.hero {
  padding: 24rpx var(--pad-x) 8rpx;
}
.hero-inner {
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}
.title {
  font-size: 44rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -1rpx;
}
.greet-sub {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.slogan {
  font-size: 26rpx;
  color: var(--ink-3);
}
.date-chip {
  font-size: 21rpx;
  font-weight: 700;
  color: var(--brand);
  background: var(--brand-tint);
  padding: 4rpx 16rpx;
  border-radius: var(--r-pill);
}

/* ---------- 翻周 ---------- */
.week-nav {
  display: flex;
  gap: 16rpx;
  margin-top: 24rpx;
}
.nav-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8rpx;
  font-size: 26rpx;
  font-weight: 600;
  color: var(--brand);
  background: var(--card);
  border: 1rpx solid var(--line);
  border-radius: var(--r-md);
  padding: 16rpx 0;
}
.nav-btn.off {
  color: var(--ink-3);
  background: var(--surface-2);
  opacity: 0.6;
}

/* ---------- 体重 ---------- */
.w-line {
  display: flex;
  align-items: baseline;
  gap: 12rpx;
}
.w-from {
  font-size: 36rpx;
  color: var(--ink-3);
}
.w-big {
  font-size: 68rpx;
  font-weight: 700;
  color: var(--ink);
  letter-spacing: -2rpx;
}
.w-unit {
  font-size: 26rpx;
  color: var(--ink-3);
  margin-left: 4rpx;
}
.w-note {
  margin-top: 16rpx;
  font-size: 24rpx;
  color: var(--ink-3);
}

/* ---------- 体型行（体脂 / 腰围） ---------- */
.body-row {
  display: flex;
  gap: 40rpx;
  margin-top: 24rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid var(--line);
}
.body-item {
  flex: 1;
}
.body-hd {
  display: flex;
  align-items: center;
  gap: 10rpx;
}
.body-l {
  font-size: 23rpx;
  color: var(--ink-3);
}
.lvl {
  font-size: 19rpx;
  font-weight: 700;
  padding: 2rpx 12rpx;
  border-radius: var(--r-pill);
}
.lvl.good {
  color: var(--brand);
  background: var(--brand-tint);
}
.lvl.warn {
  color: var(--amber, #8a5a00);
  background: var(--amber-tint, #fff4dc);
}
.lvl.bad {
  color: var(--red);
  background: var(--red-tint);
}
.body-line {
  display: flex;
  align-items: baseline;
  gap: 8rpx;
  margin-top: 6rpx;
}
.body-num {
  font-size: 34rpx;
  font-weight: 700;
  color: var(--ink);
}
.body-unit {
  font-size: 22rpx;
  color: var(--ink-3);
}
.body-chg {
  font-size: 22rpx;
  font-weight: 600;
}
.body-chg.g {
  color: var(--brand);
}
.body-chg.r {
  color: var(--red);
}

/* ---------- 数据网格 ---------- */
.stat-grid {
  display: flex;
  flex-wrap: wrap;
}
.stat {
  width: 50%;
  padding: 8rpx 0 20rpx;
}
.stat-v {
  display: flex;
  align-items: baseline;
  gap: 6rpx;
}
.stat-v .num {
  font-size: 40rpx;
  font-weight: 700;
  color: var(--ink);
}
.stat-u {
  font-size: 22rpx;
  color: var(--ink-3);
}
.stat-l {
  font-size: 23rpx;
  color: var(--ink-3);
  margin-top: 4rpx;
}

/* ---------- 点评卡 ---------- */
.tip-card {
  padding: 28rpx var(--pad-card);
}
.tip-head {
  display: flex;
  align-items: center;
  gap: 12rpx;
  margin-bottom: 16rpx;
}
.tip-title {
  font-size: 28rpx;
  font-weight: 700;
  color: var(--ink);
}
.tip {
  display: flex;
  align-items: flex-start;
  margin-bottom: 10rpx;
}
.tip-txt {
  font-size: 27rpx;
  color: var(--ink-2);
  line-height: 1.55;
  flex: 1;
}
.goal-item {
  display: flex;
  align-items: center;
  gap: 14rpx;
  margin-bottom: 12rpx;
}
.goal-box {
  width: 36rpx;
  height: 36rpx;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--brand-tint);
  color: var(--brand);
  font-size: 22rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}

/* ---------- 空态 ---------- */
.empty {
  margin: 0 var(--pad-x) var(--gap-card);
  padding: 40rpx 0;
  text-align: center;
}
.empty-t {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--ink-2);
}
.empty-s {
  display: block;
  font-size: 24rpx;
  color: var(--ink-3);
  margin-top: 8rpx;
}

/* ---------- 操作区：一行两列，压短下半屏 ---------- */
.actions {
  margin: 8rpx var(--pad-x) 0;
  display: flex;
  gap: 16rpx;
}
.action-main {
  flex: 1.5;
}
.action-sub {
  flex: 1;
  line-height: 1.2;
}
.action-tip {
  margin: 12rpx var(--pad-x) 0;
  font-size: 20rpx;
  color: var(--ink-3);
  text-align: center;
}
.disclaimer {
  margin: 24rpx var(--pad-x) 0;
  font-size: 20rpx;
  color: var(--ink-3);
  text-align: center;
}

/* ---------- 离屏画布 ---------- */
.share-canvas {
  position: fixed;
  left: -9999rpx;
  top: 0;
  width: 375px;
  height: 1400px;
}
</style>
