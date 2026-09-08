/**
 * 周报分享图绘制（Canvas 2D，微信小程序）
 *
 * v2 设计要点：
 * - 头部加高到 176px，标题与头像之间留出 16px 呼吸距离
 * - 主卡体重主数字放大到 40px bold，主次层级更清晰
 * - 2×2 数据格改为「彩色圆角方块 + 图标 + 数字 + 标签」组合，扫读更快
 * - 点评块头部用「实心彩色圆 + 白色图标」与数据格视觉呼应
 * - 下周目标改为编号圆点，强化「待办」结构感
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
  ink4: "#8aa49a", // 弱化标签用
  bg: "#f6f8f7",
  surface2: "#eef0ee", // 中性浅灰（运动格）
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

function fillCircle(ctx, cx, cy, r, fill) {
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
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
  // 主卡高度：顶距 20 + 标签行 22 + 体重行 50 + 分割区 40 + 2×44 网格 + 底距 20 = 250
  const mainH = 250;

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

  // ---------------- 头部渐变
  const g = ctx.createLinearGradient(0, 0, CARD_W, layout.headerH);
  g.addColorStop(0, "#078157");
  g.addColorStop(1, "#04603b");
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
    ctx.fillStyle = C.white;
    ctx.fillText("我的减肥周报", cx, 96);

    font(ctx, 13);
    ctx.fillStyle = "rgba(255,255,255,0.85)";
    ctx.fillText(layout.rangeText, cx, 134);
    ctx.textAlign = "left";
  } else {
    // 无头像：左对齐紧凑版式
    font(ctx, 28, true);
    ctx.fillStyle = C.white;
    ctx.fillText("我的减肥周报", 24, 48);

    font(ctx, 13);
    ctx.fillStyle = "rgba(255,255,255,0.85)";
    ctx.fillText(layout.rangeText, 24, 86);
  }

  // ---------------- 主卡
  ctx.save();
  ctx.shadowColor = "rgba(15,36,25,0.14)";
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
    const txt = flat ? "持平" : `${arrow} ${Math.abs(change).toFixed(1)} kg`;
    font(ctx, 13, true);
    const bw = ctx.measureText(txt).width + 24;
    const bh = 24;
    const bx = PAD + INNER_W - 20 - bw;
    const by2 = y - 1;
    fillRRect(ctx, bx, by2, bw, bh, 12, flat ? C.bg : down ? C.brandTint : C.redTint);
    ctx.fillStyle = flat ? C.ink3 : down ? C.brand : C.red;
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
  if (icons.arrow) ctx.drawImage(icons.arrow, arrowX, rowBase + 14, 16, 16);
  const w2 = 16;

  font(ctx, 40, true);
  ctx.fillStyle = C.ink;
  ctx.fillText(layout.weight.end, cx + w1 + 8 + w2 + 8, rowBase);
  const w3 = ctx.measureText(layout.weight.end).width;

  font(ctx, 14);
  ctx.fillStyle = C.ink3;
  ctx.fillText("kg", cx + w1 + 8 + w2 + 8 + w3 + 6, rowBase + 22);

  // 分隔线
  y = layout.mainY + 122;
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

    // 彩色圆角方块
    fillRRect(ctx, gx, cellY, iconBox, iconBox, 8, cell.tint);
    if (icons[cell.icon]) {
      const off = (iconBox - iconInner) / 2;
      ctx.drawImage(icons[cell.icon], gx + off, cellY + off, iconInner, iconInner);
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
    ctx.shadowColor = "rgba(15,36,25,0.08)";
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
      } else if (icons[b.icon]) {
        // 兜底：用原色图标
        ctx.drawImage(icons[b.icon], iconCx - 7, iconCy - 7, 14, 14);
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
