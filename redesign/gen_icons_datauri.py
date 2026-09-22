# -*- coding: utf-8 -*-
"""把 static/icons/*.png 转成 base64 data-URI，生成 miniapp/src/icons/index.js。
AppIcon 用它做 mask 上色；PNG 原文件全部保留不动（fallback 与后续清理用）。"""
import os, glob, base64, collections

# 仓库可能整体搬迁，路径一律从脚本位置推导：<repo>/redesign/../miniapp/src
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "miniapp", "src"))
SRC = os.path.join(ROOT, "static", "icons")
OUT_DIR = os.path.join(ROOT, "icons")
OUT = os.path.join(OUT_DIR, "index.js")

# 每个图标名只取一个形状（mask 只用 alpha，颜色无关），优先 default
by_name = {}
for p in sorted(glob.glob(os.path.join(SRC, "*.png"))):
    fn = os.path.basename(p)[:-4]
    name, _, variant = fn.rpartition("_")
    if not name:
        name, variant = fn, "default"
    cur = by_name.get(name)
    if cur is None or (variant == "default" and cur[0] != "default"):
        by_name[name] = (variant, p)

lines = []
total = 0
for name in sorted(by_name):
    variant, p = by_name[name]
    raw = open(p, "rb").read()
    total += len(raw)
    b64 = base64.b64encode(raw).decode("ascii")
    lines.append('  "%s": "data:image/png;base64,%s",' % (name, b64))

os.makedirs(OUT_DIR, exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("// 自动生成，请勿手改。由 redesign/gen_icons_datauri.py 从 static/icons/*.png 生成。\n")
    f.write("// 每个图标名只保留一份形状（mask 只取 alpha），颜色由 AppIcon 的 color prop 决定。\n")
    f.write("// 原 PNG variant 文件全部保留，作为不支持 mask 时的 fallback。\n")
    f.write("const ICON_DATAURI = {\n")
    f.write("\n".join(lines))
    f.write("\n};\n\n")
    f.write("export function iconDataUri(name) {\n  return ICON_DATAURI[name] || \"\";\n}\n\n")
    f.write("export default ICON_DATAURI;\n")

print("icon names:", len(by_name), "raw bytes:", total, "js bytes:", os.path.getsize(OUT))
