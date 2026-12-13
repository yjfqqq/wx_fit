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
import tempfile
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
STATIC = HERE.parent / "src" / "static"
TABBAR_OUT = STATIC / "tabbar"
ICON_OUT = HERE.parent / "assets" / "icons"
TABBAR_OUT.mkdir(parents=True, exist_ok=True)
ICON_OUT.mkdir(parents=True, exist_ok=True)

# 原生 TabBar：输出文件名 -> Tabler 图标名。
TABBAR_ICONS = {
    "tab_today": "home",
    "tab_record": "clipboard-text",
    "tab_ai": "sparkles",
    "tab_profile": "user",
}

# 页面图标：输出文件名 -> (Tabler 图标名, 实际需要的颜色变体)。
# 只声明代码中使用到的图标和变体，避免下载完整图标库。
PAGE_ICONS = {
    "activity": ("activity", ("default",)),
    "arrow-up": ("arrow-up", ("white",)),
    "history": ("history", ("ink2",)),
    "alert-circle": ("alert-circle", ("default",)),
    "alert-triangle": ("alert-triangle", ("amber",)),
    "barbell": ("barbell", ("cyan",)),
    "bell": ("bell", ("brand",)),
    "bike": ("bike", ("default",)),
    "bolt": ("bolt", ("default",)),
    "bulb": ("bulb", ("amber",)),
    "calculator": ("calculator", ("amber",)),
    "calendar": ("calendar", ("default",)),
    "cheese": ("cheese", ("amber-deep",)),
    "calendar-stats": ("calendar-stats", ("blue",)),
    "calendar-week": ("calendar-week", ("brand",)),
    "camera": ("camera", ("brand",)),
    "chart-line": ("chart-line", ("default",)),
    "check": ("check", ("brand",)),
    "chevron-down": ("chevron-down", ("default",)),
    "chevron-left": ("chevron-left", ("default",)),
    "chevron-right": ("chevron-right", ("default",)),
    "database-export": ("database-export", ("blue",)),
    "drop": ("droplet", ("azure",)),
    "edit": ("edit", ("default",)),
    "flag": ("flag", ("cyan",)),
    "flame": ("flame", ("amber-deep",)),
    "gender-female": ("gender-female", ("default",)),
    "gender-male": ("gender-male", ("default",)),
    "heartbeat": ("heartbeat", ("default",)),
    "help-circle": ("help-circle", ("default",)),
    # 餐次图标：与 record 页 mt1~mt4 的配色一一对应（早=琥珀 / 午=品牌绿 / 晚=蓝 / 加餐=中性）
    "meal-sunrise": ("sunrise", ("amber",)),
    "meal-sun": ("sun", ("brand",)),
    "meal-moon": ("moon", ("blue",)),
    "meal-cookie": ("cookie", ("default",)),
    "meat": ("meat", ("green",)),
    "minus": ("minus", ("default",)),
    "photo": ("photo", ("default",)),
    "plus": ("plus", ("default",)),
    "refresh": ("refresh", ("brand",)),
    "report-analytics": ("report-analytics", ("azure",)),
    "run": ("run", ("default",)),
    "scale": ("scale", ("default",)),
    "search": ("search", ("default",)),
    "settings": ("settings", ("azure",)),
    "shoe": ("shoe", ("default",)),
    "sparkles": ("sparkles", ("ai",)),
    "star": ("star", ("default",)),
    "swimming": ("swimming", ("default",)),
    "target": ("target", ("blue",)),
    "trend-down": ("trending-down", ("default",)),
    "trend-up": ("trending-up", ("amber-deep",)),
    "weight": ("weight", ("green",)),
    "tools-kitchen-2": ("tools-kitchen-2", ("default",)),
    "trash": ("trash", ("default",)),
    "trophy": ("trophy", ("brand",)),
    "user-edit": ("user-edit", ("default",)),
    "walk": ("walk", ("default",)),
}

COLORS = {
    # v4 晨蓝遗留色（default/brand/amber/blue/danger/white 档）
    "default": "656E8C",
    "brand": "3B49B8",
    "amber": "A8620A",
    "danger": "D04538",
    "blue": "0B6A99",
    "white": "FFFFFF",
    # V20 语义色：青绿 brand-700 / 湖青 cyan-600 / 晴蓝 azure-600 / 琥珀 amber-700
    "green": "0C6E4D",
    "cyan": "0B7387",
    "azure": "2360C4",
    "amber-deep": "87471C",
    "energy": "D9480F",
    "sport": "1864AB",
    "water": "1971C2",
    "meal": "A85B12",
    "protein": "9C4221",
    "carb": "8B6914",
    "fat": "A67C00",
    # AI 助手页：深色语义档，压在浅底胶囊上保证对比度
    "ink2": "66716C",
    "ai": "8B7CF6",
    "food-deep": "B4622E",
    "weight-deep": "2E7A62",
    "water-deep": "2E7F8D",
    "sport-deep": "3D6FBF",
}
TABBAR_COLORS = {"gray": "64726C", "brand": "0C6E4D"}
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


NODE = shutil.which("node",)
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
    # 中间文件一律落在系统临时目录：不污染仓库，也不受工作区删除保护影响。
    svg_fd, svg_name = tempfile.mkstemp(prefix="wxfit-icon-", suffix=".svg")
    os.close(svg_fd)
    svg_path = Path(svg_name)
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
    fd, converter_name = tempfile.mkstemp(prefix="wxfit-icon-", suffix=".cjs")
    os.close(fd)
    converter = Path(converter_name)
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
    print(f"已生成 {generated} 个 Tabler PNG 图标。")


if __name__ == "__main__":
    main()