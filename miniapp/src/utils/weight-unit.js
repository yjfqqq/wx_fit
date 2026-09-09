import { computed, ref } from "vue";

export const WEIGHT_UNIT_KG = "kg";
export const WEIGHT_UNIT_JIN = "jin";

const STORAGE_KEY = "fit_weight_unit";

function readStoredUnit() {
  try {
    const value = typeof uni !== "undefined" ? uni.getStorageSync(STORAGE_KEY) : "";
    return value === WEIGHT_UNIT_JIN ? WEIGHT_UNIT_JIN : WEIGHT_UNIT_KG;
  } catch (error) {
    return WEIGHT_UNIT_KG;
  }
}

/**
 * 后端始终使用 kg；这里只维护用户的展示偏好。
 * 中国大陆日常使用的 1 斤 = 0.5 kg，因此换算系数为 2。
 */
export const weightUnit = ref(readStoredUnit());
export const isJin = computed(() => weightUnit.value === WEIGHT_UNIT_JIN);
export const weightUnitLabel = computed(() => (isJin.value ? "斤" : "公斤"));

export function setWeightUnit(unit) {
  const next = unit === WEIGHT_UNIT_JIN ? WEIGHT_UNIT_JIN : WEIGHT_UNIT_KG;
  weightUnit.value = next;
  try {
    if (typeof uni !== "undefined") uni.setStorageSync(STORAGE_KEY, next);
  } catch (error) {}
}

/** kg 数据转为当前展示单位，返回数值以便图表继续计算。 */
export function weightFromKg(value) {
  if (value == null || value === "") return null;
  const number = Number(value);
  if (!Number.isFinite(number)) return null;
  return isJin.value ? number * 2 : number;
}

/** 当前输入单位转回 kg，所有接口写入统一调用此方法。 */
export function weightToKg(value) {
  if (value == null || value === "") return null;
  const number = Number(value);
  if (!Number.isFinite(number)) return null;
  return isJin.value ? number / 2 : number;
}

export function formatWeight(value, decimals = 1) {
  const converted = weightFromKg(value);
  return converted == null ? "--" : converted.toFixed(decimals);
}
