export function today() {
  return fmt(new Date());
}

export function fmt(d) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export function addDays(dateStr, n) {
  const d = new Date(dateStr + "T00:00:00");
  d.setDate(d.getDate() + n);
  return fmt(d);
}

export function daysAgo(n) {
  return addDays(today(), -n);
}

export function monthOf(dateStr) {
  return dateStr.slice(0, 7);
}

export function weekdayCN(dateStr) {
  const d = new Date(dateStr + "T00:00:00");
  return "日一二三四五六"[d.getDay()];
}

export function niceDate(dateStr) {
  const t = today();
  if (dateStr === t) return "今天";
  if (dateStr === addDays(t, -1)) return "昨天";
  const [, m, d] = dateStr.split("-");
  return `${Number(m)}月${Number(d)}日`;
}

/* ============================================================
   减肥日历 · 日期工具
   全程使用本地 YYYY-MM-DD 字符串，禁止 new Date("2026-09-08") 依赖 UTC 解析。
   ============================================================ */

/** 当月天数。交给 new Date(y, m, 0) 算，自动处理 28/29/30/31 与闰年 */
export function daysInMonth(year, month) {
  return new Date(Number(year), Number(month), 0).getDate();
}

/** 星期几（周一 = 0 … 周日 = 6），中国习惯周一为一周第一天 */
export function mondayIndex(dateStr) {
  const d = new Date(dateStr + "T00:00:00");
  return (d.getDay() + 6) % 7;
}

/**
 * 生成 7 列月历格子：前补上月空白（null），后补下月空白（null）。
 * 返回长度必为 7 的倍数，保证网格不会缺角。
 */
export function monthGrid(year, month) {
  const y = Number(year);
  const m = Number(month);
  const total = daysInMonth(y, m);
  const lead = mondayIndex(`${y}-${String(m).padStart(2, "0")}-01`);
  const cells = [];
  for (let i = 0; i < lead; i += 1) cells.push(null);
  for (let d = 1; d <= total; d += 1) {
    cells.push(`${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`);
  }
  while (cells.length % 7 !== 0) cells.push(null);
  return cells;
}

/** 月份加减，自动跨年。delta = -1 上个月 / +1 下个月 */
export function shiftMonth(year, month, delta) {
  const d = new Date(Number(year), Number(month) - 1 + Number(delta), 1);
  return { year: d.getFullYear(), month: d.getMonth() + 1 };
}

/** 是否未来日期（YYYY-MM-DD 定长，字典序 = 时间序） */
export function isFuture(dateStr) {
  return dateStr > today();
}

/** "2026-09-08" -> { y: 2026, m: 9, d: 8 } */
export function parts(dateStr) {
  const [y, m, d] = dateStr.split("-");
  return { y: Number(y), m: Number(m), d: Number(d) };
}
