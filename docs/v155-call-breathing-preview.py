# -*- coding: utf-8 -*-
"""v1.55 渲染示意：DeepSeek 两个鲸鱼槽按调用呼吸 + LLM 槽线宽 ×2。

全部状态帧来自 main.create_widget_image 的当前生产渲染；busy 是用
activity 字典合成的展示态，不是实时扫描结果。
用法：python docs/v155-call-breathing-preview.py
产物：docs/v155-call-breathing-preview.png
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

    tag = "v1.55 · 已实施"
    tf = f(14)
    tw = d.textlength(tag, font=tf)
    d.rounded_rectangle([44, 24, 44 + tw + 26, 52], radius=14,
                        fill=(30, 58, 42), outline=(90, 190, 130), width=1)
    d.text((57, 27), tag, font=tf, fill=(178, 246, 204))
    d.text((44, 62), "DeepSeek 两槽按调用呼吸 · LLM 线宽 ×2", font=f(29), fill=TXT)
    d.text((44, 108),
           "线宽：四个 LLM 槽统一 1.8 → 3.6px（加粗一倍），外径仍 15px；番茄钟仍 3.0px。",
           font=f(15, False), fill=WARM)
    d.text((44, 132),
           "DeepSeek 的 busy 信号来自 DSH 会话日志：只标记发起本轮调用的那个鲸鱼槽；只覆盖 DSH 发起的调用（含子代理）。",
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
        ("线宽 ×2（已生效）", ACCENT),
        ("• 四个 LLM 槽：1.8 → 3.6px，半径仍 15px", TXT),
        ("• 环内留白 4.2 → 2.4px；番茄钟不动", TXT),
        ("", TXT),
        ("DeepSeek 两个鲸鱼槽怎么判 busy", ACCENT),
        ("• deepseek-account → 平台鲸鱼（旧）", TXT),
        ("• deepseek-official → API 鲸鱼（内置 Key）", TXT),
        ("• pi-ai 的 deepseek 路由 → API 鲸鱼", TXT),
        ("• 读 DSH 本地会话：最后一个 turn/start 后", TXT),
        ("  未 turn/end → 该 provider 的鲸鱼叠冷白呼吸环", TXT),
        ("  周期 2.4s，同相位 now，与第 4 槽同一绘制", DIM),
        ("• idle 时：平台鲸鱼无呼吸；API 鲸鱼仍按", TXT),
        ("  余额档位呼吸（原设计，与调用无关）", TXT),
        ("", TXT),
        ("边界", ACCENT),
        ("• 不新增网络请求，不读 Key 明文", TXT),
        ("• 只认 DSH 发起的调用；curl / 其它客户端", TXT),
        ("  直接用同一把 Key，此方式测不到", WARM),
        ("", TXT),
        ("图上 GLM / Codex / DeepSeek busy 为合成展示；", DIM),
        ("空闲列为 t=0.60s 相位，峰/谷分别 t=0.60 / 1.80s。", DIM),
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
