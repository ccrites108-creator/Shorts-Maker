"""
Shorts Maker - TikTok stats from Windsor.ai.

If your TikTok account is connected in Windsor.ai (the "TikTok Organic" connector), the growth agents can read
your real numbers instead of you typing them in: views and new followers for each posted video, and the
account's follower count (TikTok Shop opens up at 1,000 followers).

Your Windsor API key is on https://onboard.windsor.ai/app/data-preview (or the account page). It stays on
this computer, in your settings.

License: MIT (see LICENSE)
"""

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

API_BASE = os.environ.get("WINDSOR_API_BASE", "https://connectors.windsor.ai").rstrip("/")
CONNECTOR = "tiktok_organic"
SHOP_GOAL = 1000   # followers TikTok asks for before TikTok Shop selling opens up
VIDEO_FIELDS = ["account_id", "video_id", "video_caption", "video_create_datetime", "video_views_count",
                "video_new_followers", "video_likes", "video_share_url"]
ACCOUNT_FIELDS = ["account_id", "username", "total_followers_count"]


class WindsorError(Exception):
    pass


def _get(key, fields, date_preset):
    q = urllib.parse.urlencode({"api_key": key, "fields": ",".join(fields), "date_preset": date_preset})
    req = urllib.request.Request(f"{API_BASE}/{CONNECTOR}?{q}", headers={"User-Agent": "ShortsMaker"})
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as err:
        if err.code in (401, 403):
            raise WindsorError("Windsor.ai didn't accept the API key. Check it in Settings.")
        raise WindsorError(f"Windsor.ai returned an error ({err.code}).")
    except (OSError, ValueError) as err:
        raise WindsorError(f"Couldn't reach Windsor.ai ({err}).")
    if isinstance(data, dict) and data.get("error"):
        raise WindsorError(f"Windsor.ai said: {data.get('error')}")
    rows = data.get("data") if isinstance(data, dict) else data
    return rows if isinstance(rows, list) else []


def handle(text):
    """'@Found It First' -> 'founditfirst', so account names compare loosely."""
    return re.sub(r"[^a-z0-9_.]", "", str(text or "").lower().lstrip("@"))


def fetch(key):
    """{'videos': [...], 'accounts': {handle: followers}} for the last 90 days."""
    if not key:
        raise WindsorError("Add your Windsor.ai API key in Settings first.")
    accounts, names = {}, {}
    for r in _get(key, ACCOUNT_FIELDS, "last_3dT"):
        user = handle(r.get("username"))
        if user:
            names[str(r.get("account_id"))] = user   # Windsor's account_id is an internal code, not the @name
        if r.get("total_followers_count") is not None:
            accounts[user or handle(r.get("account_id"))] = max(accounts.get(user, 0), int(r["total_followers_count"]))
    videos = []
    for r in _get(key, VIDEO_FIELDS, "last_90dT"):
        if not r.get("video_id"):
            continue
        videos.append({"id": str(r["video_id"]), "account": names.get(str(r.get("account_id")), ""),
                       "caption": r.get("video_caption") or "", "created": r.get("video_create_datetime") or "",
                       "views": int(r.get("video_views_count") or 0), "followers": int(r.get("video_new_followers") or 0),
                       "likes": int(r.get("video_likes") or 0), "url": r.get("video_share_url") or ""})
    return {"videos": videos, "accounts": accounts}


def _words(text):
    text = re.sub(r"#\w+", " ", str(text or "").lower())
    return [w for w in re.findall(r"[a-z0-9']+", text) if len(w) > 2]


def match_score(made, video):
    """How sure we are that a TikTok video is this finished video (0..1), from the caption and title words."""
    theirs = set(_words(video["caption"]))
    if not theirs:
        return 0.0
    best = 0.0
    for text in (made.get("caption"), made.get("title")):
        ours = _words(text)
        if len(ours) >= 3:
            best = max(best, sum(w in theirs for w in ours) / len(ours))
    return best


def match_videos(made_list, videos, account=""):
    """Pairs (made entry, TikTok video) that clearly belong together. Each TikTok video is used once."""
    acct = handle(account)
    pool = [v for v in videos if not acct or not v["account"] or v["account"] == acct]
    pairs, used = [], set()
    for m in made_list:
        scored = sorted(((match_score(m, v), v) for v in pool if v["id"] not in used), key=lambda x: -x[0])
        if scored and scored[0][0] >= 0.6:
            used.add(scored[0][1]["id"])
            pairs.append((m, scored[0][1]))
    return pairs
