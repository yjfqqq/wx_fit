# -*- coding: utf-8 -*-
"""扫描 miniapp/src 下所有样式颜色，输出统计与分组（只读，不改任何文件）"""
import os, re, json, collections, math

ROOT = r"C:\Users\admin\Desktop\wx_fit\miniapp\src"
EXTS = (".vue", ".scss", ".css", ".less", ".sass", ".styl", ".js", ".json")
SKIP_DIRS = {"node_modules", ".git", "dist", "unpackage"}

HEX = re.compile(r"#([0-9a-fA-F]{3,8})\b")
RGB = re.compile(r"rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*(?:,\s*([\d.]+)\s*)?\)")
VARDEF = re.compile(r"(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{3,8}|rgba?\([^)]*\))")

def norm_hex(h):
    h = h.lower()
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) == 8:
        h = h[:6]  # 忽略 alpha，单独统计
    return "#" + h

def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def label(c):
    """给颜色一个粗略的色相名，便于人工分组"""
    r, g, b = hex2rgb(c)
    mx, mn = max(r, g, b), min(r, g, b)
    d = mx - mn
    if d < 12:
        if mx > 240: return "白"
        if mx < 40: return "近黑"
        return "灰"
    if mx == r:
        h = 60 * (((g - b) / d) % 6)
    elif mx == g:
        h = 60 * (((b - r) / d) + 2)
    else:
        h = 60 * (((r - g) / d) + 4)
    s = 0 if mx == 0 else d / mx
    l = mx / 255
    if s < 0.15: 
        return "灰(低饱和)" if l > 0.5 else "暗灰"
    if h < 20 or h >= 330: name = "红"
    elif h < 45: name = "橙"
    elif h < 70: name = "黄"
    elif h < 100: name = "黄绿"
    elif h < 150: name = "绿"
    elif h < 190: name = "青绿"
    elif h < 220: name = "青"
    elif h < 260: name = "蓝"
    elif h < 290: name = "紫"
    else: name = "品红"
    return name

files = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
    for fn in filenames:
        if fn.lower().endswith(EXTS):
            files.append(os.path.join(dirpath, fn))

color_files = collections.defaultdict(set)   # color -> files
color_count = collections.Counter()
file_colors = collections.defaultdict(collections.Counter)
var_defs = {}

for p in files:
    rel = os.path.relpath(p, ROOT).replace("\\", "/")
    try:
        txt = open(p, encoding="utf-8", errors="ignore").read()
    except Exception:
        continue
    for m in HEX.finditer(txt):
        c = norm_hex(m.group(1))
        color_count[c] += 1
        color_files[c].add(rel)
        file_colors[rel][c] += 1
    for m in RGB.finditer(txt):
        r, g, b = (int(float(x)) for x in m.group(1, 2, 3))
        a = m.group(4)
        c = "rgba(%d,%d,%d,%s)" % (r, g, b, a if a else "1")
        color_count[c] += 1
        color_files[c].add(rel)
        file_colors[rel][c] += 1
    for m in VARDEF.finditer(txt):
        var_defs.setdefault(m.group(1), set()).add((m.group(2).strip().lower(), rel))

# 只保留纯 hex 做色相分组
hex_colors = [c for c in color_count if c.startswith("#")]
by_hue = collections.defaultdict(list)
for c in hex_colors:
    by_hue[label(c)].append(c)
for k in by_hue:
    by_hue[k].sort(key=lambda c: (-color_count[c], c))

print("=== 文件数 ===")
print(len(files))
print("\n=== 颜色总数（去重）===")
print("hex:", len(hex_colors), " rgba:", len([c for c in color_count if c.startswith("rgba")]))
print("总去重:", len(color_count), " 总出现次数:", sum(color_count.values()))

print("\n=== 按色相分组 ===")
for k in sorted(by_hue, key=lambda k: -len(by_hue[k])):
    items = by_hue[k]
    print("\n[%s] %d 个" % (k, len(items)))
    for c in items[:40]:
        print("   %s  x%-4d  %s" % (c, color_count[c], label(c)) + ("  | " + ", ".join(sorted(color_files[c])[:3]) if len(color_files[c]) <= 3 else "  | %d 个文件" % len(color_files[c])))

print("\n=== 每文件颜色数（前 40）===")
for rel, cnt in sorted(file_colors.items(), key=lambda kv: -len(kv[1]))[:40]:
    print("%-52s %3d 种  %4d 次  主色: %s" % (rel, len(cnt), sum(cnt.values()), ", ".join(c for c, _ in cnt.most_common(4))))

print("\n=== 全局 CSS 变量定义 ===")
for k in sorted(var_defs):
    vals = sorted(var_defs[k])
    print("%-24s %s" % (k, "; ".join("%s (%s)" % (v, f) for v, f in vals[:4])))
