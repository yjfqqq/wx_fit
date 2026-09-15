/**
 * 体重单位换算单测：斤 ↔ 公斤。
 *
 * 这是用户体重的命脉 —— 换算错一位小数点，所有趋势图、热量预算、
 * BMI 分级全部跟着错，而且表面看不出问题（数字还是那个数量级）。
 * 之前一直没有用例兜着，这里补上。
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { test } from "node:test";

const src = readFileSync(new URL("../src/utils/weight-unit.js", import.meta.url), "utf8");

// 剥掉 ESM 语法后在 vm 里跑，和 portion-unit 的测试同一套路：
// ref / computed 给最小实现，够触发求值即可
const sandbox = {
  ref: (value) => ({ value }),
  computed: (getter) => ({
    get value() {
      return getter();
    },
  }),
};
const code = src
  .replaceAll("export ", "")
  .replace(/^\s*import .*?;\s*$/gm, "");

const utils = vm.runInNewContext(
  code +
    "\n;({WEIGHT_UNIT_KG,WEIGHT_UNIT_JIN,weightUnit,isJin,weightUnitLabel,setWeightUnit,weightFromKg,weightToKg,formatWeight})",
  sandbox,
);

const {
  WEIGHT_UNIT_KG,
  WEIGHT_UNIT_JIN,
  weightUnit,
  isJin,
  weightUnitLabel,
  setWeightUnit,
  weightFromKg,
  weightToKg,
  formatWeight,
} = utils;

test("默认单位是公斤（无 uni 环境时兜底）", () => {
  assert.equal(weightUnit.value, WEIGHT_UNIT_KG);
  assert.equal(isJin.value, false);
  assert.equal(weightUnitLabel.value, "公斤");
});

test("公斤模式：换算前后保持原值", () => {
  setWeightUnit(WEIGHT_UNIT_KG);
  assert.equal(weightFromKg(68.5), 68.5);
  assert.equal(weightToKg(68.5), 68.5);
});

test("斤模式：1kg = 2 斤", () => {
  setWeightUnit(WEIGHT_UNIT_JIN);
  assert.equal(weightFromKg(68.5), 137);
  assert.equal(weightToKg(137), 68.5);
  assert.equal(weightUnitLabel.value, "斤");
});

test("往返换算不丢精度", () => {
  for (const unit of [WEIGHT_UNIT_KG, WEIGHT_UNIT_JIN]) {
    setWeightUnit(unit);
    for (const kg of [40, 52.5, 68.5, 93.2, 120]) {
      assert.equal(weightToKg(weightFromKg(kg)), kg);
    }
  }
});

test("非法输入返回 null，不产出 NaN", () => {
  setWeightUnit(WEIGHT_UNIT_JIN);
  for (const bad of [null, undefined, "", "abc", NaN, {}]) {
    assert.equal(weightFromKg(bad), null, `fromKg(${String(bad)})`);
    assert.equal(weightToKg(bad), null, `toKg(${String(bad)})`);
  }
});

test("0 是合法体重而非空值", () => {
  setWeightUnit(WEIGHT_UNIT_KG);
  assert.equal(weightToKg(0), 0);
  assert.equal(weightFromKg(0), 0);
});

test("字符串数字也能换算", () => {
  setWeightUnit(WEIGHT_UNIT_JIN);
  assert.equal(weightToKg("130"), 65);
});

test("formatWeight 空值兜底成 --", () => {
  setWeightUnit(WEIGHT_UNIT_KG);
  assert.equal(formatWeight(null), "--");
  assert.equal(formatWeight(""), "--");
  assert.equal(formatWeight("abc"), "--");
  assert.equal(formatWeight(68.5), "68.5");
  assert.equal(formatWeight(68.55, 0), "69");
});

test("toFixed 对 x.x5 不保证四舍五入（踩过的坑，钉住）", () => {
  // 68.55 内部是 68.549999999999997158，所以 toFixed(1) 得 "68.5" 而非 "68.6"。
  // 结论：toFixed 按二进制实际值取位，对肉眼看起来正好是 x.x5 的数不做十进制四舍五入。
  // 展示层要是依赖「看起来应该进位」，得自己按十进制处理，别指望 toFixed。
  setWeightUnit(WEIGHT_UNIT_KG);
  assert.equal(formatWeight(68.55), "68.5");
  assert.equal(formatWeight(68.65), "68.7");
});

test("setWeightUnit 遇到非法值回落公斤，不接受第三种单位", () => {
  setWeightUnit(WEIGHT_UNIT_JIN);
  assert.equal(isJin.value, true);
  setWeightUnit("stone");
  assert.equal(weightUnit.value, WEIGHT_UNIT_KG);
  setWeightUnit(null);
  assert.equal(weightUnit.value, WEIGHT_UNIT_KG);
});
