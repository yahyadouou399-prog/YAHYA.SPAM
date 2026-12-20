import json
import os
import random
import socket
import threading
import time
import uuid
import struct
import secrets
import string
import hashlib
import hmac
import urllib3
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote, urlparse

import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from flask import Flask, jsonify, render_template_string, request

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
APP_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(APP_DIR, "yahya.json")
WEB_HOST = "0.0.0.0"
WEB_PORT = int(os.environ.get("PORT", "5000"))

AES_KEY = b"4>!?DMF*4U+:T$.4"
AES_IV = b"tru1*eN!tIC.b}j~"
CLIENT_ID = 100067
CLIENT_SECRET = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
OAUTH_TOKEN_URL = "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant"
VERSION_CHECK_URL = "https://version.ggwhitehawk.com/live/ver.php"
DEFAULT_GAME_VER = "1.135.3"
DEFAULT_RELEASE_VER = "OB56"
DEFAULT_VERCFG_SIGN = "1.d730388340c30660"
DEFAULT_REGION = "ME"
JWT_REFRESH_SECONDS = 3600

ME_IPS = ["178.130.120.15", "82.167.12.33", "212.100.220.14", "185.125.190.22"]
ME_AREAS = [("Riyadh", "A"), ("Dubai", "B"), ("Jeddah", "C"), ("Cairo", "D")]
ME_CARRIERS = ["zain", "stc", "etisalat", "orange"]

OB56_MAP_RESOURCES = [
    {1: 3, 2: 395}, {1: 4, 2: 392}, {1: 5, 2: 192},
    {1: 29, 2: 204}, {1: 22, 2: 120}, {1: 14, 2: 175}, {1: 21},
]

REGION_LANG = {
    'ME': 'ar', 'IND': 'hi', 'ID': 'id', 'VN': 'vi', 'TH': 'th',
    'BD': 'bn', 'PK': 'ur', 'TW': 'zh', 'RU': 'ru', 'CIS': 'ru',
    'SAC': 'es', 'BR': 'pt', 'NA': 'es', 'SG': 'en', 'US': 'es',
    'EU': 'de', 'EUROPE': 'de', 'LK': 'en',
}

_REGIONAL_IPS: Dict[str, List[str]] = {
    'BD': ['103.145.210.140', '103.191.178.178', '103.191.179.228', '103.205.180.12', '103.108.144.50'],
    'IND': ['103.212.144.10', '49.36.128.45', '106.51.72.18', '117.211.89.20'],
    'ME': ME_IPS,
    'SG': ['103.252.112.5', '118.189.15.22', '165.225.112.44'],
    'ID': ['103.10.66.12', '180.252.88.19', '114.124.200.55'],
    'PK': ['110.37.224.15', '182.185.120.25', '39.42.110.18', '119.155.88.42'],
    'VN': ['113.161.72.18', '14.161.24.55', '171.244.18.90'],
    'TH': ['110.168.42.19', '171.96.178.44', '58.11.45.80'],
    'TW': ['114.32.45.18', '61.220.112.40'],
    'LK': ['112.134.88.15', '124.43.12.77'],
    'BR': ['177.67.80.12', '187.115.44.90', '200.147.67.142', '191.252.110.18'],
    'NA': ['172.56.21.44', '104.192.80.15', '74.125.140.22', '99.180.42.11'],
    'US': ['172.56.21.44', '104.192.80.15', '74.125.140.22', '99.180.42.11'],
    'SAC': ['181.46.120.15', '190.192.88.40', '200.75.112.18'],
    'EUROPE': ['185.60.112.15', '88.198.24.110', '195.82.146.22', '176.59.40.18'],
    'EU': ['185.60.112.15', '88.198.24.110', '195.82.146.22'],
    'CIS': ['95.165.40.18', '178.176.72.44'],
    'RU': ['95.165.40.18', '178.176.72.44'],
}

_REGIONAL_AREAS: Dict[str, List[Tuple[str, str]]] = {
    'BD': [('Dhaka', 'A'), ('Chittagong', 'B'), ('Rajshahi', 'C'), ('Sylhet', 'E'), ('Khulna', 'D')],
    'IND': [('Mumbai', 'A'), ('Delhi', 'B'), ('Bangalore', 'C'), ('Kolkata', 'D')],
    'ME': ME_AREAS,
    'SG': [('Singapore', 'A')],
    'ID': [('Jakarta', 'A'), ('Surabaya', 'B'), ('Bandung', 'C')],
    'PK': [('Karachi', 'A'), ('Lahore', 'B'), ('Islamabad', 'C')],
    'VN': [('Hanoi', 'A'), ('Ho Chi Minh', 'B')],
    'TH': [('Bangkok', 'A'), ('Chiang Mai', 'B')],
    'TW': [('Taipei', 'A')],
    'LK': [('Colombo', 'A')],
    'BR': [('Sao Paulo', 'SP'), ('Rio de Janeiro', 'RJ')],
    'NA': [('New York', 'NY'), ('Dallas', 'TX'), ('Los Angeles', 'CA')],
    'US': [('New York', 'NY'), ('Dallas', 'TX'), ('Los Angeles', 'CA')],
    'SAC': [('Buenos Aires', 'BA'), ('Santiago', 'RM')],
    'EUROPE': [('Frankfurt', 'HE'), ('Amsterdam', 'NH'), ('Paris', 'IDF')],
    'EU': [('Frankfurt', 'HE'), ('Amsterdam', 'NH')],
    'CIS': [('Moscow', 'MOW')],
    'RU': [('Moscow', 'MOW')],
}

REGION_PROFILES: Dict[str, Dict[str, Any]] = {
    'IND': {
        'pkg_name': 'com.garena.game.ffi',
        'apk_hash': 'dd9d4c174e0472d34b7fd34bd5924bc9',
        'storage_95': 111207,
        'default_client_version': '1.135.3',
        'play_pkg': 'com.garena.game.ffi',
    },
    'DEFAULT': {
        'pkg_name': 'com.dts.freefireth',
        'apk_hash': 'b8e0cd5e295eee42f5860d3c86e483dd',
        'storage_95': 111107,
        'default_client_version': '1.135.3',
        'play_pkg': 'com.dts.freefireth',
    },
}


def _canonical_region(region: Optional[str]) -> str:
    r = str(region or 'BD').strip().upper()
    return 'EUROPE' if r == 'EU' else (r or 'BD')


def _get_region_profile(region: str) -> Dict[str, Any]:
    return REGION_PROFILES.get((region or 'ID').upper(), REGION_PROFILES['DEFAULT'])


def _get_regional_ip(region: Optional[str]) -> str:
    r = _canonical_region(region)
    return random.choice(_REGIONAL_IPS.get(r, _REGIONAL_IPS['BD']))

def print_error(msg: str):
    print(f"[ERROR] {msg}", flush=True)


def print_info(msg: str):
    print(f"[INFO] {msg}", flush=True)


def print_warning(msg: str):
    print(f"[WARN] {msg}", flush=True)


def print_success(msg: str):
    print(f"[OK] {msg}", flush=True)


def encrypt_aes(plain_hex: str) -> str:
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(
        pad(bytes.fromhex(plain_hex), AES.block_size)
    ).hex()


def encrypt_api(plain_hex: str) -> str:
    return encrypt_aes(plain_hex)


def encrypt_api_bytes(plain: bytes) -> bytes:
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(plain, AES.block_size))


def Encrypt_ID(uid) -> str:
    n = int(uid)
    out = []
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out).hex()
def _enc_vr(n: int) -> bytes:
    if n < 0:
        return b""
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


def _pb_varint(fn, val):
    return _enc_vr((fn << 3) | 0) + _enc_vr(val)


def _pb_length(fn, val):
    raw = val.encode("utf-8") if isinstance(val, str) else bytes(val)
    return _enc_vr((fn << 3) | 2) + _enc_vr(len(raw)) + raw


def encode_varint(n):
    return _enc_vr(n)


def _pb_encode_ordered(fields: Dict[int, Any]) -> bytes:
    buf = bytearray()
    for num in sorted((int(k) for k in fields.keys())):
        val = fields[num] if num in fields else fields.get(str(num))
        if val is None:
            continue
        if isinstance(val, bool):
            val = int(val)
        if isinstance(val, int):
            buf.extend(_pb_varint(num, val))
        elif isinstance(val, (bytes, bytearray)):
            buf.extend(_pb_length(num, bytes(val)))
        else:
            buf.extend(_pb_length(num, str(val)))
    return bytes(buf)


def CrEaTe_ProTo(fields: dict) -> bytes:
    packet = bytearray()
    for f, v in fields.items():
        if isinstance(f, str):
            try:
                f = int(f)
            except ValueError:
                continue
        if isinstance(v, dict):
            packet.extend(_pb_length(f, CrEaTe_ProTo(v)))
        elif isinstance(v, list):
            for item in v:
                if isinstance(item, dict):
                    packet.extend(_pb_length(f, CrEaTe_ProTo(item)))
                elif isinstance(item, bool):
                    packet.extend(_pb_varint(f, 1 if item else 0))
                elif isinstance(item, int):
                    packet.extend(_pb_varint(f, item))
                elif isinstance(item, (str, bytes, bytearray)):
                    packet.extend(_pb_length(f, item))
        elif isinstance(v, bool):
            packet.extend(_pb_varint(f, 1 if v else 0))
        elif isinstance(v, int):
            packet.extend(_pb_varint(f, v))
        elif isinstance(v, (str, bytes, bytearray)):
            packet.extend(_pb_length(f, v))
    return bytes(packet)


def create_proto(fields):
    return CrEaTe_ProTo(fields)


def GeneRaTePk(pk_hex: str, opcode: str, K, V) -> bytes:
    if isinstance(K, str):
        K = bytes.fromhex(K) if len(K) == 32 else K.encode("latin1")
    if isinstance(V, str):
        V = bytes.fromhex(V) if len(V) == 32 else V.encode("latin1")
    enc_hex = AES.new(K, AES.MODE_CBC, V).encrypt(pad(bytes.fromhex(pk_hex), 16)).hex()
    length_bytes = len(enc_hex) // 2
    hexlen = hex(length_bytes)[2:]
    if len(hexlen) % 2 != 0:
        hexlen = "0" + hexlen
    pad_len = 12 - len(opcode) - len(hexlen)
    if pad_len < 0:
        pad_len = 0
    return bytes.fromhex(opcode + ("0" * pad_len) + hexlen + enc_hex)


def create_packet(Pk, N, K, V):
    return GeneRaTePk(Pk, N, K, V)


def _rv(data, pos):
    r, s = 0, 0
    while pos < len(data):
        b = data[pos]
        pos += 1
        r |= (b & 0x7F) << s
        if not (b & 0x80):
            break
        s += 7
    return r, pos


def parse_pb_raw(data: bytes) -> dict:
    f = {}
    pos = 0
    n = len(data)
    while pos < n:
        try:
            k, pos = _rv(data, pos)
        except Exception:
            break
        fn = k >> 3
        wt = k & 7
        try:
            if wt == 0:
                v, pos = _rv(data, pos)
            elif wt == 2:
                ln, pos = _rv(data, pos)
                v = data[pos:pos + ln]
                pos += ln
            elif wt == 5:
                v = data[pos:pos + 4]
                pos += 4
            elif wt == 1:
                v = data[pos:pos + 8]
                pos += 8
            else:
                break
        except Exception:
            break
        f.setdefault(fn, []).append(v)
    return f


_FIELD_102_BYTES = bytes.fromhex('4503454457550c0766')

_OB56_102 = bytes.fromhex('4a521717585a5f0848530e170e58110d173a5d0508545c730914076a1507525b436b5a0162')
_OB56_108 = bytes.fromhex(
    '474752450101010074020000a1c032da9739fca9d42675b36ae2d8bb1eb62363db9e9aacf5e31b69bba429f196af2a8d'
    '07fc613241718f7b614109fa3ad737f74ed07d8102719606abe4a08b9535b4edebc820f32a71b5ec6c13691b95ff26dc'
    '3fc04c7b56961743ba398580cc82fe653005f417a05814f4d9a724a4b0c88954c141c765de7ee4833cf72db56cb65b04'
    '1440fbc85cb901eb6a8c391989645e18233d40eb488411d71cda9af027b9746d05a8d4eafa737db9dd4a876eee8ccb5a'
    '7d76ae9ac3c786a2e601bc0ebd50696a34b3b0e0e6ba74b4608cd73b3a513acda9eddc05d23dad74b4840d99e1c7abb7'
    'd880c1519806124ba63aeda42a5658e45b7311d5a7d0e1d1e17c95bb83c9f23c6d5ffa32ef2aa1314084727fff95704f'
    '5194e2f79cd02c5dd5407a31fade65f53246d7f1f2672ebad8ecbd5cef2f55358f20307b80642f2b694bb34bb51a3eeb'
    'f615f9e0dc8157f15adea4fb1187daeaf11141c5f4299bdfebf5da802ffcaa2d2c1dcda0ecba2af2fb95a03a93a60189'
    '508f1d55a3e8759fc12f1589a40be776f941250127a3a4c50cfb3c5272201181c615a479ff73b269f4d0ad427ec9579fe'
    'c714ce46821db1285f3aa6c4ac08c18d209dd1db665c497f24926fb63ffc299236bc12b8b0a8eec7b02fa1bd2a0d163b'
    '52520706a96aeda5b715144ad6f43760ac1b8e64d5513c4eb0a7beb8f1fc45acc92a8f7cee77fee3e3411a94fb81921a'
    'b347a61284d2031899677a0efe11a4fa40a46e53ff3d9e1e333de215eeaab16d8f16885c45f1a11cf28d4fe3d08f58d3'
    '4a0a326bb9bc4374fc5ebf3f8df781630b04d106791397c26a37f891aeb1722b72c3c21789f0753d63d508b2705d62a4b'
    '5671aefae8e902c041dea04bdbf71523a85bbbb3798e162133017d4751665cd1f6f3959dd5d48d7873541b8c0ade5731'
    'e94b8177f6b089'
)

_REAL_CLIENT_PROFILE = {
    8: 'Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)',
    9: 'Handheld',
    12: 1672,
    13: 750,
    14: '338',
    15: 'ARMv7 VFPv3 NEON | 2002 | 8',
    16: 3702,
    17: 'Mali-G52',
    18: 'OpenGL ES 3.2 v1.r38p1-01bet0-mbs2v41_0.6d20ec041e51b2f2d25dfc265586ebe8',
    24: 'Handheld',
    25: 'samsung SM-E135F',
    57: '7428b253defc164018c604a1ebbfebdf',
    60: 52037,
    61: 5355,
    62: 3723,
    63: 3,
    64: 5483,
    65: 52037,
    66: 5483,
    67: 52037,
    74: '/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==/lib/arm',
    77: '7428b253defc164018c604a1ebbfebdf|/data/app/~~yACsV8QOk9OexgajWQP30A==/com.dts.freefireth-Bi_wPVrrhYM2nYncc29q7Q==/base.apk',
    90: 'Khulna',
    91: 'D',
    94: 'KqsHT3Yeqo3RLRl8efNiL3aL/1SHwlSrtK0DwNAqdkNBQz70TeVy+icaIwuR3UK4b65Uf3IG5xBFEv0uu+jQZI+rOYCmNCsXjJT4QcZaYgoaaUGG',
    96: '{"cur_rate":null,"support_etc2":false}',
    104: 53792,
    105: 1,
    106: 'https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6b2078db9d22dd98f8e9386a39af8462',
    107: DEFAULT_VERCFG_SIGN,
}

_DEVICE_CACHE: Dict[str, dict] = {}
_DEVICE_LOCK = threading.Lock()


def get_device_for_account(account_identifier, region='BD'):
    key = str(account_identifier)
    reg = _canonical_region(region)
    with _DEVICE_LOCK:
        if key in _DEVICE_CACHE:
            entry = _DEVICE_CACHE[key]
            return entry
    dev_list = [('Samsung', 'SM-E135F', 'Mali-G52',
                 'Android OS 14 / API-34 (UP1A.231005.007/E135FXXSEEZE2)',
                 1672, 750, '338', 3702, 'ARMv7 VFPv3 NEON | 2002 | 8')]
    brand, model, gpu, os_ver, sw, sh, dpi, mem, proc = random.choice(dev_list)
    dev = {
        'unique_device_id': f'Google|{uuid.uuid4()}',
        'brand': brand,
        'model': model,
        'gpu_renderer': gpu,
        'system_software': os_ver,
        'screen_width': sw,
        'screen_height': sh,
        'screen_dpi': dpi,
        'memory': mem,
        'processor_details': proc,
        'client_ip': _get_regional_ip(reg),
    }
    with _DEVICE_LOCK:
        _DEVICE_CACHE[key] = dev
    return dev

def _build_real_login_fields(access_token, open_id, platform, client_version, dev=None,
                              lang_code='en', region='BD', client_version_code=None) -> Dict[int, Any]:
    plat_str = str(platform)
    plat_int = int(platform) if str(platform).isdigit() else 4
    reg = _canonical_region(region)
    prof = _get_region_profile(reg)
    f = dict(_REAL_CLIENT_PROFILE)
    if isinstance(dev, dict):
        if dev.get('system_software'):
            f[8] = str(dev['system_software'])
        if dev.get('screen_width'):
            try:
                f[12] = int(dev['screen_width'])
            except Exception:
                pass
        if dev.get('screen_height'):
            try:
                f[13] = int(dev['screen_height'])
            except Exception:
                pass
        if f.get(12, 0) < f.get(13, 0):
            f[12], f[13] = (f[13], f[12])
        if dev.get('screen_dpi'):
            f[14] = str(dev['screen_dpi'])
        if dev.get('processor_details'):
            f[15] = str(dev['processor_details'])
        if dev.get('memory'):
            try:
                f[16] = int(dev['memory'])
            except Exception:
                pass
        if dev.get('gpu_renderer'):
            f[17] = str(dev['gpu_renderer'])
        if dev.get('gpu_version'):
            f[18] = str(dev['gpu_version'])
        if dev.get('model'):
            br = str(dev.get('brand') or '').strip()
            md = str(dev['model']).strip()
            f[25] = md if not br or md.lower().startswith(br.lower()) else f'{br} {md}'
    dev_id = (dev or {}).get('unique_device_id') or f'Google|{uuid.uuid4()}'
    area_pool = _REGIONAL_AREAS.get(reg, _REGIONAL_AREAS['BD'])
    city_name, state_code = area_pool[abs(hash(str(dev_id))) % len(area_pool)]
    _eff_cv = '1.135.3'
    _eff_cvc = '2019121489'
    _cip = str((dev or {}).get('client_ip') or '')
    if (not _cip) or _cip == 'direct' or (
        reg in ('ME', 'BR', 'NA', 'US', 'SAC', 'EUROPE', 'CIS', 'RU')
        and _cip.startswith(('103.', '27.', '202.', '110.'))
    ):
        _cip = _get_regional_ip(reg)
    f.update({
        3: str(datetime.now())[:-7],
        4: 'free fire',
        5: 1 if plat_str in ('1', '4') else plat_int,
        7: _eff_cv,
        11: 'CarrierDataNetwork',
        19: dev_id,
        20: _cip,
        21: lang_code,
        22: str(open_id),
        23: plat_str,
        26: reg,
        29: str(access_token),
        30: 1,
        42: 'Cellular',
        73: 1,
        74: '/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/lib/arm64',
        76: 1,
        77: '2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/base.apk',
        78: 3,
        79: 2,
        81: '64',
        83: _eff_cvc,
        85: 3,
        86: 'OpenGLES2',
        87: 8191,
        88: plat_int,
        90: city_name,
        91: state_code,
        92: random.randint(8000, 18000),
        93: 'android',
        95: int(prof.get('storage_95', 111107)),
        97: 1,
        98: 1,
        99: plat_str,
        100: plat_str,
        102: _OB56_102,
        103: 1,
        106: 'https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685',
        107: DEFAULT_VERCFG_SIGN,
        108: _OB56_108,
    })
    if reg == 'IND':
        f.update({
            57: 'dd9d4c174e0472d34b7fd34bd5924bc9',
            73: 3,
            74: '/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/lib/arm64',
            76: 3,
            77: 'dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/base.apk',
            106: 'https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87',
            107: DEFAULT_VERCFG_SIGN,
        })
    return f


def _build_major_login_pb(open_id: str, access_token: str, region: str = "ME") -> bytes:
    reg = _canonical_region(region)
    dev = get_device_for_account(str(open_id), region=reg)
    lang = REGION_LANG.get(reg, 'en')
    f = _build_real_login_fields(
        access_token, open_id, platform="4",
        client_version=DEFAULT_GAME_VER, dev=dev,
        lang_code=lang, region=reg,
    )
    return _pb_encode_ordered(f)


def _oauth_sync(uid: str, password: str) -> Optional[dict]:
    hdrs = {
        "User-Agent": "GarenaMSDK/4.0.44(samsung SM-E135F;Android 14;ar;ME;app 1.135.3 2019121489;)",
        "Content-Type": "application/json; charset=utf-8",
    }
    payload = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "client_type": 2,
        "device_id": "",
        "password": password,
        "response_type": "token",
        "uid": int(uid),
    }
    try:
        r = requests.post(OAUTH_TOKEN_URL, headers=hdrs, json=payload, verify=False, timeout=15)
        if r.status_code not in (200, 201):
            print_error(f"OAuth HTTP {r.status_code} uid={uid}")
            return None
        j = r.json()
        if j.get("code") != 0:
            print_error(f"OAuth code={j.get('code')} msg={j.get('msg')} uid={uid}")
            return None
        d = j.get("data", {})
        if not d.get("access_token") or not d.get("open_id"):
            print_error(f"OAuth no token/open_id uid={uid}")
            return None
        return d
    except Exception as e:
        print_error(f"OAuth exception uid={uid}: {e}")
        return None

def _get_version_config(region: str = "ME"):
    try:
        r = requests.get(
            VERSION_CHECK_URL,
            params={
                "version": DEFAULT_GAME_VER, "lang": "ar",
                "device": "android", "channel": "android",
                "appstore": "googleplay", "region": region,
                "whitelist_version": "1.3.0", "whitelist_sp_version": "1.0.0",
            },
            verify=False,
            timeout=8,
        )
        if r.status_code == 200:
            d = r.json()
            return (
                str(d.get("latest_release_version") or DEFAULT_RELEASE_VER),
                str(d.get("remote_version") or DEFAULT_GAME_VER),
                str(d.get("server_url") or "https://loginbp.ppmainecoonghj.com").rstrip("/"),
                str(d.get("vercfg_sign") or DEFAULT_VERCFG_SIGN),
            )
    except Exception as e:
        print_warning(f"version config failed: {e}")
    return DEFAULT_RELEASE_VER, DEFAULT_GAME_VER, "https://loginbp.ppmainecoonghj.com", DEFAULT_VERCFG_SIGN

def tcp_full_login_session(uid: str, password: str, region: str = "ME") -> Optional[dict]:
    acc = _oauth_sync(uid, password)
    if not acc:
        return None
    release_ver, game_ver, login_base, _ = _get_version_config(region)
    pb_bytes = _build_major_login_pb(acc["open_id"], acc["access_token"], region)
    enc = encrypt_api_bytes(pb_bytes)
    headers = {
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-GA-SV": str(int(time.time())),
        "Authorization": "Bearer ",
        "X-GA": "v1 1",
        "ReleaseVersion": release_ver,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    try:
        r = requests.post(f"{login_base}/MajorLogin", headers=headers, data=enc, verify=False, timeout=15)
        print_info(f"MajorLogin HTTP {r.status_code} len={len(r.content)} uid={uid}")
        if r.status_code not in (200, 201) or not r.content:
            print_error(f"MajorLogin failed uid={uid} status={r.status_code} body={r.text[:200]}")
            return None
        parsed = None
        for off in (0, 64, 48, 32, 16, 8, 80, 128, 96, 60, 56, 40, 24, 20, 12, 4):
            if off >= len(r.content):
                continue
            cand = parse_pb_raw(r.content[off:])
            j = cand.get(8, [None])[0]
            if isinstance(j, bytes) and j.startswith(b"eyJ"):
                parsed = cand
                break
        if not parsed:
            print_error(f"MajorLogin no JWT in response uid={uid} raw={r.content[:80].hex()}")
            return None
        jwt_tok = parsed[8][0].decode("utf-8", "ignore")
        acc_id = parsed.get(1, [int(uid)])[0]
        srv_time = parsed.get(21, [int(time.time())])[0]
        reg_raw = parsed.get(2, [region.encode()])[0]
        reg = reg_raw.decode("utf-8", "ignore") if isinstance(reg_raw, bytes) else str(reg_raw)
        srv_url_raw = parsed.get(10, [login_base.encode()])[0]
        srv_url = srv_url_raw.decode("utf-8", "ignore") if isinstance(srv_url_raw, bytes) else str(srv_url_raw)
        if srv_url and not srv_url.startswith("http"):
            srv_url = f"https://{srv_url}"
        key = parsed.get(22, [AES_KEY])[0]
        iv = parsed.get(23, [AES_IV])[0]
        if not isinstance(key, (bytes, bytearray)) or len(key) != 16:
            key = AES_KEY
        if not isinstance(iv, (bytes, bytearray)) or len(iv) != 16:
            iv = AES_IV
        online_addr = "202.81.106.94:39699"
        try:
            gld_headers = dict(headers)
            gld_headers["Authorization"] = f"Bearer {jwt_tok}"
            gr = requests.post(
                f"{srv_url.rstrip('/')}/GetLoginData",
                headers=gld_headers,
                data=enc,
                verify=False,
                timeout=12,
            )
            if gr.status_code == 200 and gr.content:
                for off in (0, 64, 48, 32, 16, 8, 80, 128, 96):
                    if off >= len(gr.content):
                        continue
                    gp = parse_pb_raw(gr.content[off:])
                    o = gp.get(14, [None])[0]
                    if isinstance(o, bytes) and b":" in o:
                        online_addr = o.decode("utf-8", "ignore")
                        break
        except Exception as e:
            print_warning(f"GetLoginData failed uid={uid}: {e}")
        oip, oport = online_addr.rsplit(":", 1)
        return {
            "uid": str(uid),
            "account_id": int(acc_id),
            "token": jwt_tok,
            "key": bytes(key),
            "iv": bytes(iv),
            "timestamp": int(srv_time),
            "region": reg or region,
            "server_url": srv_url,
            "online_ip": oip,
            "online_port": int(oport),
            "release_version": release_ver,
        }
    except Exception as e:
        print_error(f"tcp_full_login_session exception uid={uid}: {e}")
        return None
def build_online_auth_pkt(account_id: int, token: str, timestamp: int, key: bytes, iv: bytes,
                           region: str = "ME") -> bytes:
    enc = AES.new(key, AES.MODE_CBC, iv).encrypt(pad(token.encode("utf-8"), 16))
    reg = str(region or "ME").upper()
    pfx = "7319" if reg in ("ID", "BD") else ("7314" if reg == "IND" else "7315")
    uid_hex = f"{int(account_id):016x}"
    ts_hex = f"{int(timestamp):08x}"
    enc_len = f"{len(enc):08x}"
    return bytes.fromhex(f"{pfx}{uid_hex}{ts_hex}00000000{ts_hex}{enc_len}") + enc


def _sq_opcode(region: str = "ME") -> str:
    reg = str(region or "ME").lower()
    if reg == "ind":
        return "0514"
    if reg in ("bd", "id"):
        return "0519"
    return "0515"


def SPamSqForSpm(Uid, K, V) -> bytes:
    uid = int(Uid)
    if not 0 < uid < 2**64:
        raise ValueError("Invalid UID")
    same_value = [4096, 16384, 8192][int(time.time() * 1000) % 3]
    fields = {
        1: 33, 2: {
            1: uid, 2: "ME", 3: 1, 4: 1,
            5: bytes([1, 7, 9, 10, 11, 18, 25, 26, 32]),
            6: "iG:[C][B][FF0000] @ZrZBaN", 7: 330, 8: 1000, 10: "ME",
            11: bytes([49, 97, 99, 52, 98, 56, 48, 101, 99, 102, 48, 52, 55, 56, 97, 52, 52, 50, 48, 51, 98, 102, 56, 102, 97, 99, 54, 49, 50, 48, 102, 53]),
            12: 1, 13: uid,
            14: {1: 2203434355, 2: 8, 3: bytes([16, 21, 8, 10, 11, 19, 12, 15, 17, 4, 7, 2, 3, 13, 14, 18, 1, 5, 6])},
            16: 1, 17: 1, 18: 312, 19: 46, 23: bytes([16, 1, 24, 1]), 26: "", 28: "",
            31: {1: 1, 2: same_value}, 32: same_value,
            34: {1: uid, 2: 8, 3: bytes([15, 6, 21, 8, 10, 11, 19, 12, 17, 4, 14, 20, 7, 2, 1, 5, 16, 3, 13, 18])},
        }, 10: "en", 13: {2: 1, 3: 1},
    }
    return GeneRaTePk(CrEaTe_ProTo(fields).hex(), "0515", K, V)


def ExiT(idT, K, V) -> bytes:
    fields = {1: 7, 2: {1: int(idT) if idT is not None else 0}}
    return GeneRaTePk(CrEaTe_ProTo(fields).hex(), "0515", K, V)


def OpEnSq(K, V, region: str = "ME") -> bytes:
    reg = str(region or "ME").upper()
    fields = {
        1: 1, 2: {
            2: bytes.fromhex("01"), 3: 1, 4: 3, 5: "en",
            8: {1: "IDC1", 2: 123, 3: reg},
            9: 2, 10: bytes.fromhex("01090a0b1219202729"), 11: 1, 13: 1,
            14: {
                1: "08FBA33B4BABE2790205390333330000009700050092005F72697EB2134DCBB2467625142201040e38e848dc0e748c3f6aa04d81000000ff1113090dcacfa16d",
                2: 478, 3: "7e585d55", 4: "y[Z]", 6: 12,
                7: "15686677735a7506101c", 8: DEFAULT_GAME_VER, 9: 3, 10: 1,
                11: "03626253513637754174",
            },
            19: 329, 21: bytes.fromhex("374f521955"),
            24: OB56_MAP_RESOURCES,
            27: "a_6534489873065906362",
        },
    }
    return GeneRaTePk(CrEaTe_ProTo(fields).hex(), _sq_opcode(region), K, V)


def cHSq(squad_type: int, target_uid: int, K, V, region: str = "ME") -> bytes:
    fields = {1: 17, 2: {1: int(target_uid), 2: 1, 3: int(squad_type), 4: 1, 5: str(region or "ME").upper()}}
    return GeneRaTePk(CrEaTe_ProTo(fields).hex(), _sq_opcode(region), K, V)


def SEnd_InV(squad_type: int, target_uid: int, K, V, region: str = "ME") -> bytes:
    fields = {1: 2, 2: {1: int(target_uid), 2: str(region or "ME").upper(), 4: 1}}
    return GeneRaTePk(CrEaTe_ProTo(fields).hex(), _sq_opcode(region), K, V)


def leave_team(account_id, key, iv, region='BD'):
    cmd = _sq_opcode(region)
    return GeneRaTePk(CrEaTe_ProTo({1: 7, 2: {1: int(account_id)}}).hex(), cmd, key, iv)


# ============================================================
#  HTTP helpers
# ============================================================
def _http_headers(token: str, release_ver: str) -> dict:
    return {
        "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 9; ASUS_Z01QD Build/PI)",
        "Connection": "Keep-Alive",
        "Accept-Encoding": "gzip",
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/x-www-form-urlencoded",
        "Expect": "100-continue",
        "X-Unity-Version": "2018.4.12f1",
        "X-GA": "v1 1",
        "ReleaseVersion": release_ver,
    }


def send_friend_request(target_uid: str, token: str, release_ver: str) -> bool:
    try:
        enc_target = Encrypt_ID(target_uid)
        payload = f"08a7c4839f1e10{enc_target}1801"
        enc_payload = encrypt_api(payload)
        res = requests.post(
            "https://clientbp.ppmainecoonghj.com/RequestAddingFriend",
            headers=_http_headers(token, release_ver),
            data=bytes.fromhex(enc_payload),
            verify=False,
            timeout=6,
        )
        return res.status_code == 200
    except Exception:
        return False


def send_visit(target_uid: str, token: str, release_ver: str) -> bool:
    try:
        enc_target = Encrypt_ID(target_uid)
        payload = f"08{enc_target}1801"
        enc_payload = encrypt_api(payload)
        res = requests.post(
            "https://clientbp.ppmainecoonghj.com/GetPlayerPersonalShow",
            headers=_http_headers(token, release_ver),
            data=bytes.fromhex(enc_payload),
            verify=False,
            timeout=6,
        )
        return res.status_code == 200
    except Exception:
        return False

@dataclass
class SpamJob:
    uid: str
    stop_event: threading.Event = field(default_factory=threading.Event)
    threads: List[threading.Thread] = field(default_factory=list)
    started_at: float = field(default_factory=time.time)
    squad_packets: int = 0
    team_invites: int = 0
    visits: int = 0
    friends: int = 0
    active: bool = True


class SpamEngine:
    def __init__(self):
        self.lock = threading.Lock()
        self.accounts: List[dict] = []
        self.sessions: Dict[str, dict] = {}
        self.online_uids: List[str] = []
        self.login_done: bool = False
        self.login_progress: str = "في انتظار التشغيل..."
        self.logs: List[dict] = []
        self.jobs: Dict[str, SpamJob] = {}
        self._keepalive_stop = threading.Event()
        self._keepalive_sockets: Dict[str, socket.socket] = {}

    def log(self, msg: str, kind: str = "info"):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        print(line, flush=True)
        with self.lock:
            self.logs.append({"ts": time.strftime("%H:%M:%S"), "msg": msg, "kind": kind})
            if len(self.logs) > 400:
                self.logs = self.logs[-400:]

    def start_background_login(self):
        t = threading.Thread(target=self._login_worker, daemon=True)
        t.start()

    def _open_tcp_session(self, acc: dict) -> Optional[dict]:
        uid = str(acc.get("uid", "")).strip()
        pwd = str(acc.get("password", "")).strip()
        reg = str(acc.get("region") or DEFAULT_REGION).upper()
        if not uid or not pwd:
            return None
        sess = tcp_full_login_session(uid, pwd, reg)
        if not sess:
            return None
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(6)
        try:
            sock.connect((sess["online_ip"], sess["online_port"]))
            auth_pkt = build_online_auth_pkt(
                sess["account_id"], sess["token"], sess["timestamp"],
                sess["key"], sess["iv"], reg
            )
            sock.sendall(auth_pkt)
        except Exception as e:
            print_warning(f"TCP connect failed uid={uid}: {e}")
            try:
                sock.close()
            except Exception:
                pass
            return None
        sess["sock"] = sock
        sess["login_ts"] = time.time()
        return sess

    def _login_worker(self):
        if not os.path.exists(ACCOUNTS_FILE):
            self.login_progress = "لم يتم العثور على accounts_ob56.json"
            self.log("ملف accounts_ob56.json غير موجود", "error")
            self.login_done = True
            return
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                data = []
        except Exception as e:
            self.login_progress = f"خطأ قراءة الحسابات: {e}"
            self.log(self.login_progress, "error")
            self.login_done = True
            return

        with self.lock:
            self.accounts = data
        total = len(data)
        self.log(f"جاري تحميل {total} حساب من accounts_ob56.json...", "info")

        for idx, acc in enumerate(data, start=1):
            uid = str(acc.get("uid", "")).strip()
            name = str(acc.get("name") or uid)
            sess = self._open_tcp_session(acc)
            if sess:
                with self.lock:
                    self.sessions[uid] = sess
                    self._keepalive_sockets[uid] = sess["sock"]
                    if uid not in self.online_uids:
                        self.online_uids.append(uid)
                self.login_progress = f"تم تسجيل الدخول بالحساب {idx}/{total} ({name})"
                self.log(f"تم تسجيل الدخول بالحساب {idx}/{total}: {name} ({uid}) - ONLINE", "success")
            else:
                self.login_progress = f"فشل تسجيل الدخول {idx}/{total} ({name})"
                self.log(f"فشل تسجيل الدخول بالحساب {idx}/{total}: {name} ({uid})", "warn")
            time.sleep(0.15)

        self.login_done = True
        self.login_progress = f"اكتمل التحميل: {len(self.online_uids)}/{total} حساب أونلاين"
        self.log(self.login_progress, "success")
        threading.Thread(target=self._keepalive_loop, daemon=True).start()

    def _keepalive_loop(self):
        while not self._keepalive_stop.is_set():
            with self.lock:
                uids = list(self.online_uids)
            for uid in uids:
                if self._keepalive_stop.is_set():
                    break
                with self.lock:
                    sess = self.sessions.get(uid)
                if not sess:
                    continue
                sock = sess.get("sock")
                reg = str(sess.get("region") or DEFAULT_REGION).upper()
                ka = bytes.fromhex("0219" if reg in ("ID", "BD") else ("0214" if reg == "IND" else "0215"))
                try:
                    if sock:
                        sock.sendall(ka)
                except Exception:
                    acc = next((a for a in self.accounts if str(a.get("uid")) == uid), None)
                    if acc:
                        new_sess = self._open_tcp_session(acc)
                        if new_sess:
                            with self.lock:
                                self.sessions[uid] = new_sess
                                self._keepalive_sockets[uid] = new_sess["sock"]
            time.sleep(25)

    def _get_session_for_uid(self, uid: str) -> Optional[dict]:
        with self.lock:
            sess = self.sessions.get(uid)
        if sess and (time.time() - sess.get("login_ts", 0)) < JWT_REFRESH_SECONDS:
            return sess
        acc = next((a for a in self.accounts if str(a.get("uid")) == uid), None)
        if not acc:
            return sess
        refreshed = self._open_tcp_session(acc)
        if refreshed:
            with self.lock:
                self.sessions[uid] = refreshed
                self._keepalive_sockets[uid] = refreshed["sock"]
            return refreshed
        return sess

    def start_spam(self, target_uid: str) -> dict:
        target_uid = str(target_uid).strip()
        if not target_uid.isdigit():
            return {"ok": False, "error": "UID غير صحيح"}

        with self.lock:
            existing = self.jobs.get(target_uid)
            if existing and existing.active:
                return {
                    "ok": True,
                    "status": "already_running",
                    "uid": target_uid,
                    "background": True,
                    "login_done": self.login_done,
                    "online_accounts": len(self.online_uids),
                    "message": f"السبام شغال في الخلفية على {target_uid}",
                }
            job = SpamJob(uid=target_uid)
            self.jobs[target_uid] = job

        self.log(f"تم بدء سبام على ايدي {target_uid}", "success")

        def _squad_worker(slot_idx: int):
            while not job.stop_event.is_set():
                with self.lock:
                    pool = list(self.online_uids)
                if not pool:
                    job.stop_event.wait(1.0)
                    continue
                uid = pool[slot_idx % len(pool)]
                sess = self._get_session_for_uid(uid)
                if not sess:
                    job.stop_event.wait(1.5)
                    continue
                reg = str(sess.get("region") or DEFAULT_REGION).upper()
                key, iv = sess["key"], sess["iv"]
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(6)
                    sock.connect((sess["online_ip"], sess["online_port"]))
                    sock.sendall(build_online_auth_pkt(
                        sess["account_id"], sess["token"], sess["timestamp"], key, iv, reg
                    ))
                    sock.sendall(OpEnSq(key, iv, reg))
                    job.stop_event.wait(0.25)
                    sock.sendall(cHSq(5, int(target_uid), key, iv, reg))
                    job.stop_event.wait(0.25)
                    sock.sendall(SEnd_InV(5, int(target_uid), key, iv, reg))
                    job.stop_event.wait(0.25)
                    sock.sendall(SPamSqForSpm(int(target_uid), key, iv))
                    job.stop_event.wait(0.4)
                    sock.sendall(ExiT(sess["account_id"], key, iv))
                    sock.close()
                    with self.lock:
                        job.squad_packets += 1
                        job.team_invites += 1
                    self.log(f"الحساب {uid} أرسل سبام سكواد ودعوة إلى {target_uid}", "info")
                except Exception:
                    job.stop_event.wait(1.0)
                job.stop_event.wait(0.8)

        def _social_worker(slot_idx: int):
            while not job.stop_event.is_set():
                with self.lock:
                    pool = list(self.online_uids)
                if not pool:
                    job.stop_event.wait(1.5)
                    continue
                uid = pool[slot_idx % len(pool)]
                sess = self._get_session_for_uid(uid)
                if not sess:
                    job.stop_event.wait(2.0)
                    continue
                tok = sess.get("token")
                rel = sess.get("release_version") or DEFAULT_RELEASE_VER
                if tok:
                    if send_visit(target_uid, tok, rel):
                        with self.lock:
                            job.visits += 1
                        self.log(f"الحساب {uid} أرسل زيارة (Visit) إلى {target_uid}", "info")
                    if send_friend_request(target_uid, tok, rel):
                        with self.lock:
                            job.friends += 1
                        self.log(f"الحساب {uid} أرسل طلب صداقة إلى {target_uid}", "info")
                job.stop_event.wait(2.5)

        for i in range(6):
            t = threading.Thread(target=_squad_worker, args=(i,), daemon=True)
            t.start()
            job.threads.append(t)

        for i in range(4):
            t = threading.Thread(target=_social_worker, args=(i,), daemon=True)
            t.start()
            job.threads.append(t)

        return {
            "ok": True,
            "status": "started_in_background",
            "uid": target_uid,
            "background": True,
            "login_done": self.login_done,
            "online_accounts": len(self.online_uids),
            "types": ["squad_spam", "team_invites", "visits", "friend_requests"],
            "message": f"تم بدء سبام على ايدي {target_uid} في الخلفية",
        }

    def stop_spam(self, target_uid: str) -> dict:
        target_uid = str(target_uid).strip()
        with self.lock:
            job = self.jobs.get(target_uid)
            if not job or not job.active:
                return {"ok": False, "uid": target_uid, "message": "لا يوجد سبام نشط لهذا الـ UID"}
            job.active = False
            job.stop_event.set()
            stats = {
                "squad_packets": job.squad_packets,
                "team_invites": job.team_invites,
                "visits": job.visits,
                "friends": job.friends,
            }
        self.log(f"تم إيقاف السبام على ايدي {target_uid}", "warn")
        return {"ok": True, "uid": target_uid, "status": "stopped", "stats": stats}

    def snapshot(self) -> dict:
        with self.lock:
            jobs_out = {}
            for uid, j in self.jobs.items():
                jobs_out[uid] = {
                    "active": j.active,
                    "squad_packets": j.squad_packets,
                    "team_invites": j.team_invites,
                    "visits": j.visits,
                    "friends": j.friends,
                    "uptime_sec": int(time.time() - j.started_at),
                }
            return {
                "login_done": self.login_done,
                "login_progress": self.login_progress,
                "total_accounts": len(self.accounts),
                "online_accounts": len(self.online_uids),
                "jobs": jobs_out,
                "logs": list(self.logs[-80:]),
            }


engine = SpamEngine()
app = Flask(__name__)

DASHBOARD_HTML = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>YAHYADOUOU Dashboard</title>
<style>
:root {
 --bg:#080b18; --panel:#11172a; --panel2:#171e35;
 --blue:#42c8ff; --purple:#9b72ff; --text:#f2f4ff;
 --muted:#8d98b8; --border:rgba(140,160,255,.14);
}
*{box-sizing:border-box}
body{
 margin:0;background:radial-gradient(ellipse at top right,#20204b 0,transparent 40%),var(--bg);
 color:var(--text);font-family:system-ui,Arial,sans-serif;
 min-height:100vh;
}
.layout{display:flex;min-height:100vh}
.sidebar{
 width:245px;padding:28px 18px;background:rgba(13,18,37,.9);
 border-left:1px solid var(--border);flex-shrink:0;
}
.logo{font-size:22px;font-weight:900;letter-spacing:1px;
 background:linear-gradient(90deg,var(--blue),var(--purple));
 -webkit-background-clip:text;color:transparent}
.sub{color:var(--muted);font-size:12px;margin-top:5px}
.nav{margin-top:42px}
.nav div{padding:14px;margin:8px 0;border-radius:12px;color:var(--muted)}
.nav .active{background:linear-gradient(100deg,#293d70,#38265e);color:white}
.main{padding:30px;width:100%;max-width:1400px;margin:auto}
.top{display:flex;justify-content:space-between;align-items:center;gap:15px;flex-wrap:wrap}
h1{font-size:25px;margin:0}
.subtitle{color:var(--muted);font-size:13px;margin-top:7px}
button{border:1px solid var(--border);background:var(--panel2);
 color:white;padding:10px 16px;border-radius:10px;cursor:pointer}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-top:28px}
.card{background:linear-gradient(145deg,rgba(25,34,62,.96),rgba(15,21,40,.96));
 border:1px solid var(--border);border-radius:18px;padding:21px;
 box-shadow:0 12px 35px #0003}
.card small{color:var(--muted)}
.value{font-size:29px;font-weight:800;margin-top:12px}
.blue{color:var(--blue)} .purple{color:var(--purple)}
.section{margin-top:22px}
.section h3{font-size:16px;margin:0 0 14px}
.status{display:inline-flex;align-items:center;gap:8px;
 background:#172b32;color:#71f5c0;padding:8px 13px;border-radius:30px;font-size:12px}
.dot{width:8px;height:8px;border-radius:50%;background:#53e6ad}
pre{white-space:pre-wrap;overflow:auto;direction:ltr;text-align:left;
 background:#080d1b;color:#a9d8ff;border:1px solid var(--border);
 border-radius:14px;padding:18px;min-height:230px;max-height:390px;font-size:12px}
.footer{color:var(--muted);font-size:11px;text-align:center;margin-top:25px}
body.light{--bg:#edf1ff;--panel:#fff;--panel2:#e4e9fa;--text:#17203a;--muted:#596783;--border:#d6def4}
body.light .sidebar{background:#fff}
body.light .card{background:#fff}
body.light pre{background:#11172a;color:#b8dcff}
@media(max-width:760px){
 .sidebar{width:75px;padding:20px 8px}
 .logo{font-size:12px;overflow-wrap:anywhere}
 .sub,.nav span{display:none}
 .nav div{text-align:center;font-size:19px;padding:13px 5px}
 .main{padding:20px 13px}
 .grid{grid-template-columns:1fr}
 h1{font-size:21px}
}
</style>
</head>
<body>
<div class="layout">
 <aside class="sidebar">
  <div class="logo">YAHYADOUOU</div>
  <div class="sub">CONTROL CENTER</div>
  <div class="nav">
   <div class="active">▦ <span>الرئيسية</span></div>
   <div>◉ <span>حالة الخدمة</span></div>
   <div>▤ <span>السجلات</span></div>
  </div>
 </aside>
 <main class="main">
  <header class="top">
   <div>
    <h1>لوحة التحكم</h1>
    <div class="subtitle">مرحبا بك في YAHYADOUOU Control Center</div>
   </div>
   <div>
    <span class="status"><i class="dot"></i> مراقبة مباشرة</span>
    <button onclick="document.body.classList.toggle('light')">☼ الثيم</button>
   </div>
  </header>
  <section class="grid">
   <div class="card"><small>حالة تسجيل الدخول</small><div class="value blue" id="login">--</div></div>
   <div class="card"><small>الحسابات المتصلة</small><div class="value purple" id="online">0</div></div>
   <div class="card"><small>إجمالي الحسابات</small><div class="value blue" id="total">0</div></div>
  </section>
  <section class="card section">
   <h3>حالة المهام</h3>
   <div class="value purple" id="jobs">0</div>
   <small>المهام المسجلة حالياً</small>
  </section>
  <section class="section">
   <h3>سجل النظام المباشر</h3>
   <pre id="logs">جاري الاتصال...</pre>
  </section>
  <div class="footer">YAHYADOUOU • Dashboard</div>
 </main>
</div>
<script>
async function refresh(){
 try{
  const r=await fetch('/status',{cache:'no-store'});
  if(!r.ok) throw new Error('HTTP '+r.status);
  const d=await r.json();
  document.getElementById('login').textContent=d.login_progress ?? 'Unknown';
  document.getElementById('online').textContent=d.online_accounts ?? 0;
  document.getElementById('total').textContent=d.total_accounts ?? 0;
  document.getElementById('jobs').textContent=Object.keys(d.jobs||{}).length;
  const lines=(d.logs||[]).map(x=>'['+(x.ts||'')+'] '+(x.msg||'')).join('\\n');
  document.getElementById('logs').textContent=lines||'لا توجد سجلات بعد';
 }catch(e){
  document.getElementById('logs').textContent='تعذر الاتصال بالخدمة: '+e.message;
 }
}
refresh();
setInterval(refresh,3000);
</script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(DASHBOARD_HTML)


@app.route("/status")
def status():
    return jsonify(engine.snapshot())


@app.route("/spam")
def spam():
    uid = request.args.get("UID") or request.args.get("uid") or ""
    res = engine.start_spam(uid)
    return jsonify(res), (200 if res.get("ok") else 400)


@app.route("/stop")
def stop():
    uid = request.args.get("UID") or request.args.get("uid") or ""
    res = engine.stop_spam(uid)
    return jsonify(res), (200 if res.get("ok") else 400)


if __name__ == "__main__":
    engine.start_background_login()
    app.run(host=WEB_HOST, port=WEB_PORT, threaded=True)
