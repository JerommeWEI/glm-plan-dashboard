# -*- coding: utf-8 -*-
"""v1.57 渲染示意：两槽独立，只有被调用的那条做 busy 呼吸（两槽 busy 动画同款）。

全部状态帧来自 main.create_widget_image 的当前生产渲染；busy 是用
activity 字典合成的展示态，不是实时扫描结果。
用法：python docs/v157-independent-busy-preview.py
产物：docs/v157-independent-busy-preview.png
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

    tag = "v1.57 · 已实施"
    tf = f(14)
    tw = d.textlength(tag, font=tf)
    d.rounded_rectangle([44, 24, 44 + tw + 26, 52], radius=14,
                        fill=(30, 58, 42), outline=(90, 190, 130), width=1)
    d.text((57, 27), tag, font=tf, fill=(178, 246, 204))
    d.text((44, 62), "DeepSeek 两鲸鱼独立调用态 · 只亮被调用的那一条", font=f(29), fill=TXT)
    d.text((44, 108),
           "v1.57：取消 v1.56 的联动；deepseek 与 deepseek_api 各管自己的槽，哪个 provider 在跑只亮对应的一条。",
           font=f(15, False), fill=WARM)
    d.text((44, 132),
           "被调用时两槽动画同款：余额档位色呼吸环打底 + 冷白 busy 环（2.4s、同相位 now）；未调用槽保持空闲样式。",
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
        ("v1.57 改动（已生效）", ACCENT),
        ("• 撤销 v1.56 的 ds_call_busy 联动", TXT),
        ("• 两槽各自按 activity.get(key) 判 busy", TXT),
        ("• 平台忙 → 只平台槽亮；API 槽保持蓝呼吸", TXT),
        ("• API 忙 → 只 API 槽亮；平台槽保持静态蓝", TXT),
        ("", TXT),
        ("被调用时的 busy 动画（同款）", ACCENT),
        ("• 余额档位色 _draw_breath_ring 打底", TXT),
        ("• 再叠冷白 _draw_activity_overlay(busy)", TXT),
        ("• 同相位 now → 两槽 busy 环带逐像素一致", TXT),
        ("", TXT),
        ("边界", ACCENT),
        ("• 空闲 API 鲸鱼的蓝/黄/红环是余额呼吸，不是调用态", WARM),
        ("• 只认 DSH 发起的调用；curl 等外部调用测不到", DIM),
        ("• 图上 busy 为合成展示；t=0.60s 峰 / 1.80s 谷", DIM),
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
