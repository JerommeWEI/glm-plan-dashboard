# -*- coding: utf-8 -*-
"""示例草图：状态轨新增一个「鲸鱼宠物 + U 底」槽位（只出预览图，不改 main.py）。

用法：python docs/whale-slot-preview.py
输出：docs/whale-slot-preview.png
"""
import importlib.util
import io
from pathlib import Path

import resvg_py
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("dash_main", ROOT / "main.py")
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)
S = m.SS

WHALE_SVG = ROOT / "assets" / "deepseek-whale.svg"
PET_SVG = (Path(r"E:\05-Ai Sand Box\dsh-home\profiles\desktop\node_modules")
           / "dsh-plugin-whale-pet" / "assets" / "working.svg")

DS_BLUE = (77, 107, 254)
DS_DISC = (52, 80, 232)
WHALE_U_TOP = (126, 92, 255)
WHALE_U_BOT = (77, 107, 254)

KEYS = ["glm", "codex", "deepseek", "whale", "pomo"]


def _whale_mask():
    png = resvg_py.svg_to_bytes(svg_path=str(WHALE_SVG), width=256, height=256)
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    a = img_alpha = im.getchannel("A")
    a = a.crop(a.getbbox())
    out = Image.new("RGBA", a.size, (255, 255, 255, 0))
    out.putalpha(a)
    return out


WHALE = _whale_mask()


def _pet(height_px):
    png = resvg_py.svg_to_bytes(svg_path=str(PET_SVG), width=int(round(height_px * 116 / 89)),
                              height=height_px)
    return Image.open(io.BytesIO(png)).convert("RGBA")


def _u_tile(img, cx, cy, side, radius):
    """圆角方形底盘：蓝紫渐变 + 半透明大写 U 水印。"""
    w = int(round(side * S))
    grad = Image.new("RGBA", (w, w))
    gd = ImageDraw.Draw(grad)
    for yy in range(w):
        t = yy / max(1, w - 1)
        c = tuple(int(round(WHALE_U_TOP[k] + (WHALE_U_BOT[k] - WHALE_U_TOP[k]) * t)) for k in range(3))
        gd.line([(0, yy), (w, yy)], fill=c + (255,))
    mask = Image.new("L", (w, w), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, w - 1], radius=int(radius * S), fill=255)
    grad.putalpha(mask)
    img.alpha_composite(grad, (int(round(cx - w / 2)), int(round(cy - w / 2))))


def render_rail(scale=2, values=(100, 37), pomo_progress=0.64):
    specs = m._slot_specs(KEYS)
    height = m._widget_h(len(KEYS))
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

    for i, key in enumerate(KEYS):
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
            m._draw_ring(d, img, cx, cy, radius, stroke, 1.0, DS_BLUE + (255,))
            m._draw_icon_disc(d, cx, cy, glyph * 0.75, DS_DISC + (255,))
            ww = int(round(14.0 * S))
            wh = int(round(ww * WHALE.height / WHALE.width))
            img.alpha_composite(WHALE.resize((ww, wh), Image.LANCZOS),
                                (int(round(cx - ww / 2)), int(round(cy - wh / 2))))
            draw_centered(specs[i][1] + 19, "¥206", m.TEXT_SUB)
        elif key == "whale":
            # 新槽草图：蓝紫渐变圆角方底 + 大写 U 水印 + 鲸鱼宠物贴纸
            _u_tile(img, cx, cy, 34, 11)
            ufont = m._load_font(m.NUM_FONT, 27 * S)
            d = ImageDraw.Draw(img)
            d.text((cx, cy - 5.5 * S), "U", font=ufont, fill=(255, 255, 255, 95), anchor="mm")
            pet = _pet(int(round(23 * S)))
            img.alpha_composite(pet, (int(round(cx - pet.width / 2)), int(round(cy - pet.height / 2 + 4 * S))))
            d = ImageDraw.Draw(img)
            draw_centered(specs[i][1] + 19, "¥199", m.TEXT_SUB)
        else:  # pomo
            sc = m._stage_color("rest")
            m._draw_ring(d, img, cx, cy, radius, stroke, pomo_progress, sc)
            m._draw_icon_disc(d, cx, cy, glyph * 0.75, sc)
            m._draw_pomodoro_mark(d, cx, cy, glyph, (248, 248, 250, 255))
            draw_centered(specs[i][1] + 19, f"{pomo_progress * 100:.0f}%", m.TEXT_SUB)

    return img.resize((m.WIDGET_W * scale, height * scale), Image.LANCZOS)


def _bg(W, H):
    base = Image.new("RGB", (W, H))
    d0 = ImageDraw.Draw(base)
    top, bottom = (17, 20, 29), (8, 9, 13)
    for y in range(H):
        t = y / (H - 1)
        d0.line([(0, y), (W, y)],
                fill=tuple(int(round(top[k] + (bottom[k] - top[k]) * t)) for k in range(3)))
    return base


def _font(spec, px, weight=None):
    return m._load_font(spec, int(round(px)), weight)


def compose():
    W, H = 1040, 730
    canvas = _bg(W, H)
    RAIL_X, RAIL_Y, RAIL_SCALE = 900, 34, 2

    # 轨道投影
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        [RAIL_X, RAIL_Y + 10, RAIL_X + 88, RAIL_Y + 634],
        radius=30, fill=(0, 0, 0, 170))
    layer = layer.filter(ImageFilter.GaussianBlur(16))
    canvas.paste(layer, (0, 0), layer)

    rail = render_rail(scale=RAIL_SCALE)
    canvas.paste(rail, (RAIL_X, RAIL_Y), rail)

    d = ImageDraw.Draw(canvas, "RGBA")
    LX = 48
    font_tag = _font(m.ZH_FONT, 13, m.ZH_WEIGHT)
    tag = "示例 · 草案"
    tw = d.textbbox((0, 0), tag, font=font_tag)[2]
    d.rounded_rectangle([LX, 30, LX + tw + 26, 58], radius=14,
                        fill=(126, 92, 255, 46), outline=(150, 130, 255, 150), width=2)
    d.text((LX + 13, 34), tag, font=font_tag, fill=(190, 180, 255, 255))
    d.text((LX + tw + 40, 35), "状态轨 +1 槽：鲸鱼 Icon", font=font_tag, fill=(255, 255, 255, 150))

    # 两个槽的放大对照（4×）
    zoom = render_rail(scale=4, values=(100, 37))
    specs = m._slot_specs(KEYS)
    zx = {"deepseek": 60, "whale": 300}
    for key, x0 in zx.items():
        cy = specs[[k for k, _ in specs].index(key)][1] * 4
        box = (0, cy - 30 * 4, m.WIDGET_W * 4, cy + 30 * 4)
        crop = zoom.crop(box)
        canvas.paste(crop, (x0, 96), crop)
        if key == "deepseek":
            label = "现有 · 官方 DeepSeek 鲸鱼"
            note = ["蓝底白鲸 + 外环报余额档位", "当前 ¥206 → 蓝环（正常）"]
        else:
            label = "新槽 · 鲸鱼宠物 + U 底"
            note = ["右下角那只「敲键盘的鲸鱼」", "底盘蓝紫渐变，中间是大写 U"]
        d.text((x0 - 16, 66), label, font=_font(m.ZH_FONT, 13, m.ZH_WEIGHT), fill=(255, 255, 255, 200))
        for i, t in enumerate(note):
            d.text((x0 - 16, 342 + i * 26), t, font=_font(m.ZH_FONT, 13, m.ZH_WEIGHT),
                   fill=(255, 255, 255, 140))

    # 说明
    y = 420
    d.line([(LX, y), (LX + 520, y)], fill=(255, 255, 255, 30), width=1)
    y += 16
    d.text((LX, y), "我的理解", font=_font(m.ZH_FONT, 16, m.ZH_WEIGHT), fill=(255, 255, 255, 235))
    y += 34
    lines = [
        "1. 轨道现有 4 槽：GLM Z / Codex / DeepSeek(¥206) / 番茄钟 64%；",
        "   其中 DeepSeek 蓝底白鲸槽 v1.51 已在运行。",
        "2. 「再开一个鲸鱼 Icon」= 末尾再加一槽：图标用 DSH 右下角",
        "   那只敲键盘的鲸鱼宠物，位置排 DeepSeek 之后、番茄钟之前。",
        "3. 「价格背景 = U」我按字面画成：图标底盘是一个大写 U 的底色，",
        "   下面挂价格数字（这里先放 ¥199 占位，并非实时值）。",
    ]
    for i, t in enumerate(lines):
        d.text((LX, y), t, font=_font(m.ZH_FONT, 13.5, m.ZH_WEIGHT), fill=(255, 255, 255, 185))
        y += 24

    y += 8
    d.rounded_rectangle([LX, y, LX + 520, y + 96], radius=14,
                        fill=(255, 214, 10, 18), outline=(255, 214, 10, 90), width=2)
    d.text((LX + 16, y + 10), "U 含义我不确定，请选一个：", font=_font(m.ZH_FONT, 13.5, m.ZH_WEIGHT),
           fill=(255, 214, 10, 255))
    opts = [
        "A. 底盘印大写 U 字（就是这张图）    B. U = USD 美元计价",
        "C. 外环改成 U 形弧（开口向上）        D. U = uns-api 的用量/价",
    ]
    for i, t in enumerate(opts):
        d.text((LX + 16, y + 44 + i * 24), t, font=_font(m.ZH_FONT, 13, m.ZH_WEIGHT),
               fill=(255, 255, 255, 185))

    # 右侧轨道说明
    d.text((RAIL_X - 150, RAIL_Y + 650), "状态轨草案 · 2×（实际 44×312，5 槽）",
           font=_font(m.ZH_FONT, 12, m.ZH_WEIGHT), fill=(255, 255, 255, 120))
    return canvas


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "whale-slot-preview.png"
    compose().save(out)
    print("saved:", out)
