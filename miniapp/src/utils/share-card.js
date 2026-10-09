import { formatWeight, weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import T, { alpha } from "@/styles/tokens";

/**
 * 周报分享图绘制（Canvas 2D，微信小程序）
 *
 * v4：内容与周报页面保持一致 ——
 *   1. 头部：头像 + 「我的减肥周报」 + 日期区间
 *   2. 体重趋势卡：标题 + 当前体重 + 趋势说明 + 真实每日曲线（贝塞尔+渐变面积）
 *      + 周初体重/本周变化 两栏 + 目标进度条（有目标才画）
 *   3. 本周数据卡：2×2 居中磁贴（图标 + 标签 + 数值），与页面统计卡同构
 *   4. AI 周总结卡：标题 + 副标 + 摘要面板 + 三个标签胶囊
 *   5. 页脚
 *
 * 画布按 375 逻辑宽排版，调用方负责按 dpr 放大。
 * 分两步：buildLayout() 先量文本算出总高，drawCard() 再按布局画——
 * 因为改 canvas.height 会重置变换，必须在布局定稿后再定尺寸。
 */

export const CARD_W = 375;
const PAD = 16;
const INNER_W = CARD_W - PAD * 2; // 343

// Color System v3：与 styles/tokens.js 同源（canvas 不支持 CSS 变量）
const C = {
  brand: T.brand600,
  brandDeep: T.brand700,
  brandTint: T.brandTint,
  brandPale: "#F0FAF6", // primary-pale
  brand400: T.brand400,
  ink: T.ink,
  ink2: T.ink2,
  ink3: T.ink3,
  ink4: T.ink3, // 弱化标签用
  bg: T.bg,
  surface2: T.surface2,
  card: T.surface,
  line: T.line,
  red: T.danger,
  amber: T.warn,
  white: T.onBrand,
  // 功能图标色（与页面统计卡一致）
  iconFood: T.iconFood,
  iconExercise: T.iconExercise,
  iconWater: T.iconWater,
};

const FONT = "sans-serif";

function font(ctx, size, bold = false) {
  ctx.font = `${bold ? "bold " : ""}${size}px ${FONT}`;
}

function rrect(ctx, x, y, w, h, r) {
  const rr = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}

function fillRRect(ctx, x, y, w, h, r, fill) {
  rrect(ctx, x, y, w, h, r);
  ctx.fillStyle = fill;
  ctx.fill();
}

function fillCircle(ctx, cx, cy, r, fill) {
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.fillStyle = fill;
  ctx.fill();
}

// 矢量图标：Tabler Icons 官方路径（与 scripts/gen_icons.py 同源），24 视框 / 描边 2
const TABLER_PATHS = {
  "rice-bowl":
    "M4 8h16a1 1 0 0 1 1 1v.5c0 1.5-2.517 5.573-4 6.5v1a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1v-1c-1.687-1.054-4-5-4-6.5V9a1 1 0 0 1 1-1",
  run: "M13 4m-1 0a1 1 0 1 0 2 0a1 1 0 1 0 -2 0 M4 17l5 1l.75 -1.5 M15 21l0 -4l-4 -3l1 -6 M7 12l0 -3l5 -1l3 3l3 1",
  walk: "M12 4a1 1 0 1 0 2 0a1 1 0 1 0 -2 0 M7 21l3 -4 M16 21l-2 -4l-3 -3l1 -6 M6 12l2 -3l4 -1l3 3l3 1",
  droplet:
    "M7.502 19.423c2.602 2.105 6.395 2.105 8.996 0s3.262-5.708 1.566-8.546l-4.89-7.26c-.42-.625-1.287-.803-1.936-.397a1.4 1.4 0 0 0-.41.397l-4.893 7.26C4.24 13.715 4.9 17.318 7.502 19.423",
};

/** 拆出路径指令 + 参数（Tabler 只用到 M/L/H/V/C/A/Z 及小写相对形式） */
function parsePathData(d) {
  const re = /([MmLlHhVvCcSsQqTtAaZz])|(-?(?:\d+\.?\d*|\.\d+))/g;
  const out = [];
  let m;
  let cur = null;
  while ((m = re.exec(d))) {
    if (m[1]) {
      cur = { cmd: m[1], args: [] };
      out.push(cur);
    } else if (cur) {
      cur.args.push(parseFloat(m[2]));
    }
  }
  return out;
}

/** 椭圆弧：端点参数化 → 圆心参数化（SVG 规范附录 F.6） */
function svgArc(ctx, rx, ry, phiDeg, fa, fs, x2, y2, x1, y1) {
  if (!rx || !ry) {
    ctx.lineTo(x2, y2);
    return;
  }
  rx = Math.abs(rx);
  ry = Math.abs(ry);
  const phi = (phiDeg * Math.PI) / 180;
  const cp = Math.cos(phi);
  const sp = Math.sin(phi);
  const dx2 = (x1 - x2) / 2;
  const dy2 = (y1 - y2) / 2;
  const x1p = cp * dx2 + sp * dy2;
  const y1p = -sp * dx2 + cp * dy2;
  let rxp = rx;
  let ryp = ry;
  const lambda = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry);
  if (lambda > 1) {
    const k = Math.sqrt(lambda);
    rxp = rx * k;
    ryp = ry * k;
  }
  const sign = fa !== fs ? 1 : -1;
  const num = rxp * rxp * ryp * ryp - rxp * rxp * y1p * y1p - ryp * ryp * x1p * x1p;
  const den = rxp * rxp * y1p * y1p + ryp * ryp * x1p * x1p;
  const co = sign * Math.sqrt(Math.max(0, den ? num / den : 0));
  const cxp = (co * rxp * y1p) / ryp;
  const cyp = (-co * ryp * x1p) / rxp;
  const cx = cp * cxp - sp * cyp + (x1 + x2) / 2;
  const cy = sp * cxp + cp * cyp + (y1 + y2) / 2;
  const ux = (x1p - cxp) / rxp;
  const uy = (y1p - cyp) / ryp;
  const vx = (-x1p - cxp) / rxp;
  const vy = (-y1p - cyp) / rxp;
  let theta1 = Math.atan2(uy, ux);
  let dTheta = Math.atan2(ux * vy - uy * vx, ux * vx + uy * vy);
  if (!fs && dTheta > 0) dTheta -= Math.PI * 2;
  if (fs && dTheta < 0) dTheta += Math.PI * 2;
  if (Math.abs(rxp - ryp) < 1e-6 && !phi) {
    ctx.arc(cx, cy, rxp, theta1, theta1 + dTheta, !fs);
  } else {
    ctx.ellipse(cx, cy, rxp, ryp, phi, theta1, theta1 + dTheta, !fs);
  }
}

/** 把一段 SVG path 描到当前 ctx 路径上 */
function traceSvgPath(ctx, d) {
  let x = 0;
  let y = 0;
  let sx = 0;
  let sy = 0;
  for (const seg of parsePathData(d)) {
    const U = seg.cmd.toUpperCase();
    const rel = seg.cmd !== U;
    const a = seg.args;
    let i = 0;
    const n = () => a[i++];
    if (U === "Z") {
      ctx.closePath();
      x = sx;
      y = sy;
      continue;
    }
    do {
      switch (U) {
        case "M": {
          const nx = n() + (rel ? x : 0);
          const ny = n() + (rel ? y : 0);
          if (i === 2) {
            ctx.moveTo(nx, ny);
            sx = nx;
            sy = ny;
          } else {
            ctx.lineTo(nx, ny);
          }
          x = nx;
          y = ny;
          break;
        }
        case "L": {
          const nx = n() + (rel ? x : 0);
          const ny = n() + (rel ? y : 0);
          ctx.lineTo(nx, ny);
          x = nx;
          y = ny;
          break;
        }
        case "H": {
          const nx = n() + (rel ? x : 0);
          ctx.lineTo(x, y);
          x = nx;
          break;
        }
        case "V": {
          const ny = n() + (rel ? y : 0);
          ctx.lineTo(x, ny);
          y = ny;
          break;
        }
        case "C": {
          const x1 = n() + (rel ? x : 0);
          const y1 = n() + (rel ? y : 0);
          const x2 = n() + (rel ? x : 0);
          const y2 = n() + (rel ? y : 0);
          const nx = n() + (rel ? x : 0);
          const ny = n() + (rel ? y : 0);
          ctx.bezierCurveTo(x1, y1, x2, y2, nx, ny);
          x = nx;
          y = ny;
          break;
        }
        case "S": {
          const x2 = n() + (rel ? x : 0);
          const y2 = n() + (rel ? y : 0);
          const nx = n() + (rel ? x : 0);
          const ny = n() + (rel ? y : 0);
          ctx.bezierCurveTo(2 * x - x2, 2 * y - y2, x2, y2, nx, ny);
          x = nx;
          y = ny;
          break;
        }
        case "Q": {
          const qx = n() + (rel ? x : 0);
          const qy = n() + (rel ? y : 0);
          const nx = n() + (rel ? x : 0);
          const ny = n() + (rel ? y : 0);
          ctx.quadraticCurveTo(qx, qy, nx, ny);
          x = nx;
          y = ny;
          break;
        }
        case "A": {
          const rx = n();
          const ry = n();
          const rot = n();
          const fa = n();
          const fs = n();
          const nx = n() + (rel ? x : 0);
          const ny = n() + (rel ? y : 0);
          svgArc(ctx, rx, ry, rot, !!fa, !!fs, nx, ny, x, y);
          x = nx;
          y = ny;
          break;
        }
      }
    } while (i < a.length);
  }
}

function drawVectorIcon(ctx, name, x, y, size, color) {
  const d = TABLER_PATHS[name];
  if (!d) return;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(size / 24, size / 24);
  ctx.lineWidth = 2;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.beginPath();
  traceSvgPath(ctx, d);
  ctx.stroke();
  ctx.restore();
}

/** 按可用宽度逐字换行（中文没有空格，只能这样切） */
function wrapText(ctx, text, maxW) {
  const lines = [];
  let cur = "";
  for (const ch of String(text)) {
    if (cur && ctx.measureText(cur + ch).width > maxW) {
      lines.push(cur);
      cur = ch;
    } else {
      cur += ch;
    }
  }
  if (cur) lines.push(cur);
  return lines;
}

/* ---------------- 与页面同口径的数据推导 ---------------- */

const WEEK_DAYS = ["一", "二", "三", "四", "五", "六", "日"];

/** "YYYY-MM-DD" → 周一=0 … 周日=6；本地时区构造，避免 UTC 偏移 */
function weekdayOf(dateStr) {
  const [y, mo, d] = String(dateStr).split("-").map(Number);
  return (new Date(y, mo - 1, d).getDay() + 6) % 7;
}

function trendToneOf(m) {
  const c = m.change;
  if (c == null || Math.abs(c) < 0.05) return "neutral";
  return c < 0 ? "good" : "warn";
}

function trendTextOf(m, hasWeight) {
  const c = m.change;
  if (c == null) return hasWeight ? "本周称重次数还不够" : "记录体重后查看趋势";
  if (Math.abs(c) < 0.05) return "这一周体重整体平稳";
  return c < 0 ? "这一周体重整体下降" : "这一周体重有所上升";
}

function briefOf(m, hasWeight) {
  const c = m.change;
  const latest = formatWeight(m.end_weight ?? m.start_weight);
  if (!hasWeight) return null;
  return {
    label1: "周初体重",
    value1: formatWeight(m.start_weight),
    label2: c == null ? "本周变化" : Math.abs(c) < 0.05 ? "本周持平" : c < 0 ? "本周减少" : "本周增加",
    value2: c == null ? latest : Math.abs(weightFromKg(c)).toFixed(1),
  };
}

function goalProgressOf(goal, m) {
  const current = m.end_weight ?? m.start_weight;
  if (!goal || goal.start_weight == null || goal.target_weight == null || current == null) return null;
  const start = Number(goal.start_weight);
  const target = Number(goal.target_weight);
  const now = Number(current);
  if (![start, target, now].every(Number.isFinite) || Math.abs(target - start) < 0.01) return null;
  const raw = target < start ? (start - now) / (start - target) : (now - start) / (target - start);
  return Math.max(0, Math.min(100, Math.round(raw * 100)));
}

function statTiles(m) {
  return [
    { label: "日均摄入", value: Number(m.avg_intake || 0).toLocaleString(), unit: "kcal", icon: "rice-bowl", color: C.iconFood },
    { label: "运动时长", value: Number(m.exercise_min || 0).toLocaleString(), unit: "分钟", icon: "run", color: C.iconExercise },
    { label: "日均步数", value: Number(m.avg_steps || 0).toLocaleString(), unit: "步", icon: "walk", color: C.iconExercise },
    { label: "日均饮水", value: Number(m.avg_water_ml || 0).toLocaleString(), unit: "ml", icon: "droplet", color: C.iconWater },
  ];
}

function aiTitleOf(m) {
  const c = m.change;
  if (c != null && c < -0.05) return "整体节奏稳定，减重方向正确";
  if (c != null && c > 0.05) return "本周略有波动，继续调整节奏";
  if ((m.record_days || 0) >= 5) return "记录保持稳定，继续积累变化";
  return "先保持记录，再逐步调整节奏";
}

function aiSummaryOf(report) {
  const r = report || {};
  const parts = [...(r.highlights || []), ...(r.improvements || [])].filter(Boolean).slice(0, 3);
  if (!parts.length) return "继续保持记录，稳定的节奏比短期波动更重要。";
  return parts.map((item) => String(item).replace(/[。；;]+$/, "")).join("；") + "。";
}

function aiTagsOf(m) {
  return [
    { text: Number(m.budget_hit_days || 0) >= 4 ? "饮食稳定" : "饮食待调整", color: "#0C6E4D", bg: "#F0FAF6" },
    { text: Number(m.exercise_count || 0) >= 3 ? "运动达标" : "运动待加强", color: "#5A87E7", bg: "#EDF4FE" },
    { text: Number(m.avg_steps || 0) >= 8000 ? "步数达标" : "步数待提升", color: "#D98B31", bg: "#FFF1E8" },
  ];
}

/**
 * 量出整张图的高度与各块坐标。ctx 只需能 measureText 即可。
 * goal：用户目标（画目标进度条），可为 null。
 */
export function buildLayout(ctx, report, hasAvatar = false, goal = null) {
  const m = report.metrics || {};
  const hasWeight = m.start_weight != null || m.end_weight != null;

  // 头部高度：头像 20~80 + 标题 96~126 + 日期 134~151，底部留 22px 给卡片悬浮区
  const HEADER_H = hasAvatar ? 192 : 188;
  const MAIN_OVERLAP = 22;
  const mainY = HEADER_H - MAIN_OVERLAP;

  // ---- 卡1：体重趋势
  const trendTitleY = mainY + 18;
  const trendNoteY = trendTitleY + 26;
  const chartX = PAD + 16;
  const chartW = INNER_W - 32;
  const chartY = trendNoteY + 22;
  const chartH = hasWeight ? 96 : 56;
  const axisY = chartY + chartH + 6;
  let cur = axisY + 14;
  const brief = briefOf(m, hasWeight);
  let briefY = 0;
  let briefH = 0;
  if (brief) {
    briefY = cur + 6;
    briefH = 60;
    cur = briefY + briefH;
  }
  const progress = goalProgressOf(goal, m);
  let goalY = 0;
  let goalH = 0;
  if (progress != null) {
    goalY = cur + 12;
    goalH = 42;
    cur = goalY + goalH;
  }
  const trendH = cur + 18 - mainY;
  const trendBottom = mainY + trendH;

  // ---- 卡2：本周数据（2×2 居中磁贴）
  const statsY = trendBottom + 12;
  const statsTitleY = statsY + 16;
  const tilesY = statsTitleY + 30;
  const tileH = 104;
  const tileGap = 10;
  const tileW = (INNER_W - 40 - tileGap) / 2;
  const statsH = tilesY - statsY + tileH * 2 + tileGap + 16;
  const statsBottom = statsY + statsH;

  // ---- 卡3：AI 周总结
  const aiY = statsBottom + 12;
  const aiTitleY = aiY + 16;
  const aiSubY = aiTitleY + 22;
  const panelX = PAD + 16;
  const panelW = INNER_W - 32;
  const panelY = aiSubY + 18;
  font(ctx, 12);
  const summaryLines = wrapText(ctx, aiSummaryOf(report), panelW - 24);
  const panelH = 24 + summaryLines.length * 19;
  const tagsY = panelY + panelH + 12;
  const tagH = 26;
  const aiH = tagsY + tagH + 16 - aiY;

  const footerY = aiY + aiH + 22;
  const height = footerY + 36;

  return {
    height,
    headerH: HEADER_H,
    hasAvatar,
    mainY,
    // 趋势卡
    trendH,
    trendTitleY,
    trendNoteY,
    chartX,
    chartY,
    chartW,
    chartH,
    axisY,
    brief,
    briefY,
    briefH,
    progress,
    goalY,
    goalH,
    goalTargetText: progress != null ? formatWeight(goal.target_weight) : "",
    trendTone: trendToneOf(m),
    trendText: trendTextOf(m, hasWeight),
    weight: { start: formatWeight(m.start_weight), end: formatWeight(m.end_weight ?? m.start_weight), change: m.change },
    // 数据卡
    statsY,
    statsTitleY,
    tilesY,
    tileW,
    tileH,
    tileGap,
    grid: statTiles(m),
    // AI 卡
    aiY,
    aiH,
    aiTitleY,
    aiSubY,
    panelX,
    panelY,
    panelW,
    panelH,
    summaryLines,
    tagsY,
    tagH,
    aiTitle: aiTitleOf(m),
    tags: aiTagsOf(m),
    rangeText: report.date_range_text || "",
  };
}

/** 圆形头像。没有头像时画半透明圆占位 */
function drawAvatar(ctx, img, cx, cy, r) {
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.closePath();
  ctx.clip();
  if (img && img.width) {
    const scale = Math.max((r * 2) / img.width, (r * 2) / img.height);
    const dw = img.width * scale;
    const dh = img.height * scale;
    ctx.drawImage(img, cx - dw / 2, cy - dh / 2, dw, dh);
  } else {
    ctx.fillStyle = alpha(T.surface, 0.24);
    ctx.fillRect(cx - r, cy - r, r * 2, r * 2);
  }
  ctx.restore();

  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.strokeStyle = alpha(T.surface, 0.7);
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();
}

/** 画头部装饰：两个柔和半透明白圆，破除纯渐变的单调 */
function drawHeroDecor(ctx, headerH) {
  ctx.save();
  ctx.globalAlpha = 0.1;
  ctx.beginPath();
  ctx.arc(CARD_W - 24, 12, 78, 0, Math.PI * 2);
  ctx.fillStyle = C.white;
  ctx.fill();
  ctx.restore();

  ctx.save();
  ctx.globalAlpha = 0.06;
  ctx.beginPath();
  ctx.arc(18, headerH + 8, 52, 0, Math.PI * 2);
  ctx.fillStyle = C.white;
  ctx.fill();
  ctx.restore();
}

/** 体重走势曲线：与页面 drawTrendChart 同款（贝塞尔平滑 + 渐变面积 + 白底绿点） */
function drawTrendCurve(ctx, pts, x, y, w, h) {
  if (!pts || pts.length < 2) return;
  const vals = pts.map((p) => weightFromKg(p.kg));
  const xs = pts.map((p) => x + (w * weekdayOf(p.date)) / 6);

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
  const padTop = 8;
  const ys = vals.map((v) => y + padTop + ((max - v) / (max - min)) * (h - padTop - 6));

  const n = vals.length;
  const STROKE = "#43A889"; // = tokens --color-weight

  // 两根横向网格线
  ctx.strokeStyle = C.line;
  ctx.lineWidth = 1;
  for (const gy of [y + h * 0.3, y + h * 0.66]) {
    ctx.beginPath();
    ctx.moveTo(x, gy);
    ctx.lineTo(x + w, gy);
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

  // 渐变面积
  tracePath();
  ctx.lineTo(xs[n - 1], y + h);
  ctx.lineTo(xs[0], y + h);
  ctx.closePath();
  const grad = ctx.createLinearGradient(0, y, 0, y + h);
  grad.addColorStop(0, "rgba(67, 168, 137, 0.22)");
  grad.addColorStop(1, "rgba(67, 168, 137, 0)");
  ctx.fillStyle = grad;
  ctx.fill();

  // 描边曲线
  tracePath();
  ctx.strokeStyle = STROKE;
  ctx.lineWidth = 2.5;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.stroke();

  // 数据点：白底绿描边
  for (let i = 0; i < n; i++) {
    ctx.beginPath();
    ctx.arc(xs[i], ys[i], 3, 0, Math.PI * 2);
    ctx.fillStyle = "#fff";
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = STROKE;
    ctx.stroke();
  }
}

/** 卡片白底 + 阴影 */
function drawCardBg(ctx, x, y, w, h) {
  ctx.save();
  ctx.shadowColor = alpha(T.ink, 0.08);
  ctx.shadowBlur = 16;
  ctx.shadowOffsetY = 4;
  fillRRect(ctx, x, y, w, h, 18, C.card);
  ctx.restore();
}

/** 按 layout 绘制整张图。调用前需已设好 canvas 尺寸与 dpr 缩放 */
export function drawCard(ctx, report, layout, avatarImg, icons = {}) {
  const m = report.metrics || {};
  ctx.textBaseline = "top";
  ctx.textAlign = "left";

  // ---------------- 背景
  ctx.fillStyle = C.bg;
  ctx.fillRect(0, 0, CARD_W, layout.height);

  // ---------------- 头部（Fresh Mint：白底墨色文字）
  ctx.fillStyle = C.card;
  ctx.fillRect(0, 0, CARD_W, layout.headerH);
  drawHeroDecor(ctx, layout.headerH);

  if (layout.hasAvatar) {
    const cx = CARD_W / 2;
    drawAvatar(ctx, avatarImg, cx, 50, 30);

    ctx.textAlign = "center";
    font(ctx, 24, true);
    ctx.fillStyle = C.ink;
    ctx.fillText("我的减肥周报", cx, 96);

    font(ctx, 13);
    ctx.fillStyle = C.ink3;
    ctx.fillText(layout.rangeText, cx, 134);
    ctx.textAlign = "left";
  } else {
    font(ctx, 28, true);
    ctx.fillStyle = C.ink;
    ctx.fillText("我的减肥周报", 24, 48);

    font(ctx, 13);
    ctx.fillStyle = C.ink3;
    ctx.fillText(layout.rangeText, 24, 86);
  }

  const contentX = PAD + 20;
  const contentW = INNER_W - 40;
  const rightX = PAD + INNER_W - 20;

  // ---------------- 卡1：体重趋势
  drawCardBg(ctx, PAD, layout.mainY, INNER_W, layout.trendH);

  font(ctx, 15, true);
  ctx.fillStyle = C.ink;
  ctx.fillText("体重趋势", contentX, layout.trendTitleY);

  if (layout.weight.end != null && layout.weight.end !== "") {
    font(ctx, 10);
    ctx.fillStyle = C.ink3;
    ctx.textAlign = "right";
    ctx.fillText("当前体重", rightX, layout.trendTitleY + 1);
    font(ctx, 12);
    const unitW = ctx.measureText(weightUnitLabel.value).width;
    font(ctx, 26, true);
    ctx.fillStyle = C.ink;
    ctx.fillText(layout.weight.end, rightX - unitW - 4, layout.trendTitleY + 12);
    font(ctx, 12);
    ctx.fillStyle = C.ink2;
    ctx.fillText(weightUnitLabel.value, rightX, layout.trendTitleY + 26);
    ctx.textAlign = "left";
  }

  // 趋势说明（颜色与页面 trend-note 一致）
  const change = layout.weight.change;
  const tone = layout.trendTone;
  const toneColor = tone === "good" ? C.brand : tone === "warn" ? C.red : C.ink2;
  const arrow = change != null && Math.abs(change) >= 0.05 ? (change < 0 ? "↓ " : "↑ ") : "";
  font(ctx, 12);
  ctx.fillStyle = toneColor;
  ctx.fillText(`${arrow}${layout.trendText}`, contentX, layout.trendNoteY);

  // 曲线（真实每日数据；不足两点画占位提示）
  const pts = report.weight_points || [];
  if (pts.length >= 2) {
    drawTrendCurve(ctx, pts, layout.chartX, layout.chartY, layout.chartW, layout.chartH);
  } else {
    font(ctx, 12);
    ctx.fillStyle = C.ink3;
    ctx.textAlign = "center";
    ctx.fillText("本周还没有记录体重", CARD_W / 2, layout.chartY + layout.chartH / 2 - 6);
    ctx.textAlign = "left";
  }

  // 星期轴
  font(ctx, 10);
  ctx.fillStyle = C.ink3;
  ctx.textAlign = "center";
  for (let i = 0; i < 7; i++) {
    ctx.fillText(WEEK_DAYS[i], layout.chartX + (layout.chartW * i) / 6, layout.axisY);
  }
  ctx.textAlign = "left";

  // 周初体重 / 本周变化 两栏
  if (layout.brief) {
    const pw = (contentW - 12) / 2;
    const b = layout.brief;
    const toneColor2 = tone === "good" ? C.brand : tone === "warn" ? C.red : C.ink;
    [
      { x: contentX, label: b.label1, value: b.value1, color: C.ink },
      { x: contentX + pw + 12, label: b.label2, value: b.value2, color: toneColor2 },
    ].forEach((col) => {
      fillRRect(ctx, col.x, layout.briefY, pw, layout.briefH, 12, C.bg);
      font(ctx, 10);
      ctx.fillStyle = C.ink3;
      ctx.fillText(col.label, col.x + 14, layout.briefY + 12);
      font(ctx, 18, true);
      ctx.fillStyle = col.color;
      ctx.fillText(col.value, col.x + 14, layout.briefY + 30);
      font(ctx, 10);
      ctx.fillStyle = C.ink3;
      ctx.fillText(weightUnitLabel.value, col.x + 14 + ctx.measureText(col.value).width + 4, layout.briefY + 38);
    });
  }

  // 目标进度条
  if (layout.progress != null) {
    font(ctx, 11);
    ctx.fillStyle = C.ink2;
    ctx.fillText(`目标 ${layout.goalTargetText} ${weightUnitLabel.value}`, contentX, layout.goalY + 2);
    ctx.textAlign = "right";
    font(ctx, 11, true);
    ctx.fillText(`${layout.progress}%`, rightX, layout.goalY + 2);
    ctx.textAlign = "left";

    fillRRect(ctx, contentX, layout.goalY + 20, contentW, 8, 4, C.line);
    if (layout.progress > 0) {
      const g = ctx.createLinearGradient(contentX, 0, contentX + contentW, 0);
      g.addColorStop(0, C.brand);
      g.addColorStop(1, C.brand400);
      fillRRect(ctx, contentX, layout.goalY + 20, (contentW * layout.progress) / 100, 8, 4, g);
    }
  }

  // ---------------- 卡2：本周数据（2×2 居中磁贴）
  drawCardBg(ctx, PAD, layout.statsY, INNER_W, layout.statsH);

  font(ctx, 15, true);
  ctx.fillStyle = C.ink;
  ctx.fillText("本周数据", contentX, layout.statsTitleY);
  font(ctx, 10);
  ctx.fillStyle = C.ink3;
  ctx.textAlign = "right";
  ctx.fillText("4 项核心记录", rightX, layout.statsTitleY + 4);
  ctx.textAlign = "left";

  layout.grid.forEach((cell, i) => {
    const gx = contentX + (i % 2) * (layout.tileW + layout.tileGap);
    const gy = layout.tilesY + Math.floor(i / 2) * (layout.tileH + layout.tileGap);
    fillRRect(ctx, gx, gy, layout.tileW, layout.tileH, 14, C.bg);

    const cxT = gx + layout.tileW / 2;
    drawVectorIcon(ctx, cell.icon, cxT - 10, gy + 14, 20, cell.color);

    font(ctx, 11);
    ctx.fillStyle = C.ink2;
    ctx.textAlign = "center";
    ctx.fillText(cell.label, cxT, gy + 42);

    font(ctx, 20, true);
    const vw = ctx.measureText(cell.value).width;
    font(ctx, 11);
    const uw = ctx.measureText(cell.unit).width;
    const total = vw + 4 + uw;
    font(ctx, 20, true);
    ctx.fillStyle = C.ink;
    ctx.fillText(cell.value, cxT - total / 2, gy + 62);
    font(ctx, 11);
    ctx.fillStyle = C.ink3;
    ctx.fillText(cell.unit, cxT - total / 2 + vw + 4, gy + 70);
    ctx.textAlign = "left";
  });

  // ---------------- 卡3：AI 周总结
  drawCardBg(ctx, PAD, layout.aiY, INNER_W, layout.aiH);

  font(ctx, 14, true);
  ctx.fillStyle = C.ink;
  ctx.fillText(layout.aiTitle, contentX, layout.aiTitleY);
  font(ctx, 10);
  ctx.fillStyle = C.ink3;
  ctx.fillText("根据本周体重、饮食、运动和步数综合生成", contentX, layout.aiSubY);

  fillRRect(ctx, layout.panelX, layout.panelY, layout.panelW, layout.panelH, 12, C.brandPale);
  font(ctx, 12);
  ctx.fillStyle = C.ink2;
  layout.summaryLines.forEach((line, i) => {
    ctx.fillText(line, layout.panelX + 12, layout.panelY + 12 + i * 19);
  });

  // 标签胶囊
  let tagX = layout.panelX;
  layout.tags.forEach((tag) => {
    font(ctx, 11, true);
    const tw = ctx.measureText(tag.text).width;
    fillRRect(ctx, tagX, layout.tagsY, tw + 24, layout.tagH, 13, tag.bg);
    ctx.fillStyle = tag.color;
    ctx.textAlign = "center";
    ctx.fillText(tag.text, tagX + (tw + 24) / 2, layout.tagsY + 7);
    ctx.textAlign = "left";
    tagX += tw + 24 + 10;
  });

  // ---------------- 页脚
  font(ctx, 12);
  ctx.fillStyle = C.ink4;
  ctx.textAlign = "center";
  ctx.fillText("记录不间断，变化看得见", CARD_W / 2, layout.footerY);
  ctx.textAlign = "left";
}
