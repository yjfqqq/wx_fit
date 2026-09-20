# -*- coding: utf-8 -*-
"""Color System v3 落地：把各页面 <style> 块内的硬编码色值替换为全局令牌。
只读 <style> 块；跳过 CSS 自定义属性定义行（避免自引用）；不动任何布局属性。"""
import os, re, sys, collections

ROOT = r"C:\Users\admin\Desktop\wx_fit\miniapp\src"

TARGETS = [
    "pages/index/index.vue",
    "pages/record/record.vue",
    "pages/record/food-select.vue",
    "pages/record/food-custom.vue",
    "pages/trend/trend.vue",
    "pages/trend/detail.vue",
    "pages/profile/profile.vue",
    "pages/profile/plan.vue",
    "pages/profile/info.vue",
    "pages/profile/goal.vue",
    "pages/profile/health.vue",
    "pages/report/report.vue",
    "components/DietScoreCard.vue",
    "components/FoodPhotoRecorder.vue",
    "components/calendar/WeightCalendar.vue",
    "components/calendar/DayDetailSheet.vue",
    "components/calendar/MonthSummary.vue",
    "components/calendar/CalendarDayCell.vue",
    "styles/components.css",
]

M = {
    # 背景 / 面
    "f4f7f5": "var(--bg)", "f1f3f9": "var(--bg)", "f7faf9": "var(--bg)",
    "f2f5f6": "var(--bg)", "f4f6f7": "var(--bg)",
    "eef1f2": "var(--surface-2)", "f7f9fa": "var(--surface-2)",
    "eceef6": "var(--surface-2)", "eff3f1": "var(--surface-2)",
    "e9f4ef": "var(--surface-2)", "eaf5f1": "var(--surface-2)",
    "edf4f0": "var(--surface-2)", "eef4f0": "var(--surface-2)",
    "eef5f2": "var(--surface-2)", "f0f8f5": "var(--surface-2)",
    "f1f3f5": "var(--surface-2)", "f3f4ef": "var(--surface-2)",
    "f4f6f4": "var(--surface-2)", "f8fafb": "var(--surface-2)",
    "eff9fa": "var(--icon-water-bg)", "c2e8ef": "var(--icon-water-bg)",
    # 线 / 轨道
    "dfe3ee": "var(--line)", "e4e8ea": "var(--line)", "e9edf0": "var(--line)",
    "e8ecef": "var(--line)", "dde5e1": "var(--line)",
    "c3cad9": "var(--line-strong)",
    "d5dae6": "var(--surface-3)", "adb8d0": "var(--surface-3)",
    "c9d3d0": "var(--surface-3)", "c8d4d0": "var(--surface-3)",
    # 文字
    "000000": "var(--ink)", "141a33": "var(--ink)", "0d1815": "var(--ink)",
    "17221e": "var(--ink)", "22302a": "var(--ink)", "21322a": "var(--ink)",
    "3a4363": "var(--ink-2)", "344052": "var(--ink-2)", "293344": "var(--ink-2)",
    "4a5a54": "var(--ink-2)", "416b5b": "var(--ink-2)", "527363": "var(--ink-2)",
    "586b62": "var(--ink-2)", "5f6f67": "var(--ink-2)", "64726c": "var(--ink-2)",
    "697a72": "var(--ink-2)", "6d7a74": "var(--ink-2)", "76817a": "var(--ink-2)",
    "5a6485": "var(--ink-3)", "818c9a": "var(--ink-3)", "929ba8": "var(--ink-3)",
    "a0a8b3": "var(--ink-3)", "656e8c": "var(--ink-3)", "667181": "var(--ink-3)",
    "6b7684": "var(--ink-3)", "5a6a75": "var(--ink-3)", "798680": "var(--ink-3)",
    "83908a": "var(--ink-3)", "939ca8": "var(--ink-3)", "9aa3ae": "var(--ink-3)",
    "8a948e": "var(--ink-3)", "7e8983": "var(--ink-3)", "818b85": "var(--ink-3)",
    "8a958f": "var(--ink-3)", "bcc9c3": "var(--ink-4)",
    # 品牌
    "3b49b8": "var(--brand-600)", "0c6e4d": "var(--brand-600)",
    "176f56": "var(--brand-600)", "17745a": "var(--brand-600)",
    "0f7a4a": "var(--brand-600)", "23765e": "var(--brand-600)",
    "315d50": "var(--brand-600)", "347f68": "var(--brand-600)",
    "41846f": "var(--brand-600)", "4a5bd6": "var(--brand-600)",
    "0f8a60": "var(--brand-600)", "19805f": "var(--brand-600)",
    "16805f": "var(--brand-600)", "16a06f": "var(--brand-600)",
    "1aa375": "var(--brand-600)", "2f7a55": "var(--brand-600)",
    "31836b": "var(--brand-600)",
    "2c378f": "var(--brand-700)", "232c73": "var(--brand-700)",
    "0a5540": "var(--brand-700)", "274d42": "var(--brand-700)",
    "31473e": "var(--brand-700)",
    "1187c0": "var(--brand-400)", "0b6a99": "var(--brand-400)",
    "2360c4": "var(--brand-400)", "5795ee": "var(--brand-400)",
    "1c4c9c": "var(--brand-400)", "8bb7f5": "var(--brand-400)",
    "0f8fa6": "var(--brand-400)", "0b7387": "var(--brand-400)",
    "2faac0": "var(--brand-400)", "6c9bd1": "var(--brand-400)",
    "83cbae": "var(--brand-400)", "99cbb9": "var(--brand-400)",
    "e9ebfc": "var(--brand-tint)", "e2f3ea": "var(--brand-tint)",
    "e6f4ec": "var(--brand-tint)", "e7f4ef": "var(--brand-tint)",
    "e8f5ef": "var(--brand-tint)", "f0f8f4": "var(--brand-tint)",
    "e5f3ee": "var(--brand-tint)", "d9e8e2": "var(--brand-tint)",
    "dce9fd": "var(--brand-tint)", "e3f1fa": "var(--brand-tint)",
    "e8f0fd": "var(--brand-tint)", "eaf3fb": "var(--brand-tint)",
    # 提醒 / 饮食
    "a8620a": "var(--icon-warn)", "8a5300": "var(--icon-warn)",
    "ce7226": "var(--icon-warn)", "87471c": "var(--icon-warn)",
    "9d691c": "var(--icon-warn)", "a05a2c": "var(--icon-warn)",
    "8a5a00": "var(--icon-warn)", "c08a2d": "var(--icon-warn)",
    "d9a05b": "var(--icon-warn)", "e08a5a": "var(--icon-warn)",
    "e4b95b": "var(--icon-warn)", "f5c064": "var(--icon-warn)",
    "fff3dc": "var(--warn-tint)", "fef6ec": "var(--warn-tint)",
    "fff3df": "var(--warn-tint)", "fdf5e8": "var(--warn-tint)",
    "fff4dc": "var(--warn-tint)", "fdeee4": "var(--warn-tint)",
    # 危险
    "d04538": "var(--icon-danger)", "a8322a": "var(--icon-danger)",
    "c0482b": "var(--icon-danger)", "c4694f": "var(--icon-danger)",
    "9b6e58": "var(--icon-danger)",
    "fdecea": "var(--danger-tint)", "fdedea": "var(--danger-tint)",
}

RGBA_MAP = [
    (r"rgba\(\s*20\s*,\s*26\s*,\s*51\s*,", "rgba(30, 37, 34,"),
    (r"rgba\(\s*59\s*,\s*73\s*,\s*184\s*,", "rgba(85, 114, 104,"),
    (r"rgba\(\s*15\s*,\s*122\s*,\s*74\s*,", "rgba(85, 114, 104,"),
    (r"rgba\(\s*74\s*,\s*91\s*,\s*214\s*,", "rgba(85, 114, 104,"),
    (r"rgba\(\s*208\s*,\s*69\s*,\s*56\s*,", "rgba(154, 81, 72,"),
    (r"rgba\(\s*0\s*,\s*0\s*,\s*0\s*,", "rgba(30, 37, 34,"),
    (r"rgba\(\s*22\s*,\s*33\s*,\s*29\s*,", "rgba(30, 37, 34,"),
    (r"rgba\(\s*13\s*,\s*24\s*,\s*21\s*,", "rgba(30, 37, 34,"),
    (r"rgba\(\s*23\s*,\s*34\s*,\s*30\s*,", "rgba(30, 37, 34,"),
    (r"rgba\(\s*12\s*,\s*110\s*,\s*77\s*,", "rgba(85, 114, 104,"),
    (r"rgba\(\s*6\s*,\s*121\s*,\s*76\s*,", "rgba(85, 114, 104,"),
    (r"rgba\(\s*15\s*,\s*36\s*,\s*25\s*,", "rgba(30, 37, 34,"),
]

STYLE_RE = re.compile(r"(<style[^>]*>)(.*?)(</style>)", re.S)
DEF_RE = re.compile(r"^\s*--[\w-]+\s*:")


def convert_css(css):
    out = []
    for line in css.split("\n"):
        if DEF_RE.match(line):
            out.append(line)
            continue
        # 白色：按属性语义替换
        line = re.sub(r"(color\s*:\s*)#(?:ffffff|fff)\b", r"\1var(--on-brand)", line)
        line = re.sub(r"(background(?:-color)?\s*:\s*)#(?:ffffff|fff)\b", r"\1var(--surface)", line)
        line = re.sub(r"#(?:ffffff|fff)\b", "var(--surface)", line)

        def rep(m):
            h = m.group(1).lower()
            if len(h) == 3:
                h = "".join(c * 2 for c in h)
            return M.get(h, m.group(0))

        line = re.sub(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", rep, line)
        for pat, to in RGBA_MAP:
            line = re.sub(pat, to, line)
        out.append(line)
    return "\n".join(out)


total = collections.Counter()
for rel in TARGETS:
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        print("skip(missing):", rel)
        continue
    s = open(p, encoding="utf-8").read()
    before = len(re.findall(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", s))

    def blk(m):
        return m.group(1) + convert_css(m.group(2)) + m.group(3)

    s2 = STYLE_RE.sub(blk, s)
    # 模板里的窗口底色（page-meta / navigation-bar）用字面量
    s2 = re.sub(r'#(?:F1F3F9|F4F7F5|f1f3f9|f4f7f5)\b', '#F6F7F5', s2)
    after = len(re.findall(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", s2))
    if s2 != s:
        open(p, "w", encoding="utf-8").write(s2)
    total[rel] = before - after
    print("%-46s %3d -> %3d" % (rel, before, after))

print("\ntotal replaced:", sum(total.values()))
