import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "node:test";
import { exIconOf } from "../src/utils/exercise-icon.js";
import { exerciseIconDataUri, EXERCISE_ICON_NAMES } from "../src/icons/exercise.js";

const here = path.dirname(fileURLToPath(import.meta.url));
const iconsCode = readFileSync(path.resolve(here, "../src/icons/index.js"), "utf8");
const seedPath = path.resolve(here, "../../server/app/db/seed_data.py");

function hasIcon(name) {
  return Boolean(exerciseIconDataUri(name)) || iconsCode.includes(`"${name}":`);
}

test("所有自定义运动 SVG 图标均输出合法的 data:image/svg+xml URI", () => {
  assert.equal(EXERCISE_ICON_NAMES.length, 48);
  for (const name of EXERCISE_ICON_NAMES) {
    const uri = exerciseIconDataUri(name);
    assert.ok(uri.startsWith("data:image/svg+xml,"), `${name} 缺少 SVG data URI`);
    const decoded = decodeURIComponent(uri.slice("data:image/svg+xml,".length));
    assert.ok(decoded.startsWith("<svg ") && decoded.endsWith("</svg>"), `${name} SVG 包裹不完整`);
  }
});

test("后端全部 53 种系统运动 100% 有专属图标、不回落 activity 且互不撞车", () => {
  if (!existsSync(seedPath)) return;
  const foodCats = new Set(["主食", "肉蛋", "水产", "蔬菜", "水果", "豆奶", "饮料", "坚果", "零食", "外卖", "甜品", "火锅", "速食", "调味料"]);
  const seed = readFileSync(seedPath, "utf8");
  const exercises = [...seed.matchAll(/^\s*\("([^"]+)",\s*"[^"]+",\s*"[^"]+",\s*"([^"]+)",/gm)]
    .map((m) => ({ name: m[1], cat: m[2] }))
    .filter((x) => !foodCats.has(x.cat));

  assert.equal(exercises.length, 53);
  const used = new Set();
  for (const ex of exercises) {
    const icon = exIconOf(ex.name);
    assert.notEqual(icon, "activity", `运动「${ex.name}」不应回落到默认 activity`);
    assert.equal(hasIcon(icon), true, `运动「${ex.name}」指向的图标 ${icon} 未注册`);
    assert.equal(used.has(icon), false, `运动「${ex.name}」与其它运动撞车图标: ${icon}`);
    used.add(icon);
  }
});

test("常见扩展运动名称可通过关键词智能匹配", () => {
  assert.equal(exIconOf("户外登山"), "ex-mountain");
  assert.equal(exIconOf("动感单车燃脂课"), "ex-spin-bike");
  assert.equal(exIconOf("晨间八段锦"), "ex-taichi");
  assert.equal(exIconOf("哑铃卧推"), "ex-dumbbell");
  assert.equal(exIconOf("尊巴舞蹈"), "ex-dance");
  assert.equal(exIconOf("泰拳训练"), "ex-boxing");
  assert.equal(exIconOf(""), "activity");
});
