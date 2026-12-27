"""Official APIs: Pinterest API v5 and Meta Graph API (Facebook Page + Instagram).
Secrets come from environment variables (GitHub Actions secrets)."""
import os
import time

import requests

TIMEOUT = 30
REQUIRED = {
    "pinterest": ["PINTEREST_BOARD_ID"],
    "facebook": ["FB_PAGE_ID", "FB_PAGE_TOKEN"],
    "instagram": ["IG_USER_ID", "FB_PAGE_TOKEN"],
}


def env(name):
    return os.environ.get(name, "").strip()


def configured(platform):
    ok = all(env(n) for n in REQUIRED[platform])
    if platform == "pinterest":
        ok = ok and bool(env("PINTEREST_ACCESS_TOKEN") or (
            env("PINTEREST_REFRESH_TOKEN") and env("PINTEREST_APP_ID") and env("PINTEREST_APP_SECRET")))
    return ok


def _call(method, url, what, **kw):
    """HTTP call whose errors never echo the request URL (it may carry a token)."""
    try:
        r = requests.request(method, url, timeout=TIMEOUT, **kw)
    except requests.RequestException as e:
        raise RuntimeError(f"{what}: network error ({type(e).__name__})") from None
    if r.status_code >= 400:
        raise RuntimeError(f"{what}: HTTP {r.status_code}: {r.text[:400]}")
    return r.json()


# ---------- Pinterest ----------

def _pinterest_token():
    if env("PINTEREST_REFRESH_TOKEN"):
        data = _call("POST", "https://api.pinterest.com/v5/oauth/token", "Pinterest token refresh",
                     auth=(env("PINTEREST_APP_ID"), env("PINTEREST_APP_SECRET")),
                     data={"grant_type": "refresh_token", "refresh_token": env("PINTEREST_REFRESH_TOKEN")})
        return data["access_token"]
    return env("PINTEREST_ACCESS_TOKEN")


def post_pinterest(text, link, image_url):
    body = {"board_id": env("PINTEREST_BOARD_ID"), "link": link,
            "media_source": {"source_type": "image_url", "url": image_url}, **text}
    data = _call("POST", "https://api.pinterest.com/v5/pins", "Pinterest pin",
                 headers={"Authorization": f"Bearer {_pinterest_token()}"}, json=body)
    return data.get("id")


# ---------- Facebook Page ----------

def _graph(cfg, path):
    return f"https://graph.facebook.com/{cfg.get('graph_api_version', 'v23.0')}/{path}"


def post_facebook(message, link, cfg):
    data = _call("POST", _graph(cfg, f"{env('FB_PAGE_ID')}/feed"), "Facebook post",
                 data={"message": message, "link": link, "access_token": env("FB_PAGE_TOKEN")})
    return data.get("id")


def check(cfg):
    """Read-only test of each configured platform. Posts nothing."""
    results = {}
    if configured("facebook"):
        try:
            d = _call("GET", _graph(cfg, env("FB_PAGE_ID")), "Facebook Page",
                      params={"fields": "name", "access_token": env("FB_PAGE_TOKEN")})
            results["facebook"] = f"OK: Page '{d.get('name')}'"
        except Exception as e:
            results["facebook"] = f"FAILED: {e}"
    if configured("instagram"):
        try:
            d = _call("GET", _graph(cfg, env("IG_USER_ID")), "Instagram account",
                      params={"fields": "username", "access_token": env("FB_PAGE_TOKEN")})
            results["instagram"] = f"OK: @{d.get('username')}"
        except Exception as e:
            results["instagram"] = f"FAILED: {e}"
    if configured("pinterest"):
        try:
            d = _call("GET", f"https://api.pinterest.com/v5/boards/{env('PINTEREST_BOARD_ID')}",
                      "Pinterest board", headers={"Authorization": f"Bearer {_pinterest_token()}"})
            results["pinterest"] = f"OK: board '{d.get('name')}'"
        except Exception as e:
            results["pinterest"] = f"FAILED: {e}"
    for name in REQUIRED:
        results.setdefault(name, "not set up yet")
    return results


# ---------- Instagram (Business/Creator account linked to the Page) ----------

def post_instagram(caption, image_url, cfg):
    token, ig = env("FB_PAGE_TOKEN"), env("IG_USER_ID")
    container = _call("POST", _graph(cfg, f"{ig}/media"), "Instagram upload",
                      data={"image_url": image_url, "caption": caption, "access_token": token})["id"]
    for _ in range(20):
        status = _call("GET", _graph(cfg, container), "Instagram status",
                       params={"fields": "status_code", "access_token": token}).get("status_code")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing ended with {status}")
        time.sleep(3)
    # Instagram can answer "media is not ready" (code 9007) even after FINISHED: wait and retry.
    for attempt in range(6):
        try:
            data = _call("POST", _graph(cfg, f"{ig}/media_publish"), "Instagram publish",
                         data={"creation_id": container, "access_token": token})
            return data.get("id")
        except RuntimeError as e:
            if '"code":9007' not in str(e) or attempt == 5:
                raise
            time.sleep(10)
