"""GLM + Codex + DeepSeek + OpenGo 悬浮小组件 + 番茄工作闹钟（v1.60）。

状态轨：GLM 额度、Codex 周额度（可多账号）、DeepSeek 账户余额、DeepSeek API 余额、
OpenGo 订阅（rolling 5h / weekly / monthly 三窗口最紧剩余）、番茄阶段。
Win11 Acrylic 玻璃、贴左/右屏幕缘、悬停展开详情卡（倒计时/时刻两种重置时间显示）。

v1.59 性能：会话日志增量 zstd 扫描（15 s 全枚举）、scandir 最新 mtime、槽瓦片按状态
签名缓存渲染（整轨 = 缓存底板 + 6 张瓦片）；拆除停用的 MiMo 代码。
v1.60：AST 压缩（去注释/docstring、去冗余空白），并把只读的页面文档保留在 README。

结构（自上而下）：Windows 外观/配置读取 → 各源 fetch → 本地会话闲忙扫描 → 番茄状态
→ 图标/详情/菜单绘制 → 分层窗口 → 显示器/贴边几何 → GLMWidget 类（窗口与交互）
→ 单实例与入口。凭据只从 DSH 凭据库 refs 段读取（DEEPSEEK_API_KEY / OPENGO_API_KEY），
不复制不落盘；任何接口失败都保留既有读数，不伪造数字。
"""

import ctypes
import ipaddress
import json
import math
import os
import socket
import sys
import threading
import time
import traceback
import tkinter as tk
import winreg
import winsound
from collections import OrderedDict
from datetime import datetime, time as dtime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from winotify import Notification
_LOG_PATH = Path(__file__).resolve().parent / 'dashboard.log'

class _Tee:

    def __init__(self, *streams):
        self._streams = [s for s in streams if s is not None]

    def write(self, data):
        for s in self._streams:
            try:
                s.write(data)
            except Exception:
                pass
        return len(data)

    def flush(self):
        for s in self._streams:
            try:
                s.flush()
            except Exception:
                pass
_log_file = open(_LOG_PATH, 'a', encoding='utf-8', buffering=1)
sys.stdout = _Tee(sys.stdout, _log_file)
sys.stderr = _Tee(sys.stderr, _log_file)

def _install_exc_hooks():

    def _dump(where):

        def handler(*args):
            print(f'==== 未捕获异常（{where}）====')
            traceback.print_exception(*args)
        return handler
    sys.excepthook = _dump('主线程')
    if hasattr(sys, 'unraisablehook'):
        sys.unraisablehook = _dump('unraisable')
    if hasattr(threading, 'excepthook'):
        threading.excepthook = lambda e: _dump('子线程')(e.exc_type, e.exc_value, e.exc_traceback)

    def _tk_handler(exc_type, exc_value, exc_tb):
        print('==== Tk 回调未捕获异常 ====')
        traceback.print_exception(exc_type, exc_value, exc_tb)
    return _tk_handler
_TK_CALLBACK_EXC_HOOK = _install_exc_hooks()
REFRESH_INTERVAL = 300
IDLE_REFRESH_INTERVAL = 600
BACKOFF_BASE = 60
BACKOFF_CAP = 900
DEAD_AFTER = 12
SETTINGS_PATH = Path.home() / '.claude' / 'settings.json'
CONFIG_PATH = Path(__file__).resolve().parent / 'config.json'
ZCODE_CLI_CONFIG_PATH = Path.home() / '.zcode' / 'cli' / 'config.json'
ZCODE_PROVIDERS_PATH = Path.home() / '.zcode' / 'v2' / 'config.json'
ICON_PATH = Path(__file__).resolve().parent / 'tomato.ico'
ICON_PNG = Path(__file__).resolve().parent / 'tomato.png'
UI_STATE_PATH = Path(__file__).resolve().parent / 'ui_state.json'
AUMID = 'GlmDashboard'
AUTOSTART_REG_KEY = 'Software\\Microsoft\\Windows\\CurrentVersion\\Run'
AUTOSTART_NAME = 'GlmDashboard'
POMODORO_WORK_MIN = 45
POMODORO_REST_MIN = 15
WORK_SESSIONS = ((dtime(9, 0), dtime(11, 30)), (dtime(13, 30), dtime(18, 0)))
WS_EX_LAYERED = 524288
GWL_EXSTYLE = -20
ULW_ALPHA = 2
AC_SRC_OVER = 0
AC_SRC_ALPHA = 1

class _POINT(ctypes.Structure):
    _fields_ = [('x', ctypes.c_long), ('y', ctypes.c_long)]

class _SIZE(ctypes.Structure):
    _fields_ = [('cx', ctypes.c_long), ('cy', ctypes.c_long)]

class _BLENDFUNCTION(ctypes.Structure):
    _fields_ = [('BlendOp', ctypes.c_byte), ('BlendFlags', ctypes.c_byte), ('SourceConstantAlpha', ctypes.c_byte), ('AlphaFormat', ctypes.c_byte)]

class _BMPINFOHEADER(ctypes.Structure):
    _fields_ = [('biSize', ctypes.c_ulong), ('biWidth', ctypes.c_long), ('biHeight', ctypes.c_long), ('biPlanes', ctypes.c_ushort), ('biBitCount', ctypes.c_ushort), ('biCompression', ctypes.c_ulong), ('biSizeImage', ctypes.c_ulong), ('biXPelsPerMeter', ctypes.c_long), ('biYPelsPerMeter', ctypes.c_long), ('biClrUsed', ctypes.c_ulong), ('biClrImportant', ctypes.c_ulong)]
_WCA_ACCENT_POLICY = 19
_ACCENT_ENABLE_ACRYLICBLURBEHIND = 4
CORNER_RADIUS = 12

class _ACCENT_POLICY(ctypes.Structure):
    _fields_ = [('AccentState', ctypes.c_int), ('AccentFlags', ctypes.c_int), ('GradientColor', ctypes.c_ulong), ('AnimationId', ctypes.c_int)]

class _WCA_DATA(ctypes.Structure):
    _fields_ = [('Attribute', ctypes.c_int), ('Data', ctypes.c_void_p), ('SizeOfData', ctypes.c_size_t)]

def _set_acrylic(hwnd, r=28, g=28, b=30, a=110):
    color = a << 24 | b << 16 | g << 8 | r
    policy = _ACCENT_POLICY(_ACCENT_ENABLE_ACRYLICBLURBEHIND, 0, color, 0)
    data = _WCA_DATA(_WCA_ACCENT_POLICY, ctypes.cast(ctypes.pointer(policy), ctypes.c_void_p), ctypes.sizeof(policy))
    return bool(ctypes.windll.user32.SetWindowCompositionAttribute(ctypes.c_void_p(hwnd), ctypes.byref(data)))

def _unset_acrylic(hwnd):
    policy = _ACCENT_POLICY(0, 0, 0, 0)
    data = _WCA_DATA(_WCA_ACCENT_POLICY, ctypes.cast(ctypes.pointer(policy), ctypes.c_void_p), ctypes.sizeof(policy))
    return bool(ctypes.windll.user32.SetWindowCompositionAttribute(ctypes.c_void_p(hwnd), ctypes.byref(data)))

def _set_round_corners(hwnd, w, h, radius=CORNER_RADIUS):
    rgn = ctypes.windll.gdi32.CreateRoundRectRgn(0, 0, w + 1, h + 1, radius * 2, radius * 2)
    if not rgn:
        return False
    ok = ctypes.windll.user32.SetWindowRgn(ctypes.c_void_p(hwnd), rgn, True)
    if not ok:
        ctypes.windll.gdi32.DeleteObject(rgn)
    return bool(ok)

def _clear_window_region(hwnd):
    return bool(ctypes.windll.user32.SetWindowRgn(ctypes.c_void_p(hwnd), None, True))

def _set_dwm_round(hwnd, pref=2):
    return bool(ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), 33, ctypes.byref(ctypes.c_int(pref)), 4))

def _read_zcode_config():
    try:
        with open(ZCODE_PROVIDERS_PATH, encoding='utf-8') as f:
            providers = json.load(f).get('provider', {})
    except (json.JSONDecodeError, OSError):
        return ('', '')
    try:
        with open(ZCODE_CLI_CONFIG_PATH, encoding='utf-8') as f:
            active_id = json.load(f).get('model', {}).get('providerId', '')
    except (json.JSONDecodeError, OSError):
        active_id = ''

    def _usable(pid):
        options = (providers.get(pid) or {}).get('options', {})
        return (options.get('baseURL', ''), options.get('apiKey', ''))
    base_url, token = _usable(active_id)
    if base_url and token:
        return (base_url, token)
    for pid, spec in providers.items():
        if pid == active_id or not spec.get('enabled'):
            continue
        base_url, token = _usable(pid)
        if base_url and token:
            print(f"ZCode 活动供应商 {active_id or '(未指定)'} 无可用 API key，改用 {pid}")
            return (base_url, token)
    return ('', '')

def read_raw_config(skip_local_config=False):
    base_url, token = _read_zcode_config()
    if (not base_url or not token) and (not skip_local_config) and CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, encoding='utf-8') as f:
                cfg = json.load(f)
            base_url = base_url or cfg.get('base_url', '')
            token = token or cfg.get('token', '')
        except (json.JSONDecodeError, OSError) as exc:
            print(f'config.json 读取失败: {exc}')
    if not base_url or not token:
        base_url = base_url or os.environ.get('ANTHROPIC_BASE_URL', '')
        token = token or os.environ.get('ANTHROPIC_AUTH_TOKEN', '')
    if (not base_url or not token) and SETTINGS_PATH.exists():
        with open(SETTINGS_PATH, encoding='utf-8') as f:
            env = json.load(f).get('env', {})
        base_url = base_url or env.get('ANTHROPIC_BASE_URL', '')
        token = token or env.get('ANTHROPIC_AUTH_TOKEN', '')
    return (base_url, token)

def load_config():
    base_url, token = read_raw_config()
    if not base_url or not token:
        return (None, None)
    parsed = urlparse(base_url)
    if not parsed.scheme or not parsed.netloc:
        return (None, None)
    return (f'{parsed.scheme}://{parsed.netloc}', token)
SUPPORTED_USAGE_HOSTS = ('api.z.ai', 'open.bigmodel.cn', 'dev.bigmodel.cn')

class _NoRedirect(HTTPRedirectHandler):

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None
_OPENER = build_opener(_NoRedirect)

def _validated_usage_url(base_domain):
    parsed = urlparse(base_domain)
    if parsed.scheme != 'https' or parsed.hostname not in SUPPORTED_USAGE_HOSTS:
        return None
    try:
        infos = socket.getaddrinfo(parsed.hostname, 443, socket.AF_UNSPEC, socket.SOCK_STREAM)
    except socket.gaierror:
        return None
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return None
    return f'https://{parsed.hostname}/api/monitor/usage/quota/limit'

def fetch_usage():
    base_domain, token = load_config()
    if not base_domain:
        return None
    host = urlparse(base_domain).hostname or ''
    if host not in SUPPORTED_USAGE_HOSTS:
        print(f'不支持的用量接口域名: {host}（仅支持 z.ai / open.bigmodel.cn / dev.bigmodel.cn）')
        return None
    url = _validated_usage_url(base_domain)
    if not url:
        print(f'用量接口 URL 校验失败: {host}（域名白名单 / DNS 解析未通过）')
        return None
    req = Request(url, headers={'Authorization': token, 'Accept-Language': 'en-US,en', 'Content-Type': 'application/json'})
    try:
        with _OPENER.open(req, timeout=10) as resp:
            body = json.loads(resp.read().decode('utf-8'))
            _gate_reset('glm')
            data = body.get('data') or body
            if not data.get('limits'):
                print(f"GLM 用量接口无额度数据: {body.get('msg') or str(body)[:150]}")
                return None
            token_limits = [item for item in data.get('limits', []) if item.get('type') in ('TOKENS_LIMIT', 'CREDIT_LIMIT')]
            if token_limits:
                short_term_limit = next((item for item in token_limits if item.get('unit') == 3), None)
                weekly_limit = next((item for item in token_limits if item.get('unit') == 6), None)
                if not short_term_limit and (not weekly_limit):
                    return None

                def valid_percentage(limit):
                    if not limit or isinstance(limit.get('percentage'), bool):
                        return None
                    try:
                        value = float(limit.get('percentage'))
                    except (TypeError, ValueError, OverflowError):
                        return None
                    return value if math.isfinite(value) and 0 <= value <= 100 else None

                def reset_seconds(limit):
                    if not limit:
                        return None
                    try:
                        millis = float(limit.get('nextResetTime'))
                    except (TypeError, ValueError, OverflowError):
                        return None
                    if not math.isfinite(millis) or not 1000000000000.0 <= millis < 100000000000000.0:
                        return None
                    return millis / 1000
                return {'short_term_percentage': valid_percentage(short_term_limit), 'short_term_reset_ts': reset_seconds(short_term_limit), 'weekly_percentage': valid_percentage(weekly_limit), 'weekly_reset_ts': reset_seconds(weekly_limit)}
    except (URLError, OSError, json.JSONDecodeError, KeyError) as exc:
        _gate_report('glm', exc)
        print(f'API 错误: {exc}')
    return None
DEEPSEEK_BALANCE_URL = 'https://platform.deepseek.com/api/v0/users/get_user_summary'
DEEPSEEK_BALANCE_MAX_BYTES = 65536
DEEPSEEK_WARN_YUAN = 50.0
DEEPSEEK_DANGER_YUAN = 5.0
DEEPSEEK_CREDENTIAL_KEY = 'deepseek-account-platform/default'

def _deepseek_credentials_path():
    home = os.environ.get('DSH_HOME')
    candidates = [Path(home) / '.credentials.yaml'] if home else []
    candidates += [Path.home() / name / '.credentials.yaml' for name in ('.dsh-home', '.dsh', '.dsh-headless')]
    for path in candidates:
        if path.is_file():
            return path
    return None

def _deepseek_token():
    path = _deepseek_credentials_path()
    if path is None:
        return ''
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except OSError:
        return ''
    record_indent = None
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        indent = len(line) - len(line.lstrip(' '))
        if record_indent is None:
            if stripped == f'{DEEPSEEK_CREDENTIAL_KEY}:':
                record_indent = indent
            continue
        if indent <= record_indent:
            break
        if stripped.startswith('token:'):
            token = stripped.split(':', 1)[1].strip().strip('\'"')
            if token and (not token.startswith('<')):
                return token
    return ''

def _deepseek_wallet_amount(wallets, currency='CNY'):
    total = 0.0
    if not isinstance(wallets, list):
        return total
    for wallet in wallets:
        if not isinstance(wallet, dict):
            continue
        if wallet.get('currency') not in (None, '', currency):
            continue
        raw = wallet.get('balance')
        if isinstance(raw, bool):
            continue
        try:
            amount = float(raw)
        except (TypeError, ValueError, OverflowError):
            continue
        if math.isfinite(amount):
            total += amount
    return total

def fetch_deepseek_balance():
    token = _deepseek_token()
    if not token:
        print('DeepSeek 余额: 未找到 DSH 账户凭据（DSH_HOME/.credentials.yaml）')
        return {'balance': None}
    req = Request(DEEPSEEK_BALANCE_URL, headers={'x-dsh-auth-token': token, 'accept': 'application/json', 'x-client-bundle-id': '', 'x-client-locale': 'zh_CN', 'x-client-timezone-offset': '28800', 'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/143 Safari/537.36'})
    try:
        with _OPENER.open(req, timeout=15) as resp:
            raw = resp.read(DEEPSEEK_BALANCE_MAX_BYTES + 1)
        if len(raw) > DEEPSEEK_BALANCE_MAX_BYTES:
            print('DeepSeek 余额接口响应过大，已忽略')
            return None
        body = json.loads(raw.decode('utf-8'))
    except (URLError, OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f'DeepSeek 余额接口错误: {exc}')
        return None
    if not isinstance(body, dict):
        print('DeepSeek 余额接口返回格式异常')
        return None
    if body.get('code') not in (0, None):
        print(f"DeepSeek 余额接口业务失败: {body.get('msg') or str(body)[:150]}")
        return None
    data = body.get('data')
    biz = data.get('biz_data') if isinstance(data, dict) else None
    if not isinstance(biz, dict):
        print(f"DeepSeek 余额接口无数据: {body.get('msg') or str(body)[:150]}")
        return None
    normal_wallets = biz.get('normal_wallets')
    bonus_wallets = biz.get('bonus_wallets')
    if not isinstance(normal_wallets, list) and (not isinstance(bonus_wallets, list)):
        print('DeepSeek 余额响应缺少钱包数据')
        return None
    normal = _deepseek_wallet_amount(normal_wallets)
    bonus = _deepseek_wallet_amount(bonus_wallets)
    return {'balance': normal + bonus, 'normal': normal, 'bonus': bonus}
DEEPSEEK_API_BALANCE_URL = 'https://api.deepseek.com/user/balance'
DEEPSEEK_API_MAX_BYTES = 65536
DEEPSEEK_API_KEY_REF = 'DEEPSEEK_API_KEY'

def _dsh_credential_ref(ref_name):
    path = _deepseek_credentials_path()
    if path is None:
        return ''
    try:
        lines = path.read_text(encoding='utf-8').splitlines()
    except OSError:
        return ''
    refs_indent = None
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        indent = len(line) - len(line.lstrip(' '))
        if refs_indent is None:
            if stripped == 'refs:':
                refs_indent = indent
            continue
        if indent <= refs_indent:
            break
        if stripped.startswith(ref_name + ':'):
            value = stripped.split(':', 1)[1].strip().strip('\'"')
            if value and (not value.startswith('<')):
                return value
    return ''

def _deepseek_api_key():
    return _dsh_credential_ref(DEEPSEEK_API_KEY_REF)

def _deepseek_api_amount(raw):
    if isinstance(raw, bool):
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError):
        return None
    return value if math.isfinite(value) else None

def fetch_deepseek_api_balance():
    key = _deepseek_api_key()
    if not key:
        print('DeepSeek API 余额: 未找到 API Key 凭据（DSH_HOME/.credentials.yaml refs.DEEPSEEK_API_KEY）')
        return {'balance': None}
    req = Request(DEEPSEEK_API_BALANCE_URL, headers={'Authorization': f'Bearer {key}', 'accept': 'application/json', 'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/143 Safari/537.36'})
    try:
        with _OPENER.open(req, timeout=15) as resp:
            raw = resp.read(DEEPSEEK_API_MAX_BYTES + 1)
        if len(raw) > DEEPSEEK_API_MAX_BYTES:
            print('DeepSeek API 余额接口响应过大，已忽略')
            return None
        body = json.loads(raw.decode('utf-8'))
    except (URLError, OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f'DeepSeek API 余额接口错误: {exc}')
        return None
    if not isinstance(body, dict):
        print('DeepSeek API 余额接口返回格式异常')
        return None
    infos = body.get('balance_infos')
    if not isinstance(infos, list):
        print(f'DeepSeek API 余额接口无数据: {str(body)[:150]}')
        return None
    cny = next((item for item in infos if isinstance(item, dict) and str(item.get('currency', '')).upper() == 'CNY'), None)
    if cny is None:
        print('DeepSeek API 余额响应缺少 CNY 钱包')
        return None
    total = _deepseek_api_amount(cny.get('total_balance'))
    if total is None:
        print('DeepSeek API 余额响应缺少 total_balance')
        return None
    topup = _deepseek_api_amount(cny.get('topped_up_balance')) or 0.0
    granted = _deepseek_api_amount(cny.get('granted_balance')) or 0.0
    return {'balance': max(0.0, total), 'topup': topup, 'granted': granted}
OPENGO_USAGE_URL = 'https://opencode.ai/zen/go/v1/usage'
OPENGO_API_KEY_REF = 'OPENGO_API_KEY'
OPENGO_USAGE_MAX_BYTES = 32768
OPENGO_WINDOWS = ('rolling', 'weekly', 'monthly')
OPENGO_WINDOW_LABELS = {'rolling': '5h', 'weekly': '周', 'monthly': '月'}

def _opengo_api_key():
    return _dsh_credential_ref(OPENGO_API_KEY_REF)

def _parse_opengo_usage(body):
    if not isinstance(body, dict):
        return None
    usage = body.get('usage')
    if not isinstance(usage, dict):
        return None
    windows = {}
    for name in OPENGO_WINDOWS:
        item = usage.get(name)
        if not isinstance(item, dict):
            continue
        pct = item.get('percent')
        if isinstance(pct, bool) or not isinstance(pct, (int, float)):
            continue
        pct = float(pct)
        if not math.isfinite(pct) or pct < 0 or pct > 100:
            continue
        reset_ts = 0.0
        raw = item.get('resetsAt')
        if isinstance(raw, str):
            try:
                dt = datetime.fromisoformat(raw.strip().replace('Z', '+00:00'))
                if dt.tzinfo is not None:
                    reset_ts = dt.timestamp()
            except ValueError:
                pass
        windows[name] = {'remaining': max(0.0, 100.0 - pct), 'reset_ts': reset_ts}
    if not windows:
        return None
    return {'windows': windows}

def fetch_opengo_usage():
    key = _opengo_api_key()
    if not key:
        print('OpenGo 订阅: 未找到 API Key 凭据（DSH_HOME/.credentials.yaml refs.OPENGO_API_KEY）')
        return {'windows': None}
    req = Request(OPENGO_USAGE_URL, headers={'Authorization': f'Bearer {key}', 'accept': 'application/json', 'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/143 Safari/537.36'})
    try:
        with _OPENER.open(req, timeout=15) as resp:
            raw = resp.read(OPENGO_USAGE_MAX_BYTES + 1)
        if len(raw) > OPENGO_USAGE_MAX_BYTES:
            print('OpenGo 订阅接口响应过大，已忽略')
            return None
        body = json.loads(raw.decode('utf-8'))
    except (URLError, OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f'OpenGo 订阅接口错误: {exc}')
        return None
    parsed = _parse_opengo_usage(body)
    if parsed is None:
        print('OpenGo 订阅接口返回格式异常或无可用窗口读数')
    return parsed
CODEX_HOME = Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex')))
CODEX_USAGE_HOSTS = ('uapi.ccwu.cc',)
CODEX_USAGE_MAX_BYTES = 65536
CODEX_PROXY_URL = os.environ.get('CODEX_PROXY_URL', 'http://127.0.0.1:12334')
_codex_proxy_opener = None
CODEX_RETRY_ATTEMPTS = 3
CODEX_RETRY_GAP = 25

def _discover_codex_profiles():
    profiles = [('', CODEX_HOME)]
    seen = {CODEX_HOME.resolve()} if CODEX_HOME.exists() else set()
    try:
        candidates = sorted(Path.home().glob('.codex-*'))
    except OSError:
        return profiles
    for d in candidates:
        try:
            if not d.is_dir() or not (d / 'auth.json').exists():
                continue
            if d.resolve() in seen:
                continue
        except OSError:
            continue
        profiles.append((d.name[len('.codex-'):], d))
    return profiles
CODEX_PROFILES = _discover_codex_profiles()
_fetch_gates = {}
_gates_lock = threading.Lock()

def _gate_allows(source):
    with _gates_lock:
        return time.time() >= _fetch_gates.get(source, {}).get('until', 0)

def _gate_report(source, exc):
    if not isinstance(exc, HTTPError) or exc.code != 429:
        return
    with _gates_lock:
        gate = _fetch_gates.setdefault(source, {'until': 0, 'delay': BACKOFF_BASE})
        gate['until'] = time.time() + gate['delay']
        gate['delay'] = min(gate['delay'] * 2, BACKOFF_CAP)
    print(f"{source} 触发 429，退避 {gate['delay']} 秒")

def _gate_reset(source):
    with _gates_lock:
        _fetch_gates.pop(source, None)

def _codex_usage_url(home=CODEX_HOME):
    try:
        key = json.loads((home / 'auth.json').read_text(encoding='utf-8')).get('OPENAI_API_KEY', '')
    except (json.JSONDecodeError, OSError):
        return (None, None)
    key = (key or '').strip()
    if key.lower().startswith('bearer '):
        key = key[7:].strip()
    if not key:
        return (None, None)
    import tomllib
    try:
        with open(home / 'config.toml', 'rb') as f:
            cfg = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError):
        return (None, None)
    provider = (cfg.get('model_providers') or {}).get(cfg.get('model_provider', ''))
    host = urlparse((provider or {}).get('base_url', '')).hostname or ''
    if host not in CODEX_USAGE_HOSTS:
        if host:
            print(f'Codex 用量域名不在白名单，跳过: {host}')
        return (None, None)
    try:
        infos = socket.getaddrinfo(host, 443, socket.AF_UNSPEC, socket.SOCK_STREAM)
    except socket.gaierror:
        return (None, None)
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return (None, None)
    return (f'https://{host}/v1/usage', key)

def _codex_weekly_reset_ts(window_start):
    if not window_start:
        return 0.0
    try:
        start = datetime.fromisoformat(window_start)
    except (TypeError, ValueError):
        return 0.0
    start_ts = start.timestamp()
    reset_ts = start_ts + 7 * 86400
    now = time.time()
    if start_ts > now or now >= reset_ts:
        return 0.0
    return reset_ts

def fetch_codex_usage(home=CODEX_HOME, source='codex'):
    url, key = _codex_usage_url(home)
    if not url:
        return None
    req = Request(url, headers={'Authorization': f'Bearer {key}', 'Accept-Language': 'en-US,en'})

    def _fetch_once():
        try:
            with _OPENER.open(req, timeout=10) as resp:
                return resp.read(CODEX_USAGE_MAX_BYTES + 1)
        except URLError:
            global _codex_proxy_opener
            if not CODEX_PROXY_URL:
                raise
            if _codex_proxy_opener is None:
                _codex_proxy_opener = build_opener(_NoRedirect, ProxyHandler({'http': CODEX_PROXY_URL, 'https': CODEX_PROXY_URL}))
            with _codex_proxy_opener.open(req, timeout=10) as resp:
                return resp.read(CODEX_USAGE_MAX_BYTES + 1)
    raw = None
    for attempt in range(1, CODEX_RETRY_ATTEMPTS + 1):
        try:
            raw = _fetch_once()
            if attempt > 1:
                print(f'Codex 用量第 {attempt} 次尝试成功（节点坏窗口已翻面）')
            break
        except (URLError, OSError) as exc:
            if attempt >= CODEX_RETRY_ATTEMPTS:
                _gate_report(source, exc)
                print(f'Codex 用量错误: {exc}')
                return None
            print(f'Codex 用量第 {attempt}/{CODEX_RETRY_ATTEMPTS} 次尝试失败（{exc}），{CODEX_RETRY_GAP}s 后跨窗口重试')
            time.sleep(CODEX_RETRY_GAP)
    try:
        if len(raw) > CODEX_USAGE_MAX_BYTES:
            print('Codex 用量响应超过大小上限，已丢弃')
            return None
        _gate_reset(source)
        body = json.loads(raw.decode('utf-8'))
        sub = body.get('subscription') or {}
        weekly_limit = sub.get('weekly_limit_usd') or 0
        weekly_used = sub.get('weekly_usage_usd')
        if weekly_limit <= 0 or weekly_used is None:
            return None
        monthly_limit = sub.get('monthly_limit_usd') or 0
        monthly_used = sub.get('monthly_usage_usd')
        today_cost = (body.get('usage') or {}).get('today') or {}
        return {'weekly_remaining': max(0.0, min(100.0, (weekly_limit - weekly_used) / weekly_limit * 100)), 'weekly_reset_ts': _codex_weekly_reset_ts(sub.get('weekly_window_start')), 'weekly_used_usd': float(weekly_used), 'weekly_limit_usd': float(weekly_limit), 'monthly_remaining': max(0.0, min(100.0, (monthly_limit - monthly_used) / monthly_limit * 100)) if monthly_limit > 0 and monthly_used is not None else None, 'today_cost_usd': float(today_cost['cost']) if isinstance(today_cost, dict) and today_cost.get('cost') is not None else None, 'unrestricted': body.get('mode') == 'unrestricted' and (not sub.get('daily_limit_usd'))}
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f'Codex 用量错误: {exc}')
        return None
QUOTA_SNAPSHOT_PATH = Path('E:\\GIT_Space\\ZCode\\043-agent-model-tiering\\_ops\\quota_snapshot.json')
QUOTA_UNIT_GLM = 'plan quota percentage'
QUOTA_UNIT_GPT = 'weekly USD percentage'

def quota_snapshot_entry(source, unit, remaining_percent, reset_at_ts=None, now=None):
    if isinstance(remaining_percent, bool):
        return None
    try:
        remaining = float(remaining_percent)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(remaining) or not 0 <= remaining <= 100:
        return None
    try:
        reset_at = int(reset_at_ts) if reset_at_ts and math.isfinite(float(reset_at_ts)) else None
    except (TypeError, ValueError, OverflowError):
        reset_at = None
    return {'source': source, 'unit': unit, 'remaining_percent': round(remaining, 2), 'fetched_at': int(time.time()) if now is None else int(now), 'reset_at': reset_at, 'status': 'ok'}

def write_quota_snapshot(path, updates):
    valid_updates = {name: entry for name, entry in updates.items() if entry is not None}
    if not valid_updates:
        return None
    data = {'schema_version': 1, 'sources': {}}
    try:
        with open(path, encoding='utf-8') as fh:
            old = json.load(fh)
        if isinstance(old, dict) and isinstance(old.get('sources'), dict):
            data['sources'] = {name: entry for name, entry in old['sources'].items() if isinstance(entry, dict)}
    except (OSError, ValueError):
        pass
    data['sources'].update(valid_updates)
    path = Path(path)
    tmp = path.with_name(path.name + '.tmp-%d' % os.getpid())
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(tmp, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False)
        os.replace(tmp, path)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return data

def _update_quota_snapshot(updates):
    if not any((entry is not None for entry in updates.values())):
        return
    try:
        write_quota_snapshot(QUOTA_SNAPSHOT_PATH, updates)
    except (OSError, TypeError, ValueError) as exc:
        print(f'043 配额快照写入失败: {type(exc).__name__}')
ACTIVITY_BUSY_WINDOW = 90
ACTIVITY_BLOCKED_WINDOW = 15 * 60
ACTIVITY_SCAN_INTERVAL = 2.0

def _activity_watchers():
    watchers = {'glm': ([Path.home() / '.claude' / 'projects'], ('claude',), ('.jsonl',))}
    for slug, home in CODEX_PROFILES:
        key = 'codex' if not slug else f'codex:{slug}'
        watchers[key] = ([home / 'sessions'], ('codex',), ('.jsonl',))
    for key in DISABLED_SOURCES:
        watchers.pop(key, None)
    return watchers

class _PROCESSENTRY32(ctypes.Structure):
    _fields_ = [('dwSize', ctypes.c_ulong), ('cntUsage', ctypes.c_ulong), ('th32ProcessID', ctypes.c_ulong), ('th32DefaultHeapID', ctypes.c_void_p), ('th32ModuleID', ctypes.c_ulong), ('cntThreads', ctypes.c_ulong), ('th32ParentProcessID', ctypes.c_ulong), ('pcPriClassBase', ctypes.c_long), ('dwFlags', ctypes.c_ulong), ('szExeFile', ctypes.c_wchar * 260)]
_proc_cache = (0.0, frozenset())

def _running_process_names():
    global _proc_cache
    now = time.time()
    if now - _proc_cache[0] < 5:
        return _proc_cache[1]
    names = set()
    kernel32 = ctypes.windll.kernel32
    snapshot = kernel32.CreateToolhelp32Snapshot(2, 0)
    if snapshot and snapshot != ctypes.c_void_p(-1).value:
        entry = _PROCESSENTRY32()
        entry.dwSize = ctypes.sizeof(entry)
        if kernel32.Process32FirstW(snapshot, ctypes.byref(entry)):
            while True:
                names.add(entry.szExeFile.lower())
                if not kernel32.Process32NextW(snapshot, ctypes.byref(entry)):
                    break
        kernel32.CloseHandle(snapshot)
    _proc_cache = (now, frozenset(names))
    return _proc_cache[1]

def _newest_mtime(targets, suffix):
    newest = 0.0
    for root in targets:
        try:
            if os.path.isfile(root):
                if not os.path.basename(os.fspath(root)).endswith(suffix):
                    continue
                mtime = os.path.getmtime(root)
                if mtime > newest:
                    newest = mtime
                continue
            stack = [os.fspath(root)]
            while stack:
                try:
                    with os.scandir(stack.pop()) as it:
                        for e in it:
                            try:
                                if e.is_dir(follow_symlinks=False):
                                    stack.append(e.path)
                                elif e.name.endswith(suffix):
                                    mtime = e.stat().st_mtime
                                    if mtime > newest:
                                        newest = mtime
                            except OSError:
                                continue
                except OSError:
                    continue
        except OSError:
            continue
    return newest

def scan_activity_states():
    now = time.time()
    states = {}
    procs = None
    for key, (dirs, proc_keywords, suffixes) in _activity_watchers().items():
        age = now - _newest_mtime(dirs, suffixes)
        if age <= ACTIVITY_BUSY_WINDOW:
            states[key] = 'busy'
            continue
        if age <= ACTIVITY_BLOCKED_WINDOW:
            if procs is None:
                procs = _running_process_names()
            if any((kw in name for kw in proc_keywords for name in procs)):
                states[key] = 'blocked'
                continue
        states[key] = 'idle'
    states.update(_scan_deepseek_activity(now))
    return states
DSH_PROVIDER_TO_SLOT = {'deepseek-account': 'deepseek', 'deepseek-official': 'deepseek_api', 'deepseek': 'deepseek_api', 'opengo': 'opengo'}
_dsh_activity_cache = {}

def _dsh_session_entries():
    cred = _deepseek_credentials_path()
    entries = []
    if cred is None:
        return entries
    stack = [os.fspath(cred.parent / 'sessions')]
    while stack:
        try:
            with os.scandir(stack.pop()) as it:
                for e in it:
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        elif e.name == 'session.v4.jsonl.zstd':
                            st = e.stat()
                            entries.append((e.path, st.st_mtime_ns, st.st_size))
                    except OSError:
                        continue
        except OSError:
            continue
    return entries

def _dsh_parse_events(state, buf):
    lines = (state['pending'] + buf).split(b'\n')
    state['pending'] = lines.pop()
    provider, turn_open = (state['provider'], state['turn_open'])
    for line in lines:
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except (ValueError, UnicodeDecodeError):
            continue
        typ = ev.get('type')
        if typ == 'turn/start':
            turn_open = True
            provider = None
        elif typ == 'turn/end':
            turn_open = False
        elif typ == 'assistant/message':
            src = (ev.get('data') or {}).get('message', {}).get('source') or {}
            p = src.get('provider')
            if isinstance(p, str):
                provider = p
        elif typ == 'request/header':
            cfg = ((ev.get('data') or {}).get('header') or {}).get('config') or {}
            p = cfg.get('provider')
            if isinstance(p, str):
                provider = p
    state['provider'] = provider
    state['turn_open'] = turn_open

def _dsh_session_turn_state(path, mtime_ns=None, size=None):
    if mtime_ns is None or size is None:
        try:
            st = os.stat(path)
        except OSError:
            return (None, False)
        mtime_ns, size = (st.st_mtime_ns, st.st_size)
    cached = _dsh_activity_cache.get(path)
    if cached is not None and cached['mtime_ns'] == mtime_ns and (cached['size'] == size):
        return (cached['provider'], cached['turn_open'])
    if cached is None or size <= cached['pos']:
        state = {'pos': 0, 'pending': b'', 'provider': None, 'turn_open': False}
        start = 0
    else:
        state = dict(cached)
        start = cached['pos']
    try:
        import zstandard
        dctx = zstandard.ZstdDecompressor()
    except Exception:
        return (cached['provider'], cached['turn_open']) if cached is not None else (None, False)
    try:
        with open(path, 'rb') as fh:
            if start:
                fh.seek(start)
            reader = dctx.stream_reader(fh, read_across_frames=True)
            try:
                buf = reader.read()
                pos = fh.tell()
            finally:
                reader.close()
    except Exception:
        if start == 0:
            return (cached['provider'], cached['turn_open']) if cached is not None else (None, False)
        return _dsh_session_full_scan(path, mtime_ns, size, cached, dctx)
    _dsh_parse_events(state, buf)
    state.update(pos=pos, mtime_ns=mtime_ns, size=size)
    _dsh_activity_cache[path] = state
    return (state['provider'], state['turn_open'])

def _dsh_session_full_scan(path, mtime_ns, size, cached, dctx):
    try:
        with open(path, 'rb') as fh:
            reader = dctx.stream_reader(fh, read_across_frames=True)
            try:
                buf = reader.read()
                pos = fh.tell()
            finally:
                reader.close()
    except Exception:
        return (cached['provider'], cached['turn_open']) if cached is not None else (None, False)
    state = {'pos': 0, 'pending': b'', 'provider': None, 'turn_open': False}
    _dsh_parse_events(state, buf)
    state.update(pos=pos, mtime_ns=mtime_ns, size=size)
    _dsh_activity_cache[path] = state
    return (state['provider'], state['turn_open'])
_dsh_session_watch = {'entries': {}, 'dirs': set(), 'last_full': 0.0}
_DSH_FULL_SCAN_TTL = 15.0

def _dsh_session_hot_entries(now):
    watch = _dsh_session_watch
    entries = watch['entries']
    if now - watch['last_full'] >= _DSH_FULL_SCAN_TTL or not entries:
        entries.clear()
        for path, mtime_ns, size in _dsh_session_entries():
            entries[path] = (mtime_ns, size)
        watch['dirs'] = {os.path.dirname(p) for p in entries}
        watch['last_full'] = now
    cred = _deepseek_credentials_path()
    if cred is not None:
        try:
            with os.scandir(os.fspath(cred.parent / 'sessions')) as it:
                workspaces = [e.path for e in it if e.is_dir(follow_symlinks=False)]
        except OSError:
            workspaces = []
        for ws in workspaces:
            try:
                with os.scandir(ws) as it:
                    for e in it:
                        if not e.is_dir(follow_symlinks=False):
                            continue
                        if e.path in watch['dirs']:
                            continue
                        watch['dirs'].add(e.path)
                        p = os.path.join(e.path, 'session.v4.jsonl.zstd')
                        try:
                            st = os.stat(p)
                        except OSError:
                            continue
                        entries[p] = (st.st_mtime_ns, st.st_size)
            except OSError:
                continue
    hot = []
    now_ns = now * 1000000000.0
    window_ns = ACTIVITY_BLOCKED_WINDOW * 1000000000.0
    for path, (mtime_ns, size) in list(entries.items()):
        if now_ns - mtime_ns > window_ns:
            continue
        try:
            st = os.stat(path)
        except OSError:
            continue
        mtime_ns, size = (st.st_mtime_ns, st.st_size)
        entries[path] = (mtime_ns, size)
        if now_ns - mtime_ns <= window_ns:
            hot.append((path, mtime_ns, size))
    return hot

def _scan_deepseek_activity(now=None):
    states = {'deepseek': 'idle', 'deepseek_api': 'idle', 'opengo': 'idle'}
    now = time.time() if now is None else now
    for path, mtime_ns, size in _dsh_session_hot_entries(now):
        provider, turn_open = _dsh_session_turn_state(path, mtime_ns, size)
        if not turn_open:
            continue
        slot = DSH_PROVIDER_TO_SLOT.get(provider)
        if slot is not None:
            states[slot] = 'busy'
    return states
_workday_cache = {}

def _is_workday(day):
    if day not in _workday_cache:
        try:
            from chinese_calendar import is_workday
            _workday_cache[day] = bool(is_workday(day))
        except Exception:
            _workday_cache[day] = day.weekday() < 5
    return _workday_cache[day]

def _off(label, next_time):
    return {'stage': 'off', 'label': label, 'remaining': next_time.hour * 60 + next_time.minute, 'progress': 0, 'next_time': next_time.strftime('%H:%M')}

def _pomo_state(now=None):
    now = now or datetime.now()
    if not _is_workday(now.date()):
        return _off('假日', dtime(9, 0))
    t = now.time()
    (am_start, am_end), (pm_start, pm_end) = WORK_SESSIONS
    if t < am_start:
        return _off('待机', am_start)
    if am_end <= t < pm_start:
        return _off('午休', pm_start)
    if t >= pm_end:
        return _off('下班', dtime(9, 0))
    session_start, session_end = (am_start, am_end) if t < am_end else (pm_start, pm_end)
    to_sec = lambda tt: tt.hour * 3600 + tt.minute * 60 + tt.second
    session_len = to_sec(session_end) - to_sec(session_start)
    elapsed = (now - datetime.combine(now.date(), session_start)).total_seconds()
    cycle_sec = (POMODORO_WORK_MIN + POMODORO_REST_MIN) * 60
    cycle_idx, in_cycle = divmod(elapsed, cycle_sec)
    if in_cycle < POMODORO_WORK_MIN * 60:
        stage, stage_total = ('work', POMODORO_WORK_MIN * 60)
        stage_offset = cycle_idx * cycle_sec
    else:
        stage, stage_total = ('rest', POMODORO_REST_MIN * 60)
        stage_offset = cycle_idx * cycle_sec + POMODORO_WORK_MIN * 60
    total = min(stage_total, session_len - stage_offset)
    remain = total - (elapsed - stage_offset)
    return {'stage': stage, 'label': '工作' if stage == 'work' else '休息', 'remaining': math.ceil(remain), 'progress': remain / stage_total, 'next_time': ''}

def register_aumid():
    key_path = f'Software\\Classes\\AppUserModelId\\{AUMID}'
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            winreg.SetValueEx(key, 'DisplayName', 0, winreg.REG_SZ, 'GLM 仪表盘')
            winreg.SetValueEx(key, 'IconUri', 0, winreg.REG_SZ, str(ICON_PATH))
    except OSError as exc:
        print(f'AUMID 注册失败: {exc}')

def notify_windows(title, message):
    try:
        Notification(app_id=AUMID, title=title, msg=message, icon=str(ICON_PNG), duration='short').show()
    except Exception as exc:
        print(f'通知发送失败: {exc}')

def _autostart_command():
    pyw = Path(sys.executable).with_name('pythonw.exe')
    if not pyw.exists():
        pyw = Path(sys.executable)
    return f'"{pyw}" "{Path(__file__).resolve()}"'

def is_autostart_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_REG_KEY) as k:
            return winreg.QueryValueEx(k, AUTOSTART_NAME)[0] == _autostart_command()
    except FileNotFoundError:
        return False
    except OSError:
        return False

def set_autostart(enable):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_REG_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if enable:
                winreg.SetValueEx(k, AUTOSTART_NAME, 0, winreg.REG_SZ, _autostart_command())
            else:
                winreg.DeleteValue(k, AUTOSTART_NAME)
        return True
    except FileNotFoundError:
        return not enable
    except OSError as exc:
        print(f'自启设置失败: {exc}')
        return False
_FONT_CACHE = {}

def _load_font(candidates, size, weight=None):
    key = (candidates, size, weight)
    if key not in _FONT_CACHE:
        font = None
        for _fname in candidates:
            try:
                font = ImageFont.truetype(_fname, size)
                if weight:
                    try:
                        font.set_variation_by_axes([weight])
                    except Exception:
                        pass
                break
            except Exception:
                continue
        _FONT_CACHE[key] = font or ImageFont.load_default()
    return _FONT_CACHE[key]
WIDGET_W = 44
RAIL_RADIUS = WIDGET_W // 2
DISABLED_SOURCES = ('codex:bili',)
_SLOT_KEYS = ['glm'] + ['codex' if not slug else f'codex:{slug}' for slug, _ in CODEX_PROFILES] + ['deepseek', 'deepseek_api', 'opengo', 'pomo']
SLOT_LAYOUT = tuple((k for k in _SLOT_KEYS if k not in DISABLED_SOURCES))

def _slot_specs(keys):
    return tuple(((key, 28 + 60 * i) for i, key in enumerate(keys)))

def _widget_h(count):
    return 60 * count + 12
SLOT_SPECS = _slot_specs(SLOT_LAYOUT)
WIDGET_H = _widget_h(len(SLOT_LAYOUT))
SLOT_KEYS = tuple((key for key, _ in SLOT_SPECS))
SS = 4
CARD_BG = (28, 28, 30, 190)
HAIRLINE = (255, 255, 255, 26)
TOP_LIGHT = (255, 255, 255, 38)
RAIL_BG = (5, 5, 7, 250)
RAIL_HAIRLINE = (255, 255, 255, 12)
TEXT_SUB = (255, 255, 255, 185)
TEXT_DIM = (255, 255, 255, 100)
BAR_TRACK = (255, 255, 255, 36)
GREEN = (48, 209, 88, 255)
ORANGE = (255, 159, 10, 255)
RED = (255, 69, 58, 255)
GLM_BLUE = (18, 105, 203, 255)
CODEX_MAGENTA = (214, 51, 132, 255)
CODEX_DISC = (192, 38, 110, 255)
FOCUS_COLOR = (191, 90, 242, 255)
REST_COLOR = (100, 210, 255, 255)
OFF_COLOR = (142, 142, 147, 255)
YELLOW = (255, 214, 10, 255)
DEEPSEEK_BLUE = (77, 107, 254, 255)
DEEPSEEK_DISC = (52, 80, 232, 255)
WHALE_U_TOP = (126, 92, 255)
WHALE_U_BOTTOM = (77, 107, 254)
WHALE_API_TILE_SIDE = 18
WHALE_API_TILE_RADIUS = 5.7
WHALE_API_TILE_ALPHA = 95
WHALE_API_TILE_U_SIZE = 14.7
WHALE_API_TILE_U_DY = 2.95
WHALE_API_PET_HEIGHT = 12.3
WHALE_API_PET_OFFSET_Y = 2.05
WHALE_API_BREATH_PERIOD = 2.4
WHALE_API_RING_RADIUS = 15.0
WHALE_API_RING_STROKE = 3.6
WHALE_API_ASSET = Path(__file__).resolve().parent / 'assets' / 'deepseek-api-whale.png'
GLM_TILE = (45, 45, 45, 255)
OPENGO_AQUA = (43, 199, 180, 255)
OPENGO_DISC = (46, 46, 52, 255)
OPENCODE_INK = (238, 238, 238, 255)
OPENCODE_INNER = (110, 110, 118, 255)
NUM_FONT = ('seguisb.ttf',)
BOLD_FONT = ('segoeuib.ttf',)
ZH_FONT = ('NotoSansSC-VF.ttf', 'msyhbd.ttc', 'msyh.ttc', 'simhei.ttf')
ZH_WEIGHT = 700
EDGE_STRIP = 6
HIDE_DELAY = 1.2
PANEL_DELAY = 0.3
PANEL_SWITCH_DELAY = 0.15
PANEL_CLOSE_DELAY = 0.3
PANEL_W, PANEL_H = (168, 64)
PANEL_GAP = 8
BOOT_GRACE = 5.0

def _remaining_color(remaining):
    if remaining >= 40:
        return GREEN
    if remaining >= 15:
        return ORANGE
    return RED

def _stage_color(stage):
    if stage == 'work':
        return FOCUS_COLOR
    if stage == 'rest':
        return REST_COLOR
    return OFF_COLOR

def _deepseek_yuan(balance):
    return int(math.floor(max(0.0, float(balance)) + 0.5))

def _deepseek_level(balance):
    if balance is None:
        return None
    try:
        value = float(balance)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    yuan = _deepseek_yuan(value)
    if yuan <= DEEPSEEK_DANGER_YUAN:
        return 'red'
    if yuan <= DEEPSEEK_WARN_YUAN:
        return 'yellow'
    return 'normal'
_DEEPSEEK_LEVEL_COLORS = {'normal': DEEPSEEK_BLUE, 'yellow': YELLOW, 'red': RED}
_DEEPSEEK_LEVEL_LABELS = {'normal': '正常', 'yellow': '亮黄色预警', 'red': '亮红色预警'}

def _deepseek_ring_color(balance):
    return _DEEPSEEK_LEVEL_COLORS.get(_deepseek_level(balance), DEEPSEEK_BLUE)

def _fmt_deepseek_short(balance):
    if balance is None:
        return '--'
    try:
        value = float(balance)
    except (TypeError, ValueError):
        return '--'
    if not math.isfinite(value):
        return '--'
    return f'¥{_deepseek_yuan(value)}'

def _draw_tracked(d, cx, y_top, text, font, tracking, fill):
    total = sum((font.getlength(ch) for ch in text)) + tracking * (len(text) - 1)
    x = cx - total / 2
    for ch in text:
        d.text((x, y_top), ch, font=font, fill=fill)
        x += font.getlength(ch) + tracking

def _lift(color, k):
    r, g, b = color[:3]
    return (round(r + (255 - r) * k), round(g + (255 - g) * k), round(b + (255 - b) * k), 255)

def _draw_ring(d, img, cx, cy, radius, stroke, frac, color, no_data=False):
    s = SS
    margin = 6 * s
    half = radius + margin
    size = int(half * 2)
    layer = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    dl = ImageDraw.Draw(layer)
    lc = half
    ring_bbox = [lc - radius, lc - radius, lc + radius, lc + radius]
    if no_data:
        for start in range(-90, 270, 52):
            dl.arc(ring_bbox, start, start + 28, fill=OFF_COLOR, width=stroke)
    else:
        dl.ellipse(ring_bbox, outline=BAR_TRACK, width=stroke)
        frac = max(0.0, min(1.0, frac))
        if 0.001 < frac < 0.999:
            start = -90.0
            sweep = 360.0 * frac
            fade = min(85.0, sweep * 0.6)
            n = max(4, int(fade / 3))
            for i in range(n):
                a0 = start + fade * i / n
                a1 = start + fade * (i + 1) / n
                t = (i + 0.5) / n
                alpha = int(255 * t * t * (3 - 2 * t))
                dl.arc(ring_bbox, a0, a1 + 0.6, fill=color[:3] + (alpha,), width=stroke)
            dl.arc(ring_bbox, start + fade - 0.6, start + sweep, fill=color, width=stroke)
            ang = math.radians(start + sweep)
            hx, hy = (lc + radius * math.cos(ang), lc + radius * math.sin(ang))
            cap_r = stroke / 2
            dl.ellipse([hx - cap_r, hy - cap_r, hx + cap_r, hy + cap_r], fill=color)
            core_r = stroke * 0.34
            dl.ellipse([hx - core_r, hy - core_r, hx + core_r, hy + core_r], fill=_lift(color, 0.55))
        elif frac >= 0.999:
            dl.ellipse(ring_bbox, outline=color, width=stroke)
    left, top = (int(cx - half), int(cy - half))
    halo = layer.filter(ImageFilter.GaussianBlur(2.4 * s))
    halo.putalpha(halo.getchannel('A').point(lambda v: min(255, round(v * 1.7))))
    img.alpha_composite(halo, (left, top))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(1.0 * s)), (left, top))
    img.alpha_composite(layer, (left, top))

def _draw_glm_mark(d, cx, cy, size):
    hs = size * 0.7
    tile_r = hs * 0.32
    d.rounded_rectangle([cx - hs, cy - hs, cx + hs, cy + hs], radius=tile_r, fill=GLM_TILE)

    def X(u):
        return cx + u * hs

    def Y(v):
        return cy + v * hs
    white = (255, 255, 255, 255)
    d.polygon([(X(-0.74), Y(-0.68)), (X(0.08), Y(-0.68)), (X(0.34), Y(-0.42)), (X(-0.74), Y(-0.42))], fill=white)
    d.polygon([(X(0.1), Y(-0.68)), (X(0.58), Y(-0.68)), (X(-0.1), Y(0.58)), (X(-0.58), Y(0.58))], fill=white)
    d.polygon([(X(-0.2), Y(0.36)), (X(0.54), Y(0.36)), (X(0.72), Y(0.62)), (X(-0.2), Y(0.62))], fill=white)
_WHALE_MASK = None
_WHALE_MASK_LOCK = threading.Lock()

def _deepseek_whale_mask():
    global _WHALE_MASK
    with _WHALE_MASK_LOCK:
        if _WHALE_MASK is None:
            path = Path(__file__).resolve().parent / 'assets' / 'deepseek-whale.png'
            try:
                with Image.open(path) as im:
                    _WHALE_MASK = im.convert('RGBA')
            except (OSError, ValueError) as exc:
                print(f'DeepSeek 图标资源加载失败: {exc}')
                _WHALE_MASK = False
    return _WHALE_MASK or None

def _draw_deepseek_mark(img, cx, cy, size):
    whale = _deepseek_whale_mask()
    if whale is None:
        return
    ww = max(1, int(round(size * 14.0 / 12.0)))
    wh = max(1, int(round(ww * whale.height / whale.width)))
    glyph = whale.resize((ww, wh), Image.LANCZOS)
    img.alpha_composite(glyph, (int(round(cx - ww / 2)), int(round(cy - wh / 2))))
_WHALE_API_PET = None
_WHALE_API_PET_LOCK = threading.Lock()
_WHALE_API_TILE = None
_WHALE_API_TILE_LOCK = threading.Lock()

def _deepseek_api_pet():
    global _WHALE_API_PET
    with _WHALE_API_PET_LOCK:
        if _WHALE_API_PET is None:
            try:
                with Image.open(WHALE_API_ASSET) as im:
                    _WHALE_API_PET = im.convert('RGBA')
            except (OSError, ValueError) as exc:
                print(f'DeepSeek API 鲸鱼资源加载失败: {exc}')
                _WHALE_API_PET = False
    return _WHALE_API_PET or None

def _deepseek_api_tile(s=SS):
    global _WHALE_API_TILE
    with _WHALE_API_TILE_LOCK:
        if _WHALE_API_TILE is not None:
            return _WHALE_API_TILE
        side = int(round(WHALE_API_TILE_SIDE * s))
        grad = Image.new('RGBA', (side, side), WHALE_U_TOP + (255,))
        gd = ImageDraw.Draw(grad)
        span = max(1, side - 1)
        for yy in range(side):
            t = yy / span
            gd.line([(0, yy), (side, yy)], fill=tuple((round(WHALE_U_TOP[k] + (WHALE_U_BOTTOM[k] - WHALE_U_TOP[k]) * t) for k in range(3))) + (255,))
        mask = Image.new('L', (side, side), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, side - 1, side - 1], radius=int(round(WHALE_API_TILE_RADIUS * s)), fill=255)
        grad.putalpha(mask)
        ufont = _load_font(NUM_FONT, int(round(WHALE_API_TILE_U_SIZE * s)))
        ImageDraw.Draw(grad).text((side / 2, side / 2 - WHALE_API_TILE_U_DY * s), 'U', font=ufont, fill=(255, 255, 255, WHALE_API_TILE_ALPHA), anchor='mm')
        _WHALE_API_TILE = grad
        return grad

def _draw_deepseek_api_mark(img, cx, cy):
    tile = _deepseek_api_tile()
    img.alpha_composite(tile, (int(round(cx - tile.width / 2)), int(round(cy - tile.height / 2))))
    pet = _deepseek_api_pet()
    if pet is None:
        return
    ph = max(1, int(round(WHALE_API_PET_HEIGHT * SS)))
    pw = max(1, int(round(ph * pet.width / pet.height)))
    glyph = pet.resize((pw, ph), Image.LANCZOS)
    img.alpha_composite(glyph, (int(round(cx - pw / 2)), int(round(cy - ph / 2 + WHALE_API_PET_OFFSET_Y * SS))))

def _draw_codex_mark(d, cx, cy, size):
    width = max(2, round(size * 0.18))
    hw, hh = (size * 0.26, size * 0.36)
    d.line([(cx - hw - size * 0.12, cy - hh), (cx - hw + size * 0.16, cy), (cx - hw - size * 0.12, cy + hh)], fill=(255, 255, 255, 255), width=width, joint='curve')
    d.line([(cx + size * 0.05, cy + hh * 0.8), (cx + size * 0.42, cy + hh * 0.8)], fill=(255, 255, 255, 255), width=width)

def _draw_opengo_mark(d, cx, cy, size):
    _draw_icon_disc(d, cx, cy, size * 0.75, OPENGO_DISC)
    k = size * 1.16 / 300.0
    hw, hh = (120 * k, 150 * k)
    d.rectangle([cx - hw, cy - hh, cx + hw, cy + hh], fill=OPENCODE_INK)
    inner_hw = 60 * k
    d.rectangle([cx - inner_hw, cy - 90 * k, cx + inner_hw, cy + 30 * k], fill=OPENGO_DISC)
    d.rectangle([cx - inner_hw, cy + 30 * k, cx + inner_hw, cy + 90 * k], fill=OPENCODE_INNER)

def _draw_pomodoro_mark(d, cx, cy, size, color):
    half_w, half_h = (size * 0.32, size * 0.44)
    width = max(2, round(size * 0.15))
    d.line([(cx - half_w, cy - half_h), (cx + half_w, cy - half_h)], fill=color, width=width)
    d.line([(cx - half_w, cy + half_h), (cx + half_w, cy + half_h)], fill=color, width=width)
    d.line([(cx - half_w * 0.8, cy - half_h), (cx + half_w * 0.72, cy + half_h)], fill=color, width=width)
    d.line([(cx + half_w * 0.8, cy - half_h), (cx - half_w * 0.72, cy + half_h)], fill=color, width=width)

def _draw_icon_disc(d, cx, cy, radius, color):
    d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=color)

def _draw_quota_badge(d, cx, cy, radius, remaining):
    if remaining is None or remaining >= 40:
        return
    badge_r = max(3, radius * 0.16)
    color = _remaining_color(remaining)
    x, y = (cx + radius * 0.64, cy + radius * 0.64)
    d.ellipse([x - badge_r - 1, y - badge_r - 1, x + badge_r + 1, y + badge_r + 1], fill=RAIL_BG)
    d.ellipse([x - badge_r, y - badge_r, x + badge_r, y + badge_r], fill=color)

def _draw_activity_overlay(img, cx, cy, radius, state, now):
    if state == 'busy':
        _draw_breath_ring(img, cx, cy, radius, WHALE_API_RING_STROKE * SS, (222, 238, 255), now)
        return
    if state != 'blocked':
        return
    s = SS
    color, r, stroke, period = (ORANGE[:3], radius + 3.0 * s, 1.6 * s, 1.6)
    amp = 0.5 + 0.5 * math.sin(2 * math.pi * now / period)
    core_alpha = int(40 + 110 * amp)
    boost = 0.7 + 2.4 * amp
    margin = 6 * s
    half = r + margin
    size = int(half * 2)
    layer = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    dl = ImageDraw.Draw(layer)
    lc = half
    dl.ellipse([lc - r, lc - r, lc + r, lc + r], outline=color + (core_alpha,), width=max(1, round(stroke)))
    left, top = (int(cx - half), int(cy - half))
    glow = layer.filter(ImageFilter.GaussianBlur(2.0 * s))
    glow.putalpha(glow.getchannel('A').point(lambda v: min(255, round(v * boost))))
    img.alpha_composite(glow, (left, top))
    img.alpha_composite(layer, (left, top))

def _draw_breath_ring(img, cx, cy, radius, stroke, color, now, period=WHALE_API_BREATH_PERIOD):
    s = SS
    amp = 0.5 + 0.5 * math.sin(2 * math.pi * now / period)
    core_alpha = int(55 + 200 * amp)
    margin = 4 * s
    half = radius + margin
    size = int(round(half * 2))
    layer = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    dl = ImageDraw.Draw(layer)
    lc = size / 2
    dl.ellipse([lc - radius, lc - radius, lc + radius, lc + radius], outline=color[:3] + (core_alpha,), width=max(1, round(stroke)))
    left, top = (int(round(cx - half)), int(round(cy - half)))
    glow = layer.filter(ImageFilter.GaussianBlur(2.0 * s))
    glow.putalpha(glow.getchannel('A').point(lambda v: min(255, round(v * (0.6 + 2.2 * amp)))))
    img.alpha_composite(glow, (left, top))
    img.alpha_composite(layer, (left, top))
_SLOT_TILE_H = 72
_SLOT_TILE_CACHE = OrderedDict()
_SLOT_TILE_CACHE_MAX = 420
_RAIL_BG_CACHE = {}
_RAIL_BG_BIG_CACHE = {}

def _rail_background_big(n):
    big = _RAIL_BG_BIG_CACHE.get(n)
    if big is None:
        s = SS
        height = _widget_h(n)
        big = Image.new('RGBA', (WIDGET_W * s, height * s), (0, 0, 0, 0))
        bd = ImageDraw.Draw(big)
        bd.rounded_rectangle([0, 0, WIDGET_W * s - 1, height * s - 1], radius=RAIL_RADIUS * s, fill=RAIL_BG, outline=RAIL_HAIRLINE, width=2)
        _RAIL_BG_BIG_CACHE[n] = big
    return big

def _rail_background(n):
    bg = _RAIL_BG_CACHE.get(n)
    if bg is None:
        bg = _rail_background_big(n).resize((WIDGET_W, _widget_h(n)), Image.LANCZOS)
        _RAIL_BG_CACHE[n] = bg
    return bg

def _draw_slot_tile(key, i, n, values, pomo, dim, activity, now):
    s = SS
    cw, ch = (WIDGET_W * s, _SLOT_TILE_H * s)
    img = _rail_background_big(n).crop((0, 60 * i * s, cw, 60 * i * s + ch))
    d = ImageDraw.Draw(img)
    cx = cw / 2
    cy = 28 * s
    radius, stroke = (15 * s, 3 * s)
    llm_stroke = int(round(WHALE_API_RING_STROKE * s))
    glyph_size = 12 * s
    pct_font = _load_font(NUM_FONT, 11 * s)

    def draw_text(y, text, color):
        bbox = d.textbbox((0, 0), text, font=pct_font)
        d.text((cx - (bbox[2] - bbox[0]) / 2 - bbox[0], y * s - bbox[1]), text, font=pct_font, fill=color)

    def draw_percentage(y, value, color=None):
        text = '--' if value is None else f'{max(0, min(100, value)):.0f}%'
        fill = TEXT_DIM if value is None else color or TEXT_SUB
        draw_text(y, text, fill)

    def draw_no_data_dash(cy):
        d.line([(cx - glyph_size * 0.28, cy), (cx + glyph_size * 0.28, cy)], fill=OFF_COLOR, width=max(2, s))
    if key == 'deepseek':
        balance = values.get('deepseek')
        ring_color = OFF_COLOR if balance is None else _deepseek_ring_color(balance)
        if activity.get('deepseek') == 'busy':
            _draw_breath_ring(img, cx, cy, WHALE_API_RING_RADIUS * s, WHALE_API_RING_STROKE * s, ring_color, now)
        elif balance is None:
            _draw_ring(d, img, cx, cy, radius, llm_stroke, 0.0, DEEPSEEK_BLUE, no_data=True)
        else:
            _draw_ring(d, img, cx, cy, radius, llm_stroke, 1.0, _deepseek_ring_color(balance))
        _draw_icon_disc(d, cx, cy, glyph_size * 0.75, DEEPSEEK_DISC)
        _draw_deepseek_mark(img, cx, cy, glyph_size)
        draw_text(47, _fmt_deepseek_short(balance), TEXT_DIM if balance is None else TEXT_SUB)
        _draw_activity_overlay(img, cx, cy, radius, activity.get(key), now)
        return img.resize((WIDGET_W, _SLOT_TILE_H), Image.LANCZOS)
    if key == 'deepseek_api':
        balance = values.get('deepseek_api')
        ring_color = OFF_COLOR if balance is None else _deepseek_ring_color(balance)
        _draw_breath_ring(img, cx, cy, WHALE_API_RING_RADIUS * s, WHALE_API_RING_STROKE * s, ring_color, now)
        _draw_deepseek_api_mark(img, cx, cy)
        d = ImageDraw.Draw(img)
        draw_text(47, _fmt_deepseek_short(balance), TEXT_DIM if balance is None else TEXT_SUB)
        _draw_activity_overlay(img, cx, cy, radius, activity.get(key), now)
        return img.resize((WIDGET_W, _SLOT_TILE_H), Image.LANCZOS)
    if key == 'opengo':
        remaining = values.get('opengo')
        hot = remaining is not None and remaining < 20
        _draw_ring(d, img, cx, cy, radius, llm_stroke, 0 if remaining is None else remaining / 100, RED if hot else OPENGO_AQUA, no_data=remaining is None)
        _draw_opengo_mark(d, cx, cy, glyph_size)
        _draw_quota_badge(d, cx, cy, radius, remaining)
        _draw_activity_overlay(img, cx, cy, radius, activity.get(key), now)
        draw_percentage(47, remaining, RED if hot else None)
        return img.resize((WIDGET_W, _SLOT_TILE_H), Image.LANCZOS)
    if key == 'pomo':
        stage_color = _stage_color(pomo['stage'])
        if dim:
            stage_color = stage_color[:3] + (int(255 - 145 * dim),)
        _draw_ring(d, img, cx, cy, radius, stroke, pomo['progress'], stage_color)
        _draw_icon_disc(d, cx, cy, glyph_size * 0.75, stage_color)
        _draw_pomodoro_mark(d, cx, cy, glyph_size, (248, 248, 250, 255))
        draw_percentage(47, pomo['progress'] * 100)
        return img.resize((WIDGET_W, _SLOT_TILE_H), Image.LANCZOS)
    remaining = values.get(key)
    ring_color = GLM_BLUE if key == 'glm' else CODEX_MAGENTA
    _draw_ring(d, img, cx, cy, radius, llm_stroke, 0 if remaining is None else remaining / 100, ring_color, no_data=remaining is None)
    if key == 'glm':
        _draw_glm_mark(d, cx, cy, glyph_size)
    elif remaining is None:
        draw_no_data_dash(cy)
    else:
        _draw_icon_disc(d, cx, cy, glyph_size * 0.75, CODEX_DISC)
        _draw_codex_mark(d, cx, cy, glyph_size)
    _draw_quota_badge(d, cx, cy, radius, remaining)
    _draw_activity_overlay(img, cx, cy, radius, activity.get(key), now)
    draw_percentage(47, remaining)
    return img.resize((WIDGET_W, _SLOT_TILE_H), Image.LANCZOS)

def _slot_tile_key(key, values, pomo, dim, activity, step):
    act = activity.get(key) or 'idle'
    ph24 = step % 24 if act == 'busy' or key == 'deepseek_api' else 0
    ph16 = step % 16 if act == 'blocked' else 0
    if key == 'pomo':
        return ('pomo', pomo.get('stage'), round(float(pomo.get('progress', 0.0)), 4), bool(dim))
    if key == 'deepseek':
        return ('deepseek', values.get('deepseek'), act, ph24, ph16)
    if key == 'deepseek_api':
        return ('deepseek_api', values.get('deepseek_api'), act, ph24, ph16)
    if key == 'opengo':
        return ('opengo', values.get('opengo'), act, ph24, ph16)
    return (key, values.get(key), act, ph24, ph16)

def create_widget_image(values, pomo, dim, activity=None, glass=False, slots=None, now=None):
    keys = tuple(slots) if slots is not None else SLOT_KEYS
    height = _widget_h(len(keys))
    if now is None:
        now = time.time()
    activity = activity or {}
    step = int(now * 10)
    qnow = step / 10.0
    img = _rail_background(len(keys)).copy()
    n = len(keys)
    for i, key in enumerate(keys):
        sig = (n, _slot_tile_key(key, values, pomo, dim, activity, step))
        tile = _SLOT_TILE_CACHE.get(sig)
        if tile is None:
            tile = _draw_slot_tile(key, i, n, values, pomo, dim, activity, qnow)
            _SLOT_TILE_CACHE[sig] = tile
            if len(_SLOT_TILE_CACHE) > _SLOT_TILE_CACHE_MAX:
                _SLOT_TILE_CACHE.popitem(last=False)
        else:
            _SLOT_TILE_CACHE.move_to_end(sig)
        img.paste(tile.crop((0, 0, WIDGET_W, 60)), (0, 60 * i))
    return img

def _create_strip_image(progress=0.0, side='right', height=WIDGET_H):
    s = SS
    img = Image.new('RGBA', (WIDGET_W * s, height * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if side == 'left':
        x0, x1 = ((WIDGET_W - 4.5) * s, (WIDGET_W - 1.5) * s)
    else:
        x0, x1 = (1.5 * s, 4.5 * s)
    y0, y1 = (8 * s, (height - 8) * s)
    d.rounded_rectangle([x0, y0, x1, y1], radius=1.5 * s, fill=(255, 255, 255, 36))
    if progress > 0.01:
        color = GREEN if progress > 0.5 else YELLOW if progress > 0.2 else RED
        fill_h = max((y1 - y0) * progress, x1 - x0)
        d.rounded_rectangle([x0, y1 - fill_h, x1, y1], radius=1.5 * s, fill=color[:3] + (220,))
    return img.resize((WIDGET_W, height), Image.LANCZOS)

def _opengo_reset_text(window, ts, clock_mode):
    if not ts:
        return '等待同步'
    if clock_mode:
        fmt = '%H:%M' if window == 'rolling' else '%m-%d %H:%M'
        return datetime.fromtimestamp(ts).strftime(fmt) + ' 重置'
    left = max(0, int(ts - time.time()))
    days, rest = divmod(left, 86400)
    if window == 'rolling' or days == 0:
        hours, minutes = divmod(rest // 60, 60)
        return f'{hours}h{minutes:02d}m 后重置'
    return f'{days}天{rest // 3600}h 后重置'

def _draw_opengo_detail_card(d, info, clock_mode, s):
    windows = info.get('opengo_windows') or {}
    tightest = info.get('opengo_tightest')
    accent = OPENGO_AQUA
    if tightest is not None:
        rem = (windows.get(tightest) or {}).get('remaining')
        if rem is not None and rem < 20:
            accent = RED
    title_font = _load_font(ZH_FONT, 9 * s, ZH_WEIGHT)
    tag_font = _load_font(ZH_FONT, 8 * s, ZH_WEIGHT)
    row_font = _load_font(ZH_FONT, 9 * s, ZH_WEIGHT)
    d.text((12 * s, 6 * s), 'OpenGo 订阅', font=title_font, fill=TEXT_SUB)
    tag_right = PANEL_W - 18 if info.get('pinned') else PANEL_W - 12
    if tightest is not None:
        tag = '最紧 ' + OPENGO_WINDOW_LABELS.get(tightest, tightest)
    else:
        tag = {'no_key': '未配置 Key', 'unauthorized': 'Key 未授权', 'no_subscription': '无订阅'}.get(info.get('opengo_note') or '', '')
    if tag:
        d.text((tag_right * s, 7 * s), tag, font=tag_font, fill=accent, anchor='ra')
    for i, name in enumerate(OPENGO_WINDOWS):
        y = 21 + 14 * i
        item = windows.get(name)
        remaining = item.get('remaining') if isinstance(item, dict) else None
        label = OPENGO_WINDOW_LABELS[name]
        if remaining is None:
            text = f'{label} 剩余 -- · 等待同步'
        else:
            text = f"{label} 剩余 {remaining:.0f}% · {_opengo_reset_text(name, item.get('reset_ts') or 0, clock_mode)}"
        d.text((12 * s, y * s), text, font=row_font, fill=accent if name == tightest else TEXT_SUB)
    return accent

def create_detail_image(info, target, glass=False):
    s = SS
    cw, ch = (PANEL_W * s, PANEL_H * s)
    img = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=12 * s, fill=(24, 24, 27, 232), outline=HAIRLINE, width=2)
    d.line([(14 * s, 2 * s), ((PANEL_W - 14) * s, 2 * s)], fill=TOP_LIGHT, width=s)
    clock_mode = info.get('reset_clock')

    def reset_text(ts):
        if not ts:
            return '等待同步'
        if clock_mode:
            return f"重置 {datetime.fromtimestamp(ts).strftime('%H:%M')}"
        left = max(0, int(ts - time.time()))
        hours, remainder = divmod(left, 3600)
        return f'重置 {hours}h{remainder // 60:02d}m'
    if target == 'opengo':
        accent = _draw_opengo_detail_card(d, info, clock_mode, s)
        if info.get('pinned'):
            r = 2.5 * s
            d.ellipse([cw - 12 * s - r, 9 * s - r, cw - 12 * s + r, 9 * s + r], fill=accent)
        return img.resize((PANEL_W, PANEL_H), Image.LANCZOS)
    line_two_color = TEXT_DIM
    if target == 'glm':
        value = info['glm_remaining']
        title, accent = ('GLM 用量', GLM_BLUE)
        line_one = f"周额度 {info['glm_weekly']:.0f}%"
        line_two = reset_text(info['glm_reset_ts'])
        meta_x = 84
    elif target.startswith('codex'):
        slug = target.split(':', 1)[1] if ':' in target else ''
        value = info['codex_remaining']
        title = 'Codex 用量' if not slug else f'Codex·{slug}'
        accent = CODEX_MAGENTA
        meta_x = 70
        line_one = f"周 ${info['codex_weekly_used']:.1f}/${info['codex_weekly_limit']:.0f}"
        today = info.get('codex_today_cost')
        ts = info.get('codex_reset_ts') or 0
        if not ts:
            reset = '等待窗口'
        elif clock_mode:
            reset = datetime.fromtimestamp(ts).strftime('%m-%d %H:%M')
        else:
            days, rem = divmod(max(0, int(ts - time.time())), 86400)
            reset = f'{days}天{rem // 3600}h'
        line_two = f'{reset} · 今日 ${today:.1f}' if today is not None else reset
    elif target in ('deepseek', 'deepseek_api'):
        if target == 'deepseek':
            value = info.get('deepseek_balance')
            title = 'DeepSeek 余额'
            bonus = info.get('deepseek_bonus') or 0.0
        else:
            value = info.get('deepseek_api_balance')
            title = 'DeepSeek API 余额'
            bonus = info.get('deepseek_api_granted') or 0.0
        accent = DEEPSEEK_BLUE
        line_one = '充值余额' if bonus <= 0 else f'含赠送 ¥{bonus:.2f}'
        level = _deepseek_level(value)
        line_two = '等待同步' if level is None else _DEEPSEEK_LEVEL_LABELS.get(level, '正常')
        if level == 'yellow':
            line_two_color = YELLOW
        elif level == 'red':
            line_two_color = RED
        elif level == 'normal':
            line_two_color = DEEPSEEK_BLUE
        meta_x = 84
    else:
        value = info['pomo_progress'] * 100
        title, accent = ('番茄阶段', _stage_color(info['pomo_stage']))
        line_one = info['pomo_label']
        line_two = info['pomo_detail']
        meta_x = 84
    title_font = _load_font(ZH_FONT, 10 * s, ZH_WEIGHT)
    if target == 'deepseek_api':
        title_font = _load_font(ZH_FONT, 9 * s, ZH_WEIGHT)
        meta_x = max(meta_x, 12 + d.textlength(title, font=title_font) / s + 6)
    if target in ('deepseek', 'deepseek_api'):
        value_font = _load_font(NUM_FONT, 22 * s)
        value_text = '¥--' if value is None else f'¥{max(0.0, float(value)):.2f}'
    elif isinstance(value, str):
        value_font = _load_font(ZH_FONT, 22 * s, ZH_WEIGHT)
        value_text = value
    elif value is None:
        value_font = _load_font(NUM_FONT, 22 * s)
        value_text = '--'
    else:
        value_font = _load_font(NUM_FONT, 22 * s)
        value_text = f'{max(0, min(100, value)):.0f}%'
    meta_font = _load_font(ZH_FONT, 9 * s, ZH_WEIGHT)
    if target in ('deepseek', 'deepseek_api'):
        base_meta_x = meta_x
        value_w = d.textlength(value_text, font=value_font) / s
        meta_x = max(meta_x, 12 + value_w + 8)
        if meta_x > 108:
            value_font = _load_font(NUM_FONT, 18 * s)
            value_w = d.textlength(value_text, font=value_font) / s
            meta_x = max(base_meta_x, 12 + value_w + 8)
    d.text((12 * s, 8 * s), title, font=title_font, fill=TEXT_SUB)
    d.text((12 * s, 25 * s), value_text, font=value_font, fill=TEXT_DIM if value is None else accent)
    d.text((meta_x * s, 23 * s), line_one, font=meta_font, fill=TEXT_SUB)
    d.text((meta_x * s, 40 * s), line_two, font=meta_font, fill=line_two_color)
    if info.get('pinned'):
        r = 2.5 * s
        d.ellipse([cw - 12 * s - r, 9 * s - r, cw - 12 * s + r, 9 * s + r], fill=accent)
    return img.resize((PANEL_W, PANEL_H), Image.LANCZOS)
MENU_ITEM_H = 26
MENU_SEP_H = 9
MENU_PAD_X = 12
MENU_PAD_Y = 6
MENU_SHADOW = 8

def create_menu_image(labels, hover=-1):
    s = SS
    font = _load_font(ZH_FONT, 10 * s, ZH_WEIGHT)
    text_w = max((font.getlength(t) for t in labels if t), default=0)
    w = math.ceil(text_w / s) + 2 * MENU_PAD_X + 14
    rows_h = sum((MENU_SEP_H if t is None else MENU_ITEM_H for t in labels))
    h = rows_h + 2 * MENU_PAD_Y
    cw, ch = ((w + 2 * MENU_SHADOW) * s, (h + 2 * MENU_SHADOW) * s)
    img = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    sh = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    x0, y0 = (MENU_SHADOW * s, MENU_SHADOW * s)
    x1, y1 = (x0 + w * s - 1, y0 + h * s - 1)
    ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + 2 * s, x1, y1 + 2 * s], radius=10 * s, fill=(0, 0, 0, 110))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3 * s)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x1, y1], radius=10 * s, fill=(26, 26, 30, 242), outline=HAIRLINE, width=2)
    d.line([(x0 + 10 * s, y0 + 2 * s), (x1 - 10 * s, y0 + 2 * s)], fill=TOP_LIGHT, width=s)
    ty = y0 + MENU_PAD_Y * s
    for i, text in enumerate(labels):
        if text is None:
            cy = ty + MENU_SEP_H * s // 2
            d.line([(x0 + 10 * s, cy), (x1 - 10 * s, cy)], fill=HAIRLINE, width=max(1, s // 2))
            ty += MENU_SEP_H * s
            continue
        if i == hover:
            d.rounded_rectangle([x0 + 4 * s, ty, x1 - 4 * s, ty + MENU_ITEM_H * s], radius=6 * s, fill=(10, 132, 255, 255))
        bbox = d.textbbox((0, 0), text, font=font)
        d.text((x0 + MENU_PAD_X * s, ty + (MENU_ITEM_H * s - (bbox[3] - bbox[1])) / 2 - bbox[1]), text, font=font, fill=(245, 245, 247, 255))
        ty += MENU_ITEM_H * s
    out_w, out_h = (w + 2 * MENU_SHADOW, h + 2 * MENU_SHADOW)
    return (img.resize((out_w, out_h), Image.LANCZOS), (w, h, MENU_SHADOW))

def _update_layered_window(hwnd, img):
    w, h = img.size
    r, g, b, a = img.split()
    bgra = Image.merge('RGBA', (ImageChops.multiply(b, a), ImageChops.multiply(g, a), ImageChops.multiply(r, a), a)).tobytes()
    bmi = _BMPINFOHEADER()
    bmi.biSize = ctypes.sizeof(_BMPINFOHEADER)
    bmi.biWidth = w
    bmi.biHeight = -h
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    bmi.biCompression = 0
    ppvBits = ctypes.c_void_p()
    hdc = ctypes.windll.user32.GetDC(None)
    hBitmap = ctypes.windll.gdi32.CreateDIBSection(hdc, ctypes.byref(bmi), 0, ctypes.byref(ppvBits), None, 0)
    ctypes.windll.user32.ReleaseDC(None, hdc)
    if not hBitmap:
        return
    ctypes.memmove(ppvBits, bgra, len(bgra))
    hdcMem = ctypes.windll.gdi32.CreateCompatibleDC(None)
    oldBmp = ctypes.windll.gdi32.SelectObject(hdcMem, hBitmap)
    blend = _BLENDFUNCTION()
    blend.BlendOp = AC_SRC_OVER
    blend.BlendFlags = 0
    blend.SourceConstantAlpha = 255
    blend.AlphaFormat = AC_SRC_ALPHA
    ptSrc = _POINT(0, 0)
    size = _SIZE(w, h)
    ctypes.windll.user32.UpdateLayeredWindow(hwnd, None, None, ctypes.byref(size), hdcMem, ctypes.byref(ptSrc), 0, ctypes.byref(blend), ULW_ALPHA)
    ctypes.windll.gdi32.SelectObject(hdcMem, oldBmp)
    ctypes.windll.gdi32.DeleteObject(hBitmap)
    ctypes.windll.gdi32.DeleteDC(hdcMem)

class _POINT(ctypes.Structure):
    _fields_ = [('x', ctypes.c_long), ('y', ctypes.c_long)]

class _MONITORINFO(ctypes.Structure):
    _fields_ = [('cbSize', ctypes.c_uint32), ('rcMonitor', ctypes.c_long * 4), ('rcWork', ctypes.c_long * 4), ('dwFlags', ctypes.c_uint32)]

def _hmon_rect(hmon):
    if not hmon:
        return None
    mi = _MONITORINFO()
    mi.cbSize = ctypes.sizeof(_MONITORINFO)
    if not ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
        return None
    return tuple(mi.rcMonitor)

def monitor_rect_of_hwnd(hwnd):
    user32 = ctypes.windll.user32
    user32.MonitorFromWindow.restype = ctypes.c_void_p
    hmon = user32.MonitorFromWindow(ctypes.c_void_p(hwnd), 2)
    return _hmon_rect(hmon)

def monitor_rect_at_point(px, py):
    user32 = ctypes.windll.user32
    user32.MonitorFromPoint.restype = ctypes.c_void_p
    hmon = user32.MonitorFromPoint(_POINT(int(px), int(py)), 0)
    return _hmon_rect(hmon)
_MONITORINFOF_PRIMARY = 1

def primary_monitor_rect():
    user32 = ctypes.windll.user32
    found = []

    def _cb(hmon, hdc, lprect, data):
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if user32.GetMonitorInfoW(ctypes.c_void_p(hmon), ctypes.byref(mi)) and mi.dwFlags & _MONITORINFOF_PRIMARY:
            found.append(tuple(mi.rcMonitor))
            return 0
        return 1
    proc = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(_cb)
    user32.EnumDisplayMonitors(None, None, proc, None)
    return found[0] if found else None

def dock_pos_on(rect, win_w, win_h):
    return (rect[2] - win_w - 8, rect[1] + (rect[3] - rect[1] - win_h) // 2)

class GLMWidget:

    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self._win_w, self._win_h = (WIDGET_W, WIDGET_H)
        persisted = self._load_state()
        x, y, self._side = self._restore_pos(persisted)
        if x is None:
            rect = primary_monitor_rect() or monitor_rect_at_point(*self.root.winfo_pointerxy()) or (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())
            x, y = dock_pos_on(rect, self._win_w, self._win_h)
        self.root.geometry(f'{self._win_w}x{self._win_h}+{x}+{y}')
        self.root.update_idletasks()
        self._hwnd = self._toplevel_hwnd(int(self.root.winfo_id()))
        self._menu_win = None
        self._menu_hwnd = None
        self._menu_items = []
        self._menu_cmds = []
        self._menu_hover = -1
        self._menu_geo = None
        self._menu_armed = False
        self.root.bind('<Button-3>', self._popup_menu)
        self.root.bind('<Button-1>', self._drag_start)
        self.root.bind('<B1-Motion>', self._drag_move)
        self.root.bind('<ButtonRelease-1>', self._drag_end)
        self._drag_x = self._drag_y = 0
        self._press_xy = None
        self._dragging = False
        self._hidden = False
        self._sliding_out = False
        self._visual_mode = None
        self._panel = None
        self._panel_visible = False
        self._panel_target = None
        self._panel_pinned = False
        self._panel_animating = False
        self._hover_target = None
        self._hover_since = None
        self._panel_leave_since = None
        self._leave_since = None
        self._born = time.time()
        self._last_refresh = '--'
        self._peek_until = 0.0
        self._keep_open = bool(persisted.get('keep_open'))
        self._reset_clock = bool(persisted.get('reset_clock'))
        self._alert_bands = persisted.get('alert_bands', {})
        self._state_dirty = False
        self._state_saved_at = 0.0
        saved = persisted.get('readings', {})
        now = time.time()
        glm_saved = saved.get('glm') or {}
        self._token_remaining = glm_saved.get('remaining', 100)
        self._weekly_remaining = glm_saved.get('weekly', 100.0)
        glm_reset_ts = glm_saved.get('reset_ts')
        self._quota_reset_ts = glm_reset_ts if glm_reset_ts and glm_reset_ts > now else 0.0
        codex_saved = saved.get('codex') or {}
        self._codex = {}
        for slug, _home in CODEX_PROFILES:
            c = codex_saved.get(slug) or {}
            reset_ts = c.get('reset_ts', 0)
            self._codex[slug] = {'remaining': c.get('remaining'), 'reset_ts': reset_ts if reset_ts and reset_ts > now else 0.0, 'weekly': tuple(c.get('weekly', (0.0, 0.0))), 'today_cost': c.get('today_cost'), 'monthly': c.get('monthly'), 'unrestricted': bool(c.get('unrestricted', False))}
        deepseek_saved = saved.get('deepseek') or {}
        self._deepseek_balance = deepseek_saved.get('balance')
        self._deepseek_normal = deepseek_saved.get('normal')
        self._deepseek_bonus = deepseek_saved.get('bonus')
        self._deepseek_alert = None
        api_saved = saved.get('deepseek_api') or {}
        self._deepseek_api_balance = api_saved.get('balance')
        self._deepseek_api_topup = api_saved.get('topup')
        self._deepseek_api_granted = api_saved.get('granted')
        self._deepseek_api_alert = None
        opengo_saved = saved.get('opengo') or {}
        self._opengo = {}
        for _name in OPENGO_WINDOWS:
            _item = opengo_saved.get(_name)
            if not isinstance(_item, dict):
                _item = {}
            _remaining = _item.get('remaining')
            _reset_ts = _item.get('reset_ts') or 0
            if _remaining is None or (_reset_ts and _reset_ts <= now):
                self._opengo[_name] = None
            else:
                self._opengo[_name] = {'remaining': float(_remaining), 'reset_ts': float(_reset_ts) if _reset_ts else 0.0}
        self._opengo_note = None
        self._pomo = _pomo_state()
        self._dim = 0.0
        self._blinking = False
        self._activity = {}
        self._activity_anim = False
        self._disp = {}
        self._targets = {}
        self._animating = False
        self._refresh_timer = None
        self._dead = set()
        self._fail_counts = {}
        self._glass = False
        self._render()
        self._setup_layered()
        if self._glass:
            self._render()

    @staticmethod
    def _toplevel_hwnd(hwnd):
        user32 = ctypes.windll.user32
        parent = user32.GetParent(hwnd)
        while parent:
            hwnd = parent
            parent = user32.GetParent(hwnd)
        return hwnd

    def _setup_layered(self):
        ex = ctypes.windll.user32.GetWindowLongW(self._hwnd, GWL_EXSTYLE)
        ctypes.windll.user32.SetWindowLongW(self._hwnd, GWL_EXSTYLE, ex | WS_EX_LAYERED)
        self._glass = False
        _clear_window_region(self._hwnd)
        _set_dwm_round(self._hwnd, 1)

    def _drag_start(self, event):
        self._drag_x, self._drag_y = (event.x, event.y)
        self._press_xy = (event.x_root, event.y_root)
        self._dragging = True
        self._dismiss_menu()
        if self._panel_visible:
            self._hide_panel()

    def _drag_move(self, event):
        x = self.root.winfo_x() + event.x - self._drag_x
        y = self.root.winfo_y() + event.y - self._drag_y
        self.root.geometry(f'+{x}+{y}')

    def _drag_end(self, event):
        self._dragging = False
        if self._press_xy is not None:
            dx = event.x_root - self._press_xy[0]
            dy = event.y_root - self._press_xy[1]
            self._press_xy = None
            if dx * dx + dy * dy < 25:
                self._refresh_source(self._slot_at(event.y))
                return
        if self._hidden or self._sliding_out:
            self._hidden = False
            self._sliding_out = False
            self._render()
        else:
            rect = self._monitor_rect()
            if rect:
                x = self.root.winfo_x()
                self._side = 'left' if x - rect[0] <= rect[2] - (x + self._win_w) else 'right'
        self._save_state()

    def _monitor_rect(self):
        x, y = (self.root.winfo_x(), self.root.winfo_y())
        anchor_x = x + self._win_w - 3 if self._side == 'left' else x + 3
        return monitor_rect_at_point(anchor_x, y + self._win_h // 2) or monitor_rect_of_hwnd(self._hwnd)

    def _load_state(self):
        try:
            with open(UI_STATE_PATH, encoding='utf-8') as f:
                state = json.load(f)
            return state if isinstance(state, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _save_state(self, throttle=False):
        now = time.time()
        if throttle:
            if now - self._state_saved_at < 60:
                self._state_dirty = True
                return
        x, y = (self.root.winfo_x(), self.root.winfo_y())
        if self._hidden or self._sliding_out:
            rect = self._monitor_rect()
            if rect:
                x = rect[0] + 8 if self._side == 'left' else rect[2] - self._win_w - 8
        state = {'x': x, 'y': y, 'side': self._side, 'keep_open': self._keep_open, 'reset_clock': self._reset_clock, 'alert_bands': self._alert_bands, 'readings': {'glm': {'remaining': self._token_remaining, 'weekly': self._weekly_remaining, 'reset_ts': self._quota_reset_ts}, 'codex': {slug: {'remaining': c['remaining'], 'reset_ts': c['reset_ts'], 'weekly': list(c['weekly']), 'today_cost': c['today_cost'], 'monthly': c['monthly'], 'unrestricted': c['unrestricted']} for slug, c in self._codex.items()}, 'deepseek': {'balance': self._deepseek_balance, 'normal': self._deepseek_normal, 'bonus': self._deepseek_bonus}, 'deepseek_api': {'balance': self._deepseek_api_balance, 'topup': self._deepseek_api_topup, 'granted': self._deepseek_api_granted}, 'opengo': self._opengo}}
        try:
            path = UI_STATE_PATH.resolve()
            project_dir = Path(__file__).resolve().parent
            if project_dir not in path.parents:
                raise OSError('状态文件越出项目目录，拒绝写入')
            path.write_text(json.dumps(state, ensure_ascii=False), encoding='utf-8')
            self._state_saved_at = now
            self._state_dirty = False
        except OSError:
            pass

    def _restore_pos(self, persisted):
        try:
            x, y = (int(persisted['x']), int(persisted['y']))
        except (KeyError, TypeError, ValueError):
            return (None, None, 'right')
        side = persisted.get('side', 'right')
        if side not in ('left', 'right'):
            side = 'right'
        rect = monitor_rect_at_point(x + self._win_w // 2, y + self._win_h // 2)
        primary = primary_monitor_rect()
        if rect and (primary is None or rect == primary):
            return (x, y, side)
        return (None, None, 'right')

    def _visible_keys(self):
        return [k for k in SLOT_KEYS if k == 'pomo' or k not in self._dead]

    def _opengo_tightest(self):
        best_name, best_value = (None, None)
        for name in OPENGO_WINDOWS:
            item = self._opengo.get(name)
            value = item.get('remaining') if isinstance(item, dict) else None
            if value is None:
                continue
            if best_value is None or value < best_value:
                best_name, best_value = (name, value)
        return best_name

    def _layout(self):
        keys = self._visible_keys()
        return (keys, _slot_specs(keys))

    def _relayout(self):
        h = _widget_h(len(self._visible_keys()))
        if h == self._win_h:
            self._render()
            return
        old_h = self._win_h
        self._win_h = h
        x, y = (self.root.winfo_x(), self.root.winfo_y())
        y += (old_h - h) // 2
        rect = self._monitor_rect()
        if rect:
            y = max(rect[1], min(y, rect[3] - h))
        self._visual_mode = None
        self.root.geometry(f'{self._win_w}x{h}+{x}+{y}')
        self._render()

    def _note_fetch_result(self, key, ok):
        if ok:
            self._fail_counts.pop(key, None)
            if key in self._dead:
                self._dead.discard(key)
                print(f'{key} 恢复响应，图标已重新挂载')
                self._relayout()
            return
        n = self._fail_counts.get(key, 0) + 1
        self._fail_counts[key] = n
        if n >= DEAD_AFTER and key not in self._dead:
            self._dead.add(key)
            print(f'{key} 连续 {n} 次抓取无响应，暂时摘掉图标（恢复后自动回归）')
            if self._panel_visible and self._panel_target == key:
                self._hide_panel()
            self._relayout()

    def _slot_at(self, local_y):
        if local_y < 0 or local_y >= self._win_h:
            return None
        keys, specs = self._layout()
        breaks = tuple(((a[1] + b[1]) // 2 for a, b in zip(specs, specs[1:])))
        for (key, _), brk in zip(specs, breaks):
            if local_y < brk:
                return key
        return keys[-1]

    def _poll_hover(self):
        try:
            self._poll_hover_once()
        except Exception:
            traceback.print_exc()
        finally:
            self.root.after(150, self._poll_hover)

    def _poll_hover_once(self):
        px, py = self.root.winfo_pointerxy()
        x, y = (self.root.winfo_x(), self.root.winfo_y())
        w, h = (self._win_w, self._win_h)
        rect = self._monitor_rect()
        if rect:
            ml, sw = (rect[0], rect[2])
        else:
            ml, sw = (0, self.root.winfo_screenwidth())
        now = time.time()
        near_l = x <= ml + 24
        near_r = x + w >= sw - 24
        left_bound = ml if near_l else x
        right_bound = sw if near_r else x + w
        over_card = left_bound <= px <= right_bound and y <= py <= y + h
        over_rail = x <= px <= x + w and y <= py <= y + h
        hover_target = self._slot_at(py - y) if over_rail else None
        over_panel = False
        if self._panel_visible and self._panel:
            qx, qy = (self._panel.winfo_x(), self._panel.winfo_y())
            over_panel = qx <= px <= qx + PANEL_W and qy <= py <= qy + PANEL_H
        if self._hidden:
            if self._side == 'left':
                in_zone = ml <= px < ml + 16
                reveal_x = ml + 8
            else:
                in_zone = sw - 16 <= px < sw
                reveal_x = sw - w - 8
            peek = now < self._peek_until
            if peek or (in_zone and (not self._dragging) and (y - 20 <= py <= y + h + 20)):
                self._hidden = False
                self._sliding_out = True
                self._slide_to(reveal_x, on_done=self._finish_reveal)
        elif not self._dragging:
            if over_card or over_panel or self._keep_open or self._panel_pinned:
                self._leave_since = None
            elif now < self._peek_until:
                self._leave_since = None
            elif (near_l or near_r) and now - self._born > BOOT_GRACE:
                if near_l and (not near_r or x - ml <= sw - (x + w)):
                    self._side, hide_x = ('left', ml - w + EDGE_STRIP)
                else:
                    self._side, hide_x = ('right', sw - EDGE_STRIP)
                if self._leave_since is None:
                    self._leave_since = now
                elif now - self._leave_since >= HIDE_DELAY:
                    self._leave_since = None
                    self._hidden = True
                    self._render()
                    self._slide_to(hide_x)
            if hover_target:
                self._panel_leave_since = None
                if self._panel_pinned and hover_target == self._panel_target:
                    pass
                else:
                    if self._panel_pinned:
                        self._panel_pinned = False
                    if hover_target != self._hover_target:
                        self._hover_target = hover_target
                        self._hover_since = now
                    elif self._panel_visible:
                        if hover_target != self._panel_target and self._hover_since is not None and (now - self._hover_since >= PANEL_SWITCH_DELAY):
                            self._show_panel(hover_target)
                    elif self._hover_since is not None and now - self._hover_since >= PANEL_DELAY:
                        self._show_panel(hover_target)
            elif over_panel:
                self._hover_target = None
                self._hover_since = None
                self._panel_leave_since = None
            else:
                self._hover_target = None
                self._hover_since = None
                if self._panel_visible and (not self._panel_pinned):
                    if self._panel_leave_since is None:
                        self._panel_leave_since = now
                    elif now - self._panel_leave_since >= PANEL_CLOSE_DELAY:
                        self._hide_panel()
        if self._menu_win and self._menu_win.winfo_ismapped():
            pressed = ctypes.windll.user32.GetAsyncKeyState(1) & 32768 or ctypes.windll.user32.GetAsyncKeyState(2) & 32768
            if not pressed:
                self._menu_armed = True
            elif self._menu_armed:
                mx0, my0 = (self._menu_win.winfo_rootx(), self._menu_win.winfo_rooty())
                mw, mh = (self._menu_win.winfo_width(), self._menu_win.winfo_height())
                if not (mx0 <= px <= mx0 + mw and my0 <= py <= my0 + mh):
                    self._dismiss_menu()

    def _slide_to(self, target_x, steps=10, on_done=None):
        start_x = self.root.winfo_x()
        y = self.root.winfo_y()

        def step(i):
            t = (i + 1) / steps
            e = 1 - (1 - t) ** 3
            self.root.geometry(f'+{round(start_x + (target_x - start_x) * e)}+{y}')
            if i + 1 < steps:
                self.root.after(16, lambda: step(i + 1))
            elif on_done:
                self.root.after(16, on_done)
        step(0)

    def _apply_visual_mode(self, strip):
        mode = ('strip', self._side) if strip else ('full',)
        if mode == self._visual_mode:
            return
        self._visual_mode = mode
        user32, gdi32 = (ctypes.windll.user32, ctypes.windll.gdi32)
        if strip:
            rgn_x = 0 if self._side == 'right' else self._win_w - EDGE_STRIP
            rgn = gdi32.CreateRoundRectRgn(rgn_x, 0, rgn_x + EDGE_STRIP + 1, self._win_h + 1, 6, 6)
            if not user32.SetWindowRgn(ctypes.c_void_p(self._hwnd), rgn, True):
                gdi32.DeleteObject(rgn)
            _set_dwm_round(self._hwnd, 1)
            if self._glass:
                _unset_acrylic(self._hwnd)
        else:
            _clear_window_region(self._hwnd)
            if self._glass:
                _set_acrylic(self._hwnd)
                _set_dwm_round(self._hwnd)

    def _finish_reveal(self):
        self._sliding_out = False
        self._render()

    def _ensure_panel(self):
        if self._panel:
            return
        p = tk.Toplevel(self.root)
        p.overrideredirect(True)
        p.attributes('-topmost', True)
        p.geometry(f'{PANEL_W}x{PANEL_H}+0+0')
        p.update_idletasks()
        hwnd = self._toplevel_hwnd(int(p.winfo_id()))
        ex = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_LAYERED)
        self._panel = p
        self._panel_hwnd = hwnd
        p.bind('<Button-1>', lambda _e: self._toggle_panel_pin())
        blank = Image.new('RGBA', (PANEL_W, PANEL_H), (0, 0, 0, 0))
        _update_layered_window(hwnd, blank)
        self._panel_glass = _set_acrylic(hwnd) and _set_round_corners(hwnd, PANEL_W, PANEL_H)
        if self._panel_glass:
            _set_dwm_round(hwnd)
        p.withdraw()

    def _panel_position(self, target):
        card_x, card_y = (self.root.winfo_x(), self.root.winfo_y())
        rect = self._monitor_rect()
        if not rect:
            rect = (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        if self._side == 'left':
            target_x = card_x + self._win_w + PANEL_GAP
            if target_x + PANEL_W > rect[2] - PANEL_GAP:
                target_x = card_x - PANEL_W - PANEL_GAP
        else:
            target_x = card_x - PANEL_W - PANEL_GAP
            if target_x < rect[0] + PANEL_GAP:
                target_x = card_x + self._win_w + PANEL_GAP
        target_y = card_y + dict(self._layout()[1]).get(target, 28) - PANEL_H // 2
        target_x = max(rect[0] + PANEL_GAP, min(target_x, rect[2] - PANEL_W - PANEL_GAP))
        target_y = max(rect[1] + PANEL_GAP, min(target_y, rect[3] - PANEL_H - PANEL_GAP))
        return (target_x, target_y)

    def _show_panel(self, target):
        self._ensure_panel()
        was_visible = self._panel_visible
        self._panel_target = target
        self._panel_visible = True
        full = self._panel_image()
        target_x, target_y = self._panel_position(target)
        p = self._panel
        anchor_right = target_x < self.root.winfo_x()
        anchor_x = target_x + PANEL_W if anchor_right else target_x
        anchor_y = target_y + PANEL_H / 2
        if not was_visible:
            p.geometry(f'+{target_x}+{target_y}')
            p.deiconify()
            ctypes.windll.user32.SetWindowPos(ctypes.c_void_p(self._panel_hwnd), ctypes.c_void_p(self._hwnd), 0, 0, 0, 0, 1 | 2)
        self._panel_animating = True

        def step(i, steps=7):
            if not self._panel_visible or self._panel_target != target:
                self._panel_animating = False
                return
            t = (i + 1) / steps
            e = 1 - (1 - t) ** 3
            k = 0.82 + 0.18 * e
            w, h = (max(1, round(PANEL_W * k)), max(1, round(PANEL_H * k)))
            frame = full.resize((w, h), Image.LANCZOS)
            if e < 0.999:
                r, g, b, a = frame.split()
                a = a.point(lambda v: int(v * e))
                frame = Image.merge('RGBA', (r, g, b, a))
            x = round(anchor_x - w) if anchor_right else round(anchor_x)
            y = round(anchor_y - h / 2)
            p.geometry(f'+{x}+{y}')
            _update_layered_window(self._panel_hwnd, frame)
            if i + 1 < steps:
                self.root.after(16, lambda: step(i + 1))
            else:
                self._panel_animating = False
                p.geometry(f'+{target_x}+{target_y}')
                self._render_panel()
        step(0)

    def _toggle_panel_pin(self):
        if not self._panel_visible:
            return
        self._panel_pinned = not self._panel_pinned
        if self._panel_pinned:
            self._render_panel()
        else:
            self._hide_panel()

    def _hide_panel(self):
        self._panel_visible = False
        self._panel_target = None
        self._panel_pinned = False
        self._hover_target = None
        self._hover_since = None
        self._panel_leave_since = None
        if self._panel:
            self._panel.withdraw()

    def _panel_image(self):
        p = self._pomo
        if p['stage'] == 'off':
            detail = f"下次开工 {p['next_time']}"
        else:
            m, s = divmod(max(0, p['remaining']), 60)
            detail = f'{m:02d}:{s:02d}'
        target = self._panel_target
        codex_slug = target.split(':', 1)[1] if target.startswith('codex') and ':' in target else ''
        codex = self._codex.get(codex_slug, {}) if target.startswith('codex') else {}
        info = {'glm_remaining': self._token_remaining, 'glm_reset_ts': self._quota_reset_ts, 'glm_weekly': self._weekly_remaining, 'codex_remaining': codex.get('remaining'), 'codex_weekly_used': (codex.get('weekly') or (0.0, 0.0))[0], 'codex_weekly_limit': (codex.get('weekly') or (0.0, 0.0))[1], 'codex_reset_ts': codex.get('reset_ts', 0), 'codex_today_cost': codex.get('today_cost'), 'deepseek_balance': self._deepseek_balance, 'deepseek_bonus': self._deepseek_bonus, 'deepseek_api_balance': self._deepseek_api_balance, 'deepseek_api_granted': self._deepseek_api_granted, 'opengo_windows': self._opengo, 'opengo_tightest': self._opengo_tightest(), 'opengo_note': self._opengo_note, 'pomo_label': p['label'], 'pomo_detail': detail, 'pomo_progress': p['progress'], 'pomo_stage': p['stage'], 'last_refresh': self._last_refresh, 'reset_clock': self._reset_clock, 'pinned': self._panel_pinned}
        return create_detail_image(info, target, glass=self._panel_glass)

    def _render_panel(self):
        if not self._panel_visible or not self._panel or (not self._panel_target):
            return
        if getattr(self, '_panel_animating', False):
            return
        _update_layered_window(self._panel_hwnd, self._panel_image())

    def _render(self):
        disp = self._disp
        tightest_name = self._opengo_tightest()
        opengo_value = self._opengo[tightest_name]['remaining'] if tightest_name is not None else None
        values = {'glm': disp.get('glm', self._token_remaining), 'deepseek': self._deepseek_balance, 'deepseek_api': self._deepseek_api_balance, 'opengo': disp.get('opengo', opengo_value)}
        for slug, c in self._codex.items():
            key = 'codex' if not slug else f'codex:{slug}'
            values[key] = disp.get(key, c['remaining']) if c['remaining'] is not None else None
        if self._hidden or self._sliding_out:
            img = _create_strip_image(self._pomo['progress'], side=self._side, height=self._win_h)
        else:
            img = create_widget_image(values, self._pomo, self._dim, activity=self._activity, glass=self._glass, slots=self._visible_keys())
        self._apply_visual_mode(self._hidden or self._sliding_out)
        _update_layered_window(self._hwnd, img)
        p = self._pomo
        if p['stage'] == 'off':
            detail = f"{p['label']}，下次开工 {p['next_time']}"
        else:
            m, s = divmod(max(0, p['remaining']), 60)
            detail = f"{p['label']} {m:02d}:{s:02d}"
        parts = []
        if 'glm' not in DISABLED_SOURCES:
            if 'glm' in self._dead:
                parts.append('GLM: API 无响应，图标已暂时摘除（恢复后自动回归）')
            else:
                parts.append(f'GLM 短期剩余: {self._token_remaining:.0f}%')
                if self._quota_reset_ts:
                    left = max(0, self._quota_reset_ts - time.time())
                    h, rem = divmod(int(left), 3600)
                    parts[-1] += f'（{h}h{rem // 60:02d}m 后重置）'
                parts.append(f'GLM 周额度剩余: {self._weekly_remaining:.0f}%')
        for slug, c in self._codex.items():
            name = 'Codex' if not slug else f'Codex·{slug}'
            if self._codex_key(slug) in self._dead:
                parts.append(f'{name}: 无响应，图标已暂时摘除（恢复后自动回归）')
                continue
            if c['remaining'] is None:
                parts.append(f'{name}: 无数据（未配置中转 / 密钥失效 / 网络失败）')
                continue
            cp = f"{name} 周预算剩余: {c['remaining']:.0f}%（${c['weekly'][0]:.1f}/${c['weekly'][1]:.0f}）"
            if c['reset_ts']:
                left = max(0, c['reset_ts'] - time.time())
                days, rem = divmod(int(left), 86400)
                cp += f'（预计 {days}天{rem // 3600}h 后重置）'
            parts.append(cp)
            if c['today_cost'] is not None:
                daily = '（无日限额）' if c['unrestricted'] else ''
                parts.append(f"{name} 今日已用: ${c['today_cost']:.2f}{daily}")
            if c['monthly'] is not None:
                parts.append(f"{name} 月额度剩余: {c['monthly']:.0f}%")
        if 'deepseek' in self._dead:
            parts.append('DeepSeek 余额: API 无响应，图标已暂时摘除（恢复后自动回归）')
        elif self._deepseek_balance is None:
            parts.append('DeepSeek 余额: 无数据（未找到 DSH 账户凭据 / 接口失败）')
        else:
            parts.append(f"DeepSeek 余额: ¥{self._deepseek_balance:.2f}（充值 ¥{self._deepseek_normal or 0.0:.2f} + 赠送 ¥{self._deepseek_bonus or 0.0:.2f}，{_DEEPSEEK_LEVEL_LABELS.get(_deepseek_level(self._deepseek_balance), '--')}）")
        if 'deepseek_api' in self._dead:
            parts.append('DeepSeek API 余额: API 无响应，图标已暂时摘除（恢复后自动回归）')
        elif self._deepseek_api_balance is None:
            parts.append('DeepSeek API 余额: 无数据（未找到 API Key 凭据 / 接口失败）')
        else:
            parts.append(f"DeepSeek API 余额: ¥{self._deepseek_api_balance:.2f}（充值 ¥{self._deepseek_api_topup or 0.0:.2f} + 赠送 ¥{self._deepseek_api_granted or 0.0:.2f}，{_DEEPSEEK_LEVEL_LABELS.get(_deepseek_level(self._deepseek_api_balance), '--')}）")
        if 'opengo' in self._dead:
            parts.append('OpenGo 订阅: API 无响应，图标已暂时摘除（恢复后自动回归）')
        elif tightest_name is None:
            if self._opengo_note == 'no_key':
                parts.append('OpenGo 订阅: 无数据（未找到 API Key 凭据 refs.OPENGO_API_KEY）')
            else:
                parts.append('OpenGo 订阅: 无数据（等待同步）')
        else:
            bits = ['OpenGo 订阅（三档共用额度）']
            for name in OPENGO_WINDOWS:
                item = self._opengo.get(name)
                label = OPENGO_WINDOW_LABELS[name]
                if item is None:
                    bits.append(f'{label} 等待同步')
                else:
                    bits.append(f"{label} 剩余 {item['remaining']:.0f}%（{_opengo_reset_text(name, item.get('reset_ts') or 0, self._reset_clock)}）")
            parts.append(' '.join(bits))
        parts.append(f'番茄钟 {detail}')
        self.root.tooltip_text = ' | '.join(parts)
        if self._panel_visible:
            self._render_panel()
        if not self._activity_anim:
            self._ensure_activity_anim()

    def _set_targets(self, **kw):
        self._targets.update(kw)
        if not self._animating:
            self._animating = True
            self._animate_tick()

    def _animate_tick(self):
        for key, tgt in list(self._targets.items()):
            cur = self._disp.get(key, tgt)
            nxt = cur + (tgt - cur) * 0.22
            if abs(tgt - nxt) < 0.2:
                nxt = tgt
                del self._targets[key]
            self._disp[key] = nxt
        self._render()
        if self._targets:
            self.root.after(33, self._animate_tick)
        else:
            self._animating = False

    def _pomo_tick(self):
        try:
            self._pomo_tick_once()
        except Exception:
            traceback.print_exc()
        finally:
            self.root.after(1000, self._pomo_tick)

    def _pomo_tick_once(self):
        old, self._pomo = (self._pomo, _pomo_state())
        if old['stage'] != self._pomo['stage']:
            self._on_stage_edge(old, self._pomo)
            self._start_blink()
        if self._state_dirty and time.time() - self._state_saved_at >= 60:
            self._save_state(throttle=True)
        self._render()

    def _on_stage_edge(self, old, new):
        if old['stage'] == 'work' and new['stage'] == 'rest':
            notify_windows('休息时间到', '45 分钟工作完成，休息 15 分钟～放松一下！')
        elif old['stage'] == 'rest' and new['stage'] == 'work':
            notify_windows('工作时间到', '休息结束，开始下一个 45 分钟工作周期！')
        elif new['stage'] == 'work':
            part = '上午' if datetime.now().hour < 12 else '下午'
            notify_windows(f'{part}开工', f'{part}工作时段开始，45 分钟工作周期启动！')
        elif new['stage'] == 'off':
            if new['label'] == '午休':
                notify_windows('上午结束', '午休时间，13:30 继续～')
            elif new['label'] == '下班':
                notify_windows('今日工作结束', '下班啦，明天 9:00 见！')

    def _start_blink(self):
        self._blink_t = 0
        if not self._blinking:
            self._blinking = True
            self._blink_step()

    def _blink_step(self):
        if self._blink_t >= 60:
            self._dim = 0.0
            self._blinking = False
            self._render()
            return
        self._blink_t += 1
        self._dim = abs(math.sin(math.pi * self._blink_t / 20))
        self._render()
        self.root.after(100, self._blink_step)

    @staticmethod
    def _codex_key(slug):
        return 'codex' if not slug else f'codex:{slug}'

    def _spawn_fetch(self, source, fetch, apply):
        if not _gate_allows(source):
            return

        def run():
            try:
                result = fetch()
            except Exception:
                traceback.print_exc()
                result = None
            self.root.after(0, lambda: apply(result))
        threading.Thread(target=run, daemon=True).start()

    def _do_refresh(self):
        for key in ('glm',):
            if key not in DISABLED_SOURCES:
                self._refresh_source(key, schedule=False)
        if 'deepseek' not in DISABLED_SOURCES:
            self._refresh_source('deepseek', schedule=False)
        if 'deepseek_api' not in DISABLED_SOURCES:
            self._refresh_source('deepseek_api', schedule=False)
        if 'opengo' not in DISABLED_SOURCES:
            self._refresh_source('opengo', schedule=False)
        for slug, home in CODEX_PROFILES:
            key = self._codex_key(slug)
            if key not in DISABLED_SOURCES:
                self._refresh_source(key, schedule=False)
        self._schedule()

    def _refresh_source(self, key, schedule=True):
        if key == 'glm':
            self._spawn_fetch('glm', fetch_usage, self._apply_glm_usage)
        elif key == 'deepseek':
            self._spawn_fetch('deepseek', fetch_deepseek_balance, self._apply_deepseek_balance)
        elif key == 'deepseek_api':
            self._spawn_fetch('deepseek_api', fetch_deepseek_api_balance, self._apply_deepseek_api_balance)
        elif key == 'opengo':
            self._spawn_fetch('opengo', fetch_opengo_usage, self._apply_opengo_usage)
        elif key and key.startswith('codex'):
            slug = key.split(':', 1)[1] if ':' in key else ''
            home = dict(CODEX_PROFILES).get(slug)
            if home is None:
                return
            self._spawn_fetch(key, lambda: fetch_codex_usage(home, key), lambda result, s=slug: self._apply_codex_usage(result, s))
        elif key == 'pomo':
            self._render()
        else:
            return
        if schedule:
            self._schedule()

    def _check_alert(self, key, name, remaining):
        if remaining is None:
            return
        used = 100 - remaining
        crossed = 100 if used >= 99.5 else 80 if used >= 80 else 0
        band = self._alert_bands.get(key, 0)
        if crossed > band:
            self._alert_bands[key] = crossed
            if crossed >= 100:
                notify_windows(f'{name} 额度已用尽', '限额已达 100%，等窗口重置后再冲～')
            else:
                notify_windows(f'{name} 额度告急', f'已用超过 80%，剩余 {remaining:.0f}%，注意节奏～')
            self._save_state(throttle=True)
        elif used < 72 and band:
            self._alert_bands[key] = crossed
            self._save_state(throttle=True)

    def _apply_glm_usage(self, result):
        self._last_refresh = datetime.now().strftime('%H:%M:%S')
        self._note_fetch_result('glm', bool(result))
        if result:
            short_term_pct = result.get('short_term_percentage')
            if short_term_pct is not None:
                self._token_remaining = min(max(100 - short_term_pct, 0), 100)
                self._set_targets(glm=self._token_remaining)
                self._quota_reset_ts = result.get('short_term_reset_ts') or 0
                self._check_alert('glm', 'GLM 短期', self._token_remaining)
            weekly_pct = result.get('weekly_percentage')
            if weekly_pct is not None:
                self._weekly_remaining = min(max(100 - weekly_pct, 0), 100)
            self._save_state(throttle=True)
            _update_quota_snapshot({'glm_5h': quota_snapshot_entry('glm', QUOTA_UNIT_GLM, self._token_remaining, reset_at_ts=self._quota_reset_ts or None) if short_term_pct is not None else None, 'glm_week': quota_snapshot_entry('glm', QUOTA_UNIT_GLM, self._weekly_remaining, reset_at_ts=result.get('weekly_reset_ts')) if weekly_pct is not None else None})
        self._render()

    def _apply_deepseek_balance(self, balance):
        self._last_refresh = datetime.now().strftime('%H:%M:%S')
        self._note_fetch_result('deepseek', balance is not None)
        if balance and balance.get('balance') is not None:
            self._deepseek_balance = float(balance['balance'])
            self._deepseek_normal = float(balance.get('normal') or 0.0)
            self._deepseek_bonus = float(balance.get('bonus') or 0.0)
            level = _deepseek_level(self._deepseek_balance)
            if level in ('yellow', 'red') and level != self._deepseek_alert:
                name = 'DeepSeek 余额不足' if level == 'red' else 'DeepSeek 余额偏低'
                notify_windows(name, f'当前余额 ¥{self._deepseek_balance:.2f}，{_DEEPSEEK_LEVEL_LABELS[level]}')
            self._deepseek_alert = level
            self._save_state(throttle=True)
        self._render()

    def _apply_deepseek_api_balance(self, balance):
        self._last_refresh = datetime.now().strftime('%H:%M:%S')
        self._note_fetch_result('deepseek_api', balance is not None)
        if balance and balance.get('balance') is not None:
            self._deepseek_api_balance = float(balance['balance'])
            self._deepseek_api_topup = float(balance.get('topup') or 0.0)
            self._deepseek_api_granted = float(balance.get('granted') or 0.0)
            level = _deepseek_level(self._deepseek_api_balance)
            if level in ('yellow', 'red') and level != self._deepseek_api_alert:
                name = 'DeepSeek API 余额不足' if level == 'red' else 'DeepSeek API 余额偏低'
                notify_windows(name, f'当前余额 ¥{self._deepseek_api_balance:.2f}，{_DEEPSEEK_LEVEL_LABELS[level]}')
            self._deepseek_api_alert = level
            self._save_state(throttle=True)
        self._render()

    def _apply_opengo_usage(self, result):
        self._last_refresh = datetime.now().strftime('%H:%M:%S')
        self._note_fetch_result('opengo', result is not None)
        if result is not None:
            windows = result.get('windows')
            if windows is None:
                self._opengo_note = 'no_key'
                self._opengo = {name: None for name in OPENGO_WINDOWS}
            elif windows:
                self._opengo_note = None
                for name in OPENGO_WINDOWS:
                    item = windows.get(name)
                    if isinstance(item, dict):
                        self._opengo[name] = {'remaining': float(item['remaining']), 'reset_ts': float(item.get('reset_ts') or 0.0)}
            tightest = self._opengo_tightest()
            if tightest is not None:
                self._set_targets(opengo=self._opengo[tightest]['remaining'])
                self._check_alert('opengo', 'OpenGo 订阅', self._opengo[tightest]['remaining'])
            self._save_state(throttle=True)
        self._render()

    def _apply_codex_usage(self, codex, slug=''):
        self._last_refresh = datetime.now().strftime('%H:%M:%S')
        self._note_fetch_result(self._codex_key(slug), bool(codex))
        if codex:
            c = self._codex.setdefault(slug, {})
            c['remaining'] = codex['weekly_remaining']
            self._set_targets(**{self._codex_key(slug): c['remaining']})
            c['reset_ts'] = codex['weekly_reset_ts']
            c['weekly'] = (codex['weekly_used_usd'], codex['weekly_limit_usd'])
            c['today_cost'] = codex['today_cost_usd']
            c['monthly'] = codex['monthly_remaining']
            c['unrestricted'] = codex['unrestricted']
            name = 'Codex 周预算' if not slug else f'Codex·{slug} 周预算'
            self._check_alert(self._codex_key(slug), name, c['remaining'])
            self._save_state(throttle=True)
            if not slug and c['remaining'] is not None:
                _update_quota_snapshot({'gpt_week': quota_snapshot_entry('codex', QUOTA_UNIT_GPT, c['remaining'], reset_at_ts=c['reset_ts'] or None)})
        self._render()

    def _schedule(self):
        if self._refresh_timer is not None:
            try:
                self.root.after_cancel(self._refresh_timer)
            except Exception:
                pass
        active = any((state in ('busy', 'blocked') for state in self._activity.values()))
        interval = REFRESH_INTERVAL if active else IDLE_REFRESH_INTERVAL
        self._refresh_timer = self.root.after(interval * 1000, self._do_refresh)

    def _activity_loop(self):
        while True:
            try:
                states = scan_activity_states()
                self.root.after(0, lambda s=states: self._apply_activity(s))
            except Exception as exc:
                print(f'活动扫描异常: {exc}')
            time.sleep(ACTIVITY_SCAN_INTERVAL)

    def _apply_activity(self, states):
        if not self._activity:
            self._activity = states
        else:
            names = {'glm': 'GLM'}
            for key, new in states.items():
                old = self._activity.get(key)
                self._activity[key] = new
                if old == 'busy' and new != 'busy':
                    if key in ('deepseek', 'deepseek_api', 'opengo'):
                        continue
                    name = names.get(key)
                    if name is None:
                        slug = key.split(':', 1)[1] if ':' in key else ''
                        name = 'Codex' if not slug else f'Codex·{slug}'
                    self._on_session_end(name, waiting=new == 'blocked')
        self._ensure_activity_anim()
        self._render()

    def _on_session_end(self, name, waiting):
        self._peek_until = time.time() + 5
        try:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except RuntimeError:
            pass
        if waiting:
            notify_windows(f'{name} 在等你', '会话暂停，可能在等待你的输入～')
        else:
            notify_windows(f'{name} 会话结束', 'agent 已停止工作，去看看结果吧～')

    def _api_breath_active(self):
        if 'deepseek_api' not in SLOT_KEYS or 'deepseek_api' in DISABLED_SOURCES:
            return False
        if 'deepseek_api' in self._dead:
            return False
        if self._hidden or self._sliding_out:
            return False
        return True

    def _ensure_activity_anim(self):
        if self._activity_anim:
            return
        busy = any((state in ('busy', 'blocked') for state in self._activity.values()))
        if not busy and (not self._api_breath_active()):
            return
        self._activity_anim = True
        self._activity_anim_tick()

    def _activity_anim_tick(self):
        states = set(self._activity.values())
        busy = bool(states & {'busy', 'blocked'})
        if not busy and (not self._api_breath_active()):
            self._activity_anim = False
            return
        self._render()
        delay = 100 if busy else 120
        self.root.after(delay, self._activity_anim_tick)

    def _ensure_menu_win(self):
        if self._menu_win:
            return
        m = tk.Toplevel(self.root)
        m.overrideredirect(True)
        m.attributes('-topmost', True)
        m.geometry('10x10+0+0')
        m.update_idletasks()
        hwnd = self._toplevel_hwnd(int(m.winfo_id()))
        ex = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_LAYERED)
        _clear_window_region(hwnd)
        _set_dwm_round(hwnd, 1)
        self._menu_win = m
        self._menu_hwnd = hwnd
        blank = Image.new('RGBA', (10, 10), (0, 0, 0, 0))
        _update_layered_window(hwnd, blank)
        m.bind('<Motion>', self._menu_motion)
        m.bind('<Button-1>', self._menu_click)
        m.bind('<Escape>', lambda _e: self._dismiss_menu())
        m.bind('<FocusOut>', lambda _e: self._dismiss_menu())
        m.withdraw()

    def _menu_index_at(self, y):
        if not self._menu_geo:
            return -1
        ty = MENU_SHADOW + MENU_PAD_Y
        for i, text in enumerate(self._menu_items):
            h = MENU_SEP_H if text is None else MENU_ITEM_H
            if ty <= y < ty + h:
                return i if text is not None else -1
            ty += h
        return -1

    def _menu_motion(self, event):
        idx = self._menu_index_at(event.y)
        if idx != self._menu_hover:
            self._menu_hover = idx
            img, _ = create_menu_image(self._menu_items, hover=idx)
            _update_layered_window(self._menu_hwnd, img)

    def _menu_click(self, event):
        idx = self._menu_index_at(event.y)
        if idx < 0:
            return
        cmd = self._menu_cmds[idx]
        self._dismiss_menu()
        if cmd:
            cmd()

    def _dismiss_menu(self):
        if self._menu_win:
            self._menu_hover = -1
            self._menu_armed = False
            self._menu_win.withdraw()

    def _popup_menu(self, event):
        self._ensure_menu_win()
        self._menu_items = ['立即刷新', '恢复隐藏' if self._keep_open else '保持展开', '重置时间显示倒计时' if self._reset_clock else '重置时间显示时刻', '开机自启（点击切换）', None, '退出']
        self._menu_cmds = [self._do_refresh, self._toggle_keep_open, self._toggle_reset_clock, self._toggle_autostart, None, self._quit]
        self._menu_hover = -1
        self._menu_armed = False
        img, geo = create_menu_image(self._menu_items)
        self._menu_geo = geo
        card_w, card_h, shadow = geo
        win_w, win_h = img.size
        rect = self._monitor_rect() or (0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight())
        x = self.root.winfo_x() - card_w - PANEL_GAP
        if self._panel_visible and self._panel:
            x = min(x, self._panel.winfo_x() - card_w - PANEL_GAP)
        x = max(rect[0] + 4 + shadow, x) - shadow
        y = event.y_root - shadow - MENU_PAD_Y - 2
        y = max(rect[1] + 4, min(y, rect[3] - win_h - 8))
        m = self._menu_win
        m.geometry(f'{win_w}x{win_h}+{x}+{y}')
        m.deiconify()
        _update_layered_window(self._menu_hwnd, img)
        m.focus_set()

    def _toggle_keep_open(self):
        self._keep_open = not self._keep_open
        self._save_state()
        notify_windows('保持展开已开启' if self._keep_open else '保持展开已关闭', '状态轨不再自动隐藏' if self._keep_open else '空闲时将重新自动贴边隐藏')

    def _toggle_reset_clock(self):
        self._reset_clock = not self._reset_clock
        self._save_state()
        if self._panel_visible:
            self._render_panel()

    def _toggle_autostart(self):
        was_on = is_autostart_enabled()
        if set_autostart(not was_on):
            if was_on:
                notify_windows('开机自启已关闭', '不再开机自动启动仪表盘')
            else:
                notify_windows('开机自启已开启', '登录 Windows 后将自动启动仪表盘')
        else:
            notify_windows('开机自启设置失败', '请检查注册表写权限后重试')

    def _quit(self):
        print(f'[{datetime.now():%Y-%m-%d %H:%M:%S}] exit: 用户菜单退出')
        self._save_state()
        if self._menu_win:
            self._menu_win.destroy()
        if self._panel:
            self._panel.destroy()
        self.root.quit()
        self.root.destroy()

    def run(self):
        print(f'[{datetime.now():%Y-%m-%d %H:%M:%S}] start: pid={os.getpid()}')
        self.root.report_callback_exception = _TK_CALLBACK_EXC_HOOK
        register_aumid()
        self.root.after(500, self._do_refresh)
        self.root.after(1000, self._pomo_tick)
        self.root.after(150, self._poll_hover)
        threading.Thread(target=self._activity_loop, daemon=True).start()
        self.root.mainloop()

def _ensure_single_instance():
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    create_mutex = kernel32.CreateMutexW
    create_mutex.restype = ctypes.c_void_p
    create_mutex.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
    mutex = create_mutex(None, False, 'Global\\GlmDashboard_SingleInstance')
    if not mutex or ctypes.get_last_error() == 183:
        sys.exit(0)
    return mutex
if __name__ == '__main__':
    _single_mutex = _ensure_single_instance()
    try:
        _presence_dir = 'E:\\GIT_Space\\safety-precautions'
        if _presence_dir not in sys.path:
            sys.path.insert(0, _presence_dir)
        import presence_lock as _presence
        threading.Thread(target=_presence.run_service, kwargs={'camera': None}, name='presence-lock', daemon=True).start()
    except Exception:
        traceback.print_exc()
    _RESTART_LIMIT, _restarts = (5, 0)
    while True:
        try:
            GLMWidget().run()
            break
        except SystemExit:
            raise
        except BaseException:
            traceback.print_exc()
            print(f'==== 主循环异常退出，自动重启（第 {_restarts + 1}/{_RESTART_LIMIT} 次）====')
            _restarts += 1
            if _restarts >= _RESTART_LIMIT:
                print('==== 连续重启达上限，放弃重启 ====')
                break
            time.sleep(5)
