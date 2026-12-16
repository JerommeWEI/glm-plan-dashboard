# -*- coding: utf-8 -*-
"""v1.56 渲染示意：任一 DeepSeek 调用 → 两条鲸鱼同款同相位动画。

全部状态帧来自 main.create_widget_image 的当前生产渲染；busy 是用
activity 字典合成的展示态，不是实时扫描结果。
用法：python docs/v156-shared-busy-preview.py
产物：docs/v156-shared-busy-preview.png
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import main  # noqa: E402

OUT = Path(__file__).with_suffix(".png")

VALUES = {
    "glm": 100.0,
    "codex": 57.0,
    "deepseek": 285.0,
    "deepseek_api": 196.0,
}
POMO = main._pomo_state(datetime(2026, 12, 16, 17, 10))

BG = (17, 18, 22)
CARD = (23, 25, 31)
TXT = (238, 240, 246)
DIM = (158, 164, 178)
ACCENT = (122, 158, 255)
WARM = (255, 208, 122)

# (上方标签, activity, 相位 now, 标签下的附加说明)
STATES = [
    ("空闲 idle", {}, 0.6, "t=0.60s"),
    ("平台忙 · 峰", {"deepseek": "busy"}, 0.6, "t=0.60s"),
    ("平台忙 · 谷", {"deepseek": "busy"}, 1.8, "t=1.80s"),
    ("API 忙 · 峰", {"deepseek_api": "busy"}, 0.6, "t=0.60s"),
    ("API 忙 · 谷", {"deepseek_api": "busy"}, 1.8, "t=1.80s"),
]


def make_sheet():
    W, H = 1320, 900
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)

    f = lambda size, bold=True: main._load_font(main.ZH_FONT, size, 700 if bold else 400)
    f_num = lambda size: main._load_font(main.NUM_FONT, size)

    tag = "v1.56 · 已实施"
    tf = f(14)
    tw = d.textlength(tag, font=tf)
    d.rounded_rectangle([44, 24, 44 + tw + 26, 52], radius=14,
                        fill=(30, 58, 42), outline=(90, 190, 130), width=1)
    d.text((57, 27), tag, font=tf, fill=(178, 246, 204))
    d.text((44, 62), "DeepSeek 两槽联动呼吸 · 任一调用 → 两条同款", font=f(29), fill=TXT)
    d.text((44, 108),
           "v1.56：任一路 DeepSeek busy（deepseek-account 或 deepseek-official/pi-ai）→ 两条鲸鱼一起做同一套动画。",
           font=f(15, False), fill=WARM)
    d.text((44, 132),
           "参考第二条鲸鱼：余额档位色呼吸环（2.4s、同相位 now）+ 冷白 busy 环；平台忙与 API 忙的成帧逐像素一致。",
           font=f(15, False), fill=DIM)

    rail_ys = 196
    rail_x = [60, 196, 332, 468, 604]
    for i, (label, activity, now, sub) in enumerate(STATES):
        im = main.create_widget_image(VALUES, POMO, 0, activity=activity, now=now)
        big = im.resize((88, 624), Image.LANCZOS)
        x = rail_x[i]
        sheet.paste(big, (x, rail_ys), big)
        d.text((x, rail_ys - 28), label, font=f(16), fill=TXT)
        d.text((x, rail_ys + 630), sub, font=f_num(14), fill=DIM)

    # 右侧说明栏
    nx, ny = 730, 192
    items = [
        ("v1.56 改动（已生效）", ACCENT),
        ("• ds_call_busy = deepseek busy 或 deepseek_api busy", TXT),
        ("• deepseek 槽 busy 时改用余额档位色 _draw_breath_ring", TXT),
        ("• 两槽都叠同一个 _draw_activity_overlay(busy)", TXT),
        ("• 两条同相位 now → 同一时刻逐像素一致", TXT),
        ("", TXT),
        ("不变的", ACCENT),
        ("• 线宽 3.6px / 半径 15px / 番茄钟仍 3.0px", TXT),
        ("• 余额档位色：>50 蓝 · 5–50 黄 · ≤5 红", TXT),
        ("• 空闲时：平台鲸鱼静态环；API 鲸鱼余额呼吸", TXT),
        ("• 不改 scan_activity_states，不新增网络请求", TXT),
        ("", TXT),
        ("边界", ACCENT),
        ("• 只认 DSH 发起的调用；curl 等外部调用测不到", WARM),
        ("• 图上 busy 为合成展示；t=0.60s 峰 / 1.80s 谷", DIM),
        ("• 合成验证：平台忙 vs API 忙全图逐像素相等", DIM),
    ]
    for text, color in items:
        if not text:
            ny += 10
            continue
        font = f(16) if color == ACCENT else f(15, False)
        d.text((nx, ny), text, font=font, fill=color)
        ny += 26

    # 底部一条说明
    d.text((44, H - 30),
           "所有像素来自 main.create_widget_image 当前生产渲染（2× 放大）；数值为示意。",
           font=f(13, False), fill=DIM)

    sheet.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    make_sheet()
