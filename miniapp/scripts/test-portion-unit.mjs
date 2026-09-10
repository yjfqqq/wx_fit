import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { test } from "node:test";

const utilCode = readFileSync(new URL("../src/utils/portion-unit.js", import.meta.url), "utf8");
const utils = vm.runInNewContext(
  utilCode.replaceAll("export ", "")
    + "\n;({GRAM_KEY,roundGrams,roundCount,unitOptionsOf,gramsOfUnit,unitLabelOf,totalGramsOf,quantityAfterSwitch})"
);

// 韭菜盒子：小 100g / 中 130g / 大 170g。用户就是在这个食物上发现「切档位数量会变」的。
const LEAF_PIE = {
  name: "韭菜盒子", common_unit: "个", unit_weight_g: 130,
  calories_per_100g: 130,
  unit_sizes: [
    { label: "小", grams: 100 },
    { label: "中", grams: 130 },
    { label: "大", grams: 170 },
  ],
};

// vm 里造出来的数组原型不属于宿主 realm，跨 realm 的 deepEqual 会判不等，所以用字面量包一层
const keysOf = (options) => [...options.map((o) => o.key)];
const labelsOf = (options) => [...options.map((o) => o.label)];

test("单位列表：克永远第一，其余是量词 × 小中大", () => {
  const options = utils.unitOptionsOf(LEAF_PIE);
  assert.deepEqual(keysOf(options), ["g", "小", "中", "大"]);
  assert.deepEqual(labelsOf(options), ["克", "个(小)", "个(中)", "个(大)"]);
  assert.equal(options[0].grams, 1);
  assert.equal(utils.unitLabelOf(options, "中"), "个(中)");
  assert.equal(utils.unitLabelOf(options, "g"), "克");
});

test("没有 unit_sizes 的旧数据退回单一「中」档，不会崩", () => {
  const legacy = { common_unit: "碗", unit_weight_g: 400 };
  const options = utils.unitOptionsOf(legacy);
  assert.deepEqual(keysOf(options), ["g", "中"]);
  assert.equal(utils.gramsOfUnit(options, "中"), 400);
  // 找不到的单位回退到 unit_weight_g，而不是 1
  assert.equal(utils.gramsOfUnit(options, "大", 400), 400);
  assert.equal(utils.unitOptionsOf(null).length, 0);
});

test("量词之间切换只换档位，数量保持不变", () => {
  const options = utils.unitOptionsOf(LEAF_PIE);
  const from = { options, qty: "1", fallbackGrams: 130 };
  // 这正是用户报的 bug：以前会变成 0.8
  assert.equal(utils.quantityAfterSwitch({ ...from, from: "小", to: "中" }), "1");
  assert.equal(utils.quantityAfterSwitch({ ...from, from: "中", to: "大" }), "1");
  assert.equal(utils.quantityAfterSwitch({ ...from, from: "大", to: "小" }), "1");
  assert.equal(utils.quantityAfterSwitch({ ...from, from: "小", to: "小" }), "1");
  // 小数份量同样不该被改写
  assert.equal(utils.quantityAfterSwitch({ ...from, qty: "2.5", from: "小", to: "大" }), "2.5");
});

test("跨到「克」才换算，来回切不漂移", () => {
  const options = utils.unitOptionsOf(LEAF_PIE);
  const base = { options, fallbackGrams: 130 };
  // 1 个小韭菜盒子 = 100g
  assert.equal(utils.quantityAfterSwitch({ ...base, from: "小", to: "g", qty: "1" }), "100");
  assert.equal(utils.quantityAfterSwitch({ ...base, from: "中", to: "g", qty: "1" }), "130");
  assert.equal(utils.quantityAfterSwitch({ ...base, from: "大", to: "g", qty: "1" }), "170");
  // 克切回量词：250g 是 2.5 个小盒 / 1.92 个中盒
  assert.equal(utils.quantityAfterSwitch({ ...base, from: "g", to: "小", qty: "250" }), "2.5");
  assert.equal(utils.quantityAfterSwitch({ ...base, from: "g", to: "中", qty: "250" }), "1.92");
  // 300g 整份来回切必须回到原值，不能漂
  const back = utils.quantityAfterSwitch({ ...base, from: "g", to: "中", qty: "260" });
  assert.equal(back, "2");
  assert.equal(utils.quantityAfterSwitch({ ...base, from: "中", to: "g", qty: back }), "260");
});

test("空值 / 非法值返回空串，交给调用方兜底默认 1", () => {
  const options = utils.unitOptionsOf(LEAF_PIE);
  for (const qty of ["", " ", "0", "-1", "abc", "Infinity"]) {
    assert.equal(
      utils.quantityAfterSwitch({ options, from: "小", to: "中", qty, fallbackGrams: 130 }),
      "", `qty=${JSON.stringify(qty)} 应该返回空串`
    );
  }
});

test("克数换算与取整", () => {
  const options = utils.unitOptionsOf(LEAF_PIE);
  assert.equal(utils.totalGramsOf(options, "小", "1.5", 130), 150);
  assert.equal(utils.totalGramsOf(options, "g", "250", 130), 250);
  assert.equal(utils.totalGramsOf(options, "中", "", 130), 0);
  assert.equal(utils.roundGrams(249.94), 249.9);
  assert.equal(utils.roundCount(1.923), 1.92);
});
