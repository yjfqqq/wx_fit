// Fresh Mint v3: CSS / Canvas / uCharts shared color source.
// Run node scripts/generate-color-tokens.mjs after changing this file.
export const colors = {
  "bg": "#F7F9F8",
  "surface": "#FFFFFF",
  "surface-soft": "#F3F5F4",
  "text": "#18211E",
  "text-secondary": "#66716C",
  "text-tertiary": "#89938E",
  "text-disabled": "#B7BCB9",
  "line": "#E9EEEB",
  "border": "#DDE5E1",
  "primary": "#31A47C",
  "primary-pressed": "#278766",
  "primary-soft": "#DFF5EC",
  "primary-pale": "#F0FAF6",
  "weight": "#43A889",
  "food": "#F59B61",
  "exercise": "#629DF2",
  "water": "#48B7C8",
  "ai": "#8B7CF6",
  "warning": "#EFB04C",
  "danger": "#E56A63",
  "weight-soft": "#EAF7F2",
  "food-soft": "#FFF1E8",
  "exercise-soft": "#EDF4FE",
  "water-soft": "#EAF8FA",
  "ai-soft": "#F1EFFE",
  "warning-soft": "#FFF7E7",
  "danger-soft": "#FDEEEE",
  "protein": "#6C8FF0",
  "carb": "#F2B84F",
  "fat": "#E77FA8",
  "bmi-low": "#77A8D8",
  "bmi-normal": "#55B88A",
  "bmi-high": "#E7B85D",
  "bmi-obese": "#E88378",
  "trend-secondary": "#82C6AE",
  "trend-reference": "#B5C2BD",
  "exercise-secondary": "#A9C8F5",
  "grid": "rgba(24, 33, 30, 0.06)",
  "mask": "rgba(24, 33, 30, 0.45)"
};

export const cssAliases = {
  "bg": "bg",
  "card": "surface",
  "surface": "surface",
  "sheet-bg": "surface",
  "chart-bg": "surface",
  "on-brand": "surface",
  "surface-2": "surface-soft",
  "icon-neutral-bg": "surface-soft",
  "surface-3": "line",
  "line": "line",
  "ring-track": "line",
  "dot-off": "line",
  "chart-line": "line",
  "line-strong": "border",
  "ink": "text",
  "ink-2": "text-secondary",
  "icon-neutral": "text-secondary",
  "ink-3": "text-tertiary",
  "up": "text-tertiary",
  "axis": "text-tertiary",
  "ink-4": "text-disabled",
  "brand": "primary",
  "brand-fill": "primary",
  "brand-600": "primary",
  "grad-brand": "primary",
  "grad-blue": "primary",
  "down": "primary",
  "dot-on": "primary",
  "data-1": "primary",
  "brand-press": "primary-pressed",
  "brand-deep": "primary-pressed",
  "brand-700": "primary-pressed",
  "brand-tint": "primary-soft",
  "down-tint": "primary-soft",
  "good-tint": "primary-soft",
  "brand-tint-50": "primary-pale",
  "brand-300": "trend-secondary",
  "brand-400": "trend-secondary",
  "brand-light": "trend-secondary",
  "data-2": "trend-secondary",
  "data-3": "trend-reference",
  "amber": "warning",
  "amber-fill": "warning",
  "warn": "warning",
  "icon-warn": "warning",
  "amber-tint": "warning-soft",
  "warn-tint": "warning-soft",
  "icon-warn-bg": "warning-soft",
  "red": "danger",
  "red-fill": "danger",
  "danger": "danger",
  "icon-danger": "danger",
  "red-tint": "danger-soft",
  "danger-tint": "danger-soft",
  "icon-danger-bg": "danger-soft",
  "blue": "exercise",
  "blue-fill": "exercise",
  "blue-tint": "exercise-soft",
  "icon-weight": "weight",
  "dot-weight": "weight",
  "icon-food": "food",
  "dot-food": "food",
  "icon-exercise": "exercise",
  "dot-steps": "exercise",
  "icon-water": "water",
  "icon-ai": "ai",
  "icon-weight-bg": "weight-soft",
  "icon-food-bg": "food-soft",
  "icon-exercise-bg": "exercise-soft",
  "icon-water-bg": "water-soft",
  "icon-ai-bg": "ai-soft",
  "grid": "grid",
  "mask": "mask"
};

export const T = {
  bg: colors["bg"],
  surface: colors["surface"],
  surface2: colors["surface-soft"],
  surface3: colors["line"],
  line: colors["line"],
  lineStrong: colors["border"],
  ink: colors["text"],
  ink2: colors["text-secondary"],
  ink3: colors["text-tertiary"],
  ink4: colors["text-disabled"],
  mask: colors["mask"],
  brand700: colors["primary-pressed"],
  brand600: colors["primary"],
  brand400: colors["trend-secondary"],
  brand300: colors["trend-secondary"],
  brandTint: colors["primary-soft"],
  onBrand: colors["surface"],
  warn: colors["warning"],
  warnTint: colors["warning-soft"],
  danger: colors["danger"],
  dangerTint: colors["danger-soft"],
  down: colors["primary"],
  up: colors["text-tertiary"],
  iconWeight: colors["weight"],
  iconWeightBg: colors["weight-soft"],
  iconFood: colors["food"],
  iconFoodBg: colors["food-soft"],
  iconExercise: colors["exercise"],
  iconExerciseBg: colors["exercise-soft"],
  iconWater: colors["water"],
  iconWaterBg: colors["water-soft"],
  iconAi: colors["ai"],
  iconAiBg: colors["ai-soft"],
  iconWarn: colors["warning"],
  iconDanger: colors["danger"],
  iconNeutral: colors["text-secondary"],
  data1: colors["primary"],
  data2: colors["trend-secondary"],
  data3: colors["trend-reference"],
  axis: colors["text-tertiary"],
  grid: colors["grid"],
  chartLine: colors["line"],
  chartBg: colors["surface"],
  protein: colors["protein"],
  carb: colors["carb"],
  fat: colors["fat"],
};

export function alpha(color, opacity) {
  const hex = color.slice(1);
  return `rgba(${parseInt(hex.slice(0, 2), 16)}, ${parseInt(hex.slice(2, 4), 16)}, ${parseInt(hex.slice(4, 6), 16)}, ${opacity})`;
}

// Only selects display color; BMI calculations and classifications stay unchanged.
export function bmiColor(value) {
  if (value == null || !Number.isFinite(Number(value))) return T.ink3;
  return Number(value) < 18.5 ? colors["bmi-low"] : Number(value) < 24 ? colors["bmi-normal"] : Number(value) < 28 ? colors["bmi-high"] : colors["bmi-obese"];
}

export default T;

export const alphaTokens = {
  "text-alpha-0-05": [
    "text",
    "0.05"
  ],
  "text-alpha-0-14": [
    "text",
    "0.14"
  ],
  "primary-alpha-0-26": [
    "primary",
    "0.26"
  ],
  "primary-alpha-0-1": [
    "primary",
    "0.1"
  ],
  "text-alpha-0-055": [
    "text",
    "0.055"
  ],
  "text-alpha-0-06": [
    "text",
    "0.06"
  ],
  "surface-alpha-0": [
    "surface",
    "0"
  ],
  "surface-alpha-0-45": [
    "surface",
    "0.45"
  ],
  "text-alpha-0-72": [
    "text",
    "0.72"
  ],
  "surface-alpha-0-72": [
    "surface",
    "0.72"
  ],
  "surface-alpha-0-65": [
    "surface",
    "0.65"
  ],
  "text-alpha-0-08": [
    "text",
    "0.08"
  ],
  "primary-alpha-0-12": [
    "primary",
    "0.12"
  ],
  "danger-alpha-0-1": [
    "danger",
    "0.1"
  ],
  "text-alpha-0-45": [
    "text",
    "0.45"
  ],
  "primary-alpha-0-2": [
    "primary",
    "0.2"
  ],
  "text-alpha-0-4": [
    "text",
    "0.4"
  ],
  "text-alpha-0-17": [
    "text",
    "0.17"
  ],
  "text-alpha-0-065": [
    "text",
    "0.065"
  ],
  "primary-alpha-0-22": [
    "primary",
    "0.22"
  ],
  "text-alpha-0-07": [
    "text",
    "0.07"
  ],
  "primary-alpha-0-20": [
    "primary",
    "0.20"
  ],
  "text-alpha-0-15": [
    "text",
    "0.15"
  ],
  "primary-alpha-0-3": [
    "primary",
    "0.3"
  ],
  "primary-alpha-0-08": [
    "primary",
    "0.08"
  ],
  "primary-alpha-0-18": [
    "primary",
    "0.18"
  ],
  "primary-alpha-0-15": [
    "primary",
    "0.15"
  ],
  "text-alpha-0-045": [
    "text",
    "0.045"
  ],
  "primary-alpha-0-14": [
    "primary",
    "0.14"
  ],
  "text-alpha-0-46": [
    "text",
    "0.46"
  ],
  "text-alpha-0-22": [
    "text",
    "0.22"
  ],
  "primary-alpha-0-24": [
    "primary",
    "0.24"
  ],
  "text-alpha-0-12": [
    "text",
    "0.12"
  ],
  "text-alpha-0-16": [
    "text",
    "0.16"
  ]
};
