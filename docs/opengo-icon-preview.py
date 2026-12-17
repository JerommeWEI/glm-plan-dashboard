# -*- coding: utf-8 -*-
"""OpenGo 订阅额度槽 · 图标候选渲染（方案预览，不改生产代码）。

用 main.py 的绘制原语（_draw_ring / _draw_deepseek_mark / create_widget_image）
按当前状态轨风格画 4 个候选图标，放到现有 5 槽状态轨里看实际比例。
用法：python docs/opengo-icon-preview.py
产物：docs/opengo-icon-preview.png
"""
from __future__ import annotations

import math
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import main

OUT = Path(__file__).with_suffix(".png")
S = main.SS
W, H = 44, 60                      # 单槽 1× 尺寸
CX, CY = W / 2, 28.0               # 槽中心
RADIUS, STROKE = 15.0, main.WHALE_API_RING_STROKE
STROKE_PX = int(round(STROKE * S))
GLYPH = 12.0

# 沿用当前两槽的示意数值
VALUES = {"glm": 100.0, "codex": 57.0, "deepseek": 285.0, "deepseek_api": 196.0}
POMO = main._pomo_state(datetime(2026, 12, 17, 10, 0))

OPENCODE_LIGHT = (238, 238, 238, 255)   # 品牌规范 dark 版 ink #EEEEEE
OPENCODE_INNER = (110, 110, 118, 255)   # 内芯下半块（品牌 #4B4B4B，深底上抬亮一档）
GRAPHITE_DISC = (46, 46, 52, 255)       # 石墨底盘
BLUE_DISC = main.DEEPSEEK_DISC          # 与两只鲸鱼同底盘 #
AQUA = (43, 199, 180, 255)              # 订阅额度环：青绿
BLUE_RING = (92, 132, 255, 255)         # 蓝色环


# ── 候选图标（坐标均为 1×，内部按 SS 放大）─────────────────────────────

def draw_opencode_frame(d, cx, cy, height, inner=True):
    """OpenCode 官方方框标：外框 + 内芯（上镂空/下实心）。

    品牌 viewBox 240×300：外框 0..240、内芯 60..180 × 60..240，
    内芯下半 120..240 为深色块。"""
    k = height / 300.0
    hw, hh = 120 * k, 150 * k
    outer = [cx - hw, cy - hh, cx + hw, cy + hh]
    d.rectangle(outer, fill=OPENCODE_LIGHT)
    hole = [cx - 60 * k, cy - 90 * k, cx + 60 * k, cy + 90 * k]
    # 上半镂空露出底盘
    d.rectangle([hole[0], hole[1], hole[2], cy + 30 * k], fill=GRAPHITE_DISC)
    if inner:
        d.rectangle([hole[0], cy + 30 * k, hole[2], hole[3]], fill=OPENCODE_INNER)


def draw_open_frame_on_disc(img, cx, cy, disc):
    d = ImageDraw.Draw(img)
    main._draw_icon_disc(d, cx, cy, GLYPH * 0.75 * S, disc)
    draw_opencode_frame(d, cx, cy, GLYPH * 1.16 * S)


def draw_cycle_arrow(img, d, cx, cy, r, color):
    """订阅循环箭头：圆环留 70° 缺口 + 三角箭头。"""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(layer)
    sw = max(2, round(1.5 * S))
    dl.arc([cx - r, cy - r, cx + r, cy + r], 300, 640, fill=color, width=sw)
    ang = math.radians(-20)
    hx, hy = cx + r * math.cos(ang), cy + r * math.sin(ang)
    # 箭头朝向切向
    tx, ty = -math.sin(ang), math.cos(ang)
    nx, ny = math.cos(ang), math.sin(ang)
    a = 0.55 * S + sw / 2
    b = 0.30 * S + sw / 2
    dl.polygon([(hx + tx * a, hy + ty * a),
                (hx + nx * b, hy + ny * b),
                (hx - nx * b, hy - ny * b)], fill=color)
    img.alpha_composite(layer)


def draw_whale_mark(img, cx, cy, size, color=None, offset=(0.0, 0.0)):
    whale = main._deepseek_whale_mask()
    if whale is None:
        return
    ww = max(1, int(round(size * 14.0 / 12.0)))
    wh = max(1, int(round(ww * whale.height / whale.width)))
    g = whale.resize((ww, wh), Image.LANCZOS)
    img.alpha_composite(g, (int(round(cx - ww / 2 + offset[0])),
                            int(round(cy - wh / 2 + offset[1]))))


def slot_image(kind, remaining=75.0, color=AQUA, active=False, now=0.6):
    """画一整个 44×60 的候选槽（返回最终 1× RGBA）。"""
    s = S
    img = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = CX * s, CY * s
    frac = max(0.0, min(1.0, remaining / 100.0))

    if kind == "A1":       # 石墨盘 + OpenCode 方框标
        main._draw_ring(d, img, cx, cy, RADIUS * s, STROKE_PX, frac, color)
        draw_open_frame_on_disc(img, cx, cy, GRAPHITE_DISC)
    elif kind == "A2":     # 蓝盘 + OpenCode 方框标
        main._draw_ring(d, img, cx, cy, RADIUS * s, STROKE_PX, frac, color)
        draw_open_frame_on_disc(img, cx, cy, BLUE_DISC)
    elif kind == "B":      # 蓝盘白鲸 + 右下循环箭头徽标
        main._draw_ring(d, img, cx, cy, RADIUS * s, STROKE_PX, frac, color)
        d = ImageDraw.Draw(img)
        main._draw_icon_disc(d, cx, cy, GLYPH * 0.75 * s, BLUE_DISC)
        draw_whale_mark(img, cx - 0.9 * s, cy - 1.1 * s, GLYPH * 0.70 * s)
        # 徽标底盘：挖出右下角一小块深色，再画青绿箭头
        bx, by = cx + 5.3 * s, cy + 5.0 * s
        d = ImageDraw.Draw(img)
        d.ellipse([bx - 4.4 * s, by - 4.4 * s, bx + 4.4 * s, by + 4.4 * s],
                  fill=main.RAIL_BG)
        draw_cycle_arrow(img, d, bx, by, 2.8 * s, color)
    elif kind == "C":      # 石墨盘 + 方框标里放白鲸
        main._draw_ring(d, img, cx, cy, RADIUS * s, STROKE_PX, frac, color)
        d = ImageDraw.Draw(img)
        main._draw_icon_disc(d, cx, cy, GLYPH * 0.75 * s, GRAPHITE_DISC)
        # 方框标当外框，中央留鲸鱼
        k = GLYPH * 1.02 * s / 300.0
        hw, hh = 120 * k, 150 * k
        d.rectangle([cx - hw, cy - hh, cx + hw, cy + hh], fill=OPENCODE_LIGHT)
        d.rectangle([cx - 60 * k, cy - 90 * k, cx + 60 * k, cy + 90 * k],
                    fill=GRAPHITE_DISC)
        draw_whale_mark(img, cx, cy + 0.2 * s, GLYPH * 0.56 * s)
    elif kind == "D":      # 纯蓝鲸（对照：现有 DeepSeek 平台余额槽）
        main._draw_ring(d, img, cx, cy, RADIUS * s, STROKE_PX, frac, color)
        d = ImageDraw.Draw(img)
        main._draw_icon_disc(d, cx, cy, GLYPH * 0.75 * s, BLUE_DISC)
        main._draw_deepseek_mark(img, cx, cy, GLYPH * s)

    if active:
        main._draw_activity_overlay(img, cx, cy, RADIUS * s, "busy", now)

    # 环下文字：与现有槽一致（11pt，y = 槽顶 + 19）
    f = main._load_font(main.NUM_FONT, 11 * s)
    text = f"{remaining:.0f}%"
    d = ImageDraw.Draw(img)
    bb = d.textbbox((0, 0), text, font=f)
    d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], (CY + 19) * s - bb[1]), text,
           font=f, fill=main.TEXT_SUB)
    return img.resize((W, H), Image.LANCZOS)


# ── 演示用的整条状态轨（现有 4 槽 + 候选槽 + 番茄钟）───────────────────

def rail_with(kind, color=AQUA, remaining=75.0, active=False, now=0.6):
    """返回 44×(60·6+12) 的整轨：现有槽用生产渲染，候选槽用 slot_image。"""
    top_keys = ("glm", "codex", "deepseek", "deepseek_api")
    top = main.create_widget_image(VALUES, POMO, 0, slots=top_keys, now=now)
    pomo = main.create_widget_image(VALUES, POMO, 0, slots=("pomo",), now=now)
    height = main._widget_h(6)
    s = S
    base = Image.new("RGBA", (W * s, height * s), (0, 0, 0, 0))
    bd = ImageDraw.Draw(base)
    bd.rounded_rectangle([0, 0, W * s - 1, height * s - 1],
                         radius=main.RAIL_RADIUS * s, fill=main.RAIL_BG,
                         outline=main.RAIL_HAIRLINE, width=2)
    rail = base.resize((W, height), Image.LANCZOS)
    rail.alpha_composite(top, (0, 0))
    cand = slot_image(kind, remaining=remaining, color=color,
                      active=active, now=now)
    rail.alpha_composite(cand, (0, 4 * 60))            # 第 5 槽（0 基索引 4）
    rail.alpha_composite(pomo.crop((0, 0, W, 60)), (0, 5 * 60))
    return rail


# ── 预览板 ─────────────────────────────────────────────────────────────

BG = (16, 17, 21)
TXT = (238, 240, 246)
DIM = (150, 156, 170)
WARM = (255, 208, 122)
ACCENT = (122, 158, 255)

CANDS = [
    ("A1", "石墨盘 · 方框标（推荐）", "官方方框标压在石墨底盘，青绿额度环；\n与两槽蓝鲸不撞色。", AQUA),
    ("A2", "蓝盘 · OpenCode 方框标", "同一方框标换回 DeepSeek 蓝盘，\n延续「蓝鲸是同一位」的家族色。", AQUA),
    ("B", "蓝鲸 · 循环箭头徽标", "沿用白鲸剪影，右下角压青绿↻徽标\n表示「订阅循环」；12px 下最拥挤。", AQUA),
    ("C", "方框标 · 内嵌白鲸", "OpenCode 方框当外框、白鲸居中，\n图形最多，缩到 12px 会糊。", AQUA),
    ("D", "对照 · 现有 DeepSeek 余额槽", "现有生产图标（蓝盘白鲸 + 蓝环），\n仅作对照，不是候选。", main.DEEPSEEK_BLUE),
]


def make_sheet():
    col_w = 290
    cands = CANDS[:4]
    sheet_w = 60 + col_w * len(cands) + 20
    sheet_h = 1130
    sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
    d = ImageDraw.Draw(sheet)
    f = lambda size, bold=True: main._load_font(main.ZH_FONT, size, 700 if bold else 400)
    fnum = lambda size: main._load_font(main.NUM_FONT, size)

    d.text((60, 30), "OpenGo 订阅额度槽 · 图标候选", font=f(28), fill=TXT)
    d.text((60, 78),
           "按现有状态轨原尺寸绘制：槽宽 44px、图标 12px、外环 15px、环下 11pt 数字。左侧为 4× 放大，下面附 1× / 2× 原尺寸与整轨。",
           font=f(14, False), fill=DIM)

    zoom = 4
    zoom_y = 146
    zoom_w, zoom_h = W * zoom, H * zoom
    for i, (kind, name, desc, color) in enumerate(cands):
        x = 60 + i * col_w
        d.text((x, 112), f"{kind}  {name}", font=f(17), fill=TXT)
        slot = slot_image(kind, 75.0, color)
        big = slot.resize((zoom_w, zoom_h), Image.LANCZOS)
        tile = Image.new("RGB", (zoom_w + 24, zoom_h + 24), (22, 23, 28))
        tile.paste(big, (12, 12), big)
        d.rounded_rectangle([x, zoom_y, x + zoom_w + 23, zoom_y + zoom_h + 23],
                            radius=10, fill=(22, 23, 28), outline=(44, 46, 54))
        sheet.paste(tile, (x, zoom_y))
        yy = zoom_y + zoom_h + 38
        for line in desc.split("\n"):
            d.text((x, yy), line, font=f(14, False), fill=DIM)
            yy += 24
        small_y = yy + 10
        sheet.paste(slot, (x, small_y), slot)
        d.text((x, small_y + 66), "1×", font=fnum(13), fill=DIM)
        twice = slot.resize((W * 2, H * 2), Image.LANCZOS)
        sheet.paste(twice, (x + 64, small_y), twice)
        d.text((x + 64, small_y + 130), "2×", font=fnum(13), fill=DIM)

    # 整条状态轨（含候选槽）1×
    rail_y = 706
    d.text((60, rail_y - 34), "整条状态轨 1×（现有 4 槽 + OpenGo 候选槽 + 番茄钟；示意值）",
           font=f(15), fill=ACCENT)
    for i, (kind, name, desc, color) in enumerate(cands):
        x = 60 + i * col_w
        rail = rail_with(kind, color)
        sheet.paste(rail, (x + 40, rail_y), rail)
        d.text((x + 96, rail_y + 80), f"{kind}", font=f(16), fill=TXT)
        d.text((x + 96, rail_y + 106), name.split(" · ")[0], font=f(13, False), fill=DIM)

    d.text((60, sheet_h - 34),
           "示意渲染（docs/opengo-icon-preview.py），尚未写入 main.py；候选槽位于 deepseek_api 之后、番茄钟之前。",
           font=f(13, False), fill=DIM)
    sheet.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    make_sheet()
