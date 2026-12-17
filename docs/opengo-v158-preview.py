# -*- coding: utf-8 -*-
"""v1.58 OpenGo 订阅槽 · 上线预览板（全部用 main.py 的生产渲染函数）。

用法：python docs/opengo-v158-preview.py
产物：docs/v158-opengo-preview.png
"""
from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import main

OUT = Path(__file__).with_name("v158-opengo-preview.png")
W, H = 1380, 940
BG = (13, 14, 19)
PANEL = (22, 23, 30)
TXT = (240, 242, 248)
DIM = (150, 156, 172)
AQUA = (43, 199, 180)
RED = (255, 69, 58)


def font(size, bold=True, zh=True):
    if zh:
        return main._load_font(main.ZH_FONT, size, 700 if bold else 400)
    return main._load_font(main.NUM_FONT, size)


def make_rail(opengo, now):
    values = {"glm": 100.0, "codex": 57.0, "deepseek": 285.0,
              "deepseek_api": 196.0, "opengo": opengo}
    pomo = main._pomo_state(datetime(2026, 12, 17, 10, 0))
    return main.create_widget_image(values, pomo, 0, activity={}, now=now,
                                    slots=list(main.SLOT_LAYOUT))


def detail(clock, windows, tightest, note=None, pinned=False):
    info = {"opengo_windows": windows, "opengo_tightest": tightest,
            "opengo_note": note, "reset_clock": clock, "pinned": pinned}
    return main.create_detail_image(info, "opengo")


def paste_rgba(canvas, img, xy, scale=1):
    if scale != 1:
        img = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    canvas.paste(img, xy, img)


def main_render():
    now = time.time()
    windows = {
        "rolling": {"remaining": 3.0, "reset_ts": now + 3780},
        "weekly": {"remaining": 62.0, "reset_ts": now + 93.25 * 3600},
        "monthly": {"remaining": 81.0, "reset_ts": now + 742.87 * 3600},
    }
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)

    d.text((48, 36), "OpenGo 订阅槽 · v1.58", font=font(30), fill=TXT)
    d.text((48, 80), "石墨圆底 + OpenCode 方框字标 + 青绿额度环；环下数字取三窗口中最紧的剩余额度",
           font=font(14, False), fill=DIM)
    d.line([(48, 108), (W - 48, 108)], fill=(44, 47, 58))

    # ── 左区：整条状态轨（6 槽）1× 与 2× ──────────────────────────────
    rail1 = make_rail(3.0, now)
    paste_rgba(sheet, rail1, (64, 150), 1)
    d.text((64, 126), "1×", font=font(12, False, False), fill=DIM)

    rail2 = make_rail(3.0, now).resize((88, 744), Image.LANCZOS)
    # 2× 轨下移一点并完整展示？画布高 800，744 起始 130 → 874 放不下：改 1.5×
    rail2 = make_rail(3.0, now).resize((66, 558), Image.LANCZOS)
    # 1.5× 会出现半像素，不易看清；直接用 2× 的 OpenGo 槽局部放大更清楚
    d.text((140, 126), "OpenGo 槽 3×（3% · 告警红）", font=font(12, False), fill=DIM)
    slot = rail1.crop((0, 242, 44, 300)).resize((44 * 3, 58 * 3), Image.LANCZOS)
    tile = Image.new("RGBA", (slot.width + 24, slot.height + 24), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    td.rounded_rectangle([0, 0, tile.width - 1, tile.height - 1], radius=14,
                         fill=PANEL)
    tile.alpha_composite(slot, (12, 12))
    sheet.paste(tile, (140, 156), tile)

    # 不同数值下的槽（1×）：正常 62 / 20 / 19 / 无数据
    d.text((352, 126), "状态：62% / 20% / 19% 转红 / 等待同步", font=font(12, False), fill=DIM)
    labels = ["62%", "20%", "19%", "--"]
    vals = [62.0, 20.0, 19.0, None]
    for i, (v, lab) in enumerate(zip(vals, labels)):
        x = 340 + i * 66
        r = make_rail(v, now).crop((0, 240, 44, 300))
        paste_rgba(sheet, r, (x, 150), 1)
        d.text((x + 8, 214), lab, font=font(11, False, False),
               fill=RED if v is not None and v < 20 else DIM)

    # ── 右区：详情卡（倒计时 / 时钟 / 未配置）──────────────────────────
    x0 = 640
    d.text((x0, 126), "详情卡 · 倒计时模式（左 1×，右 3×）", font=font(14, False), fill=DIM)
    card_cd = detail(False, windows, "rolling")
    paste_rgba(sheet, card_cd, (x0, 154), 1)
    paste_rgba(sheet, card_cd, (x0 + 200, 154), 3)
    # 3× 高 192 → 到 346

    d.text((x0, 370), "时钟模式（pinned 右上角小点）", font=font(14, False), fill=DIM)
    card_ck = detail(True, windows, "rolling", pinned=True)
    paste_rgba(sheet, card_ck, (x0, 400), 1)
    paste_rgba(sheet, card_ck, (x0 + 200, 398), 3)

    d.text((x0, 612), "未配置凭据（不计故障，保持挂载）", font=font(14, False), fill=DIM)
    card_no = detail(False, {k: None for k in main.OPENGO_WINDOWS}, None, "no_key")
    paste_rgba(sheet, card_no, (x0, 640), 1)
    paste_rgba(sheet, card_no, (x0 + 200, 640), 3)

    # ── 底部说明 ─────────────────────────────────────────────────────
    d.text((64, 862), "读数口径：remaining = 100 − percent（percent 为已用整数）", font=font(13, False), fill=DIM)
    d.text((64, 886), "环填充与环下数字 = min(rolling 5h 剩余, weekly 剩余, monthly 剩余)；<20% 环与数字转红",
           font=font(13, False), fill=DIM)
    d.text((64, 910), "三窗口各自的重置时间在详情卡逐行列出；本板为示意值，生产数据来自 /zen/go/v1/usage",
           font=font(13, False), fill=DIM)
    sheet.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main_render()
