# -*- coding: utf-8 -*-
"""OpenGo 订阅槽（v1.58）离线自检：不启动 GUI、不发真实请求。

用法：ana-python docs/opengo-v158-selftest.py
覆盖：响应解析 / 凭据缺失 / 抓取（假 opener）/ 活动映射 / 离线渲染尺寸 /
详情卡三种状态。
"""
from __future__ import annotations

import io
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import main


SAMPLE = {
    "usage": {
        "rolling": {"status": "ok", "percent": 97,
                    "resetsAt": "2026-12-17T06:42:10.000Z"},
        "weekly": {"status": "ok", "percent": 38,
                   "resetsAt": "2026-12-21T00:00:00.000Z"},
        "monthly": {"status": "ok", "percent": 19,
                    "resetsAt": "2027-01-17T01:37:18.000Z"},
    }
}


class _FakeResp:
    def __init__(self, raw):
        self.raw = raw

    def read(self, n=-1):
        return self.raw[:n] if n and n > 0 else self.raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class _FakeOpener:
    def __init__(self, raw):
        self.raw = raw
        self.seen = []

    def open(self, req, timeout=None):
        self.seen.append(req)
        return _FakeResp(self.raw)


def test_parse():
    p = main._parse_opengo_usage(SAMPLE)
    w = p["windows"]
    assert set(w) == set(main.OPENGO_WINDOWS)
    assert abs(w["rolling"]["remaining"] - 3.0) < 1e-9
    assert abs(w["weekly"]["remaining"] - 62.0) < 1e-9
    assert abs(w["monthly"]["remaining"] - 81.0) < 1e-9
    expected = datetime(2026, 12, 17, 6, 42, 10, tzinfo=timezone.utc).timestamp()
    assert abs(w["rolling"]["reset_ts"] - expected) < 1e-3
    # 未知字段不影响；空 usage / 坏类型 / 越界百分数 / bool 被拒
    assert main._parse_opengo_usage({}) is None
    assert main._parse_opengo_usage({"usage": []}) is None
    assert main._parse_opengo_usage({"usage": {"rolling": {"percent": 101}}}) is None
    assert main._parse_opengo_usage({"usage": {"rolling": {"percent": -1}}}) is None
    assert main._parse_opengo_usage({"usage": {"rolling": {"percent": True}}}) is None
    assert main._parse_opengo_usage(
        {"usage": {"rolling": {"percent": "50"}}}) is None
    # 部分有效：只收有效窗口；不带时区的时间不采信为 epoch
    p2 = main._parse_opengo_usage({"usage": {
        "rolling": {"percent": 100, "resetsAt": "not-a-date"},
        "weekly": {"percent": 101},
    }})
    assert p2 == {"windows": {"rolling": {"remaining": 0.0, "reset_ts": 0.0}}}
    print("PASS parse: 3 windows, remaining 3/62/81, bad values skipped")


def test_key_missing_and_fetch():
    real_key = main._opengo_api_key
    try:
        main._opengo_api_key = lambda: ""
        assert main.fetch_opengo_usage() == {"windows": None}

        raw = json.dumps(SAMPLE).encode("utf-8")
        fake = _FakeOpener(raw)
        main._OPENER = fake
        main._opengo_api_key = lambda: "oc_test_key"
        got = main.fetch_opengo_usage()
        assert got["windows"]["rolling"]["remaining"] == 3.0
        req = fake.seen[0]
        assert req.full_url == main.OPENGO_USAGE_URL
        assert req.get_header("Authorization") == "Bearer oc_test_key"

        main._OPENER = _FakeOpener(b"not json")
        assert main.fetch_opengo_usage() is None
        main._OPENER = _FakeOpener(b'{"usage": {}}')
        assert main.fetch_opengo_usage() is None
    finally:
        main._opengo_api_key = real_key
    print("PASS fetch: no-key guard, auth header, malformed response -> None")


def test_activity_mapping():
    assert main.DSH_PROVIDER_TO_SLOT.get("opengo") == "opengo"
    assert "opengo" in main._scan_deepseek_activity()
    print("PASS activity: provider opengo -> slot opengo")


def test_layout_and_render():
    assert "opengo" in main.SLOT_KEYS
    assert main.SLOT_KEYS.index("opengo") == main.SLOT_KEYS.index("deepseek_api") + 1
    visible = [k for k in main.SLOT_KEYS if k not in main.DISABLED_SOURCES]
    assert len(visible) == 6, visible
    assert main._widget_h(6) == 372
    pomo = main._pomo_state(datetime(2026, 12, 17, 10, 0))
    values = {"glm": 100.0, "codex": 57.0, "deepseek": 285.0,
              "deepseek_api": 196.0, "opengo": 3.0}
    img = main.create_widget_image(values, pomo, 0, slots=visible, now=0.6)
    assert img.size == (44, 372), img.size
    # 每个状态都能渲染：正常青绿 / 告警红 / 无数据 / 100%
    for val in (None, 0.0, 3.0, 19.0, 20.0, 62.0, 100.0):
        v = dict(values, opengo=val)
        im = main.create_widget_image(v, pomo, 0, slots=visible, now=0.6)
        assert im.size == (44, 372)
        if val is None:
            continue
        # 截取 OpenGo 槽（第 5 槽，y=60*4..60*5）检查是否出现主色/红色像素
        slot = im.crop((0, 240, 44, 300)).convert("RGBA")
        px = list(slot.getdata())
        if val < 20:
            assert any(p[0] > 200 and p[1] < 120 for p in px), val
        else:
            assert any(p[1] > 150 and p[2] > 130 and p[0] < 120 for p in px), val
    print("PASS layout/render: 6 visible slots, 44x372, colors for None/0/3/19/20/62/100")


def test_detail_cards():
    now = time.time()
    win = {"rolling": {"remaining": 3.0, "reset_ts": now + 3780},
           "weekly": {"remaining": 62.0, "reset_ts": now + 3 * 86400 + 4000},
           "monthly": {"remaining": 81.0, "reset_ts": now + 30 * 86400}}
    for clock in (False, True):
        info = {"opengo_windows": win, "opengo_tightest": "rolling",
                "opengo_note": None, "reset_clock": clock, "pinned": False}
        im = main.create_detail_image(info, "opengo")
        assert im.size == (main.PANEL_W, main.PANEL_H)
    # 未配置：三行等待同步 + 未配置 Key 标签
    info = {"opengo_windows": {k: None for k in main.OPENGO_WINDOWS},
            "opengo_tightest": None, "opengo_note": "no_key",
            "reset_clock": False, "pinned": True}
    assert main.create_detail_image(info, "opengo").size == (168, 64)
    # 只有 rolling 有数据
    info = {"opengo_windows": {"rolling": win["rolling"], "weekly": None,
                               "monthly": None},
            "opengo_tightest": "rolling", "opengo_note": None,
            "reset_clock": False, "pinned": True}
    assert main.create_detail_image(info, "opengo").size == (168, 64)
    print("PASS detail card: countdown/clock/no-key/partial -> 168x64")


def test_reset_text():
    import re
    ts = time.time() + 3780
    txt = main._opengo_reset_text("rolling", ts, False)
    assert re.fullmatch(r"1h0[0-3]m 后重置", txt), txt
    txt = main._opengo_reset_text("rolling", ts, True)
    assert txt.endswith(" 重置") and len(txt) == 8, txt
    txt = main._opengo_reset_text("weekly", time.time() + 3 * 86400 + 4000, False)
    assert re.fullmatch(r"3天[01]h 后重置", txt), txt
    assert main._opengo_reset_text("weekly", 0, False) == "等待同步"
    print("PASS reset text:", main._opengo_reset_text("weekly", ts, True))


if __name__ == "__main__":
    test_parse()
    test_key_missing_and_fetch()
    test_activity_mapping()
    test_layout_and_render()
    test_detail_cards()
    test_reset_text()
    print("ALL OK")
