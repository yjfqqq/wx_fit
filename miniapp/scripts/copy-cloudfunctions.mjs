/**
 * 构建后收尾：把 cloudfunctions 拷回微信编译产物目录。
 *
 * `npm run build:mp-weixin` 会清空重建 dist/build/mp-weixin，
 * 开发者工具需要的两样东西会丢：
 *   1. cloudfunctions/ 目录（云函数本地副本，右键上传部署用）
 *   2. project.config.json 里的 "cloudfunctionRoot": "cloudfunctions/"
 * 本脚本在构建后自动补回，供 package.json 的 postbuild 钩子调用。
 *
 * 用法：node scripts/copy-cloudfunctions.mjs
 */
import { cpSync, existsSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const src = join(root, "cloudfunctions");
const dest = join(root, "dist", "build", "mp-weixin", "cloudfunctions");
const projCfg = join(root, "dist", "build", "mp-weixin", "project.config.json");

if (existsSync(src)) {
  cpSync(src, dest, { recursive: true });
  console.log("[postbuild] cloudfunctions -> dist/build/mp-weixin/cloudfunctions 已拷贝");
} else {
  console.warn("[postbuild] 未找到 cloudfunctions 源目录，跳过拷贝");
}

// uni-app 重新生成的 project.config.json 不带 cloudfunctionRoot，补上
if (existsSync(projCfg)) {
  const cfg = JSON.parse(readFileSync(projCfg, "utf-8"));
  if (cfg.cloudfunctionRoot !== "cloudfunctions/") {
    cfg.cloudfunctionRoot = "cloudfunctions/";
    writeFileSync(projCfg, JSON.stringify(cfg, null, 2) + "\n", "utf-8");
    console.log("[postbuild] project.config.json 已补 cloudfunctionRoot");
  }
}
