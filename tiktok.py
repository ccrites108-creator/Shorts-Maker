"""
Shorts Maker - sending finished videos to your TikTok drafts.

Uses TikTok's official Content Posting API in "upload" mode: the video lands in your TikTok inbox as a draft,
TikTok sends you a notification, and you open it, paste the caption and tap Post. (TikTok only lets apps post
publicly by themselves after a review that personal tools don't pass, so this is the free, allowed route.)

One-time setup (free): make an app at developers.tiktok.com, add "Login Kit" (Desktop) and "Content Posting
API", turn on the video.upload scope, add the redirect URI shown on the Settings page, then paste the app's
Client key and Client secret into Settings. Each Agent Town district can connect its own TikTok account.

License: MIT (see LICENSE)
"""

import hashlib
import json
import os
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request

AUTH_URL = os.environ.get("TIKTOK_AUTH_URL", "https://www.tiktok.com/v2/auth/authorize/")
API_BASE = os.environ.get("TIKTOK_API_BASE", "https://open.tiktokapis.com").rstrip("/")
SCOPES = "user.info.basic,video.upload"
CHUNK = 10_000_000            # TikTok wants chunks of 5 to 64 MB; the last one may be bigger
SMALL = 5 * 1024 * 1024       # files under 5 MB go up in one piece


class TikTokError(Exception):
    pass


def redirect_uri(port):
    return f"http://localhost:{port}/tiktok/callback/"

# --------------------------------------------------------------------------- signing in (OAuth with PKCE)


def new_pkce():
    """(code_verifier, code_challenge). TikTok's desktop flow uses a hex-encoded SHA-256 challenge."""
    verifier = secrets.token_urlsafe(48)[:64]
    return verifier, hashlib.sha256(verifier.encode()).hexdigest()


def authorize_url(client_key, port, state, challenge):
    q = {"client_key": client_key, "scope": SCOPES, "response_type": "code", "redirect_uri": redirect_uri(port),
         "state": state, "code_challenge": challenge, "code_challenge_method": "S256"}
    return AUTH_URL + "?" + urllib.parse.urlencode(q)


def _post_form(path, fields):
    req = urllib.request.Request(API_BASE + path, data=urllib.parse.urlencode(fields).encode(), method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
    except urllib.error.HTTPError as err:
        try:
            data = json.loads(err.read())
        except Exception:
            raise TikTokError(f"TikTok returned an error ({err.code}).")
    except OSError as err:
        raise TikTokError(f"Couldn't reach TikTok ({err}).")
    if data.get("error") and not data.get("access_token"):
        raise TikTokError(f"TikTok said: {data.get('error_description') or data.get('error')}")
    return data


def _account(data, now=None):
    now = now or time.time()
    return {"open_id": data.get("open_id", ""), "access_token": data["access_token"],
            "refresh_token": data.get("refresh_token", ""), "scope": data.get("scope", ""),
            "expires_at": now + int(data.get("expires_in") or 7200),
            "refresh_expires_at": now + int(data.get("refresh_expires_in") or 180 * 86400)}


def exchange_code(client_key, client_secret, code, port, verifier):
    data = _post_form("/v2/oauth/token/", {"client_key": client_key, "client_secret": client_secret, "code": code,
                                           "grant_type": "authorization_code", "redirect_uri": redirect_uri(port),
                                           "code_verifier": verifier})
    return _account(data)


def refresh(client_key, client_secret, account):
    data = _post_form("/v2/oauth/token/", {"client_key": client_key, "client_secret": client_secret,
                                           "grant_type": "refresh_token", "refresh_token": account["refresh_token"]})
    fresh = _account(data)
    for k in ("display_name", "avatar_url"):
        if account.get(k):
            fresh[k] = account[k]
    return fresh


def needs_refresh(account, now=None):
    return (now or time.time()) > account.get("expires_at", 0) - 300


def user_info(access_token):
    """The account's display name (shown in the town). Best effort."""
    req = urllib.request.Request(API_BASE + "/v2/user/info/?fields=open_id,display_name,avatar_url",
                                 headers={"Authorization": f"Bearer {access_token}"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return (json.loads(resp.read()).get("data") or {}).get("user") or {}
    except Exception:
        return {}

# --------------------------------------------------------------------------- uploading


def chunk_plan(size):
    """(chunk_size, total_chunk_count) following TikTok's rules."""
    if size < SMALL:
        return size, 1
    if size <= 64 * 1024 * 1024:
        chunk = min(CHUNK, size)
    else:
        chunk = CHUNK
    return chunk, max(1, size // chunk)


def _json(method, path, token, body):
    req = urllib.request.Request(API_BASE + path, data=json.dumps(body).encode(), method=method,
                                 headers={"Authorization": f"Bearer {token}",
                                          "Content-Type": "application/json; charset=UTF-8"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read())
    except urllib.error.HTTPError as err:
        try:
            data = json.loads(err.read())
        except Exception:
            raise TikTokError(f"TikTok returned an error ({err.code}).")
    except OSError as err:
        raise TikTokError(f"Couldn't reach TikTok ({err}).")
    code = (data.get("error") or {}).get("code", "ok")
    if code != "ok":
        friendly = {
            "spam_risk_too_many_pending_share": "TikTok allows 5 waiting drafts a day. Post or delete some in the "
                                                "TikTok app, then it will try again.",
            "access_token_invalid": "The TikTok sign-in expired. Connect the account again in Agent Town.",
            "scope_not_authorized": "The TikTok app doesn't have the video.upload permission. Turn it on at "
                                    "developers.tiktok.com and connect again.",
            "spam_risk_user_banned_from_posting": "TikTok has blocked this account from posting for now.",
            "rate_limit_exceeded": "TikTok says slow down. It will try again in a few minutes.",
        }.get(code)
        raise TikTokError(friendly or f"TikTok said: {(data.get('error') or {}).get('message') or code}")
    return data.get("data") or {}


def upload_to_drafts(access_token, path):
    """Send a video file to the account's TikTok inbox. Returns TikTok's publish_id."""
    size = os.path.getsize(path)
    chunk, count = chunk_plan(size)
    data = _json("POST", "/v2/post/publish/inbox/video/init/", access_token,
                 {"source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk,
                                  "total_chunk_count": count}})
    url = data.get("upload_url")
    if not url:
        raise TikTokError("TikTok didn't give an upload address.")
    with open(path, "rb") as f:
        for n in range(count):
            start = n * chunk
            end = size - 1 if n == count - 1 else start + chunk - 1   # the last chunk takes the leftover bytes
            f.seek(start)
            body = f.read(end - start + 1)
            req = urllib.request.Request(url, data=body, method="PUT", headers={
                "Content-Type": "video/mp4", "Content-Length": str(len(body)),
                "Content-Range": f"bytes {start}-{end}/{size}"})
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(req, timeout=300) as resp:
                        status = resp.status
                    break
                except urllib.error.HTTPError as err:
                    if err.code >= 500 and attempt < 2:
                        time.sleep(3)
                        continue
                    raise TikTokError(f"TikTok didn't accept the upload ({err.code}).")
                except OSError as err:
                    if attempt < 2:
                        time.sleep(3)
                        continue
                    raise TikTokError(f"The upload to TikTok was interrupted ({err}).")
            if status not in (200, 201, 206):
                raise TikTokError(f"TikTok didn't accept the upload ({status}).")
    return data.get("publish_id", "")

# --------------------------------------------------------------------------- saved accounts (on this computer)


def accounts_path(settings_dir):
    return os.path.join(settings_dir, "tiktok_accounts.json")


def load_accounts(settings_dir):
    try:
        with open(accounts_path(settings_dir), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_accounts(settings_dir, accounts):
    os.makedirs(settings_dir, exist_ok=True)
    path = accounts_path(settings_dir)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(accounts, f, indent=1)
    os.replace(path + ".tmp", path)
    try:
        os.chmod(path, 0o600)   # sign-in tokens: readable by you only
    except OSError:
        pass
