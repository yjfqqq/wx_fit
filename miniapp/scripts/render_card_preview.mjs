/**
 * 本地渲染周报分享卡 PNG（不需要微信开发者工具）。
 *
 * 用途：改 src/utils/share-card.js 后，跑这个脚本直接出效果图，
 * 验证布局 / 体型行 / 矢量图标兜底 / 空数据等形态。
 *
 * 用法（在 miniapp 目录）：
 *   NODE_PATH=<workspace>/node_modules node scripts/render_card_preview.mjs
 * 依赖 @napi-rs/canvas（canvas 2d 实现，无需原生编译）。
 *
 * 说明：加载的是真实的 src/utils/share-card.js（与线上同一份 buildLayout / drawCard）；
 * icons 传空对象强制走 drawVectorIcon 矢量兜底，avatarImg 传 null 走占位圆。
 * 输出 PNG 到 docs/。
 */
import { pathToFileURL, fileURLToPath } from "node:url";
import { copyFileSync, mkdtempSync, writeFileSync, existsSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { createRequire } from "node:module";

const __dirname = dirname(fileURLToPath(import.meta.url));

const { createCanvas, GlobalFonts } = await (async () => {
  try {
    return await import("@napi-rs/canvas");
  } catch {}
  try {
    return createRequire(join(__dirname, "../package.json"))("@napi-rs/canvas");
  } catch {}
  const envPath = process.env.NODE_PATH;
  if (envPath) {
    return createRequire(envPath.endsWith("/") ? envPath : envPath + "/")("@napi-rs/canvas");
  }
  throw new Error("找不到 @napi-rs/canvas：请在 miniapp 里 npm i -D @napi-rs/canvas，或设置 NODE_PATH");
})();

/** 注册一个中文字体（canvas 默认 sans-serif 没有 CJK 字形，会画成豆腐块） */
const CJK_ALIAS = "PreviewCJK";
for (const p of [
  "C:/Windows/Fonts/msyh.ttc", // 微软雅黑
  "C:/Windows/Fonts/msyh.ttf",
  "C:/Windows/Fonts/simhei.ttf", // 黑体
]) {
  if (existsSync(p)) {
    GlobalFonts.registerFromPath(p, CJK_ALIAS);
    break;
  }
}

// share-card.js 是 ESM 语法但所在包未声明 type:module → 拷成 .mjs 再动态 import；
// 顺手把字体名换成上面注册的中文别名（只改临时副本，源文件不动）
const tmp = mkdtempSync(join(tmpdir(), "share-card-"));
const modPath = join(tmp, "share-card.mjs");
const cardSrc = readFileSync(join(__dirname, "../src/utils/share-card.js"), "utf8").replace(
  'const FONT = "sans-serif";',
  `const FONT = "${CJK_ALIAS}";`
);
writeFileSync(modPath, cardSrc);
const { CARD_W, buildLayout, drawCard } = await import(pathToFileURL(modPath).href);

const baseMetrics = {
  start_weight: 79.0,
  end_weight: 78.5,
  change: -0.5,
  record_days: 5,
  streak_days: 3,
  avg_intake: 1650,
  avg_steps: 7600,
  exercise_count: 3,
  exercise_min: 95,
  avg_protein: 95,
  budget_kcal: 1877,
  budget_hit_days: 4,
  over_budget_days: 1,
};

const samples = [
  {
    name: "share-card-preview-body",
    hasAvatar: true,
    report: {
      has_data: true,
      date_range_text: "8月31日 - 9月6日",
      metrics: {
        ...baseMetrics,
        body_fat: 22.5,
        body_fat_change: -0.5,
        body_fat_level: "偏高",
        body_fat_tone: "warn",
        waist_cm: 88.0,
        waist_change: -0.4,
        waist_level: "偏高",
        waist_tone: "warn",
      },
      highlights: ["本周减了 0.5 kg，稳步往下走", "热量预算达标 4 天"],
      improvements: ["腰围 88.0cm 属于偏高，每天快走 20 分钟比只盯体重更管用"],
      next_goals: ["每天 8000 步", "完成 3 次运动", "体重目标 78.0 kg"],
    },
  },
  {
    name: "share-card-preview-plain",
    hasAvatar: false,
    report: {
      has_data: true,
      date_range_text: "8月31日 - 9月6日",
      // 没记体脂/腰围：体型行整行不画，主卡回落 250 标准高度
      metrics: { ...baseMetrics },
      highlights: ["本周记录了 5 天，保持住就是进步"],
      improvements: ["运动只有 0 次，离每周 3 次还差 3 次"],
      next_goals: ["每天 8000 步", "完成 3 次运动"],
    },
  },
];

const DPR = 2;
for (const s of samples) {
  // buildLayout 只用 measureText 量文本，10x10 的探针画布即可
  const probe = createCanvas(10, 10).getContext("2d");
  const layout = buildLayout(probe, s.report, s.hasAvatar);
  console.log(
    `${s.name}: height=${layout.height.toFixed(1)} mainH=${layout.mainH} bodyH=${layout.bodyH} blocks=${layout.blocks.length}`
  );

  const canvas = createCanvas(CARD_W * DPR, Math.ceil(layout.height) * DPR);
  const ctx = canvas.getContext("2d");
  ctx.scale(DPR, DPR);
  drawCard(ctx, s.report, layout, null, {});
  const out = join(__dirname, "../../docs", `${s.name}.png`);
  writeFileSync(out, await canvas.encode("png"));
  console.log(`  -> ${out}`);
}
