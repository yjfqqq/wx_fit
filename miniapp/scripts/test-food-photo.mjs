import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import vm from "node:vm";
import { test } from "node:test";
import { ref, computed } from "vue";

// pnpm 严格隔离下 @vue/compiler-sfc 作为 vue 的子依赖存在，经由 vue 入口解析可同时兼容 npm 与 pnpm
const require = createRequire(import.meta.url);
const vueRequire = createRequire(require.resolve("vue"));
const { parse, compileScript } = vueRequire("@vue/compiler-sfc");

const utilCode = readFileSync(new URL("../src/utils/food-photo.js", import.meta.url), "utf8");
function utilities(globals = {}) {
  return vm.runInNewContext(utilCode.replaceAll("export ", "")
    + "\n;({prepareFoodPhoto,photoCalories,validPhotoFood,photoRequestId,MAX_PHOTO_BASE64})", globals);
}
const utils = utilities();
const source = readFileSync(new URL("../src/components/FoodPhotoRecorder.vue", import.meta.url), "utf8");
const { descriptor } = parse(source);
const script = compileScript(descriptor, { id: "photo-test", genDefaultAs: "component" }).content;
// 脚本里的 import 全被剥掉了，模板用到的组件要在 globals 里补桩，否则 setup 里引用会 ReferenceError
const AppIcon = { name: "AppIcon", props: ["name", "size", "variant", "customClass"], render: () => null };
function recorder({ foodApi, recordApi, wx = {}, props = { recordDate: "2026-01-02", mealType: 2 } }) {
  const events = [];
  const component = vm.runInNewContext(script.replace(/^import .*;$/gm, "") + "\n;component", {
    ref, computed, foodApi, recordApi, wx, AppIcon, ...utils,
    prepareFoodPhoto: async () => "image-base64",
    uni: { showToast() {} },
  });
  return { state: component.setup(props, { expose() {}, emit: (...args) => events.push(args) }), events };
}

test("editing grams updates calories and rejects blank, negative or non-finite values", () => {
  const item = { name: "米饭", amount_g: "200", calories_per_100g: "116" };
  assert.equal(utils.photoCalories(item), 232);
  assert.equal(utils.validPhotoFood(item), true);
  for (const patch of [{ amount_g: "" }, { amount_g: "0" }, { amount_g: "Infinity" },
    { calories_per_100g: "-1" }, { calories_per_100g: "" }, { name: " " }]) {
    assert.equal(utils.validPhotoFood({ ...item, ...patch }), false);
  }
  assert.equal(utils.validPhotoFood({ ...item, calories_per_100g: "0" }), true);
  assert.match(utils.photoRequestId(), /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
});

test("portrait photos progressively compress below the cloud JSON limit", async () => {
  const attempts = [];
  const api = utilities({
    wx: { getFileSystemManager: () => ({ readFile: ({ success }) =>
      success({ data: "a".repeat(attempts.length === 1 ? 100000 : 90000) }) }) },
    uni: {
      getImageInfo: ({ success }) => success({ width: 1200, height: 1600 }),
      compressImage: (args) => { attempts.push(args); args.success({ tempFilePath: "compressed.jpg" }); },
    },
  });
  const result = await api.prepareFoodPhoto("original.jpg");
  assert.equal(attempts.length, 2);
  assert.equal(attempts[0].compressedHeight, 960);
  assert.equal(attempts[1].compressedHeight, 800);
  assert.equal(attempts[1].src, "original.jpg");
  assert.ok(result.length <= api.MAX_PHOTO_BASE64);
  assert.ok(JSON.stringify({ image_base64: result }).length < 100 * 1024);
});

test("oversize photos fail instead of sending oversized requests", async () => {
  const api = utilities({
    wx: { getFileSystemManager: () => ({ readFile: ({ success }) => success({ data: "a".repeat(100000) }) }) },
    uni: {
      getImageInfo: ({ success }) => success({ width: 1200, height: 800 }),
      compressImage: ({ success }) => success({ tempFilePath: "large.png" }),
    },
  });
  await assert.rejects(api.prepareFoodPhoto("photo.png"), /仍过大/);
});

test("camera return preserves historical date and edited portions; retry reuses the submission", async () => {
  const props = { recordDate: "2026-01-02", mealType: 3 };
  const submissions = [];
  const { state, events } = recorder({ props,
    wx: { chooseMedia: ({ success }) => {
      props.recordDate = "2026-09-08"; // 模拟系统相机返回触发父页 onShow。
      success({ tempFiles: [{ tempFilePath: "food.jpg" }] });
    } },
    foodApi: { photoConfig: async () => ({ enabled: true }), recognizePhoto: async () => ({
      items: [{ name: "米饭", amount_g: 150, calories_per_100g: 116 }],
    }) },
    recordApi: { addPhotoMeal: async (body) => {
      submissions.push(JSON.parse(JSON.stringify(body)));
      if (submissions.length === 1) throw new Error("network timeout");
    } },
  });
  await state.choose("camera");
  assert.equal(state.targetDate.value, "2026-01-02");
  state.items.value[0].amount_g = "200";
  assert.equal(state.total.value, 232);
  await state.save();
  assert.ok(state.pendingSave.value);
  assert.equal(state.saving.value, false);
  await state.save();
  assert.deepEqual(submissions[0], submissions[1]);
  assert.equal(submissions[1].record_date, "2026-01-02");
  assert.equal(submissions[1].meal_type, 3);
  assert.equal(submissions[1].items[0].amount_g, 200);
  assert.deepEqual(events, [["saved", "2026-01-02"]]);
  assert.equal(state.items.value.length, 0);
});

test("disabled service never opens camera; cancellation makes no recognition call", async () => {
  let cameraCalls = 0;
  let recognitionCalls = 0;
  const foodApi = { photoConfig: async () => ({ enabled: false }),
    recognizePhoto: async () => { recognitionCalls++; } };
  const wx = { chooseMedia: ({ fail }) => { cameraCalls++; fail({ errMsg: "chooseMedia:fail cancel" }); } };
  const { state } = recorder({ foodApi, wx });
  await state.choose("camera");
  assert.equal(cameraCalls, 0);
  assert.match(state.error.value, /未开通/);
  foodApi.photoConfig = async () => ({ enabled: true });
  await state.choose("camera");
  assert.equal(cameraCalls, 1);
  assert.equal(recognitionCalls, 0);
  assert.equal(state.error.value, "");
  assert.equal(state.busy.value, false);
});
