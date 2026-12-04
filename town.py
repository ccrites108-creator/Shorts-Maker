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
]

DISTRICTS = {
    "whatif": {"name": "What If Studio", "tagline": "Imagines big changes and turns them into stories",
               "agents": ["Nova", "Quill", "Rex", "Echo", "Pip"]},
    "shop": {"name": "TikTok Shop Market", "tagline": "Turns your products into sales videos",
             "agents": ["Scout", "Penny", "Lumen", "Cutter", "Dash"]},
}

DEFAULTS = {
    "whatif": {"autopilot": False, "per_day": 3, "niche": "science, space and history", "seconds": 45},
    "shop": {"autopilot": False, "per_day": 3, "seconds": 30},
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
        """The oldest waiting order, taken off the queue. Orders someone placed by hand go first."""
        with self.lock:
            q = self.data["queue"]
            if not q:
                return None
            pick = next((o for o in q if o.get("by") == "you"), q[0])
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

    def record_video(self, district, result, label):
        with self.lock:
            self.data["made"] = (self.data["made"] + [{"t": time.time(), "district": district, "name": result["name"],
                                                       "title": result["title"], "label": label}])[-100:]
            self.save()
        self.count_made(district)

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
                    "made": [m for m in self.data["made"] if m["district"] == key][-6:][::-1],
                })
            return {"districts": districts, "log": self.data["log"][-25:][::-1],
                    "live": dict(self.live), "roles": [{"key": r, "name": n, "does": w} for r, n, w in ROLES]}
