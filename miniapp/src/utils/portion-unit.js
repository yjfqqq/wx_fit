/**
 * 份量单位换算：克 ↔ 量词（碗 / 个 / 杯 …）× 小 / 中 / 大。
 *
 * 两条规则（踩过一次坑，别改回去）：
 *
 * 1. **量词之间切换只换档位，数量不变。** 1 小碗改成 1 中碗，不是 0.75 中碗。
 *    按克数换算会得到 0.75，显示成 0.8，再切回小碗就漂成 240g 了。
 *    用户改的是「这碗是大是小」，不是「我吃了多少」。
 * 2. **只有跨到「克」才换算**，因为数字的含义从「几份」变成了「多少克」。
 */

export const GRAM_KEY = "g";

/** 克数留一位小数就够 */
export const roundGrams = (n) => Math.round(n * 10) / 10;

/** 份数留两位：250g 切到 300g/份 的「小碗」是 0.83，来回切不至于越漂越远 */
export const roundCount = (n) => Math.round(n * 100) / 100;

/** 把食物的 unit_sizes 摊成一排可选的计量单位；克永远排第一，兜底用 */
export function unitOptionsOf(food) {
  if (!food) return [];
  // 旧缓存 / 老接口可能没有 unit_sizes，退回单一「中」档
  const sizes =
    Array.isArray(food.unit_sizes) && food.unit_sizes.length
      ? food.unit_sizes
      : [{ label: "中", grams: food.unit_weight_g }];
  return [
    { key: GRAM_KEY, label: "克", grams: 1 },
    ...sizes.map((size) => ({
      key: size.label,
      label: `${food.common_unit}(${size.label})`,
      grams: Number(size.grams) || 1,
    })),
  ];
}

export function gramsOfUnit(options, key, fallbackGrams = 1) {
  const hit = (options || []).find((unit) => unit.key === key);
  return hit ? hit.grams : fallbackGrams;
}

export function unitLabelOf(options, key) {
  const hit = (options || []).find((unit) => unit.key === key);
  return hit ? hit.label : "克";
}

export function totalGramsOf(options, key, qty, fallbackGrams = 1) {
  const value = Number(qty);
  if (!Number.isFinite(value) || value <= 0) return 0;
  return value * gramsOfUnit(options, key, fallbackGrams);
}

/**
 * 切换单位后输入框该显示的数量（字符串，跟 v-model 一致）。
 * 数量为空 / 非法时返回 ""，由调用方决定填什么默认值。
 */
export function quantityAfterSwitch({ options, from, to, qty, fallbackGrams = 1 }) {
  const value = Number(qty);
  if (!Number.isFinite(value) || value <= 0) return "";
  if (from === to) return String(value);

  // 量词之间切换：只换档位，数量保持不变
  if (from !== GRAM_KEY && to !== GRAM_KEY) return String(value);

  // 跨到「克」才换算
  const grams = from === GRAM_KEY
    ? value
    : value * gramsOfUnit(options, from, fallbackGrams);
  return to === GRAM_KEY
    ? String(roundGrams(grams))
    : String(roundCount(grams / gramsOfUnit(options, to, fallbackGrams)));
}
