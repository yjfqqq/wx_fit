# -*- coding: utf-8 -*-
"""按需生成微信小程序使用的 Tabler PNG 图标。

图标仅在构建前生成，不增加小程序运行时依赖：
Tabler (Iconify API) -> SVG -> sharp -> 透明 PNG。

运行：python scripts/gen_icons.py（仅补齐缺失资源）
强制重生成：python scripts/gen_icons.py --force
如 sharp 不在默认候选目录，可通过 ICON_SHARP_DIR 指向包含 sharp 的 node_modules。
"""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
STATIC = HERE.parent / "src" / "static"
TABBAR_OUT = STATIC / "tabbar"
ICON_OUT = STATIC / "icons"
TABBAR_OUT.mkdir(parents=True, exist_ok=True)
ICON_OUT.mkdir(parents=True, exist_ok=True)

# 原生 TabBar：输出文件名 -> Tabler 图标名。
TABBAR_ICONS = {
    "tab_today": "home",
    "tab_record": "clipboard-text",
    "tab_trend": "chart-line",
    "tab_profile": "user",
}

# 页面图标：输出文件名 -> (Tabler 图标名, 实际需要的颜色变体)。
# 只声明代码中使用到的图标和变体，避免下载完整图标库。
PAGE_ICONS = {
    "alert-triangle": ("alert-triangle", ("amber", "amber_dark", "white")),
    "arrow-right": ("arrow-right", ("default", "default_dark")),
    "bell": ("bell", ("brand", "brand_dark")),
    "bolt": ("bolt", ("default", "default_dark", "white")),
    "calendar-stats": ("calendar-stats", ("blue", "blue_dark")),
    "calendar-week": ("calendar-week", ("brand", "brand_dark", "white")),
    "chart-line": ("chart-line", ("default", "default_dark", "brand", "brand_dark", "white")),
    "check": ("check", ("brand", "brand_dark", "white")),
    "chevron-left": ("chevron-left", ("default", "default_dark")),
    "chevron-right": ("chevron-right", ("default", "default_dark")),
    "chevron-down": ("chevron-down", ("default", "default_dark")),
    "database-export": ("database-export", ("blue", "blue_dark")),
    "flame": ("flame", ("amber", "amber_dark", "white")),
    "gender-female": ("gender-female", ("default", "default_dark", "brand", "brand_dark")),
    "gender-male": ("gender-male", ("default", "default_dark", "brand", "brand_dark")),
    "help-circle": ("help-circle", ("default", "default_dark")),
    "run": ("run", ("blue", "blue_dark", "white")),
    "search": ("search", ("default", "default_dark")),
    "sparkles": ("sparkles", ("white",)),
    "star": ("star", ("default", "default_dark", "amber", "amber_dark")),
    "target": ("target", ("brand", "brand_dark", "blue", "blue_dark", "white")),
    "tools-kitchen-2": ("tools-kitchen-2", ("amber", "amber_dark")),
    "trophy": ("trophy", ("brand", "brand_dark", "white")),
    "bulb": ("bulb", ("amber", "amber_dark")),
    "user-edit": ("user-edit", ("default", "default_dark")),
    # 餐次图标：与 record 页 mt1~mt4 的配色一一对应（早=琥珀 / 午=品牌绿 / 晚=蓝 / 加餐=中性）
    "meal-sunrise": ("sunrise", ("amber", "amber_dark")),
    "meal-sun": ("sun", ("brand", "brand_dark")),
    "meal-moon": ("moon", ("blue", "blue_dark")),
    "meal-cookie": ("cookie", ("default", "default_dark")),
    # ---------- 减肥日历 ----------
    # calendar 月历 / scale 体重 / tools-kitchen-2 饮食 / shoe 步数 / run 运动
    "calendar": ("calendar", ("default", "default_dark", "brand", "brand_dark")),
    "scale": ("scale", ("default", "default_dark", "brand", "brand_dark")),
    "shoe": ("shoe", ("default", "default_dark", "brand", "brand_dark")),
    "tools-kitchen-2": (
        "tools-kitchen-2",
        ("amber", "amber_dark", "default", "default_dark"),
    ),
    "run": ("run", ("blue", "blue_dark", "white", "brand", "brand_dark")),
    "flame": ("flame", ("amber", "amber_dark", "white", "brand", "brand_dark")),
    "plus": ("plus", ("white", "default", "default_dark")),
    "edit": ("edit", ("default", "default_dark", "brand", "brand_dark")),
    "alert-circle": (
        "alert-circle",
        ("amber", "amber_dark", "default", "default_dark"),
    ),
}

COLORS = {
    "default": "52665B",
    "default_dark": "B7C8BE",
    "brand": "0E9E68",
    "brand_dark": "4ECB8B",
    "amber": "C47A16",
    "amber_dark": "F1B85A",
    "danger": "A8322A",
    "danger_dark": "FF8A82",
    "blue": "2A6A9E",
    "blue_dark": "78B8E8",
    "white": "FFFFFF",
}
TABBAR_COLORS = {"gray": "9AAEA2", "green": "0E9E68"}
API_HOSTS = (
    "https://api.iconify.design",
    "https://api.simplesvg.com",
    "https://api.unisvg.com",
)
FORCE = "--force" in sys.argv


def find_sharp_dir():
    candidates = []
    if os.environ.get("ICON_SHARP_DIR"):
        candidates.append(Path(os.environ["ICON_SHARP_DIR"]))
    candidates.extend(
        [
            HERE.parent / "node_modules",
            Path.home() / ".cache" / "codex-runtimes" / "codex-primary-runtime" / "dependencies" / "node" / "node_modules",
            Path.home() / ".workbuddy" / "binaries" / "node" / "workspace" / "node_modules",
        ]
    )
    for candidate in candidates:
        if (candidate / "sharp").is_dir():
            return candidate
    return None


NODE = shutil.which("node")
SHARP_DIR = find_sharp_dir()
if not NODE or not SHARP_DIR:
    print("未找到 Node 或 sharp。请安装 sharp，或设置 ICON_SHARP_DIR。", file=sys.stderr)
    sys.exit(1)

CONVERTER = r"""
const sharp = require('sharp');
const fs = require('fs');
const [input, output, size] = process.argv.slice(2);
sharp(fs.readFileSync(input), { density: 384 })
  .resize(Number(size), Number(size))
  .png()
  .toFile(output)
  .catch((error) => { console.error(error); process.exit(1); });
"""


def fetch_svg(icon, color):
    path = f"/tabler/{urllib.parse.quote(icon)}.svg?color=%23{color}&width=24&height=24"
    errors = []
    for host in API_HOSTS:
        try:
            request = urllib.request.Request(host + path, headers={"User-Agent": "wx-fit-tabler-generator"})
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read()
            if b"<svg" in data:
                return data
            errors.append(f"{host}: 非 SVG 响应")
        except Exception as error:
            errors.append(f"{host}: {error}")
    raise RuntimeError(f"Tabler 图标下载失败: {icon}\n" + "\n".join(errors))


def render(icon, color, output, size, converter):
    if output.exists() and not FORCE:
        return False
    svg_path = HERE / f"._icon_{output.stem}.svg"
    svg_path.write_bytes(fetch_svg(icon, color))
    env = dict(os.environ, NODE_PATH=str(SHARP_DIR))
    try:
        subprocess.run(
            [NODE, str(converter), str(svg_path), str(output), str(size)],
            env=env,
            check=True,
        )
    finally:
        svg_path.unlink(missing_ok=True)
    return True


def main():
    converter = HERE / "._icon_converter.cjs"
    converter.write_text(CONVERTER, encoding="utf-8")
    generated = 0
    try:
        for output_name, icon in TABBAR_ICONS.items():
            for variant, color in TABBAR_COLORS.items():
                generated += int(render(icon, color, TABBAR_OUT / f"{output_name}_{variant}.png", 81, converter))
        for output_name, (icon, variants) in PAGE_ICONS.items():
            for variant in variants:
                generated += int(render(icon, COLORS[variant], ICON_OUT / f"{output_name}_{variant}.png", 72, converter))
    finally:
        converter.unlink(missing_ok=True)
        for temp in HERE.glob("._icon_*.svg"):
            temp.unlink(missing_ok=True)
    print(f"已生成 {generated} 个 Tabler PNG 图标。")


if __name__ == "__main__":
    main()
