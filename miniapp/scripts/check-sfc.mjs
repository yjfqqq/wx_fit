// 快速语法门禁：parse + compileScript + compileTemplate，不做运行时验证
import { parse, compileScript, compileTemplate } from "@vue/compiler-sfc";
import { readFileSync, writeFileSync } from "node:fs";

const files = [
  "src/pages/index/index.vue",
  "src/pages/record/record.vue",
  "src/pages/trend/trend.vue",
  "src/pages/trend/detail.vue",
  "src/pages/profile/profile.vue",
  "src/components/FoodPhotoRecorder.vue",
];

const out = [];
let fail = false;
for (const f of files) {
  const source = readFileSync(f, "utf8");
  const { descriptor, errors } = parse(source, { filename: f });
  if (errors.length) {
    fail = true;
    out.push(`[FAIL] ${f} parse: ${errors.map((e) => e.message).join("; ")}`);
    continue;
  }
  try {
    compileScript(descriptor, { id: f });
  } catch (e) {
    fail = true;
    out.push(`[FAIL] ${f} script: ${e.message}`);
    continue;
  }
  const tpl = compileTemplate({
    id: f,
    filename: f,
    source: descriptor.template.content,
  });
  if (tpl.errors.length) {
    fail = true;
    out.push(`[FAIL] ${f} template: ${tpl.errors.map((e) => e.message || e).join("; ")}`);
    continue;
  }
  out.push(`[ok] ${f}`);
}
out.push(fail ? "RESULT: FAIL" : "RESULT: ALL OK");
writeFileSync(".workbuddy-check.txt", out.join("\n"));
console.log(fail ? "FAIL" : "ALL OK");
