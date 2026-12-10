"""
Shorts Maker - Agent Town.

The town is split into districts. Each district has a crew of agents that run the video pipeline from start
to finish on their own: a scout finds the next idea or product, a writer writes the script, a director
records the voice and finds the pictures, an editor cuts the video, and a publisher writes the caption and
puts the video in the posting queue.

This file holds the plain data and the bookkeeping (orders, autopilot, daily limits, the activity log).
The agents' actual work is the normal Shorts Maker pipeline; app.py runs it in a background thread.
Nothing in here talks to the network, so it is easy to test.

License: MIT (see LICENSE)
"""

import json
import os
import re
import threading
import time
import uuid

# --------------------------------------------------------------------------- the districts and their crews

ROLES = [
    # key, name shown in the town, what they do
    ("scout", "Scout", "Finds the next idea or product"),
    ("writer", "Writer", "Writes the script"),
    ("director", "Director", "Records the voice and finds the pictures"),
    ("editor", "Editor", "Adds captions and cuts the video"),
    ("publisher", "Publisher", "Writes the caption and queues it for posting"),
    ("grower", "Growth", "Grows the account: posting times, pinned comments, Part 2s of hits"),
]

DISTRICTS = {
    "whatif": {"name": "What If Studio", "tagline": "Imagines big changes and turns them into stories",
               "agents": ["Nova", "Quill", "Rex", "Echo", "Pip", "Vega"]},
    "shop": {"name": "TikTok Shop Market", "tagline": "Turns your products into sales videos",
             "agents": ["Scout", "Penny", "Lumen", "Cutter", "Dash", "Blaze"]},
}

DEFAULTS = {
    "whatif": {"autopilot": False, "per_day": 3, "niche": "science, space and history", "seconds": 45,
               "account": "", "post_times": "11:00, 15:00, 19:00", "ugc": "off",
               "auto_send": True},
    "shop": {"autopilot": False, "per_day": 3, "seconds": 30, "account": "", "post_times": "12:00, 17:00, 20:00",
             "ugc": "off", "auto_send": True},
}

PINNED_PROMPT = """You grow TikTok accounts. Write ONE pinned comment for this video that makes viewers reply and follow.

Video: {title}
Account type: {kind}

It must be a short, specific question or a fun choice (A or B?), under 20 words, then a short reason to follow.
No hashtags. No fake claims. Return ONLY valid JSON: {{"comment": "..."}}"""

PINNED_FALLBACK = {
    "whatif": "Would you want to live in that world? Yes or no, tell me why. Follow for a new What if every day.",
    "shop": "Would you use this at home, at work or on the go? Follow for more useful finds.",
}

MAX_PER_DAY = 12

IDEA_PROMPT = """You come up with ideas for viral "What if...?" short videos.

Niche: {niche}
Do not repeat any of these earlier ideas:
{avoid}

Write {count} new ideas. Each is one question that starts with "What if", under 15 words, concrete and
surprising, and something real science or history can answer.

Return ONLY valid JSON: {{"ideas": ["What if ...?", "What if ...?"]}}"""


def role_for(message):
    """Which agent is busy, judging from a pipeline progress message."""
    m = (message or "").lower()
    if re.search(r"growth|posting time|pinned|part 2", m):
        return "grower"
    if re.search(r"idea|scouting|picking the next", m):
        return "scout"
    if re.search(r"script|writing|hook", m):
        return "writer"
    if re.search(r"voice|footage|painting|picture|image|visual", m):
        return "director"
    if re.search(r"caption|assembl|putting the scenes|joining|together", m):
        return "editor"
    if re.search(r"done|caption ready|queued", m):
        return "publisher"
    return "writer"


def clean_ideas(data, avoid=()):
    """Tidy the model's idea list: real 'What if' questions, no repeats."""
    raw = data.get("ideas") if isinstance(data, dict) else data
    if not isinstance(raw, list):
        raw = next((v for v in (data or {}).values() if isinstance(v, list)), []) if isinstance(data, dict) else []
    seen = {a.lower().strip(" ?") for a in avoid}
    out = []
    for x in raw:
        if isinstance(x, dict):
            x = x.get("idea") or x.get("text") or x.get("question") or ""
        text = " ".join(str(x).split()).strip().strip('"')
        if not text:
            continue
        if not text.lower().startswith("what if"):
            text = "What if " + text[0].lower() + text[1:]
        if not text.endswith("?"):
            text = text.rstrip(".!") + "?"
        key = text.lower().strip(" ?")
        if key not in seen and 4 <= len(text.split()) <= 25:
            seen.add(key)
            out.append(text[:140])
    return out

def parse_times(text):
    """'11:00, 3pm, 19:30' -> ['11:00', '15:00', '19:30'] (sorted, at most 6)."""
    out = set()
    for part in re.split(r"[,;\s]+", str(text or "")):
        m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", part.strip().lower())
        if not m:
            continue
        h, mnt, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
        if ap == "pm" and h < 12:
            h += 12
        if ap == "am" and h == 12:
            h = 0
        if 0 <= h < 24 and 0 <= mnt < 60:
            out.add(f"{h:02d}:{mnt:02d}")
    return sorted(out)[:6]


def median(values):
    v = sorted(values)
    if not v:
        return 0
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


# --------------------------------------------------------------------------- the town's saved state


class Town:
    """Orders, settings and the activity log, saved to town.json. Safe to use from several threads."""

    def __init__(self, settings_dir):
        self.path = os.path.join(settings_dir, "town.json")
        self.lock = threading.RLock()
        self.data = self._load()
        self.live = {"district": None, "role": None, "message": "", "pct": 0, "order": None}

    # ---- saving and loading
    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}
        data = data if isinstance(data, dict) else {}
        settings = data.get("settings") if isinstance(data.get("settings"), dict) else {}
        for key, base in DEFAULTS.items():
            settings[key] = dict(base, **{k: v for k, v in (settings.get(key) or {}).items() if k in base})
        data["settings"] = settings
        for key in ("queue", "log", "ideas_used", "made"):
            data[key] = data.get(key) if isinstance(data.get(key), list) else []
        data["made"] = [m for m in data["made"] if isinstance(m, dict) and m.get("name")]
        for m in data["made"]:   # entries saved by an older version
            m["stats"] = m.get("stats") if isinstance(m.get("stats"), dict) else {}
            m.setdefault("status", "ready")
            m.setdefault("pinned", "")
            m.setdefault("post_at", None)
            m.setdefault("order", {})
            m.setdefault("label", m.get("title", ""))
            m.setdefault("title", m["name"])
        data["today"] = data.get("today") if isinstance(data.get("today"), dict) else {}
        data["shop_cursor"] = int(data.get("shop_cursor") or 0)
        return data

    def save(self):
        with self.lock:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=1)
            os.replace(self.path + ".tmp", self.path)

    # ---- settings
    def update_settings(self, district, changes):
        if district not in DISTRICTS:
            raise ValueError("unknown district")
        with self.lock:
            s = self.data["settings"][district]
            if "autopilot" in changes:
                s["autopilot"] = bool(changes["autopilot"])
            if "per_day" in changes:
                try:
                    s["per_day"] = max(1, min(MAX_PER_DAY, int(changes["per_day"])))
                except (TypeError, ValueError):
                    pass
            if "seconds" in changes:
                try:
                    s["seconds"] = max(30, min(90, int(changes["seconds"])))
                except (TypeError, ValueError):
                    pass
            if "auto_send" in changes:
                s["auto_send"] = bool(changes["auto_send"])
            if changes.get("ugc") in ("off", "free", "higgsfield"):
                s["ugc"] = changes["ugc"]
            if "account" in changes:
                handle = re.sub(r"[^A-Za-z0-9._]", "", str(changes["account"]))[:24]
                s["account"] = "@" + handle if handle else ""
            if "post_times" in changes:
                s["post_times"] = ", ".join(parse_times(changes["post_times"])) or DEFAULTS[district]["post_times"]
            if "niche" in changes and district == "whatif":
                s["niche"] = " ".join(str(changes["niche"]).split())[:120] or DEFAULTS["whatif"]["niche"]
            self.save()
            return dict(s)

    # ---- daily limits
    def _day(self):
        return time.strftime("%Y-%m-%d")

    def made_today(self, district):
        with self.lock:
            today = self.data["today"]
            if today.get("date") != self._day():
                return 0
            return int(today.get(district, 0))

    def count_made(self, district):
        with self.lock:
            today = self.data["today"]
            if today.get("date") != self._day():
                self.data["today"] = today = {"date": self._day()}
            today[district] = int(today.get(district, 0)) + 1
            self.save()

    def room_today(self, district):
        return self.made_today(district) < self.data["settings"][district]["per_day"]

    # ---- orders (work waiting for the agents)
    def add_order(self, district, **fields):
        if district not in DISTRICTS:
            raise ValueError("unknown district")
        order = {"id": uuid.uuid4().hex[:8], "district": district, "created": time.time(), **fields}
        with self.lock:
            self.data["queue"].append(order)
            self.data["queue"] = self.data["queue"][-40:]
            self.save()
        return order

    def next_order(self):
        """The oldest waiting order, taken off the queue. Your orders go first, then Part 2s the growth agent asked for."""
        with self.lock:
            q = self.data["queue"]
            if not q:
                return None
            pick = next((o for o in q if o.get("by") == "you"), None) or next((o for o in q if o.get("by") == "growth"), q[0])
            q.remove(pick)
            self.save()
            return pick

    def remove_order(self, order_id):
        with self.lock:
            self.data["queue"] = [o for o in self.data["queue"] if o.get("id") != order_id]
            self.save()

    def waiting(self, district):
        return [o for o in self.data["queue"] if o["district"] == district]

    # ---- ideas
    def used_ideas(self):
        return list(self.data["ideas_used"])[-60:]

    def remember_ideas(self, ideas):
        with self.lock:
            self.data["ideas_used"] = (self.data["ideas_used"] + list(ideas))[-200:]
            self.save()

    def next_shop_pick(self, products, formats):
        """Round-robin over (product, format) pairs so autopilot never makes the same video twice in a row."""
        if not products:
            return None
        with self.lock:
            pairs = [(p, f) for f in formats for p in products]
            pick = pairs[self.data["shop_cursor"] % len(pairs)]
            self.data["shop_cursor"] += 1
            self.save()
            return pick

    # ---- what happened
    def log(self, district, role, text, video=None):
        entry = {"t": time.time(), "district": district, "role": role, "text": text[:200]}
        if video:
            entry["video"] = video
        with self.lock:
            self.data["log"] = (self.data["log"] + [entry])[-80:]
            self.save()

    def record_video(self, district, result, label, order=None, pinned="", post_at=None):
        entry = {"t": time.time(), "district": district, "name": result["name"], "title": result["title"],
                 "caption": result.get("description", ""),
                 "label": label, "pinned": pinned, "post_at": post_at, "status": "ready", "stats": {},
                 "order": {k: v for k, v in (order or {}).items() if k in ("idea", "product_id", "format", "part")}}
        with self.lock:
            self.data["made"] = (self.data["made"] + [entry])[-100:]
            self.save()
        self.count_made(district)
        return entry

    # ---- the growth agent
    def next_post_slot(self, district, now=None):
        """The next posting time from the district's schedule that no other waiting video has taken."""
        now = now or time.time()
        times = parse_times(self.data["settings"][district]["post_times"]) or ["18:00"]
        taken = {m.get("post_at") for m in self.data["made"] if m["district"] == district and m.get("status") == "ready"}
        base = time.localtime(now)
        for day in range(0, 30):
            for hm in times:
                h, mnt = map(int, hm.split(":"))
                ts = time.mktime((base.tm_year, base.tm_mon, base.tm_mday + day, h, mnt, 0, 0, 0, -1))
                if ts > now + 600 and ts not in taken:
                    return ts
        return now + 3600

    def find_made(self, name):
        return next((m for m in self.data["made"] if m["name"] == name), None)

    def set_account_stats(self, district, followers):
        with self.lock:
            self.data.setdefault("tiktok_stats", {})[district] = {"followers": int(followers), "t": time.time()}
            self.save()

    def remove_made(self, name):
        """Take a finished video off the posting plan. True if it was there."""
        with self.lock:
            before = len(self.data["made"])
            self.data["made"] = [m for m in self.data["made"] if m["name"] != name]
            if len(self.data["made"]) == before:
                return False
            self.save()
        return True

    def set_stats(self, name, views=None, followers=None, posted=None):
        with self.lock:
            m = self.find_made(name)
            if not m:
                raise ValueError("that video isn't in the town's list")
            for key, val in (("views", views), ("followers", followers)):
                if val not in (None, ""):
                    try:
                        m["stats"][key] = max(0, int(float(val)))
                    except (TypeError, ValueError):
                        pass
            if posted is not None:
                m["status"] = "posted" if posted else ("sent" if m.get("publish_id") else "ready")
            if m["stats"]:
                m["status"] = "posted"
            self.save()
            return dict(m)

    def due_to_send(self, district, now=None):
        """Videos whose posting time has come and that haven't gone to TikTok drafts yet."""
        now = now or time.time()
        return [m for m in self.data["made"] if m["district"] == district and m.get("status") == "ready"
                and m.get("post_at") and m["post_at"] <= now and int(m.get("send_tries", 0)) < 3
                and now >= m.get("retry_at", 0)]

    def mark_sent(self, name, publish_id=None, error=None):
        with self.lock:
            m = self.find_made(name)
            if not m:
                return None
            if error:
                m["send_tries"] = int(m.get("send_tries", 0)) + 1
                m["retry_at"] = time.time() + 15 * 60
                m["send_error"] = str(error)[:200]
            else:
                m.update(status="sent", sent_at=time.time(), publish_id=publish_id or "")
                m.pop("send_error", None)
            self.save()
            return dict(m)

    def winners(self, district):
        """Videos doing at least twice as well as the district's usual video (needs 3+ with numbers), not yet followed up."""
        rated = [m for m in self.data["made"] if m["district"] == district and m["stats"].get("views") is not None]
        if len(rated) < 3:
            return []
        typical = median([m["stats"]["views"] for m in rated])
        return [m for m in rated if m["stats"]["views"] >= max(2 * typical, 1) and not m.get("followed_up")]

    def mark_followed_up(self, name):
        with self.lock:
            m = self.find_made(name)
            if m:
                m["followed_up"] = True
                self.save()

    def top_performers(self, district, n=3):
        rated = [m for m in self.data["made"] if m["district"] == district and m["stats"].get("views")]
        return sorted(rated, key=lambda m: -m["stats"]["views"])[:n]

    def format_scores(self, district):
        """Average views per shop format, best first, from the videos you added numbers to."""
        sums = {}
        for m in self.data["made"]:
            fmt = (m.get("order") or {}).get("format")
            if m["district"] == district and fmt and m["stats"].get("views") is not None:
                sums.setdefault(fmt, []).append(m["stats"]["views"])
        return sorted(((f, sum(v) / len(v)) for f, v in sums.items()), key=lambda x: -x[1])

    def set_live(self, **fields):
        with self.lock:
            self.live.update(fields)

    def snapshot(self):
        """Everything the town page needs in one go."""
        with self.lock:
            districts = []
            for key, d in DISTRICTS.items():
                busy = self.live["district"] == key
                agents = []
                for (role, rname, what), name in zip(ROLES, d["agents"]):
                    working = busy and self.live["role"] == role
                    agents.append({"role": role, "role_name": rname, "name": name, "does": what,
                                   "state": "working" if working else ("ready" if busy else "idle"),
                                   "say": self.live["message"] if working else ""})
                districts.append({
                    "key": key, "name": d["name"], "tagline": d["tagline"], "agents": agents,
                    "settings": dict(self.data["settings"][key]), "made_today": self.made_today(key),
                    "queue": [{"id": o["id"], "label": o.get("label") or o.get("idea") or "", "by": o.get("by", "auto")}
                              for o in self.waiting(key)][:10],
                    "busy": busy, "pct": self.live["pct"] if busy else 0,
                    "made": [m for m in self.data["made"] if m["district"] == key][-8:][::-1],
                    "followers": sum(int(m["stats"].get("followers") or 0) for m in self.data["made"] if m["district"] == key),
                    "views": sum(int(m["stats"].get("views") or 0) for m in self.data["made"] if m["district"] == key),
                    "tiktok_followers": (self.data.get("tiktok_stats") or {}).get(key, {}).get("followers"),
                })
            return {"districts": districts, "log": self.data["log"][-25:][::-1],
                    "live": dict(self.live), "roles": [{"key": r, "name": n, "does": w} for r, n, w in ROLES]}
