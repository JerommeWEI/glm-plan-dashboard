# -*- coding: utf-8 -*-
"""v1.61 独立运行自检：不依赖 DSH_HOME / DSH 凭据库 / DSH 会话日志。

用法：python docs/v161-independent-selftest.py [--live]
覆盖：
- 源码级：运行时代码不含 DSH_HOME / .credentials.yaml / zstandard / _dsh* 符号 / 会话日志名；
- 凭据：临时 config.json 读取、环境变量兜底、缺省空、DSH_HOME 指向不存在目录也照常读出；
- 活动：scan_activity_states() 只返回 GLM / Codex 键，无 deepseek / deepseek_api / opengo；
- 渲染：六槽 44x372 正常，activity 里残留旧的 deepseek busy 键时也不崩溃；
- --live：真实调用 DeepSeek 平台余额 / DeepSeek API 余额 / OpenGo 三个接口并打印读数。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import main


def test_source_no_dsh_runtime():
    src = (ROOT / "main.py").read_text(encoding="utf-8")
    for token in ("DSH_HOME", ".credentials.yaml", "zstandard", "session.v4.jsonl",
                  "DSH_PROVIDER_TO_SLOT", "_dsh_credential_ref", "_dsh_session",
                  "_scan_deepseek_activity", "_deepseek_credentials_path"):
        assert token not in src, token
    # 平台接口自身的请求头字段名不是依赖
    assert "x-dsh-auth-token" in src
    print("PASS source: no DSH runtime symbols (only DeepSeek platform header name kept)")


def test_credentials_ignore_dsh_home():
    saved = {k: os.environ.get(k) for k in ("DSH_HOME", "DEEPSEEK_ACCOUNT_TOKEN",
                                            "DEEPSEEK_API_KEY", "OPENGO_API_KEY")}
    saved_path = main.CONFIG_PATH
    try:
        for k in ("DEEPSEEK_ACCOUNT_TOKEN", "DEEPSEEK_API_KEY", "OPENGO_API_KEY"):
            os.environ.pop(k, None)
        os.environ["DSH_HOME"] = r"Z:\no-such-dsh-home"
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.json"
            cfg.write_text(json.dumps({
                "deepseek": {"account_token": "acc_v161", "api_key": "sk_v161"},
                "opengo": {"api_key": "oc_v161"},
            }), encoding="utf-8")
            main.CONFIG_PATH = cfg
            assert main._deepseek_token() == "acc_v161"
            assert main._deepseek_api_key() == "sk_v161"
            assert main._opengo_api_key() == "oc_v161"
            os.environ["OPENGO_API_KEY"] = "env_v161"
            cfg.write_text(json.dumps({"deepseek": {}, "opengo": {}}), encoding="utf-8")
            assert main._opengo_api_key() == "env_v161"
            assert main._deepseek_token() == ""
    finally:
        main.CONFIG_PATH = saved_path
        for k, v in saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
    print("PASS credentials: config.json -> env fallback, works with DSH_HOME=Z:/no-such-dsh-home")


def test_activity_keys():
    states = main.scan_activity_states()
    assert not ({"deepseek", "deepseek_api", "opengo"} & set(states)), states
    allowed = set(main._activity_watchers())
    assert set(states) <= allowed, (states, allowed)
    print("PASS activity:", {k: states[k] for k in sorted(states)})


def test_render():
    visible = [k for k in main.SLOT_KEYS if k not in main.DISABLED_SOURCES]
    assert len(visible) == 6, visible
    pomo = main._pomo_state(datetime(2026, 12, 17, 10, 0))
    values = {"glm": 100.0, "codex": 57.0, "deepseek": 271.0,
              "deepseek_api": 176.0, "opengo": 3.0}
    states = main.scan_activity_states()
    im = main.create_widget_image(values, pomo, 0, activity=states, slots=visible, now=0.6)
    assert im.size == (44, 372), im.size
    # 即使 activity 里仍有旧键，绘制也不崩
    legacy = dict(states, deepseek="busy", deepseek_api="busy", opengo="busy")
    im2 = main.create_widget_image(values, pomo, 0, activity=legacy, slots=visible, now=0.6)
    assert im2.size == (44, 372)
    print("PASS render: 6 slots 44x372, real activity and legacy busy keys tolerated")


def test_live():
    r1 = main.fetch_deepseek_balance()
    r2 = main.fetch_deepseek_api_balance()
    r3 = main.fetch_opengo_usage()
    print("LIVE deepseek:", r1)
    print("LIVE deepseek_api:", r2)
    w = (r3 or {}).get("windows") or {}
    print("LIVE opengo:", {k: round(v["remaining"], 2) for k, v in w.items()})
    assert r1 and r1.get("balance") is not None
    assert r2 and r2.get("balance") is not None
    assert set(w) == set(main.OPENGO_WINDOWS)


if __name__ == "__main__":
    test_source_no_dsh_runtime()
    test_credentials_ignore_dsh_home()
    test_activity_keys()
    test_render()
    if "--live" in sys.argv:
        test_live()
    print("ALL OK")
