/**
 * 记饮水（与首页饮水卡共用同一份本地存储）。
 *
 * 首页 index.vue 的水杯记录存在 home_water_log_v1，目标/杯量在 home_water_cfg_v1。
 * 这里只做「加一杯」这一件事，供 AI 助手页的快捷标签复用；
 * 首页自己的读写逻辑不动，两边靠同一份 key 与数据格式保持一致。
 */
const WATER_KEY = "home_water_log_v1";
const WATER_CFG_KEY = "home_water_cfg_v1";
const CUP_MIN = 50;
const CUP_MAX = 1000;

function today() {
  const d = new Date();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${m}-${day}`;
}

function normalizeDay(v) {
  if (v == null) return [];
  if (Array.isArray(v)) return v.filter((x) => x && Number(x.ml) > 0);
  const n = Number(v);
  return n > 0 ? [{ id: "legacy", ml: n, t: null }] : [];
}

/**
 * 加一杯，返回本次记录的 ml（失败返回 0，调用方提示）。
 */
export function addWaterCup() {
  let cup = 300;
  let log = {};
  try {
    const cfg = uni.getStorageSync(WATER_CFG_KEY) || {};
    const c = Number(cfg.cup);
    if (c >= CUP_MIN && c <= CUP_MAX) cup = c;
    log = uni.getStorageSync(WATER_KEY) || {};
  } catch (e) {
    /* 读不到就用默认杯量 */
  }
  const now = new Date();
  const t = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
  const d = today();
  const list = normalizeDay(log[d]).slice();
  list.push({ id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`, ml: cup, t });
  try {
    uni.setStorageSync(WATER_KEY, { ...log, [d]: list });
  } catch (e) {
    return 0;
  }
  return cup;
}
