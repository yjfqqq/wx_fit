<template>
  <view class="ruler-wrap">
    <canvas
      :id="canvasId"
      type="2d"
      class="ruler-canvas"
      disable-scroll
      :aria-label="ariaLabel"
      @touchstart="onTouchStart"
      @touchmove="onTouchMove"
      @touchend="onTouchEnd"
      @touchcancel="onTouchEnd"
    ></canvas>
  </view>
</template>

<script setup>
/**
 * 体重刻度尺（与记录页体重输入同款，抽自 record.vue）
 * 交互：意图判定（横向死区 + 纵向让位）→ 拖动带阻尼跟手 → 松手吸附最近刻度（easeOutCubic）。
 * 只负责选值：数值通过 update:modelValue 实时回吐（展示单位），外部负责展示与校验。
 */
import { computed, ref, watch, onMounted, getCurrentInstance } from "vue";
import T, { alpha } from "@/styles/tokens";

const props = defineProps({
  modelValue: { type: Number, default: null },
  // 刻度锚点：索引 0 对应的值（整数刻度从这里开始铺）
  min: { type: Number, default: 40 },
  step: { type: Number, default: 0.1 },
  // 可选值下限（不设上限，向右可一直滑）
  minVal: { type: Number, default: 0.1 },
  canvasId: { type: String, default: "wruler" },
  ariaLabel: { type: String, default: "体重刻度尺，左右滑动选择体重" },
});
const emit = defineEmits(["update:modelValue", "dragging"]);

const TICK_W = 8; // 刻度间距（css px）
const DRAG_PX = 12; // 手指每走 12px 走一格（阻尼）
const DEAD_ZONE = 10; // 意图死区（px）
const dpr = uni.getSystemInfoSync().pixelRatio || 2;

const instance = getCurrentInstance();
const minIdx = computed(() => Math.ceil((props.minVal - props.min) / props.step));
const idxToVal = (i) => Number((props.min + i * props.step).toFixed(1));
const valToIdx = (v) => (v - props.min) / props.step;

const dragging = ref(false);
let ctx = null;
let node = null;
let W = 0;
let H = 0;
let pos = 0; // 当前滚动位置（刻度索引，浮点）
let startX = 0;
let startY = 0;
let startPos = 0;
let intent = 0; // 0=未判定，1=横向拖动，2=纵向滚动（让位页面）
let animToken = 0;
let animating = false;

function initRuler() {
  if (ctx) return;
  const expected = ++animToken;
  uni
    .createSelectorQuery()
    .in(instance.proxy)
    .select(`#${props.canvasId}`)
    .fields({ node: true, size: true })
    .exec((res) => {
      const item = res && res[0];
      if (!item || !item.node || expected !== animToken) return;
      node = item.node;
      W = item.width;
      H = item.height || 54;
      node.width = W * dpr;
      node.height = H * dpr;
      ctx = node.getContext("2d");
      syncFromValue();
    });
}

/** 外部值 → 尺子位置（首次渲染 / 程序性回填从这里落位） */
function syncFromValue() {
  if (!ctx) return;
  const v = Number(props.modelValue);
  pos = Math.max(minIdx.value, valToIdx(Number.isFinite(v) && v > 0 ? v : props.min));
  draw();
}

function applyValue() {
  const idx = Math.max(minIdx.value, Math.round(pos));
  const next = idxToVal(idx);
  if (next !== props.modelValue) emit("update:modelValue", next);
}

// 外部改值（快捷设定等）时尺子跟过去；自己拖动/吸附写入的不回环
watch(
  () => props.modelValue,
  (raw) => {
    if (!ctx || dragging.value || animating) return;
    const v = Number(raw);
    if (!Number.isFinite(v) || v <= 0) return;
    const idx = Math.max(minIdx.value, Math.round(valToIdx(v)));
    if (Math.abs(idx - pos) < 0.5) return;
    animateTo(idx);
  }
);
watch(() => [props.min, props.step, props.minVal], () => {
  if (!ctx) return;
  syncFromValue();
});

function onTouchStart(e) {
  if (!ctx) return;
  stopAnim();
  dragging.value = true;
  animating = false;
  emit("dragging", true);
  intent = 0;
  startX = e.touches && e.touches[0] ? e.touches[0].clientX : 0;
  startY = e.touches && e.touches[0] ? e.touches[0].clientY : 0;
  startPos = pos;
}

function onTouchMove(e) {
  if (!dragging.value || !e.touches || !e.touches[0]) return;
  const dx = e.touches[0].clientX - startX;
  const dy = e.touches[0].clientY - startY;
  // 纵向先冲出死区 = 用户在滚页面，尺子立即让位，之后横向抖动不再改值
  if (!intent) {
    if (Math.abs(dy) > Math.abs(dx) && Math.abs(dy) >= DEAD_ZONE) {
      intent = 2;
      dragging.value = false;
      emit("dragging", false);
      return;
    }
    if (Math.abs(dx) < DEAD_ZONE) return;
    intent = 1;
  } else if (intent === 2) {
    return;
  }
  const eff = Math.abs(dx) - DEAD_ZONE;
  pos = Math.max(minIdx.value, startPos + (-Math.sign(dx) * eff) / DRAG_PX);
  applyValue();
  draw();
}

function onTouchEnd() {
  intent = 0;
  if (!dragging.value) return;
  dragging.value = false;
  emit("dragging", false);
  animateTo(Math.max(minIdx.value, Math.round(pos)));
}

function stopAnim() {
  animToken += 1;
  animating = false;
}

function animateTo(target) {
  if (!ctx || !node) return;
  stopAnim();
  const from = pos;
  const dist = target - from;
  if (Math.abs(dist) < 0.01) {
    pos = target;
    applyValue();
    draw();
    return;
  }
  animating = true;
  const token = animToken;
  const start = Date.now();
  const dur = 260;
  const stepFn = () => {
    if (token !== animToken) return;
    const p = Math.min(1, (Date.now() - start) / dur);
    const ease = 1 - Math.pow(1 - p, 3);
    pos = from + dist * ease;
    applyValue();
    draw();
    if (p < 1) node.requestAnimationFrame(stepFn);
    else animating = false;
  };
  node.requestAnimationFrame(stepFn);
}

function draw() {
  if (!ctx) return;
  const d = dpr;
  const w = W * d;
  const h = H * d;
  const cx = w / 2;
  const tickW = TICK_W * d;
  ctx.clearRect(0, 0, w, h);
  const first = Math.max(minIdx.value, Math.floor(pos - cx / tickW - 1));
  const last = Math.ceil(pos + cx / tickW + 1);
  const baseY = h - 20 * d;
  const insetX = 12 * d;
  ctx.textAlign = "center";
  ctx.font = `700 ${11 * d}px sans-serif`;
  for (let i = first; i <= last; i++) {
    const x = cx + (i - pos) * tickW;
    if (x < insetX || x > w - insetX) continue;
    const major = i % 10 === 0;
    const mid = i % 5 === 0;
    const tw = (major ? 2 : 1) * d;
    const th = (major ? 21 : mid ? 15 : 10) * d;
    ctx.fillStyle = major ? alpha(T.brand600, 0.38) : alpha(T.brand600, 0.23);
    ctx.fillRect(x - tw / 2, baseY - th, tw, th);
    if (major) {
      ctx.fillStyle = T.ink3;
      ctx.fillText(String(Number((props.min + i * props.step).toFixed(1))), x, h - 6 * d);
    }
  }
  // 中央指示针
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

onMounted(() => {
  initRuler();
});
</script>

<style scoped lang="scss">
.ruler-wrap {
  position: relative;
  margin-top: 28rpx;
  height: 140rpx;
  border-radius: 38rpx;
  background: var(--surface-2);
  border: 1rpx solid var(--color-primary-alpha-0-08);
  overflow: hidden;
}
.ruler-canvas {
  width: 100%;
  height: 100%;
  display: block;
}
</style>
