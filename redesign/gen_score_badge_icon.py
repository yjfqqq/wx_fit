# -*- coding: utf-8 -*-
"""生成「饮食评分」专属图标：星级徽章 = 圆环 + 实心五角星。

产出 miniapp/src/static/icons/score-badge_ai.png（128x128，AI 紫）。
AppIcon 用 mask 只取 alpha，所以形状是唯一要紧的；颜色由 color prop 决定，
这里填 AI 紫只是为了不支持 mask 时的 fallback。
运行后需再跑 gen_icons_datauri.py 重新生成 icons/index.js。
"""
import math
import os

from PIL import Image, ImageDraw

SIZE = 128
OUT = r"C:\Users\admin\Desktop\wx_fit\miniapp\src\static\icons\score-badge_ai.png"
COLOR = (139, 124, 246, 255)  # --color-ai #8B7CF6

C = SIZE / 2.0
# 与 Tabler 24 网格的 2px 描边同比例（2/24 ≈ 0.083）；128 网格 → ~10px
STROKE = max(2, round(SIZE * 0.085))


def star_points(cx, cy, r_out, r_in, n=5, start=-90.0):
    pts = []
    for i in range(n * 2):
        ang = math.radians(start + i * (360.0 / (n * 2)))
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def build():
    # alpha 画布：只画形状
    mask = Image.new("L", (SIZE, SIZE), 0)
    d = ImageDraw.Draw(mask)

    # 外圆环（描边圆）
    r_ring = SIZE * 0.44
    d.ellipse(
        [C - r_ring, C - r_ring, C + r_ring, C + r_ring],
        outline=255,
        width=STROKE,
    )

    # 内部实心五角星
    r_out = SIZE * 0.235
    r_in = r_out * 0.44
    d.polygon(star_points(C, C, r_out, r_in), fill=255)

    # 上色（fallback 用）：RGB = AI 紫，A = 形状
    img = Image.new("RGBA", (SIZE, SIZE), COLOR[:3] + (0,))
    img.putalpha(mask)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    print("saved", OUT, img.size)


if __name__ == "__main__":
    build()
