# -*- coding: utf-8 -*-
"""DeepSeek 余额槽位 · 两态配色示例（预览图生成器，仅出图，不改动 main.py）。

用法：python docs/deepseek-balance-preview.py
输出：docs/deepseek-preview-50-yellow.png、docs/deepseek-preview-5-red.png
"""
import importlib.util
import io
from pathlib import Path

import resvg_py
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
_ASSETS = Path(__file__).resolve().parent.parent / "assets"
_spec = importlib.util.spec_from_file_location("dash_main", ROOT / "main.py")
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)
S = m.SS

# ── palette ────────────────────────────────────────────────────────────────
DS_BLUE = (77, 107, 254)            # #4D6BFE DeepSeek brand blue
DS_DISC = (52, 80, 232)
DS_YELLOW = (255, 214, 10)          # 与 main.py YELLOW 相同 (#FFD60A)
DS_YELLOW_DISC = (158, 112, 0)
DS_RED = (255, 69, 58)              # 与 main.py RED 相同 (#FF453A)
DS_RED_DISC = (146, 34, 30)

WHITE = (255, 255, 255)

# 图标本体始终是 DeepSeek 蓝，只有外环随余额级别变色。
DS_DISC_FIXED = DS_DISC

STATES = {
    "yellow": {
        "ring": DS_YELLOW, "accent": DS_YELLOW,
        "short": "¥50", "value": "¥50.00", "label": "亮黄色预警",
        "note": "余额 ¥50.00，已触及黄色阈值",
    },
    "red": {
        "ring": DS_RED, "accent": DS_RED,
        "short": "¥5", "value": "¥5.00", "label": "亮红色预警",
        "note": "余额 ¥5.00，已触及红色阈值",
    },
}

LEGEND = [
    ("正常", "> ¥50", DS_BLUE, "正常"),
    ("亮黄色预警", "¥5 < 余额 ≤ ¥50", DS_YELLOW, "yellow"),
    ("亮红色预警", "余额 ≤ ¥5", DS_RED, "red"),
]


def _whale_mask():
    png = resvg_py.svg_to_bytes(svg_path=str(_ASSETS / "deepseek-whale.svg"), width=256, height=256)
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    a = im.getchannel("A")
    a = a.crop(a.getbbox())
    out = Image.new("RGBA", a.size, WHITE + (0,))
    out.putalpha(a)
    return out


WHALE = _whale_mask()


# ── 1× 原件渲染（复用 main.py 的画法，超采样 SS 后缩回目标倍率） ────────────
def render_rail(state="yellow", scale=2, values=(99, 99), pomo_progress=0.92, pomo_stage="rest"):
    keys = ("glm", "codex", "deepseek", "pomo")
    specs = m._slot_specs(list(keys))
    height = m._widget_h(len(keys))
    cw, ch = m.WIDGET_W * S, height * S
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=m.RAIL_RADIUS * S,
                        fill=m.RAIL_BG, outline=m.RAIL_HAIRLINE, width=2)
    cx = cw / 2
    radius, stroke = 15 * S, 3 * S
    glyph = 12 * S
    pct_font = m._load_font(m.NUM_FONT, 11 * S)

    def draw_centered(y, text, color):
        bbox = d.textbbox((0, 0), text, font=pct_font)
        d.text((cx - (bbox[2] - bbox[0]) / 2 - bbox[0], y * S - bbox[1]),
               text, font=pct_font, fill=color)

    st = STATES[state]
    for i, key in enumerate(keys):
        cy = specs[i][1] * S
        if key == "glm":
            m._draw_ring(d, img, cx, cy, radius, stroke, values[0] / 100, m.GLM_BLUE)
            m._draw_icon_disc(d, cx, cy, glyph * 0.75, m.GLM_BLUE)
            m._draw_glm_mark(d, cx, cy, glyph)
            draw_centered(specs[i][1] + 19, f"{values[0]:.0f}%", m.TEXT_SUB)
        elif key == "codex":
            m._draw_ring(d, img, cx, cy, radius, stroke, values[1] / 100, m.CODEX_MAGENTA)
            m._draw_icon_disc(d, cx, cy, glyph * 0.75, m.CODEX_DISC)
            m._draw_codex_mark(d, cx, cy, glyph)
            draw_centered(specs[i][1] + 19, f"{values[1]:.0f}%", m.TEXT_SUB)
        elif key == "deepseek":
            # 只有外环随余额变色；底盘与鲸鱼保持 DeepSeek 蓝 + 白，余额文字用默认灰白。
            m._draw_ring(d, img, cx, cy, radius, stroke, 1.0, st["ring"] + (255,))
            m._draw_icon_disc(d, cx, cy, glyph * 0.75, DS_DISC_FIXED + (255,))
            ww = int(round(14.0 * S))
            wh = int(round(ww * WHALE.height / WHALE.width))
            wm = WHALE.resize((ww, wh), Image.LANCZOS)
            img.alpha_composite(wm, (int(round(cx - ww / 2)), int(round(cy - wh / 2))))
            draw_centered(specs[i][1] + 19, st["short"], m.TEXT_SUB)
        else:  # pomo
            sc = m._stage_color(pomo_stage)
            m._draw_ring(d, img, cx, cy, radius, stroke, pomo_progress, sc)
            m._draw_icon_disc(d, cx, cy, glyph * 0.75, sc)
            m._draw_pomodoro_mark(d, cx, cy, glyph, (248, 248, 250, 255))
            draw_centered(specs[i][1] + 19, f"{pomo_progress * 100:.0f}%", m.TEXT_SUB)

    return img.resize((m.WIDGET_W * scale, height * scale), Image.LANCZOS)


def render_detail(value_text, state="yellow", scale=1):
    s = S
    cw, ch = m.PANEL_W * s, m.PANEL_H * s
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=12 * s, fill=(24, 24, 27, 232),
                        outline=m.HAIRLINE, width=2)
    d.line([(14 * s, 2 * s), ((m.PANEL_W - 14) * s, 2 * s)], fill=m.TOP_LIGHT, width=s)
    st = STATES[state]
    accent = st["accent"] + (255,)
    title_font = m._load_font(m.ZH_FONT, 10 * s, m.ZH_WEIGHT)
    value_font = m._load_font(m.NUM_FONT, 22 * s)
    meta_font = m._load_font(m.ZH_FONT, 9 * s, m.ZH_WEIGHT)
    d.text((12 * s, 8 * s), "DeepSeek 余额", font=title_font, fill=m.TEXT_SUB)
    # 详情卡大数字保持 DeepSeek 蓝（与 GLM 卡用品牌色一致），仅小字状态行用预警色。
    d.text((12 * s, 25 * s), value_text, font=value_font, fill=DS_BLUE + (255,))
    d.text((84 * s, 23 * s), "充值余额", font=meta_font, fill=m.TEXT_SUB)
    d.text((84 * s, 40 * s), st["label"], font=meta_font, fill=accent)
    return img.resize((m.PANEL_W * scale, m.PANEL_H * scale), Image.LANCZOS)


# ── 展示用版面 ─────────────────────────────────────────────────────────────
W, H = 920, 600
RAIL_X, RAIL_Y, RAIL_SCALE = 792, 40, 2
CARD_SCALE = 2


def _font(spec, px, weight=None):
    return m._load_font(spec, int(round(px)), weight)


def _text_w(d, text, font):
    b = d.textbbox((0, 0), text, font=font)
    return b[2] - b[0]


def _soft_shadow(canvas, box, radius, blur, alpha, dy=8):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    ld.rounded_rectangle([x0, y0 + dy, x1, y1 + dy], radius=radius, fill=(0, 0, 0, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    canvas.paste(layer, (0, 0), layer)


def _accent_glow(canvas, cx, cy, rx, ry, color, alpha, blur):
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    canvas.paste(layer, (0, 0), layer)


def _rounded_bg():
    base = Image.new("RGB", (W, H))
    d0 = ImageDraw.Draw(base)
    top, bottom = (17, 20, 29), (8, 9, 13)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(round(top[k] + (bottom[k] - top[k]) * t)) for k in range(3))
        d0.line([(0, y), (W, y)], fill=c)
    return base


def compose(state="yellow", index=1):
    st = STATES[state]
    accent = st["accent"]
    canvas = _rounded_bg()

    # 右侧柔和状态色氛围光 + 状态轨投影
    _accent_glow(canvas, RAIL_X + 44, RAIL_Y + 296, 120, 190, accent, 34, 70)
    _soft_shadow(canvas, (RAIL_X, RAIL_Y, RAIL_X + 88, RAIL_Y + 504), radius=44, blur=16, alpha=170, dy=10)

    rail = render_rail(state, scale=RAIL_SCALE)
    canvas.paste(rail, (RAIL_X, RAIL_Y), rail)

    # 悬停详情卡（2×），与轨道同倍率，右边贴轨道 16px
    card = render_detail(st["value"], state, scale=CARD_SCALE)
    card_x = RAIL_X - 16 - card.width
    ds_center_y = RAIL_Y + (m._slot_specs(list(("glm", "codex", "deepseek", "pomo")))[2][1]) * RAIL_SCALE
    card_y = int(round(ds_center_y - card.height / 2))
    _soft_shadow(canvas, (card_x, card_y, card_x + card.width, card_y + card.height),
                 radius=24, blur=14, alpha=120, dy=8)
    canvas.paste(card, (card_x, card_y), card)

    d = ImageDraw.Draw(canvas, "RGBA")
    LX = 52

    # 顶部：示例角标 + 说明
    tag_font = _font(m.ZH_FONT, 12.5, m.ZH_WEIGHT)
    tag = f"示例 {index} / 2"
    tw = _text_w(d, tag, tag_font)
    d.rounded_rectangle([LX, 34, LX + tw + 26, 60], radius=13, fill=accent + (40,), outline=accent + (140,), width=2)
    d.text((LX + 13, 38), tag, font=tag_font, fill=accent + (255,))
    d.text((LX + tw + 40, 39), "DeepSeek 余额 · 状态配色示例", font=_font(m.ZH_FONT, 12.5, m.ZH_WEIGHT),
           fill=(255, 255, 255, 150))

    # 标题：小标 + 大金额
    d.text((LX, 84), "DeepSeek 余额", font=_font(m.ZH_FONT, 14, m.ZH_WEIGHT), fill=(255, 255, 255, 175))
    d.text((LX - 2, 106), st["value"], font=_font(m.NUM_FONT, 60), fill=(255, 255, 255, 240))

    # 状态胶囊 + 阈值说明
    chip_font = _font(m.ZH_FONT, 15.5, m.ZH_WEIGHT)
    chip = st["label"]
    cw_ = _text_w(d, chip, chip_font)
    cy0, chh = 206, 34
    d.rounded_rectangle([LX, cy0, LX + cw_ + 34, cy0 + chh], radius=17, fill=accent + (44,), outline=accent + (150,), width=2)
    d.text((LX + 17, cy0 + 5), chip, font=chip_font, fill=accent + (255,))
    d.text((LX + cw_ + 34 + 12, cy0 + 8), st["note"], font=_font(m.ZH_FONT, 12, m.ZH_WEIGHT),
           fill=(255, 255, 255, 140))

    # 阈值图例：当前命中行高亮
    y = 285
    label_font = _font(m.ZH_FONT, 13.5, m.ZH_WEIGHT)
    cond_font = _font(m.ZH_FONT, 12.5, m.ZH_WEIGHT)
    for label, cond, col, key in LEGEND:
        active = key == state
        row_h = 34
        if active:
            d.rounded_rectangle([LX - 10, y - 6, LX + 356, y + row_h - 4], radius=17,
                                fill=col + (34,), outline=col + (110,), width=2)
        dot = 6
        cx0 = LX + 4 if active else LX + 4
        d.ellipse([cx0 - dot, y + 11 - dot, cx0 + dot, y + 11 + dot],
                  fill=col + (255 if active else 130,))
        d.text((LX + 22, y + 1), label, font=label_font,
               fill=col + (255,) if active else (255, 255, 255, 150))
        d.text((LX + 132, y + 2), cond, font=cond_font,
               fill=(255, 255, 255, 210) if active else (255, 255, 255, 120))
        y += 42

    # 底部说明
    note_font = _font(m.ZH_FONT, 11.5, m.ZH_WEIGHT)
    d.text((LX, 452), "鲸鱼图标恒为 DeepSeek 蓝 / 白；只有外环颜色表示预警级别。", font=note_font,
           fill=(255, 255, 255, 105))
    d.text((LX, 474), "不显示百分比：DeepSeek 显示的是账户余额（元），不是额度占比。", font=note_font,
           fill=(255, 255, 255, 105))
    d.text((LX, 496), "阈值：> ¥50 正常（DeepSeek 蓝环） · ¥5 < 余额 ≤ ¥50 亮黄环 · ≤ ¥5 亮红环", font=note_font,
           fill=(255, 255, 255, 105))

    # 右侧标注
    cap_font = _font(m.ZH_FONT, 11.5, m.ZH_WEIGHT)
    cap = "悬停详情卡 · 2×"
    d.text((card_x + 4, card_y - 26), cap, font=cap_font, fill=(255, 255, 255, 120))
    cap2 = "状态轨 · 2× 放大（实际 44×252）"
    cap2w = _text_w(d, cap2, cap_font)
    rx = RAIL_X + 44
    d.text((RAIL_X + 88 - cap2w, RAIL_Y + 512), cap2, font=cap_font, fill=(255, 255, 255, 120))

    return canvas


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent
    a = compose("yellow", 1)
    a.save(out_dir / "deepseek-preview-50-yellow.png")
    b = compose("red", 2)
    b.save(out_dir / "deepseek-preview-5-red.png")
    print("saved:", a.size, b.size)
