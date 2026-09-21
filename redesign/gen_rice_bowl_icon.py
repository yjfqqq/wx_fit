# -*- coding: utf-8 -*-
"""生成「碳水」营养行图标：米饭碗（饭团 + 碗 + 碗脚），实心剪影，小尺寸可读。

产出 miniapp/src/static/icons/rice-bowl_carb.png（128x128，碳水黄 #F2B84F）。
AppIcon 用 mask 只取 alpha；颜色由 color prop 决定，这里填碳水色仅作 fallback。
运行后需再跑 gen_icons_datauri.py 重新生成 icons/index.js。
"""
import os

from PIL import Image, ImageDraw

SIZE = 128
OUT = r"C:\Users\admin\Desktop\wx_fit\miniapp\src\static\icons\rice-bowl_carb.png"
COLOR = (242, 184, 79, 255)  # --color-carb #F2B84F


def build():
    mask = Image.new("L", (SIZE, SIZE), 0)
    d = ImageDraw.Draw(mask)

    # 饭团：上半椭圆 + 底部压平（y=54）
    d.ellipse([30, 14, 98, 56], fill=255)
    d.rectangle([30, 38, 98, 54], fill=255)

    # 碗：下半圆（圆心 y=62，r=42），饭与碗之间留 8px 空隙
    d.pieslice([22, 20, 106, 104], 0, 180, fill=255)

    # 碗脚：圆角矩形
    d.rounded_rectangle([44, 100, 84, 114], radius=6, fill=255)

    img = Image.new("RGBA", (SIZE, SIZE), COLOR[:3] + (0,))
    img.putalpha(mask)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, "PNG", optimize=True)
    print("saved", OUT, img.size)


if __name__ == "__main__":
    build()
