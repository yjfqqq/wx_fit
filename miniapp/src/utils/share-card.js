import { formatWeight, weightFromKg, weightUnitLabel } from "@/utils/weight-unit";
import T, { alpha } from "@/styles/tokens";

/**
 * 周报分享图绘制（Canvas 2D，微信小程序）
 *
 * v2 设计要点：
 * - 头部加高到 176px，标题与头像之间留出 16px 呼吸距离
 * - 主卡体重主数字放大到 40px bold，主次层级更清晰
 * - 2×2 数据格改为「彩色圆角方块 + 图标 + 数字 + 标签」组合，扫读更快
 * - 点评块头部用「实心彩色圆 + 白色图标」与数据格视觉呼应
 * - 下周目标改为编号圆点，强化「待办」结构感
 * - v3：图标统一跟随项目的图标库 Tabler Icons（与 scripts/gen_icons.py 同源）；
 *   PNG 加载失败时不再留白，改用内嵌的 Tabler 官方路径数据在 canvas 上现画（见 drawVectorIcon）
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
  brand400: T.brand400,
  ink: T.ink,
  ink2: T.ink2,
  ink3: T.ink3,
  ink4: T.ink3, // 弱化标签用
  bg: T.bg,
  surface2: T.surface2, // 中性浅灰（运动格）
  card: T.surface,
  line: T.line,
  red: T.danger,
  redTint: T.dangerTint,
  amber: T.warn,
  amberTint: T.warnTint,
  blue: T.iconExercise,
  blueTint: T.iconExerciseBg,
  white: T.onBrand,
  // 功能图标色（只用于图标与极小状态点）
  iconWeight: T.iconWeight,
  iconFood: T.iconFood,
  iconExercise: T.iconExercise,
  iconWater: T.iconWater,
  iconAi: T.iconAi,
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

// 矢量兜底图标：PNG 加载失败时用 canvas 现画，保证图标永远可见
// 项目图标统一用 Tabler Icons（scripts/gen_icons.py 从 api.iconify.design/tabler 取 SVG），
// 这里直接内嵌 Tabler 官方路径数据，24 视框 / 描边 2 / 圆角端点，与 PNG 同源同形。
const TABLER_PATHS = {
  "calendar-week":
    "M4 7a2 2 0 0 1 2 -2h12a2 2 0 0 1 2 2v12a2 2 0 0 1 -2 2h-12a2 2 0 0 1 -2 -2v-12z M16 3v4 M8 3v4 M4 11h16 M8 14v4 M12 14v4 M16 14v4",
  flame:
    "M12 12c2 -2.96 0 -7 -1 -8c0 3.038 -1.773 4.741 -3 6c-1.226 1.26 -2 3.24 -2 5a6 6 0 1 0 12 0c0 -1.532 -1.056 -3.94 -2 -5c-1.786 3 -2.791 3 -4 2z",
  run: "M13 4m-1 0a1 1 0 1 0 2 0a1 1 0 1 0 -2 0 M4 17l5 1l.75 -1.5 M15 21l0 -4l-4 -3l1 -6 M7 12l0 -3l5 -1l3 3l3 1",
  bolt: "M13 3l0 7l6 0l-8 11l0 -7l-6 0l8 -11",
  trophy:
    "M8 21l8 0 M12 17l0 4 M7 4l10 0 M17 4v8a5 5 0 0 1 -10 0v-8 M5 9m-2 0a2 2 0 1 0 4 0a2 2 0 1 0 -4 0 M19 9m-2 0a2 2 0 1 0 4 0a2 2 0 1 0 -4 0",
  "alert-triangle":
    "M12 9v4 M10.363 3.591l-8.106 13.534a1.914 1.914 0 0 0 1.636 2.871h16.214a1.914 1.914 0 0 0 1.636 -2.87l-8.106 -13.536a1.914 1.914 0 0 0 -3.274 0z M12 16h.01",
  target:
    "M12 12m-1 0a1 1 0 1 0 2 0a1 1 0 1 0 -2 0 M12 12m-5 0a5 5 0 1 0 10 0a5 5 0 1 0 -10 0 M12 12m-9 0a9 9 0 1 0 18 0a9 9 0 1 0 -18 0",
  "arrow-right": "M5 12l14 0 M13 18l6 -6 M13 6l6 6",
};

// 兜底描边色：与各数据格 PNG 图标的取色保持一致
const V_ICON_COLORS = {
  "calendar-week": C.brand,
  flame: C.iconFood,
  run: C.blue,
  bolt: C.ink2,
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
  const vy = (-y1p - cyp) / ryp;
  let theta1 = Math.atan2(uy, ux);
  let dTheta = Math.atan2(ux * vy - uy * vx, ux * vx + uy * vy);
  if (!fs && dTheta > 0) dTheta -= Math.PI * 2;
  if (fs && dTheta < 0) dTheta += Math.PI * 2;
  // rx === ry 且无旋转时走 arc，兼容性比 ellipse 更稳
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
  let pcx = 0;
  let pcy = 0;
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
            ctx.lineTo(nx, ny); // M 后跟多组坐标 = 隐式 lineto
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
          ctx.lineTo(nx, y);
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
          pcx = x2;
          pcy = y2;
          x = nx;
          y = ny;
          break;
        }
        case "S": {
          const x2 = n() + (rel ? x : 0);
          const y2 = n() + (rel ? y : 0);
          const nx = n() + (rel ? x : 0);
          const ny = n() + (rel ? y : 0);
          ctx.bezierCurveTo(2 * x - pcx, 2 * y - pcy, x2, y2, nx, ny);
          pcx = x2;
          pcy = y2;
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
          pcx = qx;
          pcy = qy;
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

/** 2×2 数据格配置：图标名 + 浅底色 + 标签文字 */
function gridItems(m) {
  return [
    {
      value: String(m.streak_days || 0),
      unit: "天",
      label: "连续记录",
      icon: "calendar-week",
      tint: C.brandTint,
    },
    {
      value: String(m.avg_intake || 0),
      unit: "kcal",
      label: "平均摄入",
      icon: "flame",
      tint: C.amberTint,
    },
    {
      value: String(m.avg_steps || 0),
      unit: "步",
      label: "平均步数",
      icon: "run",
      tint: C.blueTint,
    },
    {
      value: String(m.exercise_count || 0),
      unit: "次",
      label: m.exercise_min ? `运动 · ${m.exercise_min} 分钟` : "运动",
      icon: "bolt",
      tint: C.surface2,
    },
  ];
}

function blockDefs(report) {
  return [
    {
      type: "good",
      title: "本周做得最好",
      tint: C.brandTint,
      color: C.brand,
      icon: "trophy",
      items: report.highlights || [],
      numbered: false,
    },
    {
      type: "warn",
      title: "可以改进",
      tint: C.amberTint,
      color: C.amber,
      icon: "alert-triangle",
      items: report.improvements || [],
      numbered: false,
    },
    {
      type: "goal",
      title: "下周目标",
      tint: C.blueTint,
      color: C.blue,
      icon: "target",
      items: report.next_goals || [],
      numbered: true,
    },
  ].filter((b) => b.items.length);
}

/**
 * 量出整张图的高度与各块坐标。ctx 只需能 measureText 即可。
 */
export function buildLayout(ctx, report, hasAvatar = false) {
  const m = report.metrics || {};
  // 头部高度：头像 20~80 + 标题 96~126 + 日期 134~151，底部留 41px 给主卡悬浮区
  const HEADER_H = hasAvatar ? 192 : 188;

  // 主卡上浮量。22 是经过权衡的值：再小就丢了卡片浮在渐变上的层次感，
  // 再大日期就会被 card 顶边压住（v2 初版用 28，日期底部 151 距卡片顶 148 只剩 -3px）
  const MAIN_OVERLAP = 22;
  const mainY = HEADER_H - MAIN_OVERLAP;
  // 体型行（体脂 / 腰围）：有数据才画，主卡相应加高一行
  const body = [];
  if (m.body_fat != null) {
    body.push({
      label: "体脂率",
      value: Number(m.body_fat).toFixed(1),
      unit: "%",
      change: m.body_fat_change,
    });
  }
  if (m.waist_cm != null) {
    body.push({
      label: "腰围",
      value: Number(m.waist_cm).toFixed(1),
      unit: "cm",
      change: m.waist_change,
    });
  }
  const bodyH = body.length ? 30 : 0;
  // 主卡高度：顶距 20 + 标签行 22 + 体重行 50 + [体型行 30] + 分割区 40 + 2×44 网格 + 底距 20
  const mainH = 250 + bodyH;

  // 各点评块
  const blocks = [];
  let by = mainY + mainH + 14 + 16; // 点评卡上边距 14，块内上边距 16
  const bwid = INNER_W - 32;
  const textW = bwid - 28;

  for (const def of blockDefs(report)) {
    font(ctx, 13);
    const lines = [];
    def.items.forEach((it) => wrapText(ctx, it, textW).forEach((l) => lines.push(l)));
    // 块内：上 14 + 标题行 18 + 标题下间距 8 + 内容行(itemH=22 编号 / 19 普通) + 下 14
    const itemH = def.numbered ? 22 : 19;
    const itemsCount = def.numbered ? def.items.length : lines.length;
    const h = 14 + 18 + 8 + itemsCount * itemH + 14;
    blocks.push({ ...def, x: PAD + 16, y: by, w: bwid, h, lines });
    by += h + 10;
  }

  const adviceY = mainY + mainH + 14;
  // by 末尾多加了 10 的块间距，减掉后再补卡内下边距 16
  const adviceH = blocks.length ? by - 10 + 16 - adviceY : 0;

  const footerY = (blocks.length ? adviceY + adviceH : mainY + mainH) + 24;
  const height = footerY + 36;

  return {
    height,
    headerH: HEADER_H,
    hasAvatar,
    mainY,
    mainH,
    adviceY,
    adviceH,
    blocks,
    footerY,
    weight: { start: formatWeight(m.start_weight), end: formatWeight(m.end_weight), change: m.change },
    body,
    bodyH,
    grid: gridItems(m),
    rangeText: report.date_range_text || "",
  };
}

/** 圆形头像。没有头像时画半透明圆 + 用户剪影占位（不出现名称） */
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

  // 白色描边，把头像从渐变背景里托出来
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

/** 按 layout 绘制整张图。调用前需已设好 canvas 尺寸与 dpr 缩放 */
export function drawCard(ctx, report, layout, avatarImg, icons = {}) {
  const m = report.metrics || {};
  ctx.textBaseline = "top";
  ctx.textAlign = "left";

  // ---------------- 背景
  ctx.fillStyle = C.bg;
  ctx.fillRect(0, 0, CARD_W, layout.height);

  // ---------------- 头部（Fresh Mint：白底墨色文字）
  const g = ctx.createLinearGradient(0, 0, CARD_W, layout.headerH);
  g.addColorStop(0, C.card);
  g.addColorStop(1, C.card);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, CARD_W, layout.headerH);

  // 装饰圆
  drawHeroDecor(ctx, layout.headerH);

  if (layout.hasAvatar) {
    // 有头像：头像在上，标题/日期居中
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
    // 无头像：左对齐紧凑版式
    font(ctx, 28, true);
    ctx.fillStyle = C.ink;
    ctx.fillText("我的减肥周报", 24, 48);

    font(ctx, 13);
    ctx.fillStyle = C.ink3;
    ctx.fillText(layout.rangeText, 24, 86);
  }

  // ---------------- 主卡
  ctx.save();
  ctx.shadowColor = alpha(T.ink, 0.14);
  ctx.shadowBlur = 20;
  ctx.shadowOffsetY = 4;
  fillRRect(ctx, PAD, layout.mainY, INNER_W, layout.mainH, 18, C.card);
  ctx.restore();

  const cx = PAD + 20;
  let y = layout.mainY + 20;

  // 标签 + 变化胶囊
  font(ctx, 13);
  ctx.fillStyle = C.ink3;
  ctx.fillText("本周体重", cx, y + 2);

  const change = layout.weight.change;
  if (change != null) {
    const flat = Math.abs(change) < 0.05;
    const down = change < 0;
    const arrow = flat ? "" : down ? "↓" : "↑";
    const txt = flat ? "持平" : `${arrow} ${Math.abs(weightFromKg(change)).toFixed(1)} ${weightUnitLabel.value}`;
    font(ctx, 13, true);
    const bw = ctx.measureText(txt).width + 24;
    const bh = 24;
    const bx = PAD + INNER_W - 20 - bw;
    const by2 = y - 1;
    fillRRect(ctx, bx, by2, bw, bh, 12, flat ? C.bg : down ? C.brandTint : C.surface2);
    ctx.fillStyle = flat ? C.ink3 : down ? C.brand : C.ink3;
    ctx.textAlign = "center";
    ctx.fillText(txt, bx + bw / 2, by2 + 5);
    ctx.textAlign = "left";
  }

  // 体重数字（主数字 40px bold，起点数字 18px 灰）
  y += 30;
  const rowBase = y + 14;
  font(ctx, 18);
  ctx.fillStyle = C.ink3;
  ctx.fillText(layout.weight.start, cx, rowBase + 12);
  const w1 = ctx.measureText(layout.weight.start).width;

  const arrowX = cx + w1 + 8;
  if (icons.arrow) {
    ctx.drawImage(icons.arrow, arrowX, rowBase + 14, 16, 16);
  } else {
    drawVectorIcon(ctx, "arrow-right", arrowX, rowBase + 14, 16, C.ink3);
  }
  const w2 = 16;

  font(ctx, 40, true);
  ctx.fillStyle = C.ink;
  ctx.fillText(layout.weight.end, cx + w1 + 8 + w2 + 8, rowBase);
  const w3 = ctx.measureText(layout.weight.end).width;

  font(ctx, 14);
  ctx.fillStyle = C.ink3;
  ctx.fillText(weightUnitLabel.value, cx + w1 + 8 + w2 + 8 + w3 + 6, rowBase + 22);

  // 体型行：体脂 / 腰围（有数据才有，两列并排）
  if (layout.body && layout.body.length) {
    const colW = (INNER_W - 40) / 2;
    const bodyY = layout.mainY + 110;
    let bx = cx;
    layout.body.forEach((c) => {
      font(ctx, 11);
      ctx.fillStyle = C.ink4;
      ctx.fillText(c.label, bx, bodyY + 3);
      const lw = ctx.measureText(c.label).width;

      font(ctx, 15, true);
      ctx.fillStyle = C.ink;
      ctx.fillText(c.value, bx + lw + 6, bodyY - 2);
      const vw = ctx.measureText(c.value).width;

      font(ctx, 10);
      ctx.fillStyle = C.ink4;
      ctx.fillText(c.unit, bx + lw + 6 + vw + 2, bodyY + 4);
      const uw = ctx.measureText(c.unit).width;

      const chg = c.change;
      if (chg != null && Math.abs(chg) >= 0.05) {
        font(ctx, 10, true);
        ctx.fillStyle = chg < 0 ? C.brand : C.ink3;
        ctx.fillText(
          `${chg < 0 ? "↓" : "↑"}${Math.abs(chg).toFixed(1)}`,
          bx + lw + 6 + vw + 2 + uw + 6,
          bodyY + 4
        );
      }
      bx += colW;
    });
  }

  // 分隔线（有体型行时整体下移一行）
  y = layout.mainY + 122 + layout.bodyH;
  ctx.fillStyle = C.line;
  ctx.fillRect(cx, y, INNER_W - 40, 1);

  // ---------------- 2×2 数据格（图标方块 + 数字 + 标签）
  let gy = y + 18;
  const cellW = (INNER_W - 40) / 2;
  const iconBox = 30;
  const iconInner = 18;

  layout.grid.forEach((cell, i) => {
    const gx = cx + (i % 2) * cellW;
    const cellY = gy + Math.floor(i / 2) * 46;

    // 彩色圆角方块 + 图标（PNG 失败时用同色系矢量兜底）
    fillRRect(ctx, gx, cellY, iconBox, iconBox, 8, cell.tint);
    if (icons[cell.icon]) {
      const off = (iconBox - iconInner) / 2;
      ctx.drawImage(icons[cell.icon], gx + off, cellY + off, iconInner, iconInner);
    } else {
      const off = (iconBox - iconInner) / 2;
      drawVectorIcon(
        ctx,
        cell.icon,
        gx + off,
        cellY + off,
        iconInner,
        V_ICON_COLORS[cell.icon] || C.brand
      );
    }

    // 数字 + 单位
    const tx = gx + iconBox + 10;
    const ty = cellY + 1;
    font(ctx, 17, true);
    ctx.fillStyle = C.ink;
    ctx.fillText(cell.value, tx, ty);
    const vw = ctx.measureText(cell.value).width;

    font(ctx, 10);
    ctx.fillStyle = C.ink4;
    ctx.fillText(cell.unit, tx + vw + 3, ty + 7);

    // 标签
    font(ctx, 10);
    ctx.fillStyle = C.ink3;
    ctx.fillText(cell.label, tx, ty + 22);
  });

  // ---------------- 点评卡
  if (layout.blocks.length) {
    ctx.save();
    ctx.shadowColor = alpha(T.ink, 0.08);
    ctx.shadowBlur = 14;
    ctx.shadowOffsetY = 3;
    fillRRect(ctx, PAD, layout.adviceY, INNER_W, layout.adviceH, 18, C.card);
    ctx.restore();

    layout.blocks.forEach((b) => {
      fillRRect(ctx, b.x, b.y, b.w, b.h, 12, b.tint);

      // 头部：实心彩色圆 + 白色图标 + 标题
      const iconCx = b.x + 14 + 11;
      const iconCy = b.y + 14 + 11;
      fillCircle(ctx, iconCx, iconCy, 11, b.color);
      if (icons[b.icon + "_white"]) {
        ctx.drawImage(icons[b.icon + "_white"], iconCx - 7, iconCy - 7, 14, 14);
      } else {
        // 兜底：先原色图标，再不行就现画白色矢量
        if (icons[b.icon]) {
          ctx.drawImage(icons[b.icon], iconCx - 7, iconCy - 7, 14, 14);
        } else {
          drawVectorIcon(ctx, b.icon, iconCx - 7, iconCy - 7, 14, C.white);
        }
      }

      font(ctx, 13, true);
      ctx.fillStyle = b.color;
      ctx.fillText(b.title, b.x + 14 + 30, b.y + 15);

      // 内容
      if (b.numbered) {
        b.items.forEach((item, i) => {
          const itemY = b.y + 14 + 24 + i * 22;
          // 编号圆点
          const numCx = b.x + 14 + 9;
          const numCy = itemY + 8;
          fillCircle(ctx, numCx, numCy, 8, b.color);
          font(ctx, 10, true);
          ctx.fillStyle = C.white;
          ctx.textAlign = "center";
          ctx.fillText(String(i + 1), numCx, numCy - 5);
          ctx.textAlign = "left";

          font(ctx, 13);
          ctx.fillStyle = C.ink2;
          ctx.fillText(item, b.x + 14 + 24, itemY + 2);
        });
      } else {
        font(ctx, 13);
        ctx.fillStyle = C.ink2;
        b.lines.forEach((line, i) => {
          ctx.fillText(line, b.x + 14, b.y + 14 + 24 + i * 19);
        });
      }
    });
  }

  // ---------------- 页脚
  font(ctx, 12);
  ctx.fillStyle = C.ink4;
  ctx.textAlign = "center";
  ctx.fillText("记录不间断，变化看得见", CARD_W / 2, layout.footerY);
  ctx.textAlign = "left";

  // 体重为空时补一句提示
  if (m.start_weight == null && m.end_weight == null) {
    font(ctx, 12);
    ctx.fillStyle = C.ink3;
    ctx.textAlign = "center";
    ctx.fillText("本周还没有记录体重", CARD_W / 2, layout.mainY + 80);
    ctx.textAlign = "left";
  }
}
