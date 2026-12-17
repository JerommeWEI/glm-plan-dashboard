# -*- coding: utf-8 -*-
"""OpenGo 订阅槽离线自检（v1.58 首建；v1.62 对齐 GLM 口径）：不启动 GUI、不发真实请求。

用法：python -X utf8 docs/opengo-v158-selftest.py
覆盖：响应解析 / 凭据缺失 / 本地凭据来源（v1.61）/ 抓取（假 opener）/ 离线渲染尺寸 /
主环与徽标阈值（同 GLM）/ 悬停卡 / tooltip 与 GLM 同源同格式 / 更新走 rolling 而非最紧。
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


def test_local_credentials():
    """v1.61：凭据只读项目 config.json / 环境变量，不再依赖 DSH。"""
    import os
    import tempfile
    env_names = ("DEEPSEEK_ACCOUNT_TOKEN", "DEEPSEEK_API_KEY", "OPENGO_API_KEY")
    saved_env = {name: os.environ.pop(name, None) for name in env_names}
    saved_path = main.CONFIG_PATH
    try:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            main.CONFIG_PATH = path
            path.write_text(json.dumps({
                "deepseek": {"account_token": "acc_test", "api_key": "sk_test"},
                "opengo": {"api_key": "oc_test"},
            }, ensure_ascii=False), encoding="utf-8")
            assert main._deepseek_token() == "acc_test"
            assert main._deepseek_api_key() == "sk_test"
            assert main._opengo_api_key() == "oc_test"
            # 缺项时环境变量兜底
            path.write_text(json.dumps({"deepseek": {}, "opengo": {}}), encoding="utf-8")
            assert main._deepseek_token() == ""
            assert main._deepseek_api_key() == ""
            assert main._opengo_api_key() == ""
            os.environ["OPENGO_API_KEY"] = "env_oc"
            assert main._opengo_api_key() == "env_oc"
            os.environ.pop("OPENGO_API_KEY")
            # config.json 损坏时回落环境变量，不抛异常
            path.write_text("{broken", encoding="utf-8")
            os.environ["DEEPSEEK_API_KEY"] = "env_sk"
            assert main._deepseek_api_key() == "env_sk"
            assert not hasattr(main, "DSH_PROVIDER_TO_SLOT")
            assert not hasattr(main, "_scan_deepseek_activity")
            assert not hasattr(main, "_dsh_credential_ref")
    finally:
        main.CONFIG_PATH = saved_path
        for name, value in saved_env.items():
            os.environ.pop(name, None)
            if value is not None:
                os.environ[name] = value
    print("PASS local credentials: config.json -> env fallback, broken json safe, no DSH hooks")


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
    # v1.62 与 GLM 同口径：主环恒为品牌色（青绿 / GLM 蓝），<40% 只在图标旁点橙/红徽标，环与环下数字不整圈转红
    prev_aqua = -1
    for val in (None, 0.0, 3.0, 19.0, 39.0, 40.0, 62.0, 100.0):
        v = dict(values, opengo=val)
        im = main.create_widget_image(v, pomo, 0, slots=visible, now=0.6)
        assert im.size == (44, 372)
        # 截取 OpenGo 槽（第 5 槽，y=60*4..60*5）
        slot = im.crop((0, 240, 44, 300)).convert("RGBA")
        px = list(slot.getdata())
        aqua = sum(1 for p in px if p[1] > 140 and p[2] > 120 and p[0] < 120)
        red = sum(1 for p in px if p[0] > 200 and p[1] < 120 and p[2] < 120)
        orange = sum(1 for p in px if p[0] > 200 and 100 <= p[1] < 200 and p[2] < 100)
        if val is None:
            assert aqua == 0 and red == 0 and orange == 0
            prev_aqua = 0
            continue
        if val > 0:
            assert aqua > 0, val                   # 非零有效档位主环都是青绿（旧版 <20% 是红环，会在这里失败）
        assert aqua >= prev_aqua, (val, aqua, prev_aqua)   # 环弧长度随剩余量单调
        prev_aqua = aqua
        if val < 15:
            assert red > 0 and orange == 0, (val, red, orange)
            assert red < 60, (val, red)            # 红只来自小徽标点，不是整圈
        elif val < 40:
            assert orange > 0 and red == 0, (val, red, orange)
        else:
            assert red == 0 and orange == 0, (val, red, orange)
    print("PASS layout/render: 6 visible slots, 44x372, aqua ring always + GLM-style badge dots at <40/<15")


def test_detail_cards():
    now = time.time()
    for clock in (False, True):
        info = {"opengo_remaining": 3.0, "opengo_weekly": 62.0,
                "opengo_reset_ts": now + 3780, "reset_clock": clock, "pinned": False}
        im = main.create_detail_image(info, "opengo")
        assert im.size == (main.PANEL_W, main.PANEL_H)
        px = list(im.convert("RGBA").getdata())
        # 与 GLM 同语义：3% 时大数字仍是青绿，不出现红色强调（旧三行卡 <20% 整卡转红）
        assert sum(1 for p in px if p[0] > 200 and p[1] < 120 and p[2] < 120) == 0
        assert sum(1 for p in px if p[1] > 140 and p[2] > 120 and p[0] < 120) > 0
    # 无数据：大数字 -- / 周额度 -- / 等待同步（同一张 GLM 样式卡，无三行列表）
    info = {"opengo_remaining": None, "opengo_weekly": None,
            "opengo_reset_ts": 0.0, "reset_clock": False, "pinned": True}
    assert main.create_detail_image(info, "opengo").size == (168, 64)
    # rolling 缺失但 weekly 有值
    info = {"opengo_remaining": None, "opengo_weekly": 62.0,
            "opengo_reset_ts": 0.0, "reset_clock": False, "pinned": False}
    assert main.create_detail_image(info, "opengo").size == (168, 64)
    # 旧 v1.58 字段不再影响/触发 OpenGo 渲染
    assert main.create_detail_image({"reset_clock": False}, "opengo").size == (168, 64)
    print("PASS detail card: countdown/clock/partial/no-data 168x64, low value stays aqua")


def test_quota_parity():
    """v1.62：OpenGo 与 GLM 同一口径、同一文案构造函数。"""
    now = 10000.0
    ts = now + 3780
    win = {"rolling": {"remaining": 100.0, "reset_ts": ts},
           "weekly": {"remaining": 62.0, "reset_ts": now + 93 * 3600},
           "monthly": {"remaining": 1.0, "reset_ts": now + 700 * 3600}}
    view = main._opengo_display(win)
    # 主环取 rolling=100，不再取三档最紧（monthly=1）
    assert view == {"remaining": 100.0, "reset_ts": ts, "weekly": 62.0}, view
    # 缺 rolling：主环/大数字 None，周额度仍可见
    assert main._opengo_display({"weekly": {"remaining": 62.0}}) == {"remaining": None, "reset_ts": 0.0, "weekly": 62.0}
    assert main._opengo_display({}) == {"remaining": None, "reset_ts": 0.0, "weekly": None}
    # tooltip：与 GLM 同一构造、同格式
    g = main._quota_tooltip_lines("GLM", 100.0, ts, 62.0, now=now)
    o = main._quota_tooltip_lines("OpenGo", 100.0, ts, 62.0, now=now)
    assert g == ["GLM 短期剩余: 100%（1h03m 后重置）", "GLM 周额度剩余: 62%"], g
    assert o == [s.replace("GLM", "OpenGo") for s in g], o
    assert main._quota_tooltip_lines("OpenGo", None, 0, None, now=now) == ["OpenGo 短期剩余: --", "OpenGo 周额度剩余: --"]
    # 悬停卡两行：与 GLM 同一构造、同格式（倒计时 / 时钟 / 无重置）
    assert main._quota_detail_lines(62.0, ts, False, now=now) == ("周额度 62%", "重置 1h03m")
    assert main._quota_detail_lines(62.0, ts, True, now=now)[0] == "周额度 62%"
    assert main._quota_detail_lines(62.0, ts, True, now=now)[1] == "重置 " + time.strftime("%H:%M", time.localtime(ts))
    assert main._quota_detail_lines(None, 0, False, now=now) == ("周额度 --", "等待同步")
    print("PASS parity: display=rolling/weekly, tooltip+detail lines shared with GLM:", o)


def test_apply_uses_rolling():
    import types
    calls = {}
    stub = types.SimpleNamespace(_last_refresh="", _opengo={k: None for k in main.OPENGO_WINDOWS}, _opengo_note=None)
    stub._note_fetch_result = lambda key, ok: calls.__setitem__("note", (key, ok))
    stub._set_targets = lambda **kw: calls.__setitem__("targets", kw)
    stub._check_alert = lambda *a: calls.__setitem__("alert", a)
    stub._save_state = lambda **kw: None
    stub._render = lambda: None
    main.GLMWidget._apply_opengo_usage(stub, {"windows": {
        "rolling": {"remaining": 100.0, "reset_ts": 111.0},
        "weekly": {"remaining": 62.0, "reset_ts": 222.0},
        "monthly": {"remaining": 1.0, "reset_ts": 333.0}}})
    assert calls["targets"] == {"opengo": 100.0}, calls["targets"]       # rolling，而不是最紧的 monthly=1
    assert calls["alert"] == ("opengo", "OpenGo 短期", 100.0), calls["alert"]
    assert stub._opengo["monthly"]["remaining"] == 1.0                   # 三窗口仍全部落 state
    assert stub._opengo["weekly"]["remaining"] == 62.0
    # rolling 缺失（只有 weekly）时不改主环目标、不触发短期告警
    calls.clear()
    stub._opengo = {k: None for k in main.OPENGO_WINDOWS}
    main.GLMWidget._apply_opengo_usage(stub, {"windows": {"weekly": {"remaining": 62.0, "reset_ts": 222.0}}})
    assert "targets" not in calls and "alert" not in calls
    assert main._opengo_display(stub._opengo)["remaining"] is None
    print("PASS apply: ring target/alert use rolling only; monthly kept in state but never displayed")


if __name__ == "__main__":
    test_parse()
    test_key_missing_and_fetch()
    test_local_credentials()
    test_layout_and_render()
    test_detail_cards()
    test_quota_parity()
    test_apply_uses_rolling()
    print("ALL OK")
