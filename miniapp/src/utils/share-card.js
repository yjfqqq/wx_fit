/**
 * 周报分享图绘制（Canvas 2D，微信小程序）
 *
 * 画布按 375 逻辑宽排版，调用方负责按 dpr 放大。
 * 分两步：buildLayout() 先量文本算出总高，drawCard() 再按布局画——
 * 因为改 canvas.height 会重置变换，必须在布局定稿后再定尺寸。
 */

export const CARD_W = 375;
const PAD = 16;
const INNER_W = CARD_W - PAD * 2; // 343

// 与 App.vue「静水」设计令牌保持一致
const C = {
  brand: "#06794c",
  brandDeep: "#04603b",
  brandTint: "#def3e7",
  ink: "#0f2419",
  ink2: "#3d5a4c",
  ink3: "#5a7568",
  bg: "#f6f8f7",
  card: "#ffffff",
  line: "#e1e8e4",
  red: "#a8322a",
  redTint: "#fdecea",
  amber: "#8a5a00",
  amberTint: "#fff4dc",
  blue: "#2a6a9e",
  blueTint: "#e5f0fa",
  white: "#ffffff",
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

function fmtWeight(v) {
  return v == null ? "--" : Number(v).toFixed(1);
}

/** 主卡里的 4 个指标格 */
function gridItems(m) {
  return [
    { value: String(m.streak_days || 0), unit: "天", label: "连续记录" },
    { value: String(m.avg_intake || 0), unit: "kcal", label: "平均摄入" },
    { value: String(m.avg_steps || 0), unit: "步", label: "平均步数" },
    {
      value: String(m.exercise_count || 0),
      unit: "次",
      label: m.exercise_min ? `运动 · ${m.exercise_min} 分钟` : "运动",
    },
  ];
}

function blockDefs(report) {
  return [
    { type: "good", title: "本周做得最好", tint: C.brandTint, color: C.brand, items: report.highlights || [] },
    { type: "warn", title: "可以改进", tint: C.amberTint, color: C.amber, items: report.improvements || [] },
    { type: "goal", title: "下周目标", tint: C.blueTint, color: C.blue, items: report.next_goals || [] },
  ].filter((b) => b.items.length);
}

/**
 * 量出整张图的高度与各块坐标。ctx 只需能 measureText 即可。
 */
export function buildLayout(ctx, report, hasAvatar = false) {
  const m = report.metrics || {};
  // 有头像时头部改成「头像 + 标题 + 日期」的居中版式，需要更高
  const HEADER_H = hasAvatar ? 150 : 148;

  // ---- 主卡（高度固定：标签 + 体重行 + 分隔线 + 2×2 网格），悬浮在头部之上 36
  const mainY = HEADER_H - 36;
  const mainH = 243;

  // ---- 各点评块
  const blocks = [];
  let by = mainY + mainH + 14 + 16; // 点评卡内上边距
  const bwid = INNER_W - 32; // 块宽
  const textW = bwid - 28; // 块内文字可用宽

  for (const def of blockDefs(report)) {
    font(ctx, 13);
    const lines = [];
    def.items.forEach((it) => wrapText(ctx, it, textW).forEach((l) => lines.push(l)));
    const h = 14 + 18 + 6 + lines.length * 19 + 14;
    blocks.push({ ...def, x: PAD + 16, y: by, w: bwid, h, lines });
    by += h + 10;
  }

  const adviceY = mainY + mainH + 14;
  // by 末尾多加了 10 的块间距，减掉后再补卡内下边距 16
  const adviceH = blocks.length ? by - 10 + 16 - adviceY : 0;

  const footerY = (blocks.length ? adviceY + adviceH : mainY + mainH) + 26;
  const height = footerY + 40;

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
    weight: { start: fmtWeight(m.start_weight), end: fmtWeight(m.end_weight), change: m.change },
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
    // cover 方式铺满：按长边缩放后居中裁掉多余部分
    const scale = Math.max((r * 2) / img.width, (r * 2) / img.height);
    const dw = img.width * scale;
    const dh = img.height * scale;
    ctx.drawImage(img, cx - dw / 2, cy - dh / 2, dw, dh);
  } else {
    ctx.fillStyle = "rgba(255,255,255,0.24)";
    ctx.fillRect(cx - r, cy - r, r * 2, r * 2);
  }
  ctx.restore();

  // 白色描边，把头像从渐变背景里托出来
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.strokeStyle = "rgba(255,255,255,0.7)";
  ctx.lineWidth = 2;
  ctx.stroke();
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

  // ---------------- 头部渐变
  const g = ctx.createLinearGradient(0, 0, CARD_W, layout.headerH);
  g.addColorStop(0, "#078157");
  g.addColorStop(1, "#04603b");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, CARD_W, layout.headerH);
  // 装饰圆
  ctx.save();
  ctx.globalAlpha = 0.1;
  ctx.beginPath();
  ctx.arc(CARD_W - 30, 6, 78, 0, Math.PI * 2);
  ctx.fillStyle = C.white;
  ctx.fill();
  ctx.restore();

  if (layout.hasAvatar) {
    // ---------- 有头像：头像在上，标题/日期/昵称依次居中 ----------
    const cx = CARD_W / 2;
    drawAvatar(ctx, avatarImg, cx, 46, 30);

    ctx.textAlign = "center";
    font(ctx, 22, true);
    ctx.fillStyle = C.white;
    ctx.fillText("我的减肥周报", cx, 86);

    font(ctx, 13);
    ctx.fillStyle = "rgba(255,255,255,0.88)";
    ctx.fillText(layout.rangeText, cx, 118);
    ctx.textAlign = "left";
  } else {
    // ---------- 无头像：左对齐紧凑版式，昵称放右上角胶囊 ----------
    font(ctx, 26, true);
    ctx.fillStyle = C.white;
    ctx.fillText("我的减肥周报", 24, 42);

    font(ctx, 13);
    ctx.fillStyle = "rgba(255,255,255,0.88)";
    ctx.fillText(layout.rangeText, 24, 78);
  }

  // ---------------- 主卡
  ctx.save();
  ctx.shadowColor = "rgba(15,36,25,0.12)";
  ctx.shadowBlur = 16;
  ctx.shadowOffsetY = 4;
  fillRRect(ctx, PAD, layout.mainY, INNER_W, layout.mainH, 18, C.card);
  ctx.restore();

  const cx = PAD + 20;
  let y = layout.mainY + 20;

  font(ctx, 12);
  ctx.fillStyle = C.ink3;
  ctx.fillText("本周体重", cx, y);

  // 变化胶囊
  const change = layout.weight.change;
  if (change != null) {
    const flat = Math.abs(change) < 0.05;
    const down = change < 0;
    const txt = flat ? "持平" : `${down ? "减少" : "增加"} ${Math.abs(change).toFixed(1)} kg`;
    font(ctx, 13, true);
    const bw = ctx.measureText(txt).width + 22;
    const bx = PAD + INNER_W - 20 - bw;
    fillRRect(ctx, bx, y - 3, bw, 24, 12, flat ? C.bg : down ? C.brandTint : C.redTint);
    ctx.fillStyle = flat ? C.ink3 : down ? C.brand : C.red;
    ctx.textAlign = "center";
    ctx.fillText(txt, bx + bw / 2, y + 2);
    ctx.textAlign = "left";
  }

  // 体重数字
  y += 26;
  const rowBase = y + 12;
  font(ctx, 19);
  ctx.fillStyle = C.ink3;
  ctx.fillText(layout.weight.start, cx, rowBase);
  const w1 = ctx.measureText(layout.weight.start).width;

  const arrowX = cx + w1 + 8;
  if (icons.arrow) ctx.drawImage(icons.arrow, arrowX, rowBase + 1, 18, 18);
  const w2 = 18;

  font(ctx, 32, true);
  ctx.fillStyle = C.ink;
  ctx.fillText(layout.weight.end, cx + w1 + 8 + w2 + 8, rowBase - 6);
  const w3 = ctx.measureText(layout.weight.end).width;

  font(ctx, 13);
  ctx.fillStyle = C.ink3;
  ctx.fillText("kg", cx + w1 + 8 + w2 + 8 + w3 + 6, rowBase + 10);

  // 分隔线
  y = layout.mainY + 108;
  ctx.fillStyle = C.line;
  ctx.fillRect(cx, y, INNER_W - 40, 1);

  // ---------------- 2×2 网格
  let gy = y + 18;
  const cellW = (INNER_W - 40) / 2;
  layout.grid.forEach((cell, i) => {
    const gx = cx + (i % 2) * cellW;
    const cellY = gy + Math.floor(i / 2) * 50;

    font(ctx, 17, true);
    ctx.fillStyle = C.ink;
    ctx.fillText(cell.value, gx, cellY);
    const vw = ctx.measureText(cell.value).width;

    font(ctx, 11);
    ctx.fillStyle = C.ink3;
    ctx.fillText(cell.unit, gx + vw + 4, cellY + 6);

    font(ctx, 11);
    ctx.fillStyle = C.ink3;
    ctx.fillText(cell.label, gx, cellY + 24);
  });

  // ---------------- 点评卡
  if (layout.blocks.length) {
    ctx.save();
    ctx.shadowColor = "rgba(15,36,25,0.08)";
    ctx.shadowBlur = 12;
    ctx.shadowOffsetY = 3;
    fillRRect(ctx, PAD, layout.adviceY, INNER_W, layout.adviceH, 18, C.card);
    ctx.restore();

    layout.blocks.forEach((b) => {
      fillRRect(ctx, b.x, b.y, b.w, b.h, 12, b.tint);

      if (icons[b.type]) ctx.drawImage(icons[b.type], b.x + 14, b.y + 13, 18, 18);
      font(ctx, 13, true);
      ctx.fillStyle = b.color;
      ctx.fillText(b.title, b.x + 14 + 26, b.y + 14);

      font(ctx, 13);
      ctx.fillStyle = C.ink2;
      b.lines.forEach((line, i) => {
        ctx.fillText(line, b.x + 14, b.y + 14 + 24 + i * 19);
      });
    });
  }

  // ---------------- 页脚
  font(ctx, 12);
  ctx.fillStyle = C.ink3;
  ctx.textAlign = "center";
  ctx.fillText("记录不间断，变化看得见", CARD_W / 2, layout.footerY);
  ctx.textAlign = "left";

  // 体重为空时补一句提示，避免主卡看起来像渲染失败
  if (m.start_weight == null && m.end_weight == null) {
    font(ctx, 12);
    ctx.fillStyle = C.ink3;
    ctx.textAlign = "center";
    ctx.fillText("本周还没有记录体重", CARD_W / 2, layout.mainY + 70);
    ctx.textAlign = "left";
  }
}
