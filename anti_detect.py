# -*- coding: utf-8 -*-
"""
Anti-Detection Module for SheerID Verification Tools
Shared module for better anti-fraud bypass
"""

import random
import hashlib
import time
import uuid
import base64
import json

# ============ CHROME IMPERSONATION VERSIONS ============
CHROME_VERSIONS = [
    "chrome131", "chrome130", "chrome124", "chrome123",
    "chrome120", "chrome119", "chrome116", "chrome110",
    "chrome107", "chrome104", "chrome101", "chrome100", "chrome99",
]

IMPERSONATE_OPTIONS = {
    "chrome": ["chrome131", "chrome130", "chrome124", "chrome120"],
    "edge": ["edge131", "edge127", "edge101"],
    "safari": ["safari18", "safari17_2_ios", "safari17_0"],
}

DEFAULT_IMPERSONATE = "chrome131"

# ============ USER AGENTS ============
USER_AGENTS_CHROME = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
]

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
]

RESOLUTIONS = [
    "1920x1080", "1366x768", "1536x864", "1440x900", "1280x720",
    "2560x1440", "1600x900", "1680x1050", "1280x800", "1024x768"
]

TIMEZONES = [-8, -7, -6, -5, -4, -3, 0, 1, 2, 3, 5.5, 8, 9, 10]

LANGUAGES = [
    "en-US,en;q=0.9",
    "en-US,en;q=0.9,es;q=0.8",
    "en-GB,en;q=0.9",
    "en-CA,en;q=0.9",
    "en-AU,en;q=0.9",
]

PLATFORMS = [
    ("Windows", '"Windows"', '"Chromium";v="131", "Google Chrome";v="131", "Not_A Brand";v="24"'),
    ("Windows", '"Windows"', '"Chromium";v="130", "Google Chrome";v="130", "Not_A Brand";v="24"'),
    ("macOS", '"macOS"', '"Chromium";v="131", "Google Chrome";v="131", "Not_A Brand";v="24"'),
    ("Linux", '"Linux"', '"Chromium";v="131", "Google Chrome";v="131", "Not_A Brand";v="24"'),
]


def get_random_user_agent():
    return random.choice(USER_AGENTS)


def get_fingerprint():
    components = [
        str(int(time.time() * 1000)), str(random.random()),
        random.choice(RESOLUTIONS), str(random.choice(TIMEZONES)),
        random.choice(LANGUAGES).split(",")[0],
        random.choice(["Win32", "MacIntel", "Linux x86_64"]),
        str(random.randint(2, 16)), str(random.randint(4, 32)),
        str(uuid.uuid4()),
    ]
    return hashlib.md5("|".join(components).encode()).hexdigest()


def generate_newrelic_headers():
    trace_id = uuid.uuid4().hex + uuid.uuid4().hex[:8]
    trace_id = trace_id[:32]
    span_id = uuid.uuid4().hex[:16]
    timestamp = int(time.time() * 1000)
    
    payload = {
        "v": [0, 1],
        "d": {
            "ty": "Browser",
            "ac": "364029",
            "ap": "134291347",
            "id": span_id,
            "tr": trace_id,
            "ti": timestamp
        }
    }
    
    return {
        "newrelic": base64.b64encode(json.dumps(payload).encode()).decode(),
        "traceparent": f"00-{trace_id}-{span_id}-01",
        "tracestate": f"364029@nr=0-1-364029-134291347-{span_id}----{timestamp}"
    }


def get_headers(for_sheerid=True):
    ua = get_random_user_agent()
    platform = random.choice(PLATFORMS)
    language = random.choice(LANGUAGES)
    
    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": language,
        "cache-control": "no-cache",
        "pragma": "no-cache",
        "sec-ch-ua": platform[2],
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": platform[1],
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": ua,
    }
    
    if for_sheerid:
        nr_headers = generate_newrelic_headers()
        headers.update({
            "content-type": "application/json",
            "clientversion": "2.158.0",
            "clientname": "jslib",
            "origin": "https://services.sheerid.com",
            "referer": "https://services.sheerid.com/",
            **nr_headers
        })
    
    return headers


def random_delay(min_ms=300, max_ms=1200):
    delay = random.randint(min_ms, max_ms) / 1000
    delay += random.uniform(0, 0.15)
    time.sleep(delay)


def get_random_impersonate(browser_type=None):
    if browser_type and browser_type in IMPERSONATE_OPTIONS:
        return random.choice(IMPERSONATE_OPTIONS[browser_type])
    weights = [0.75, 0.15, 0.10]
    browser = random.choices(["chrome", "edge", "safari"], weights=weights)[0]
    return random.choice(IMPERSONATE_OPTIONS[browser])


def get_matched_ua_for_impersonate(impersonate=None):
    imp = impersonate or DEFAULT_IMPERSONATE
    version = imp.replace("chrome", "").replace("edge", "").replace("safari", "")
    for ua in USER_AGENTS_CHROME:
        if f"Chrome/{version}." in ua:
            return ua
    return USER_AGENTS_CHROME[0]


def create_session(proxy=None, impersonate=None):
    imp_version = impersonate or DEFAULT_IMPERSONATE
    
    # Try curl_cffi first (BEST - TLS fingerprint spoofing)
    try:
        from curl_cffi import requests as curl_requests
        try:
            session = curl_requests.Session(impersonate=imp_version)
            print(f"[Anti-Detect] ✅ curl_cffi + {imp_version} impersonation")
            return session, "curl_cffi", imp_version
        except Exception:
            for fallback in ["chrome120", "chrome110", "chrome100"]:
                try:
                    session = curl_requests.Session(impersonate=fallback)
                    print(f"[Anti-Detect] ✅ curl_cffi + {fallback} (fallback)")
                    return session, "curl_cffi", fallback
                except:
                    continue
            session = curl_requests.Session()
            print("[Anti-Detect] ⚠️  curl_cffi loaded but no impersonation")
            return session, "curl_cffi", None
    except ImportError:
        print("[Anti-Detect] ❌ curl_cffi not installed! pip install curl_cffi")
    
    # Fallback to requests
    import requests
    session = requests.Session()
    print("[Anti-Detect] ❌ Using requests (HIGH detection risk!)")
    return session, "requests", None


def warm_session(session, headers=None):
    base_url = "https://services.sheerid.com"
    hdrs = headers or get_headers(for_sheerid=True)
    try:
        session.get(f"{base_url}/rest/v2/config", headers=hdrs, timeout=10)
        random_delay(300, 600)
    except:
        pass
    return session


def make_request(session, method, url, impersonate=None, **kwargs):
    imp = impersonate or DEFAULT_IMPERSONATE
    session_type = type(session).__module__
    if "curl_cffi" in session_type:
        try:
            return session.request(method, url, impersonate=imp, **kwargs)
        except TypeError:
            return session.request(method, url, **kwargs)
    else:
        return session.request(method, url, **kwargs)
