import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { test } from "node:test";
import { resolveFoodImage, resolveFoodPlaceholder } from "../src/utils/food-thumbnail.js";

const here = path.dirname(fileURLToPath(import.meta.url));
const foodsDir = path.resolve(here, "../src/static/foods");
const iconsCode = readFileSync(path.resolve(here, "../src/icons/index.js"), "utf8");
const seedPath = path.resolve(here, "../../server/app/db/seed_data.py");

test("所有映射指向的本地食物图片文件都真实存在且无孤儿文件", () => {
  const src = readFileSync(path.resolve(here, "../src/utils/food-thumbnail.js"), "utf8");
  const slugs = new Set();
  for (const m of src.matchAll(/(?:,\s*|:\s*)"([a-z0-9-]+)"/g)) {
    const slug = m[1];
    if (existsSync(path.join(foodsDir, `${slug}.jpg`))) slugs.add(slug);
  }
  const diskFiles = readdirSync(foodsDir).filter((f) => f.endsWith(".jpg"));
  assert.equal(diskFiles.length, 88, `预期 88 张本地食物缩略图，实际 ${diskFiles.length}`);
  for (const f of diskFiles) {
    const slug = f.replace(/\.jpg$/, "");
    assert.ok(slugs.has(slug), `存在未被引用的孤儿图片: ${f}`);
  }
});

test("首屏主食、外卖、饮品与甜品精准匹配，复合词优先于泛词", () => {
  assert.equal(resolveFoodImage({ name: "米饭", category: "主食" }, "system"), "/static/foods/rice.jpg");
  assert.equal(resolveFoodImage({ name: "馒头", category: "主食" }, "system"), "/static/foods/mantou.jpg");
  assert.equal(resolveFoodImage({ name: "油条", category: "主食" }, "system"), "/static/foods/youtiao.jpg");
  assert.equal(resolveFoodImage({ name: "烧饼", category: "主食" }, "system"), "/static/foods/flatbread.jpg");
  assert.equal(resolveFoodImage({ name: "方便面", category: "主食" }, "system"), "/static/foods/instant-noodles.jpg");
  assert.equal(resolveFoodImage({ name: "康师傅红烧牛肉面", category: "速食" }, "system"), "/static/foods/instant-noodles.jpg");
  assert.equal(resolveFoodImage({ name: "牛肉面", category: "主食" }, "system"), "/static/foods/beef-noodles.jpg");
  assert.equal(resolveFoodImage({ name: "卤肉饭", category: "主食" }, "system"), "/static/foods/donburi.jpg");
  assert.equal(resolveFoodImage({ name: "农家小炒肉", category: "外卖" }, "system"), "/static/foods/stir-fry.jpg");
  assert.equal(resolveFoodImage({ name: "番茄炒蛋", category: "外卖" }, "system"), "/static/foods/tomato-egg.jpg");
  assert.equal(resolveFoodImage({ name: "麦当劳巨无霸", category: "外卖" }, "system"), "/static/foods/burger.jpg");
  assert.equal(resolveFoodImage({ name: "冰淇淋", category: "甜品" }, "system"), "/static/foods/ice-cream.jpg");
  assert.equal(resolveFoodImage({ name: "草莓蛋糕", category: "甜品" }, "system"), "/static/foods/cake.jpg");
  assert.equal(resolveFoodImage({ name: "珍珠奶茶", category: "饮料" }, "system"), "/static/foods/bubble-tea.jpg");
  assert.equal(resolveFoodImage({ name: "绿茶", category: "饮料" }, "system"), "/static/foods/tea.jpg");
  assert.equal(resolveFoodImage({ name: "啤酒", category: "饮料" }, "system"), "/static/foods/beer.jpg");
});

test("调味料走专属规则不误配食材，自定义食物默认保持图标占位", () => {
  assert.equal(resolveFoodImage({ name: "花生油", category: "调味料" }, "system"), "/static/foods/cooking-oil.jpg");
  assert.equal(resolveFoodImage({ name: "玉米油", category: "调味料" }, "system"), "/static/foods/cooking-oil.jpg");
  assert.equal(resolveFoodImage({ name: "酱油", category: "调味料" }, "system"), "/static/foods/soy-sauce.jpg");
  assert.equal(resolveFoodImage({ name: "老干妈", category: "外卖" }, "system"), "/static/foods/chili-sauce.jpg");
  assert.equal(resolveFoodImage({ name: "蛋黄酱", category: "调味料" }, "system"), "/static/foods/salad-dressing.jpg");
  assert.equal(resolveFoodImage({ name: "蜂蜜", category: "调味料" }, "system"), "/static/foods/spices.jpg");
  assert.equal(resolveFoodImage({ name: "无盐黄油", category: "调味料" }, "system"), "/static/foods/cheese.jpg");
  assert.equal(resolveFoodImage({ name: "米饭", category: "自定义" }, "custom"), "");
  assert.equal(resolveFoodImage({ name: "米饭", image_url: "https://cdn.example.com/a.jpg" }, "custom"), "https://cdn.example.com/a.jpg");
});

test("系统食物库全量 100% 均有真实存在的缩略图", () => {
  if (!existsSync(seedPath)) return;
  const foodCats = new Set(["主食", "肉蛋", "水产", "蔬菜", "水果", "豆奶", "饮料", "坚果", "零食", "外卖", "甜品", "火锅", "速食", "调味料"]);
  const seed = readFileSync(seedPath, "utf8");
  const items = [...seed.matchAll(/^\s*\("([^"]+)",\s*"[^"]+",\s*"[^"]+",\s*"([^"]+)",/gm)]
    .map((m) => ({ name: m[1], category: m[2] }))
    .filter((x) => foodCats.has(x.category));
  assert.ok(items.length > 1000);
  for (const it of items) {
    const img = resolveFoodImage(it, "system");
    assert.ok(img.startsWith("/static/foods/"), `系统食物缺少图片: ${it.name}(${it.category})`);
    const file = path.join(foodsDir, path.basename(img));
    assert.equal(existsSync(file), true, `映射图片不存在: ${img}`);
  }
});

test("14 个食物分类与自定义兜底图标均已注册", () => {
  const categories = ["主食", "肉蛋", "水产", "蔬菜", "水果", "豆奶", "饮料", "坚果", "零食", "甜品", "外卖", "火锅", "速食", "调味料"];
  for (const cat of categories) {
    const p = resolveFoodPlaceholder(cat, false);
    assert.ok(iconsCode.includes(`"${p.icon}":`), `分类 ${cat} 的图标 ${p.icon} 未在 icons/index.js 中注册`);
  }
  const custom = resolveFoodPlaceholder("自定义", true);
  assert.ok(iconsCode.includes(`"${custom.icon}":`));
});
