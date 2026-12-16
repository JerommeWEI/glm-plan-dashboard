# -*- coding: utf-8 -*-
"""v1.54 渲染示例：四个 LLM 槽外圈几何统一后的实际效果（直接调用 main 的生产渲染）。

用法：python docs/v154-ring-width-preview.py
产物：docs/v154-ring-width-preview.png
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
    "codex": 56.7225,
    "deepseek": 285.6547,
    "deepseek_api": 195.58,
}
POMO = main._pomo_state(datetime(2026, 12, 16, 17, 10))

BG = (17, 18, 22)
TXT = (238, 240, 246)
DIM = (158, 164, 178)
ACCENT = (122, 158, 255)
WARM = (255, 208, 122)

# 三帧：空闲、busy 峰值、busy 谷值（相位与生产代码的呼吸公式一致）
STATES = [
    ("空闲", {}, 0.6, "四个 LLM 槽：额度环 / 余额环统一 r15 · stroke 1.8px"),
    ("busy 峰值", {"glm": "busy", "codex": "busy"}, 0.6, "GLM / Codex 冷白整环：alpha 255，柔光 2.8×"),
    ("busy 谷值", {"glm": "busy", "codex": "busy"}, 1.8, "同一 _draw_breath_ring：alpha 55，柔光 0.6×"),
]


def make_sheet():
    W, H = 1320, 900
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)

    f = lambda size, bold=True: main._load_font(main.ZH_FONT, size, 700 if bold else 400)
    f_num = lambda size: main._load_font(main.NUM_FONT, size)

    tag = "v1.54 · 已实施"
    tf = f(14)
    tw = d.textlength(tag, font=tf)
    d.rounded_rectangle([44, 24, 44 + tw + 26, 52], radius=14,
                        fill=(30, 58, 42), outline=(90, 190, 130), width=1)
    d.text((57, 27), tag, font=tf, fill=(178, 246, 204))
    d.text((44, 62), "四个 LLM 槽外圈统一 · 实渲染", font=f(29), fill=TXT)
    d.text((44, 108),
           "外径保持 15px，线宽统一 1.8px；GLM / Codex 的 busy 冷白呼吸环改为直接调用第 4 槽同一 _draw_breath_ring。",
           font=f(15, False), fill=DIM)
    d.text((44, 132),
           "第 4 槽鲸鱼底盘 22 → 18（−18%）：U、鲸鱼、圆角等比缩放，圈内留白 2.2 → 4.2px；鲸鱼环 r15 / 1.8 不变。",
           font=f(15, False), fill=WARM)

    rail_ys = 196
    rail_x = [110, 246, 382]
    for i, (label, activity, now, _) in enumerate(STATES):
        im = main.create_widget_image(VALUES, POMO, 0, activity=activity, now=now)
        big = im.resize((88, 624), Image.LANCZOS)
        x = rail_x[i]
        sheet.paste(big, (x, rail_ys), big)
        d.text((x, rail_ys - 28), label, font=f(17), fill=TXT)
        d.text((x, rail_ys + 630), f"now={now:.2f}s", font=f_num(14), fill=DIM)

    # 右侧说明
    nx = 530
    ny = 190
    items = [
        ("统一后的几何（1×）", ACCENT),
        ("• GLM / Codex / DeepSeek / API：半径 15px，线宽 1.8px", TXT),
        ("   · 原：半径 15，线宽 3.0；busy 白环 2.2", DIM),
        ("• GLM / Codex busy 呼吸环：半径 15px，线宽 1.8px", TXT),
        ("   · 直接复用 _draw_breath_ring，2.4s 周期 / 同一相位 now", DIM),
        ("   · 环芯 alpha 55→255、柔光 0.6→2.8×，与第 4 槽逐字节一致", DIM),
        ("", TXT),
        ("第 4 槽（DeepSeek API 余额）", ACCENT),
        ("• 底盘 22 → 18，圆角 7 → 5.7，U 字号 18 → 14.7", TXT),
        ("• 宠物高 15 → 12.3，中心下移 2.5 → 2.05", TXT),
        ("• 外圈保持 r15 / 1.8；档位色（蓝 / 黄 / 红）语义未动", TXT),
        ("", TXT),
        ("未动 / 边界", ACCENT),
        ("• DeepSeek 两只鲸鱼槽仍无闲忙 watcher，不会因模型运行而呼吸", TXT),
        ("• 番茄钟（非 LLM）：半径 15、线宽 3.0，保持原样", TXT),
        ("• blocked 的琥珀外脉冲不变（1.6s）", TXT),
        ("", TXT),
        ("验证", ACCENT),
        ("• 同相位下 _draw_activity_overlay(busy) 与 _draw_breath_ring 输出字节一致", TXT),
        ("• 图中 GLM / Codex 的 busy 为合成场景；当前实扫两者均为 idle", DIM),
    ]
    for j, (text, color) in enumerate(items):
        if not text:
            ny += 10
            continue
        font = f(16) if not text.startswith(("• ", "   ")) else f(15, False)
        d.text((nx, ny), text, font=font, fill=color)
        ny += 27 if not text.startswith("   ") else 25

    d.text((44, H - 30),
           "数值：余额 ¥285.65（平台）/ ¥195.58（API，示意）；图中 2× 放大；所有像素来自 main.create_widget_image 当前生产渲染。",
           font=f(13, False), fill=DIM)

    sheet.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    make_sheet()
