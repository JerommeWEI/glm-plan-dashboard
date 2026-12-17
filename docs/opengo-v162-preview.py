# -*- coding: utf-8 -*-
"""v1.62 OpenGo 订阅槽 · GLM 同口径上线预览板（全部用 main.py 的生产渲染函数）。

用法：python -X utf8 docs/opengo-v162-preview.py
产物：docs/v162-opengo-glm-parity-preview.png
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

OUT = Path(__file__).with_name("v162-opengo-glm-parity-preview.png")
W, H = 1540, 1320
BG = (13, 14, 19)
TXT = (240, 242, 248)
DIM = (150, 156, 172)
RED = (255, 69, 58)

SLOTS = [k for k in main.SLOT_KEYS if k not in main.DISABLED_SOURCES]


def font(size, bold=True, zh=True):
    if zh:
        return main._load_font(main.ZH_FONT, size, 700 if bold else 400)
    return main._load_font(main.NUM_FONT, size)


def rail(glm, opengo, now):
    values = {"glm": glm, "codex": 22.6, "deepseek": 270.94, "deepseek_api": 169.61,
              "opengo": opengo}
    pomo = main._pomo_state(datetime(2026, 12, 17, 10, 0))
    return main.create_widget_image(values, pomo, 0, activity={}, now=now, slots=SLOTS)


def detail(target, remaining, weekly, reset_ts, clock=False, pinned=False):
    prefix = "glm" if target == "glm" else "opengo"
    info = {f"{prefix}_remaining": remaining, f"{prefix}_weekly": weekly,
            f"{prefix}_reset_ts": reset_ts, "reset_clock": clock, "pinned": pinned}
    return main.create_detail_image(info, target)


def paste_rgba(canvas, img, xy, scale=1):
    if scale != 1:
        img = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    canvas.paste(img, xy, img)


def main_render():
    now = time.time()
    reset_ts = now + 3781
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)

    d.text((48, 30), "OpenGo 订阅槽 · v1.62：与 GLM 同口径", font=font(30), fill=TXT)
    d.text((48, 80), "主环 / 环下数字 / 悬停卡大数字 = rolling 5h 剩余；悬停卡与 tooltip 的周额度、重置倒计时与 GLM 同源同格式",
           font=font(14, False), fill=DIM)
    d.line([(48, 112), (W - 48, 112)], fill=(44, 47, 58))

    # ── 左上：六槽状态轨 + GLM / OpenGo 槽 4× 对照 ─────────────────────
    d.text((64, 132), "六槽状态轨 1×", font=font(13, False), fill=DIM)
    r1 = rail(100.0, 100.0, now)
    paste_rgba(sheet, r1, (64, 170), 1)
    d.text((54, 552), "44×372", font=font(11, False, False), fill=DIM)

    d.text((170, 132), "GLM 槽 4×", font=font(13, False), fill=DIM)
    paste_rgba(sheet, r1.crop((0, 0, 44, 60)), (170, 170), 4)
    d.text((398, 132), "OpenGo 槽 4×（主环 = 5h 剩余 · 青绿）", font=font(13, False), fill=DIM)
    paste_rgba(sheet, r1.crop((0, 240, 44, 300)), (398, 170), 4)
    d.text((170, 430), "主色恒蓝 / 青绿；徽标点 <40% 橙、<15% 红（同 GLM）", font=font(12, False), fill=DIM)

    # ── 右：悬停卡 3×（GLM vs OpenGo，同数值）──────────────────────────
    d.text((960, 132), "悬停卡 3× · 同数值对照（倒计时模式 · 重置 1h03m）", font=font(13, False), fill=DIM)
    d.text((960, 164), "GLM · 倒计时模式", font=font(13, False), fill=DIM)
    paste_rgba(sheet, detail("glm", 100.0, 62.0, reset_ts), (960, 188), 3)
    d.text((960, 404), "OpenGo · 倒计时模式", font=font(13, False), fill=DIM)
    paste_rgba(sheet, detail("opengo", 100.0, 62.0, reset_ts), (960, 428), 3)

    # ── 中：OpenGo 徽标档位阶梯 3× ────────────────────────────────────
    d.line([(48, 680), (W - 48, 680)], fill=(44, 47, 58))
    d.text((64, 700), "OpenGo 档位阶梯 3×：主环恒青绿（低额度也不变红），徽标点 <40% 橙 / <15% 红（复用 GLM 的 _draw_quota_badge）",
           font=font(13, False), fill=DIM)
    labels = ["100%", "62%", "39% · 橙点", "19% · 橙点", "3% · 红点", "--"]
    vals = [100.0, 62.0, 39.0, 19.0, 3.0, None]
    for i, (v, lab) in enumerate(zip(vals, labels)):
        x = 64 + i * 170
        tile = rail(100.0, v, now).crop((0, 240, 44, 300))
        paste_rgba(sheet, tile, (x, 740), 3)
        d.text((x, 926), lab, font=font(12, False), fill=DIM)

    # ── 底：低额度 3% 对照 3×（不整卡转红）────────────────────────────
    d.line([(48, 984), (W - 48, 984)], fill=(44, 47, 58))
    d.text((64, 1004), "低额度 3% 对照 3×：大数字仍用品牌色（GLM 蓝 / OpenGo 青绿），不整卡转红；只有槽位徽标点变红",
           font=font(13, False), fill=DIM)
    d.text((64, 1040), "GLM · 3%", font=font(13, False), fill=DIM)
    paste_rgba(sheet, detail("glm", 3.0, 62.0, reset_ts), (64, 1064), 3)
    d.text((600, 1040), "OpenGo · 3%", font=font(13, False), fill=DIM)
    paste_rgba(sheet, detail("opengo", 3.0, 62.0, reset_ts), (600, 1064), 3)

    d.text((48, 1286), "monthly 仍解析并写入 readings.opengo，但不参与主环 / 悬停显示；读数来自 /zen/go/v1/usage，本板为示意值",
           font=font(12, False), fill=DIM)
    sheet.save(OUT)
    print("saved:", OUT)

if __name__ == "__main__":
    main_render()
