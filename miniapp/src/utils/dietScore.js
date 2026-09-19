// AI 饮食评分：本地规则版（后续可整体替换为真实 AI 接口）。
//
// 设计要点：
// - 评分必须结合「当前时间 / 已记录餐次」推算全天预期进度 expectedProgress，
//   避免早晨营养完成度天然偏低被打低分；
// - 所有计算是纯函数，输入真实数据、输出结果对象，页面组件只做展示；
// - 将来接真 AI：本地负责 score 与基础状态，AI 负责 summary / suggestions，
//   替换点在 buildDietSuggestions（改为请求接口）即可，其余不动。

/** 一天内不同时段的「预期完成进度」参考区间中值 */
const TIME_PROGRESS = [
  { hour: 10.5, progress: 0.3 },  // 早餐后 20%~35%
  { hour: 13.5, progress: 0.55 }, // 午餐后 45%~65%
  { hour: 17.5, progress: 0.7 },
  { hour: 20.5, progress: 0.85 }, // 晚餐后 75%~100%
  { hour: 24, progress: 1 },
];

/**
 * 全天预期进度：取「当前时间进度」与「已记录餐次进度」的较大者。
 * @param {Date} now            当前时间（历史日期评分时由调用方传全天结束语境）
 * @param {number[]} mealTypes  当天已记录的餐次集合（1早/2午/3晚/4加）
 */
export function getExpectedDayProgress(now = new Date(), mealTypes = []) {
  const h = now.getHours() + now.getMinutes() / 60;
  let timeProgress = 1;
  for (const seg of TIME_PROGRESS) {
    if (h < seg.hour) {
      timeProgress = seg.progress;
      break;
    }
  }
  // 每记完一餐，预期进度至少推进到该餐的参考水位（补记也不至于误判为不足）
  const MEAL_WATER = { 1: 0.3, 2: 0.55, 3: 0.85, 4: 0.9 };
  let mealProgress = 0;
  for (const t of mealTypes) mealProgress = Math.max(mealProgress, MEAL_WATER[t] || 0);
  return Math.min(Math.max(timeProgress, mealProgress), 1);
}

const clamp01 = (n) => Math.min(Math.max(n, 0), 1);

/**
 * 单项营养状态。ratio = current / target，与 dayProgress 对照：
 * 达到当前时段预期 → 合理/充足；接近 → 接近目标；落后较多 → 可补充/优先补充；超量 → 偏高。
 * @returns {{label: string, tone: 'good'|'warn'|'over'|'muted'}}
 */
export function getNutrientStatus(current, target, nutrientType, dayProgress) {
  const cur = Math.max(Number(current) || 0, 0);
  const tgt = Number(target) || 0;
  if (tgt <= 0) return { label: "暂无目标", tone: "muted" };
  const ratio = cur / tgt;
  const e = clamp01(Number(dayProgress) || 1);

  if (nutrientType === "energy") {
    if (ratio > 1.15) return { label: "超出较多", tone: "over" };
    if (ratio > 1.05) return { label: "偏高", tone: "over" };
    if (ratio >= e * 0.9 && ratio <= 1.05) return { label: "合理", tone: "good" };
    if (ratio >= e * 0.6) return { label: "接近目标", tone: "good" };
    if (ratio >= e * 0.35) return { label: "可补充", tone: "warn" };
    return { label: "优先补充", tone: "warn" };
  }

  // 三大营养素：达到当前时段预期即可「合理」，达到全天目标九成以上才叫「充足」
  if (ratio > 1.3) return { label: "偏高", tone: "over" };
  if (ratio >= Math.max(e, 0.9)) return { label: "充足", tone: "good" };
  if (ratio >= e) return { label: "合理", tone: "good" };
  if (ratio >= e * 0.75) return { label: "接近目标", tone: "good" };
  if (ratio >= e * 0.45) return { label: "可补充", tone: "warn" };
  return { label: "优先补充", tone: "warn" };
}

/** 分数 → 评语文案（不制造挫败感） */
function levelText(score) {
  if (score >= 90) return "营养结构很好";
  if (score >= 80) return "整体表现不错";
  if (score >= 70) return "整体还不错";
  if (score >= 60) return "还有提升空间";
  return "饮食结构需要调整";
}

const MACRO_FOOD_TIPS = {
  protein: "鸡蛋、鱼虾、鸡胸肉、奶制品",
  carbs: "全谷物、薯类、水果",
  fat: "坚果、橄榄油、深海鱼",
};

/**
 * 计算饮食评分（纯函数）。
 * @param {object} input
 *   kcal/kcalTarget, carbs/carbTarget, protein/proteinTarget, fat/fatTarget
 *   foods: 当天食物记录数组（用 food_source:food_id 或 title 去重）
 *   dayProgress: getExpectedDayProgress 的结果
 * @returns {object|null} 无任何记录时返回 null（由调用方渲染空态）
 */
export function calculateDietScore(input) {
  const {
    kcal = 0,
    kcalTarget = 0,
    carbs = 0,
    carbTarget = 0,
    protein = 0,
    proteinTarget = 0,
    fat = 0,
    fatTarget = 0,
    foods = [],
    dayProgress = 1,
  } = input || {};

  const nutrients = [
    { key: "calorie", name: "总热量", unit: "千卡", current: kcal, target: kcalTarget },
    { key: "carb", name: "碳水", unit: "g", current: carbs, target: carbTarget },
    { key: "protein", name: "蛋白质", unit: "g", current: protein, target: proteinTarget },
    { key: "fat", name: "脂肪", unit: "g", current: fat, target: fatTarget },
  ].map((n) => {
    const st = getNutrientStatus(n.current, n.target, n.key === "calorie" ? "energy" : n.key, dayProgress);
    const pct = n.target > 0 ? Math.round((n.current / n.target) * 100) : 0;
    return { ...n, percent: pct, barPercent: Math.min(pct, 100), status: st.label, tone: st.tone };
  });

  const byKey = Object.fromEntries(nutrients.map((n) => [n.key, n]));

  // —— 热量合理度 30 分：落在「时段预期 × 0.9 ~ 1.15」区间内得满分，偏离线性扣减 ——
  let energyScore = 0;
  {
    const tgt = kcalTarget > 0 ? kcalTarget : 0;
    if (tgt > 0) {
      const ratio = kcal / tgt;
      const e = clamp01(dayProgress);
      const low = e * 0.9;
      let s;
      if (ratio >= low && ratio <= 1.15) s = 30;
      else if (ratio < low) s = Math.max(0, 30 - ((low - ratio) / Math.max(e, 0.2)) * 55);
      else s = Math.max(0, 30 - (ratio - 1.15) * 60);
      energyScore = Math.round(s * 10) / 10;
    }
  }

  // —— 三大营养素平衡 40 分 ——
  const MACRO_POINTS = { good: 13.3, warn: 7, over: 8, muted: 10 };
  const macroScore =
    ["carb", "protein", "fat"].reduce(
      (t, k) => t + (MACRO_POINTS[byKey[k].tone] ?? 7),
      0
    ) || 0;

  // —— 食物多样性 20 分：项目暂无食物分类，按不同食物种数打分（food_source:food_id 去重） ——
  const distinct = new Set(
    foods.map((f) =>
      f && f.food_id != null && f.food_source ? `${f.food_source}:${f.food_id}` : f?.title || ""
    ).filter(Boolean)
  ).size;
  const n = distinct;
  const diversityScore = n <= 0 ? 0 : n <= 2 ? 8 : n <= 5 ? 14 : 20;

  // —— 记录完整度 10 分：已记录餐次数 ——
  const mealCount = new Set(foods.map((f) => f?.meal_type).filter(Boolean)).size;
  const recordScore = mealCount <= 0 ? 0 : mealCount === 1 ? 4 : mealCount === 2 ? 7 : mealCount === 3 ? 9 : 10;

  const score = Math.max(
    0,
    Math.min(100, Math.round(energyScore + macroScore + diversityScore + recordScore))
  );

  // —— 标签：最多 2 个（热量 + 最需要关注的宏量营养素）——
  const tags = [];
  const en = byKey.calorie;
  if (en.tone === "good" || en.tone === "over") tags.push({ label: `热量${en.status}`, tone: en.tone });
  const worst = ["protein", "carb", "fat"]
    .map((k) => byKey[k])
    .filter((m) => m.tone === "warn")
    .sort((a, b) => a.percent - b.percent)[0];
  if (worst) tags.push({ label: `${worst.name}${worst.status}`, tone: "warn" });
  else if (!tags.length && byKey.protein.tone === "good")
    tags.push({ label: "营养均衡", tone: "good" });

  // —— 总结 ——
  let summary;
  const lacks = ["protein", "carb", "fat"].map((k) => byKey[k]).filter((m) => m.tone === "warn");
  if (en.tone === "over" || en.status === "偏高" || en.status === "超出较多") {
    summary = `今日热量摄入已超过全天目标，后续餐次建议清淡一些，注意总体能量控制。`;
  } else if (lacks.length) {
    summary = `当前热量控制较合理，但${lacks.map((m) => m.name).join("、")}摄入进度落后于当前时间段预期，后续餐次可以重点改善营养结构。`;
  } else {
    summary = "各项营养进度基本符合当前时间段预期，继续保持规律的饮食节奏。";
  }

  const suggestions = buildDietSuggestions({ byKey, kcal, kcalTarget, dayProgress });

  // 记录过少时降低结论确定性
  const sparse = foods.length <= 1;

  return {
    score,
    level: levelText(score),
    summary,
    tags: tags.slice(0, 2),
    nutrients,
    suggestions,
    sparse,
    distinctFoods: distinct,
    mealCount,
  };
}

/**
 * 生成 AI 分析建议（最多 3 条：先「做得好」，再「需要改善」）。
 * 本地规则版；接真 AI 时把本函数改为请求后端，返回结构保持一致即可。
 */
export function buildDietSuggestions({ byKey, kcal, kcalTarget, dayProgress }) {
  const out = [];
  const en = byKey.calorie;
  if (en.tone === "good") {
    const room = kcalTarget > 0 ? Math.max(Math.round(kcalTarget * dayProgress - kcal), 0) : null;
    out.push({
      type: "good",
      title: "当前总热量控制合理",
      desc: room != null && room > 0 ? `目前已摄入 ${Math.round(kcal)} 千卡，仍有空间安排后续餐次。` : "今日热量摄入与当前时段预期匹配。",
    });
  } else if (en.tone === "over") {
    out.push({
      type: "attention",
      title: "总热量摄入偏高",
      desc: `已摄入 ${Math.round(kcal)} 千卡，超过全天目标进度，后续餐次建议清淡、控量。`,
    });
  }

  const lacks = ["protein", "carb", "fat"]
    .map((k) => byKey[k])
    .filter((m) => m.tone === "warn")
    .sort((a, b) => a.percent - b.percent);
  for (const m of lacks.slice(0, out.length >= 2 ? 1 : 2)) {
    out.push({
      type: "attention",
      title: `${m.name}需要${m.status === "优先补充" ? "优先补充" : "适量增加"}`,
      desc: `当前${m.name}摄入进度低于当前时间段预期，可增加${MACRO_FOOD_TIPS[m.key] || "均衡食材"}等。`,
    });
  }

  if (!out.length) {
    out.push({
      type: "good",
      title: "营养进度符合预期",
      desc: "各营养素完成情况与当前时间段预期基本一致，继续保持。",
    });
  }
  return out.slice(0, 3);
}
