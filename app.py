"""
Shorts Maker - the web page and the little server behind it.

Run this file (or double-click "Start Shorts Maker.bat"). Your browser opens a page
where you type an idea and get a finished short vertical video.
Everything runs on your own computer; nothing here is reachable from the internet.

The page itself (HTML, CSS, JavaScript) lives in ui.py. The story tools live in story.py.

License: MIT (see LICENSE)
"""

import json
import os
import subprocess
import sys
import threading
import time
import traceback
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import base64
import io

import ai_images as ai
import clipper as cliplib
import shapedrop as shapelib
import windsor as windsorlib
import shop as shoplib
import shorts_maker as sm
import story as storylib
import town as townlib
import updater
import ugc as ugclib
import tiktok as tiktoklib
from ui import PAGE

PORT = int(os.environ.get("SHORTS_PORT", "8765"))
FAKE_AUDIO = bool(os.environ.get("SHORTS_FAKE_AUDIO"))  # for testing only
JOBS = {}
LOCK = threading.Lock()

VOICES = [   # Microsoft's free neural voices. The calm, natural ones come first.
    ("en-US-AndrewNeural", "Andrew (US, male) · warm and calm"),
    ("en-US-AvaNeural", "Ava (US, female) · soft and natural"),
    ("en-US-BrianNeural", "Brian (US, male) · relaxed and friendly"),
    ("en-US-EmmaNeural", "Emma (US, female) · gentle and clear"),
    ("en-US-ChristopherNeural", "Christopher (US, male) · steady and deep"),
    ("en-GB-SoniaNeural", "Sonia (UK, female) · calm"),
    ("en-GB-RyanNeural", "Ryan (UK, male) · calm"),
    ("en-US-GuyNeural", "Guy (US, male) · upbeat"),
    ("en-US-DavisNeural", "Davis (US, male) · deep"),
    ("en-US-JennyNeural", "Jenny (US, female) · bright"),
    ("en-US-AriaNeural", "Aria (US, female) · bright"),
]
VOICE_KEYS = {v[0] for v in VOICES}
VOICE_SAMPLE = ("What if you could hear the ocean from anywhere on Earth? Take a slow breath, "
                "and let's find out together.")

BUSY = "Something is already running (maybe an agent in Agent Town). Please wait for it to finish, or pause autopilot in the Town."


# --------------------------------------------------------------------------- background jobs

class Busy(Exception):
    pass


# --------------------------------------------------------------------------- live updates
# The app checks GitHub every couple of minutes while it is open. When there's a new version it waits until
# nothing is being made, swaps in the new files and restarts itself in the same window. The open page notices
# and refreshes, so you never have to close anything.

RESTART_CODE = 75   # tells the little supervisor process "start me again, I've just been updated"
UPDATE_EVERY = max(30, int(os.environ.get("SHORTS_UPDATE_EVERY", "120")))
BUILD = updater.current_version() or f"local-{int(time.time())}"
UPDATE = {"pending": False, "state": "idle", "message": "", "checked": 0}
SERVER = {"httpd": None}
UPDATE_LOCK = threading.Lock()


def jobs_running():
    with LOCK:
        return any(j["state"] == "running" for j in JOBS.values())


def check_for_update(force=False):
    """Look for a new version and, if there is one, install it and restart. Returns a short status."""
    if not UPDATE_LOCK.acquire(blocking=False):
        return "Already checking."
    try:
        UPDATE["checked"] = time.time()
        latest = updater.latest_version()
        if not latest:
            UPDATE["message"] = "Couldn't reach GitHub to check for updates. Will try again soon."
            return UPDATE["message"]
        if latest == updater.current_version():
            UPDATE["message"] = "You have the newest version."
            return UPDATE["message"]
        UPDATE.update(pending=True, state="waiting", message="A new version is ready. Installing it as soon as the current video is finished.")
        while jobs_running():   # never cut a video off halfway
            time.sleep(3)
        UPDATE.update(state="installing", message="Installing the new version...")
        try:
            changed = updater.update(latest, live=True)
        except Exception as err:
            UPDATE.update(pending=False, state="idle", message=f"The update didn't download ({err}). Will try again soon.")
            return UPDATE["message"]
        if changed is None:
            UPDATE.update(pending=False, state="idle", message="The update didn't download. Will try again soon.")
            return UPDATE["message"]
        if "requirements.txt" in changed:
            subprocess.call([sys.executable, "-m", "pip", "install", "-q", "-r", os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")])
        if not any(n.endswith(".py") or n == "requirements.txt" for n in changed):
            UPDATE.update(pending=False, state="idle", message="Updated (no restart needed).")
            return UPDATE["message"]
        if not os.environ.get("SHORTS_SUPERVISED"):
            UPDATE.update(pending=False, state="idle", message="A new version was installed. Close and reopen Shorts Maker to use it.")
            return UPDATE["message"]
        UPDATE.update(state="restarting", message="Restarting with the new version...")
        print(f"\nInstalled an update ({len(changed)} file(s)). Restarting...\n")
        threading.Timer(1.0, restart).start()
        return UPDATE["message"]
    finally:
        UPDATE_LOCK.release()


def restart():
    """Quit straight away with RESTART_CODE; the supervisor starts the new version. (The operating system
    frees the port. Shutting the server down politely first would let the program end with a normal exit
    code before this one, and then it wouldn't come back.)"""
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(RESTART_CODE)


def update_loop():
    time.sleep(20)
    while True:
        try:
            check_for_update()
        except Exception:
            traceback.print_exc()
        time.sleep(UPDATE_EVERY)


def start_job(kind, target, *args, message="Starting...", pct=1):
    """Run one job at a time in a background thread. Returns the job id (the page polls /api/status)."""
    with LOCK:
        if UPDATE["pending"] or any(j["state"] == "running" for j in JOBS.values()):
            raise Busy()
        job_id = uuid.uuid4().hex[:8]
        JOBS[job_id] = {"state": "running", "kind": kind, "pct": pct, "message": message}
    threading.Thread(target=target, args=(job_id,) + args, daemon=True).start()
    return job_id


def guarded(job, work):
    """Run work(); turn problems into a message the page can show."""
    try:
        work()
    except (sm.PipelineError, ai.AIError, cliplib.ClipError, shapelib.ShapeError) as err:
        job.update(state="error", message=str(err) + (saved_note() if job.get("kind") == "video" else ""))
    except Exception as err:  # something unexpected: show it, and print details in the console
        traceback.print_exc()
        job.update(state="error", message=f"Something unexpected went wrong: {err}"
                   + (saved_note() if job.get("kind") == "video" else ""))


def saved_note():
    """After a failed video: tell the person their finished scenes are kept."""
    return ("\n\nYour progress is saved. Click Continue under the button (or Make my video again with the same "
            "settings) and it picks up where it stopped.") if sm.list_unfinished() else ""


def run_setup(job_id):
    job = JOBS[job_id]

    def progress(pct, msg):
        job["pct"] = pct
        job["message"] = msg

    def work():
        ai.setup_ai(progress)
        job.update(state="done", pct=100, message="AI images are ready!")
    guarded(job, work)


def run_setup_video(job_id):
    job = JOBS[job_id]

    def progress(pct, msg):
        job["pct"] = pct
        job["message"] = msg

    def work():
        ai.setup_video(progress)
        sm.save_settings({"ai_motion": "video"})
        job.update(state="done", pct=100, message="AI video is ready! New AI scenes will be smooth video clips.")
    guarded(job, work)


def run_job(job_id, idea, style, mode, seconds=None, script=None, image_style=None, story=None):
    job = JOBS[job_id]

    def progress(pct, msg):
        if pct is not None:
            job["pct"] = pct
        job["message"] = msg

    def work():
        result = sm.make_video(idea, style, "ollama", progress, fake_audio=FAKE_AUDIO, visual_mode=mode,
                               steps=lambda items: job.update(steps=items), seconds=seconds, script=script,
                               image_style=image_style, story=story)
        if story and story.get("series_id") and story.get("part"):  # remember which part of the series this is
            storylib.mark_part_done(sm.SETTINGS_DIR, story["series_id"], story["part"] - 1, result["name"])
        job.update(state="done", pct=100, message="Done!", result={
            "name": result["name"], "title": result["title"],
            "description": result["description"], "script": result["script"],
            "warnings": result.get("warnings", [])})
    guarded(job, work)


def run_draft(job_id, idea, style, seconds, story):
    job = JOBS[job_id]

    def work():
        script = sm.draft_script(idea, style, "ollama", lambda pct, msg: job.update(message=msg), seconds, story)
        job.update(state="done", pct=100, message="Script ready.", result={"script": script})
    guarded(job, work)


def run_hooks(job_id, idea, script):
    job = JOBS[job_id]

    def work():
        job["message"] = "Thinking up new hooks..."
        try:
            clean = sm.clean_script(script) if script else None
        except ValueError:
            clean = None
        hooks = sm.suggest_hooks(idea, clean, sm.load_settings())
        job.update(state="done", pct=100, message="Here are some hooks.", result={"hooks": hooks})
    guarded(job, work)


def run_rewrite(job_id, script, index, instruction, story):
    job = JOBS[job_id]

    def work():
        job["message"] = "Rewriting the scene..."
        scene = sm.rewrite_scene(script, index, instruction, sm.load_settings(), story)
        job.update(state="done", pct=100, message="Scene rewritten.", result={"index": index, "scene": scene})
    guarded(job, work)


def run_series_plan(job_id, topic, parts, fmt, tone, bible):
    job = JOBS[job_id]

    def work():
        job["message"] = "Planning the series..."
        series = sm.plan_series(topic, parts, fmt, tone, sm.load_settings(), bible)
        note = series.pop("note", "")
        items = storylib.load_series(sm.SETTINGS_DIR)
        items.insert(0, series)
        storylib.save_series(sm.SETTINGS_DIR, items[:30])
        job.update(state="done", pct=100, message="Series planned.", result={"series": series, "note": note})
    guarded(job, work)


def run_shop_batch(job_id, product, formats, cta, mode, seconds, image_style, ugc_engine="off"):
    """TikTok Shop: make one video per format for the same product, one after the other."""
    job = JOBS[job_id]
    total = len(formats)

    def work():
        made, problems = [], []
        for n, fmt in enumerate(formats):
            name = shoplib.SHOP_FORMATS[fmt]["name"]
            prefix = f"Video {n + 1} of {total} ({name}): " if total > 1 else ""

            def progress(pct, msg, n=n, prefix=prefix):
                if pct is not None:
                    job["pct"] = int((n * 100 + pct) / total)
                job["message"] = prefix + msg
            story = storylib.normalize({"shop": {"format": fmt, "cta": cta, "product": product},
                                        "ugc": {"engine": ugc_engine, "creator": "shop"}})
            try:
                result = sm.make_video(product["name"], "", "ollama", progress, fake_audio=FAKE_AUDIO, visual_mode=mode,
                                       steps=lambda items: job.update(steps=items), seconds=seconds,
                                       image_style=image_style, story=story)
            except sm.PipelineError as err:
                if total == 1:
                    raise
                problems.append(f"{name}: {err}")
                continue
            made.append({"name": result["name"], "title": result["title"], "description": result["description"]})
            job["made"] = list(made)
        if not made:
            raise sm.PipelineError("None of the videos could be made.\n\n" + "\n".join(problems))
        last = made[-1]
        job.update(state="done", pct=100, message=f"Done! Made {len(made)} video(s).", result={
            "name": last["name"], "title": last["title"], "description": last["description"],
            "videos": made, "warnings": problems})
    guarded(job, work)


# --------------------------------------------------------------------------- Clip Studio

def run_clip_setup(job_id):
    job = JOBS[job_id]

    def work():
        cliplib.install_addons(lambda pct, msg: job.update(pct=pct, message=msg))
        job.update(state="done", pct=100, message="Clip Studio is ready.", result={})
    guarded(job, work)


def run_clip_link(job_id, url):
    """Download a video from a link (direct file, Google Drive, Dropbox) into Clip Studio."""
    job = JOBS[job_id]

    def work():
        meta = cliplib.add_from_link(url, progress=lambda pct, msg: job.update(pct=pct, message=msg))
        job.update(state="done", pct=100, message="Added.", result={"source": meta})
    guarded(job, work)


def run_clip_find(job_id, source_id, count, length, quality):
    """Transcribe a long video and pick its best moments."""
    job = JOBS[job_id]

    def work():
        meta = cliplib.load_source(source_id)
        if not meta:
            raise cliplib.ClipError("That video is gone. Add it again.")
        moments, warnings = cliplib.find_moments(meta, sm.load_settings(), count, length, quality,
                                                 progress=lambda pct, msg: job.update(pct=pct, message=msg))
        meta.update(moments=moments, quality=quality, length=length)
        cliplib.save_source(meta)
        job.update(state="done", pct=100, message=f"Found {len(moments)} moments.",
                   result={"id": source_id, "moments": moments, "warnings": warnings})
    guarded(job, work)


def run_clip_make(job_id, source_id, picks, layout, captions, title, district, titles):
    """Cut the chosen moments into vertical clips; optionally hand each to a district's Publisher."""
    job = JOBS[job_id]

    def work():
        meta = cliplib.load_source(source_id)
        if not meta:
            raise cliplib.ClipError("That video is gone. Add it again.")
        words = cliplib.words_for(meta, meta.get("quality", "fast"))
        made, problems = [], []
        for n, i in enumerate(picks):
            moment = dict(meta["moments"][i])
            if titles.get(str(i)):
                moment["title"] = titles[str(i)]
            prefix = f"Clip {n + 1} of {len(picks)}: "

            def progress(pct, msg, n=n, prefix=prefix):
                job.update(pct=int(5 + 90 * n / len(picks)), message=prefix + msg)
            try:
                result = cliplib.make_clip(meta, moment, words, layout, captions, title, progress)
            except cliplib.ClipError as err:
                problems.append(f"\"{moment['title']}\": {err}")
                continue
            if district in townlib.DISTRICTS:
                post_at = TOWN.next_post_slot(district)
                TOWN.record_video(district, result, "Clip: " + result["title"],
                                  pinned=growth_comment(district, result["title"]), post_at=post_at)
                when = time.strftime("%a %I:%M %p", time.localtime(post_at)).replace(" 0", " ")
                TOWN.log(district, "publisher", f"Got a clip from Clip Studio: \"{result['title']}\". Posting it {when}.",
                         video=result["name"])
                result["post_at"] = post_at
            made.append(result)
        if not made:
            raise cliplib.ClipError("None of the clips could be made.\n\n" + "\n".join(problems))
        last = made[-1]
        job.update(state="done", pct=100, message=f"Made {len(made)} clip(s).", result={
            "name": last["name"], "title": last["title"], "description": last["description"], "videos": made,
            "warnings": problems, "district": district})
    guarded(job, work)


def run_shape_setup(job_id):
    job = JOBS[job_id]

    def work():
        shapelib.install_bpy(lambda pct, msg: job.update(pct=pct, message=msg))
        job.update(state="done", pct=100, message="Shape Drops is ready.")
    guarded(job, work)


def run_shapes(job_id, count, shapes, palettes, quality, district):
    """Render a batch of Shape Drop videos, each different; optionally hand each to a district's Publisher."""
    job = JOBS[job_id]

    def work():
        specs = shapelib.plan_batch(count, shapes, palettes)
        job.update(pct=1, message="Checking your graphics card...")
        cmd = shapelib.find_blender()
        if not cmd:
            raise shapelib.ShapeError("Shape Drops needs Blender (free). Click 'Set up Shape Drops' first.")
        import tempfile
        engine = shapelib.pick_engine(cmd, tempfile.mkdtemp(prefix="shapeprobe-"))
        made, problems = [], []
        for n, spec in enumerate(specs):
            prefix = f"Video {n + 1} of {len(specs)} ({shapelib.SHAPES[spec['shape']]}): "

            def progress(pct, msg, n=n, prefix=prefix):
                job.update(pct=int(2 + 96 * (n + (pct or 0) / 100) / len(specs)), message=prefix + msg)
            try:
                result = shapelib.make_video(spec, quality, progress, engine=engine)
            except shapelib.ShapeError as err:
                problems.append(f"{shapelib.SHAPES[spec['shape']]}: {err}")
                continue
            if district in townlib.DISTRICTS:
                post_at = TOWN.next_post_slot(district)
                TOWN.record_video(district, result, "Shape drop: " + result["title"], post_at=post_at,
                                  pinned="Which shape should the nets fall on next? 👇")
                when = time.strftime("%a %I:%M %p", time.localtime(post_at)).replace(" 0", " ")
                TOWN.log(district, "publisher", f"Got a Shape Drop: \"{result['title']}\". Posting it {when}.",
                         video=result["name"])
                result["post_at"] = post_at
            made.append(result)
        if not made:
            raise shapelib.ShapeError("None of the videos could be made.\n\n" + "\n".join(problems))
        last = made[-1]
        job.update(state="done", pct=100, message=f"Made {len(made)} Shape Drop video(s).", result={
            "name": last["name"], "title": last["title"], "description": last["description"], "videos": made,
            "warnings": problems, "district": district, "engine": engine})
    guarded(job, work)


def save_photos(product, images):
    """Store the photos the page sent (data: URLs) as clean JPEGs. Replaces the product's old photos."""
    from PIL import Image
    folder = shoplib.photo_dir(sm.SETTINGS_DIR, product["id"])
    os.makedirs(folder, exist_ok=True)
    for old in os.listdir(folder):
        if old.endswith(".jpg"):
            os.remove(os.path.join(folder, old))
    names = []
    for raw in images[:shoplib.MAX_PHOTOS]:
        if not isinstance(raw, str) or "," not in raw:
            continue
        try:
            img = Image.open(io.BytesIO(base64.b64decode(raw.split(",", 1)[1], validate=False)))
            img = img.convert("RGB")
            img.thumbnail((2000, 2000))
        except Exception:
            continue
        name = f"{len(names) + 1}.jpg"
        img.save(os.path.join(folder, name), quality=90)
        names.append(name)
    product["photos"] = names
    return product


def shop_products():
    items = shoplib.load_products(sm.SETTINGS_DIR)
    for p in items:
        p["photo_urls"] = [f"/shop-photo/{p['id']}/{n}" for n in p["photos"]]
    return items


# --------------------------------------------------------------------------- agent town

TOWN = townlib.Town(sm.SETTINGS_DIR)
TOWN_PAUSE = {"until": 0}   # after a problem the town waits a little, so it doesn't retry in a tight loop


def claim_slot(kind, message):
    """Take the one-job-at-a-time slot for the town, if it's free. Returns the job id or None."""
    with LOCK:
        if UPDATE["pending"] or any(j["state"] == "running" for j in JOBS.values()):
            return None
        job_id = uuid.uuid4().hex[:8]
        JOBS[job_id] = {"state": "running", "kind": kind, "pct": 1, "message": message}
        return job_id


def town_scout_whatif():
    s = TOWN.data["settings"]["whatif"]
    room = s["per_day"] - TOWN.made_today("whatif")
    TOWN.set_live(district="whatif", role="scout", message="Scouting for fresh What if ideas...", pct=5)
    used = TOWN.used_ideas()
    prompt = townlib.IDEA_PROMPT.format(niche=s["niche"], count=max(3, room),
                                        avoid="\n".join(f"- {u}" for u in used[-40:]) or "- (none yet)")
    top = TOWN.top_performers("whatif")
    if top:   # the growth agent tells the scout what the audience liked
        prompt += ("\n\nThese earlier ideas got the most views, so make new ones in a similar spirit (not copies):\n" +
                   "\n".join(f"- {m['label']}" for m in top))
    ideas = []
    for _ in range(3):
        try:
            ideas = townlib.clean_ideas(sm._first_json(sm.ask_ollama(prompt, sm.load_settings())), used)
        except ValueError:
            ideas = []
        if ideas:
            break
    if not ideas:
        raise sm.PipelineError("The scout couldn't come up with ideas this time.")
    ideas = ideas[:max(1, room)]
    TOWN.remember_ideas(ideas)
    for idea in ideas:
        TOWN.add_order("whatif", idea=idea, label=idea, by="auto")
    TOWN.log("whatif", "scout", f"Found {len(ideas)} new idea(s): " + " / ".join(ideas))


def town_scout_shop():
    products = shoplib.load_products(sm.SETTINGS_DIR)
    if not products:
        last = TOWN.data["log"][-1]["text"] if TOWN.data["log"] else ""
        note = "No products yet. Add one on the TikTok Shop tab and the crew will start."
        if last != note:
            TOWN.log("shop", "scout", note)
        return False
    best = [f for f, _ in TOWN.format_scores("shop")][:2]   # the growth agent's favourite styles come up more often
    formats = best + list(shoplib.SHOP_FORMATS)
    product, fmt = TOWN.next_shop_pick(products, formats)
    label = f"{product['name']} ({shoplib.SHOP_FORMATS[fmt]['name']})"
    TOWN.add_order("shop", product_id=product["id"], format=fmt, label=label, by="auto")
    TOWN.log("shop", "scout", f"Picked the next video: {label}")
    return True


def town_run_order(order, job):
    district = order["district"]
    seconds = TOWN.data["settings"][district]["seconds"]

    def progress(pct, msg):
        if pct is not None:
            job["pct"] = pct
        job["message"] = msg
        TOWN.set_live(role=townlib.role_for(msg), message=msg, pct=job["pct"])

    ugc = {"engine": TOWN.data["settings"][district].get("ugc"), "creator": district}
    if district == "whatif":
        idea, label = order["idea"], order["idea"]
        story = storylib.normalize({"format": "whatif", "tone": "dramatic", "ending": "follow", "ugc": ugc})
    else:
        product = next((p for p in shoplib.load_products(sm.SETTINGS_DIR) if p["id"] == order.get("product_id")), None)
        if not product:
            TOWN.log(district, "scout", f"Skipped {order.get('label')}: that product was deleted.")
            return
        idea, label = product["name"], order.get("label") or product["name"]
        story = storylib.normalize({"shop": {"format": order.get("format"), "cta": order.get("cta") or "cart",
                                             "product": product}, "ugc": ugc})
    TOWN.set_live(district=district, role="writer", message=f"Starting: {label}", pct=2, order=label)
    TOWN.log(district, "writer", f"Started: {label}")
    result = sm.make_video(idea, "", "ollama", progress, fake_audio=FAKE_AUDIO, seconds=seconds, story=story)
    TOWN.set_live(role="publisher", message="Caption ready. Queued for posting.", pct=100)
    TOWN.log(district, "publisher", f"Finished \"{result['title']}\". Caption and hashtags are ready.", video=result["name"])
    time.sleep(2)   # let the publisher have their moment on the map
    TOWN.set_live(role="grower", message="Growth plan: picking a posting time and writing a pinned comment...", pct=100)
    post_at = TOWN.next_post_slot(district)
    pinned = growth_comment(district, result["title"])
    TOWN.record_video(district, result, label, order=order, pinned=pinned, post_at=post_at)
    when = time.strftime("%a %I:%M %p", time.localtime(post_at)).replace(" 0", " ")
    TOWN.log(district, "grower", f"Best time to post \"{result['title']}\": {when}. Pinned comment ready: {pinned}")
    time.sleep(2)


def growth_comment(district, title):
    """A pinned comment that gets replies. Falls back to a solid template if the model can't help."""
    kind = "What if science and history stories" if district == "whatif" else "useful product finds"
    try:
        data = sm._first_json(sm.ask_ollama(townlib.PINNED_PROMPT.format(title=title, kind=kind), sm.load_settings()))
        text = " ".join(str(data.get("comment") or "").split()).strip('"')
        if 4 <= len(text.split()) <= 40 and "#" not in text:
            return text
    except Exception:
        pass
    return townlib.PINNED_FALLBACK[district]


WINDSOR = {"last": 0.0, "message": ""}
WINDSOR_EVERY = 3 * 3600


def windsor_sync():
    """Read real TikTok numbers from Windsor.ai: views and new followers for each posted video, and each
    account's follower count. Returns a short summary."""
    key = sm.load_settings().get("windsor_api_key")
    data = windsorlib.fetch(key)
    WINDSOR["last"] = time.time()
    updated = 0
    for district in townlib.DISTRICTS:
        account = TOWN.data["settings"][district].get("account") or ""
        acct = windsorlib.handle(account)
        if acct and acct in data["accounts"]:
            TOWN.set_account_stats(district, data["accounts"][acct])
        elif not acct and len(data["accounts"]) == 1:   # no account typed and only one in Windsor: use it
            TOWN.set_account_stats(district, next(iter(data["accounts"].values())))
        found = 0
        made = [m for m in TOWN.data["made"] if m["district"] == district and m.get("status") in ("sent", "posted")]
        for m, v in windsorlib.match_videos(made, data["videos"], account):
            TOWN.set_stats(m["name"], v["views"], v["followers"], True)
            updated += 1
            found += 1
        if found:
            TOWN.log(district, "grower", f"Read the latest TikTok numbers from Windsor.ai for {found} video(s).")
        growth_follow_ups(district)
    WINDSOR["message"] = (f"Synced {len(data['videos'])} TikTok videos from Windsor.ai; matched {updated} "
                          "of your videos.")
    return WINDSOR["message"]


def growth_follow_ups(district):
    """When a video does far better than usual, the growth agent orders a Part 2 while the topic is hot."""
    for m in TOWN.winners(district):
        o = m.get("order") or {}
        if district == "whatif" and o.get("idea"):
            idea = f"Part 2 of: {o['idea']} Go deeper into what happens next, with new details."
            TOWN.add_order("whatif", idea=idea, label="Part 2: " + o["idea"], by="growth")
        elif district == "shop" and o.get("product_id"):
            fmt = next((f for f in shoplib.SHOP_FORMATS if f != o.get("format")), shoplib.DEFAULT_FORMAT)
            TOWN.add_order("shop", product_id=o["product_id"], format=fmt, by="growth",
                           label=f"Follow-up: {m['label']} ({shoplib.SHOP_FORMATS[fmt]['name']})")
        else:
            continue
        TOWN.mark_followed_up(m["name"])
        TOWN.log(district, "grower", f"\"{m['title']}\" is a hit ({m['stats']['views']:,} views). Ordered a follow-up while it's hot.")


# --------------------------------------------------------------------------- tiktok drafts

TIKTOK_LOGINS = {}   # state -> (district, code_verifier, time): sign-ins in progress
TIKTOK_LOCK = threading.Lock()


def tiktok_keys():
    s = sm.load_settings()
    return s.get("tiktok_client_key", "").strip(), s.get("tiktok_client_secret", "").strip()


def tiktok_token(district):
    """A working access token for the district's account (refreshed when needed), or raises TikTokError."""
    with TIKTOK_LOCK:
        accounts = tiktoklib.load_accounts(sm.SETTINGS_DIR)
        acc = accounts.get(district)
        if not acc:
            raise tiktoklib.TikTokError("Connect this district's TikTok account first.")
        if tiktoklib.needs_refresh(acc):
            key, secret = tiktok_keys()
            if time.time() > acc.get("refresh_expires_at", 0):
                raise tiktoklib.TikTokError("The TikTok sign-in expired. Connect the account again in Agent Town.")
            acc = tiktoklib.refresh(key, secret, acc)
            accounts[district] = acc
            tiktoklib.save_accounts(sm.SETTINGS_DIR, accounts)
        return acc["access_token"]


def send_to_drafts(entry):
    """The publisher sends one finished video to its district's TikTok drafts."""
    path = os.path.join(sm.OUTPUT_DIR, os.path.basename(entry["name"]))
    if not os.path.isfile(path):
        raise tiktoklib.TikTokError("The video file is gone from the library.")
    publish_id = tiktoklib.upload_to_drafts(tiktok_token(entry["district"]), path)
    TOWN.mark_sent(entry["name"], publish_id)
    who = TOWN.data["settings"][entry["district"]].get("account") or "your account"
    TOWN.log(entry["district"], "publisher",
             f"Sent \"{entry['title']}\" to the TikTok drafts of {who}. Open TikTok, paste the caption and tap Post.")
    return publish_id


def town_send_due():
    """At each video's posting time, the publisher sends it to TikTok drafts (if the district is connected)."""
    accounts = tiktoklib.load_accounts(sm.SETTINGS_DIR)
    for district in townlib.DISTRICTS:
        if district not in accounts or not TOWN.data["settings"][district].get("auto_send", True):
            continue
        for entry in TOWN.due_to_send(district)[:1]:   # one at a time; TikTok allows 5 waiting drafts a day
            TOWN.set_live(district=district, role="publisher", message="Sending a video to your TikTok drafts...", pct=100)
            try:
                send_to_drafts(entry)
            except Exception as err:
                TOWN.mark_sent(entry["name"], error=err)
                TOWN.log(district, "publisher", f"Couldn't send \"{entry['title']}\" to TikTok: {err} Will try again in 15 minutes.")
            finally:
                TOWN.set_live(district=None, role=None, message="", pct=0, order=None)


def town_tick():
    """One step of the town: run the next order, or let a scout on autopilot find more work."""
    if (not jobs_running() and time.time() - WINDSOR["last"] > WINDSOR_EVERY
            and sm.load_settings().get("windsor_api_key")):
        try:
            windsor_sync()
        except Exception as err:
            WINDSOR.update(last=time.time(), message=str(err))
    if not jobs_running():
        try:
            town_send_due()
        except Exception:
            traceback.print_exc()
    if time.time() < TOWN_PAUSE["until"]:
        return
    order = TOWN.next_order()
    if not order:
        for district in townlib.DISTRICTS:
            s = TOWN.data["settings"][district]
            if s["autopilot"] and TOWN.room_today(district) and not TOWN.waiting(district):
                job_id = claim_slot("town", "Scouting...")
                if not job_id:
                    return
                try:
                    if district == "whatif":
                        town_scout_whatif()
                    else:
                        town_scout_shop()
                    JOBS[job_id].update(state="done", pct=100, message="Scouted.")
                except Exception as err:   # keep the town alive whatever happens
                    JOBS[job_id].update(state="error", message=str(err))
                    TOWN.log(district, "scout", f"Problem: {err} Trying again in 2 minutes.")
                    TOWN_PAUSE["until"] = time.time() + 120
                finally:
                    TOWN.set_live(district=None, role=None, message="", pct=0, order=None)
                return
        return
    job_id = claim_slot("town", "An agent is working...")
    if not job_id:
        with TOWN.lock:   # someone is using the page: put the order back and try again later
            TOWN.data["queue"].insert(0, order)
            TOWN.save()
        return
    try:
        town_run_order(order, JOBS[job_id])
        JOBS[job_id].update(state="done", pct=100, message="Done!")
    except Exception as err:
        if not isinstance(err, (sm.PipelineError, ai.AIError)):
            traceback.print_exc()
        JOBS[job_id].update(state="error", message=str(err))
        tries = int(order.get("tries", 0)) + 1
        again = tries < 2
        TOWN.log(order["district"], townlib.role_for(TOWN.live.get("message")),
                 f"Problem with {order.get('label')}: {err}" + (" Trying again in 2 minutes." if again else " Skipped it."))
        if again:   # one more try later (finished scenes are kept, so it picks up where it stopped)
            with TOWN.lock:
                TOWN.data["queue"].insert(0, dict(order, tries=tries))
                TOWN.save()
            TOWN_PAUSE["until"] = time.time() + 120
    finally:
        TOWN.set_live(district=None, role=None, message="", pct=0, order=None)


def town_loop():
    while True:
        time.sleep(3)
        try:
            town_tick()
        except Exception:
            traceback.print_exc()


# --------------------------------------------------------------------------- helpers

SOURCES = {"whatif": "What If agents", "shop": "Shop agents", "series": "Series", "shop_tab": "TikTok Shop tab",
           "create": "Create tab", "clips": "Clip Studio", "shapes": "Shape Drops"}


def list_videos():
    """Every finished video in the output folder, newest first, with where it came from and its posting status."""
    town_made = {m["name"]: m for m in TOWN.data.get("made", [])} if TOWN else {}
    series_parts = set()
    for s in storylib.load_series(sm.SETTINGS_DIR):
        for part in s.get("parts", []) if isinstance(s, dict) else []:
            if isinstance(part, dict) and part.get("video"):
                series_parts.add(part["video"])
    items = []
    if os.path.isdir(sm.OUTPUT_DIR):
        for f in sorted(os.listdir(sm.OUTPUT_DIR), reverse=True):
            if f.endswith(".mp4"):
                title, desc, notes = f[:-4], "", ""
                try:
                    with open(os.path.join(sm.OUTPUT_DIR, f[:-4] + ".txt"), encoding="utf-8") as t:
                        notes = t.read()
                    parts = notes.split("\n\n")
                    title = parts[0].strip() or title
                    desc = parts[1].strip() if len(parts) > 1 and not parts[1].startswith("---") else ""
                except OSError:
                    pass
                when = ""
                try:
                    when = time.strftime("%b %d, %I:%M %p", time.strptime(f[:15], "%Y%m%d-%H%M%S"))
                except ValueError:
                    pass
                made = town_made.get(f)
                if "--- clip ---" in notes:
                    source = "clips"
                elif "--- shape drop ---" in notes:
                    source = "shapes"
                elif made:
                    source = made.get("district") if made.get("district") in ("whatif", "shop") else "whatif"
                elif f in series_parts:
                    source = "series"
                elif "--- product ---" in notes:
                    source = "shop_tab"
                else:
                    source = "create"
                item = {"name": f, "title": title, "when": when, "desc": desc, "source": source,
                        "source_name": SOURCES[source]}
                if made:
                    item["status"] = made.get("status") or "ready"
                    if made.get("post_at") and item["status"] == "ready":
                        item["post_at"] = time.strftime("%a %I:%M %p", time.localtime(made["post_at"])).replace(" 0", " ")
                items.append(item)
    return items[:300]


def story_options():
    return {
        "formats": [{"key": k, "name": v["name"], "tagline": v["tagline"], "beats": v["beats"]}
                    for k, v in storylib.STORY_FORMATS.items()],
        "tones": [{"key": k, "name": v[0]} for k, v in storylib.TONES.items()],
        "endings": [{"key": k, "name": v[0]} for k, v in storylib.ENDINGS.items()],
    }


def story_from_body(body):
    """Build the story settings for a request. A series part takes its story from the series."""
    series_id, index = body.get("series_id"), body.get("part_index")
    if storylib.slug_ok(series_id) and isinstance(index, int):
        series = next((s for s in storylib.load_series(sm.SETTINGS_DIR) if s["id"] == series_id), None)
        if series and 0 <= index < len(series["parts"]):
            return storylib.story_for_part(series, index)
    return storylib.normalize({"format": body.get("story_format"), "tone": body.get("tone"),
                               "ending": body.get("ending"), "bible": body.get("bible")})


# --------------------------------------------------------------------------- the web server

class Handler(BaseHTTPRequestHandler):
    server_version = "ShortsMaker"

    def log_message(self, *args):
        pass

    # ---- helpers
    def send_json(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def read_json(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            return body if isinstance(body, dict) else {}
        except ValueError:
            return {}

    def start(self, kind, target, *args, message="Starting...", pct=1):
        try:
            self.send_json({"id": start_job(kind, target, *args, message=message, pct=pct)})
        except Busy:
            self.send_json({"error": "Installing an update. Try again in a few seconds." if UPDATE["pending"] else BUSY}, 409)

    def send_file(self, path, ctype, download_name=None):
        size = os.path.getsize(path)
        start, end, code = 0, size - 1, 200
        rng = self.headers.get("Range")
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            try:
                if a == "":
                    start = max(size - int(b), 0)
                else:
                    start = int(a)
                    if b:
                        end = min(int(b), size - 1)
                code = 206
            except ValueError:
                start, end, code = 0, size - 1, 200
            if code == 206 and (start > end or start >= size):
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.end_headers()
        remaining = end - start + 1
        try:
            with open(path, "rb") as f:
                f.seek(start)
                while remaining > 0:
                    chunk = f.read(min(1 << 16, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    # ---- GET
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            data = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif url.path == "/api/status":
            job = JOBS.get(parse_qs(url.query).get("id", [""])[0])
            self.send_json(job or {"state": "error", "message": "Unknown job."}, 200 if job else 404)
        elif url.path == "/api/settings":
            s = sm.load_settings()
            self.send_json({"has_key": bool(s["pexels_key"]), "has_pixabay_key": bool(s["pixabay_key"]),
                            "has_hf_key": bool(s.get("higgsfield_key_id") and s.get("higgsfield_key_secret")),
                            "has_tiktok_app": bool(s.get("tiktok_client_key") and s.get("tiktok_client_secret")),
                            "has_windsor_key": bool(s.get("windsor_api_key")), "windsor_message": WINDSOR["message"],
                            "tiktok_redirect": tiktoklib.redirect_uri(PORT),
                            "creators": {k: ugclib.has_creator(sm.SETTINGS_DIR, k) for k in ("shop", "whatif")},
                            "ollama_model": s["ollama_model"], "version": sm.__version__,
                            "voice": s["voice"], "voices": VOICES, "ai_ready": ai.ai_ready(),
                            "visual_mode": s["visual_mode"], "ai_image_quality": s["ai_image_quality"],
                            "ai_memory": s.get("ai_memory", "auto"), "ai_motion": s.get("ai_motion", "still"),
                            "video_ready": ai.video_ready(), "voice_speed": s.get("voice_speed", "calm"),
                            "voice_speeds": [[k, v[0]] for k, v in sm.VOICE_SPEEDS.items()], "ai_low_remembered": ai.low_memory_remembered(),
                            "video_seconds": sm.clamp_seconds(s["video_seconds"]),
                            "image_style": s["image_style"], "intro_button": s["intro_badge"],
                            "story_format": s["story_format"], "story_tone": s["story_tone"],
                            "story_ending": s["story_ending"],
                            "image_styles": [[k, v[0]] for k, v in sm.IMAGE_STYLES.items()]})
        elif url.path == "/api/story-options":
            self.send_json(story_options())
        elif url.path.startswith("/creator/"):
            key = url.path[9:].removesuffix(".jpg")
            path = ugclib.creator_path(sm.SETTINGS_DIR, key)
            if key in ("shop", "whatif") and os.path.isfile(path):
                self.send_file(path, "image/jpeg")
            else:
                self.send_error(404)
        elif url.path == "/api/ping":
            self.send_json({"build": BUILD, "update": {k: UPDATE[k] for k in ("state", "message", "checked")},
                            "live_updates": bool(os.environ.get("SHORTS_SUPERVISED")), "every": UPDATE_EVERY})
        elif url.path == "/api/town":
            snap = TOWN.snapshot()
            accounts = tiktoklib.load_accounts(sm.SETTINGS_DIR)
            for d in snap["districts"]:
                acc = accounts.get(d["key"])
                d["tiktok"] = {"connected": bool(acc), "name": (acc or {}).get("display_name", "")}
            snap["tiktok_ready"] = all(tiktok_keys())
            self.send_json(snap)
        elif url.path == "/tiktok/connect":
            return self.tiktok_connect(parse_qs(url.query).get("district", [""])[0])
        elif url.path.rstrip("/") == "/tiktok/callback":
            return self.tiktok_callback(parse_qs(url.query))
        elif url.path == "/api/shop/options":
            self.send_json({"formats": [{"key": k, "name": v["name"], "tagline": v["tagline"], "beats": v["beats"]}
                                        for k, v in shoplib.SHOP_FORMATS.items()],
                            "ctas": [{"key": k, "name": v[0]} for k, v in shoplib.CTAS.items()]})
        elif url.path == "/api/shop/products":
            self.send_json({"items": shop_products()})
        elif url.path.startswith("/shop-photo/"):
            pid, _, name = url.path[12:].partition("/")
            path = os.path.join(shoplib.photo_dir(sm.SETTINGS_DIR, pid), name)
            if storylib.slug_ok(pid) and name in [f"{n}.jpg" for n in range(1, shoplib.MAX_PHOTOS + 1)] and os.path.isfile(path):
                self.send_file(path, "image/jpeg")
            else:
                self.send_error(404)
        elif url.path == "/api/clips":
            self.send_json({"sources": cliplib.list_sources(), "missing": cliplib.addons_missing(),
                            "lengths": [[k, v[2]] for k, v in cliplib.LENGTHS.items()],
                            "districts": [[k, v["name"]] for k, v in townlib.DISTRICTS.items()]})
        elif url.path == "/api/shapes":
            self.send_json({"status": shapelib.status(),
                            "shapes": [[k, v] for k, v in shapelib.SHAPES.items()],
                            "palettes": [[k, v["name"], v["backdrop"], v["wire"]] for k, v in shapelib.PALETTES.items()],
                            "qualities": [[k, v[3]] for k, v in shapelib.QUALITY.items()],
                            "districts": [[k, v["name"]] for k, v in townlib.DISTRICTS.items()]})
        elif url.path == "/api/clips/source":
            meta = cliplib.load_source(parse_qs(url.query).get("id", [""])[0])
            if not meta:
                return self.send_json({"error": "That video is gone."}, 404)
            meta.pop("path", None)
            self.send_json(meta)
        elif url.path == "/api/series":
            self.send_json({"items": storylib.load_series(sm.SETTINGS_DIR)})
        elif url.path == "/api/unfinished":
            self.send_json({"items": sm.list_unfinished()[:3]})
        elif url.path == "/api/voice/preview":
            q = parse_qs(url.query)
            voice = (q.get("voice") or [""])[0]
            speed = (q.get("speed") or ["calm"])[0]
            if voice not in VOICE_KEYS or speed not in sm.VOICE_SPEEDS:
                return self.send_json({"error": "Unknown voice."}, 400)
            folder = os.path.join(sm.SETTINGS_DIR, "voice_samples")
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, f"{voice}_{speed}.mp3")
            if not os.path.isfile(path) or os.path.getsize(path) == 0:
                try:
                    sm.online_voice(VOICE_SAMPLE, voice, path, sm.voice_rate("+0%", speed))
                except Exception as err:
                    if os.path.exists(path):
                        os.remove(path)
                    return self.send_json({"error": f"Couldn't reach Microsoft's voice service for a sample ({err})."}, 502)
            self.send_file(path, "audio/mpeg")
        elif url.path == "/api/videos":
            self.send_json(list_videos())
        elif url.path == "/api/videos/folder":
            self.send_json({"folder": os.path.abspath(sm.OUTPUT_DIR)})
        elif url.path.startswith("/video/"):
            name = os.path.basename(unquote(url.path[7:]))
            path = os.path.join(sm.OUTPUT_DIR, name)
            if name.endswith(".mp4") and os.path.isfile(path):
                dl = name if "download" in parse_qs(url.query) else None
                self.send_file(path, "video/mp4", dl)
            else:
                self.send_error(404)
        else:
            self.send_error(404)

    # ---- POST
    def do_POST(self):
        url = urlparse(self.path)
        if url.path == "/api/clips/upload":   # a raw video file, too big to send as JSON
            return self.post_clip_upload(url)
        body = self.read_json()
        route = url.path
        if route == "/api/generate":
            return self.post_generate(body)
        if route == "/api/resume":
            return self.post_resume(body)
        if route == "/api/discard":
            sm.discard_unfinished(str(body.get("key", "")))
            return self.send_json({"ok": True})
        if route == "/api/draft":
            idea = str(body.get("idea", "")).strip()
            if not idea:
                return self.send_json({"error": "Type an idea first."}, 400)
            seconds = sm.clamp_seconds(body.get("seconds", 45))
            story = story_from_body(body)
            sm.save_settings({"video_seconds": seconds})
            return self.start("draft", run_draft, idea, str(body.get("style", "")).strip(), seconds, story, pct=5)
        if route == "/api/hooks":
            script = body.get("script") if isinstance(body.get("script"), dict) else None
            return self.start("hooks", run_hooks, str(body.get("idea", "")).strip(), script, pct=5)
        if route == "/api/rewrite":
            script = body.get("script") if isinstance(body.get("script"), dict) else None
            index = body.get("index")
            if not script or not isinstance(index, int):
                return self.send_json({"error": "Nothing to rewrite."}, 400)
            return self.start("rewrite", run_rewrite, script, index, str(body.get("instruction", ""))[:300],
                              story_from_body(body), pct=10)
        if route == "/api/series/plan":
            topic = str(body.get("topic", "")).strip()
            if not topic:
                return self.send_json({"error": "Type what the series is about first."}, 400)
            try:
                parts = max(2, min(8, int(body.get("parts", 4))))
            except (TypeError, ValueError):
                parts = 4
            story = storylib.normalize({"format": body.get("story_format"), "tone": body.get("tone"),
                                        "bible": body.get("bible")})
            return self.start("series", run_series_plan, topic, parts, story["format"], story["tone"], story["bible"], pct=10)
        if route == "/api/series/save":
            try:
                series = storylib.clean_series(body.get("series"))
            except ValueError as err:
                return self.send_json({"error": f"That series can't be saved ({err})."}, 400)
            if not storylib.slug_ok(series["id"]):
                series["id"] = uuid.uuid4().hex[:8]
            items = [s for s in storylib.load_series(sm.SETTINGS_DIR) if s.get("id") != series["id"]]
            items.insert(0, series)
            storylib.save_series(sm.SETTINGS_DIR, items[:30])
            return self.send_json({"series": series})
        if route == "/api/series/delete":
            sid = str(body.get("id", ""))
            items = [s for s in storylib.load_series(sm.SETTINGS_DIR) if s.get("id") != sid]
            storylib.save_series(sm.SETTINGS_DIR, items)
            return self.send_json({"ok": True})
        if route == "/api/tiktok/send":
            entry = TOWN.find_made(str(body.get("name", "")))
            if not entry:
                return self.send_json({"error": "That video isn't in the town's list."}, 404)
            try:
                send_to_drafts(entry)
            except tiktoklib.TikTokError as err:
                return self.send_json({"error": str(err)}, 400)
            return self.send_json({"ok": True})
        if route == "/api/tiktok/disconnect":
            with TIKTOK_LOCK:
                accounts = tiktoklib.load_accounts(sm.SETTINGS_DIR)
                accounts.pop(str(body.get("district")), None)
                tiktoklib.save_accounts(sm.SETTINGS_DIR, accounts)
            return self.send_json({"ok": True})
        if route == "/api/creator":
            return self.post_creator(body)
        if route == "/api/update/check":
            threading.Thread(target=check_for_update, daemon=True).start()
            return self.send_json({"ok": True})
        if route == "/api/town/settings":
            try:
                return self.send_json({"settings": TOWN.update_settings(str(body.get("district")), body)})
            except ValueError as err:
                return self.send_json({"error": str(err)}, 400)
        if route == "/api/town/order":
            return self.post_town_order(body)
        if route == "/api/town/stats":
            try:
                entry = TOWN.set_stats(str(body.get("name", "")), body.get("views"), body.get("followers"),
                                       body.get("posted") if isinstance(body.get("posted"), bool) else None)
            except ValueError as err:
                return self.send_json({"error": str(err)}, 404)
            growth_follow_ups(entry["district"])
            return self.send_json({"ok": True})
        if route == "/api/windsor/sync":
            try:
                return self.send_json({"ok": True, "message": windsor_sync()})
            except windsorlib.WindsorError as err:
                WINDSOR["message"] = str(err)
                return self.send_json({"error": str(err)}, 400)
        if route == "/api/town/delete_video":
            name = os.path.basename(str(body.get("name", "")))
            if not TOWN.remove_made(name):
                return self.send_json({"error": "That video isn't in the posting plan anymore."}, 404)
            if body.get("file"):   # also delete the video and its notes from the Library
                path = os.path.join(sm.OUTPUT_DIR, name)
                try:
                    for f in (path, path[:-4] + ".txt"):
                        if name.endswith(".mp4") and os.path.isfile(f):
                            os.remove(f)
                except OSError as err:
                    return self.send_json({"error": f"Took it off the plan, but couldn't delete the file ({err}). "
                                                    "Close anything that is playing it and delete it from the Library."}, 500)
            return self.send_json({"ok": True})
        if route == "/api/town/remove":
            TOWN.remove_order(str(body.get("id", "")))
            return self.send_json({"ok": True})
        if route == "/api/shop/save":
            return self.post_shop_save(body)
        if route == "/api/shop/delete":
            shoplib.delete_product(sm.SETTINGS_DIR, str(body.get("id", "")))
            return self.send_json({"ok": True})
        if route.startswith("/api/clips/"):
            return self.post_clips(route, body)
        if route == "/api/shapes/setup":
            return self.start("shapesetup", run_shape_setup, message="Getting Shape Drops ready...", pct=2)
        if route == "/api/shapes/make":
            return self.post_shapes(body)
        if route == "/api/shop/generate":
            return self.post_shop_generate(body)
        if route == "/api/reveal":
            return self.post_reveal(body)
        if route == "/api/delete":
            return self.post_delete(body)
        if route == "/api/setup-ai-video":
            return self.start("setup_video", run_setup_video, pct=0)
        if route == "/api/setup-ai":
            return self.start("setup", run_setup, pct=0)
        if route == "/api/settings":
            return self.post_settings(body)
        self.send_error(404)

    def post_generate(self, body):
        idea = str(body.get("idea", "")).strip()
        script = body.get("script") if isinstance(body.get("script"), dict) else None
        if not idea and not script:
            return self.send_json({"error": "Type an idea first."}, 400)
        mode = body.get("mode") if body.get("mode") in ("stock", "ai_images", "mix") else None
        if mode in ("ai_images", "mix") and not ai.ai_ready():
            return self.send_json({"error": "AI images aren't set up yet. Click \"Set up AI images\" first."}, 400)
        story = story_from_body(body)
        remember = {}
        if mode:
            remember["visual_mode"] = mode
        if body.get("quality") in ai.SIZES:
            remember["ai_image_quality"] = body["quality"]
        seconds = sm.clamp_seconds(body.get("seconds", 45))
        remember["video_seconds"] = seconds
        if body.get("intro") in ("none", "subscribe", "follow", "both"):
            remember["intro_badge"] = body["intro"]
        image_style = body.get("image_style") if body.get("image_style") in sm.IMAGE_STYLES else "auto"
        remember["image_style"] = image_style
        if story and not story.get("part"):   # a series part follows its series, so don't overwrite the person's usual choices
            remember.update(story_format=story["format"], story_tone=story["tone"], story_ending=story["ending"])
        sm.save_settings(remember)
        self.start("video", run_job, idea, str(body.get("style", "")).strip(), mode, seconds, script,
                   None if image_style == "auto" else image_style, story)

    def send_page(self, title, text, back="/#town"):
        import html as _html
        title, text = _html.escape(str(title)), _html.escape(str(text))
        html = (f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                f"<title>{title}</title><body style='background:#04050b;color:#eef2ff;font:16px system-ui;display:grid;"
                f"place-items:center;min-height:100vh;margin:0;text-align:center;padding:20px'><div><h2>{title}</h2>"
                f"<p>{text}</p><p><a style='color:#22e4ff' href='{back}'>Back to Shorts Maker</a></p></div>"
                f"<script>setTimeout(()=>location.href='{back}',2500)</script>").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(html)))
        self.end_headers()
        self.wfile.write(html)

    def tiktok_connect(self, district):
        key, secret = tiktok_keys()
        if district not in townlib.DISTRICTS:
            return self.send_page("Unknown district", "Pick a district in Agent Town.")
        if not (key and secret):
            return self.send_page("Add your TikTok app first", "Paste your TikTok Client key and secret in Settings "
                                  "(the steps are listed there), then click Connect again.", "/#settings")
        import secrets as _secrets
        state = _secrets.token_urlsafe(24)
        verifier, challenge = tiktoklib.new_pkce()
        TIKTOK_LOGINS[state] = (district, verifier, time.time())
        self.send_response(302)
        self.send_header("Location", tiktoklib.authorize_url(key, PORT, state, challenge))
        self.end_headers()

    def tiktok_callback(self, q):
        state = (q.get("state") or [""])[0]
        login = TIKTOK_LOGINS.pop(state, None)
        if (q.get("error") or [""])[0]:
            return self.send_page("TikTok didn't connect", (q.get("error_description") or q.get("error"))[0])
        if not login or time.time() - login[2] > 900:
            return self.send_page("That sign-in expired", "Click Connect in Agent Town again.")
        district, verifier, _ = login
        key, secret = tiktok_keys()
        try:
            acc = tiktoklib.exchange_code(key, secret, (q.get("code") or [""])[0], PORT, verifier)
        except tiktoklib.TikTokError as err:
            return self.send_page("TikTok didn't connect", str(err))
        if "video.upload" not in acc.get("scope", "video.upload"):
            return self.send_page("Missing permission", "TikTok didn't grant video.upload. Turn it on for your app at "
                                  "developers.tiktok.com and connect again.")
        info = tiktoklib.user_info(acc["access_token"])
        acc["display_name"] = info.get("display_name", "")
        with TIKTOK_LOCK:
            accounts = tiktoklib.load_accounts(sm.SETTINGS_DIR)
            accounts[district] = acc
            tiktoklib.save_accounts(sm.SETTINGS_DIR, accounts)
        TOWN.log(district, "publisher", f"Connected to TikTok{(' as ' + acc['display_name']) if acc['display_name'] else ''}. "
                 "Finished videos will go to your drafts at their posting time.")
        self.send_page("TikTok connected", f"{townlib.DISTRICTS[district]['name']} will now send its videos to your TikTok drafts.")

    def post_creator(self, body):
        """Save the face that talks in UGC hooks, for one district."""
        from PIL import Image, ImageOps
        key = body.get("district")
        raw = body.get("image")
        if key not in ("shop", "whatif") or not isinstance(raw, str) or "," not in raw:
            return self.send_json({"error": "Pick a photo first."}, 400)
        try:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(base64.b64decode(raw.split(",", 1)[1])))).convert("RGB")
            img.thumbnail((1600, 1600))
        except Exception:
            return self.send_json({"error": "That file isn't a photo this app can read."}, 400)
        os.makedirs(ugclib.creators_dir(sm.SETTINGS_DIR), exist_ok=True)
        img.save(ugclib.creator_path(sm.SETTINGS_DIR, key), quality=92)
        return self.send_json({"ok": True, "url": f"/creator/{key}.jpg?t={int(time.time())}"})

    def post_town_order(self, body):
        district = body.get("district")
        if district == "whatif":
            idea = " ".join(str(body.get("idea", "")).split())[:200]
            if not idea:
                return self.send_json({"error": "Type a What if idea first."}, 400)
            TOWN.add_order("whatif", idea=idea, label=idea, by="you")
        elif district == "shop":
            product = next((p for p in shoplib.load_products(sm.SETTINGS_DIR) if p["id"] == body.get("product_id")), None)
            if not product:
                return self.send_json({"error": "Pick a product first (add one on the TikTok Shop tab)."}, 400)
            fmt = body.get("format") if body.get("format") in shoplib.SHOP_FORMATS else shoplib.DEFAULT_FORMAT
            TOWN.add_order("shop", product_id=product["id"], format=fmt, by="you",
                           label=f"{product['name']} ({shoplib.SHOP_FORMATS[fmt]['name']})")
        else:
            return self.send_json({"error": "Unknown district."}, 400)
        TOWN.log(district, "scout", "New order from you: " + TOWN.data["queue"][-1]["label"])
        self.send_json({"ok": True})

    def post_shop_save(self, body):
        raw = body.get("product") if isinstance(body.get("product"), dict) else {}
        old = next((p for p in shoplib.load_products(sm.SETTINGS_DIR) if p["id"] == raw.get("id")), None)
        raw = dict(raw, photos=old["photos"] if old else [])
        product = shoplib.normalize_product(raw)
        if not product:
            return self.send_json({"error": "Type the product's name first."}, 400)
        if isinstance(body.get("images"), list):
            save_photos(product, body["images"])
        shoplib.save_product(sm.SETTINGS_DIR, product)
        product["photo_urls"] = [f"/shop-photo/{product['id']}/{n}" for n in product["photos"]]
        self.send_json({"product": product})

    def post_shop_generate(self, body):
        product = next((p for p in shoplib.load_products(sm.SETTINGS_DIR) if p["id"] == body.get("product_id")), None)
        if not product:
            return self.send_json({"error": "Save the product first."}, 400)
        mode = body.get("mode") if body.get("mode") in ("stock", "ai_images", "mix") else None
        if mode in ("ai_images", "mix") and not ai.ai_ready():
            return self.send_json({"error": "AI images aren't set up yet. Click \"Set up AI images\" first."}, 400)
        try:
            count = int(body.get("count", 1))
        except (TypeError, ValueError):
            count = 1
        formats = shoplib.formats_for_batch(body.get("format"), count)
        cta = body.get("cta") if body.get("cta") in shoplib.CTAS else shoplib.DEFAULT_CTA
        seconds = sm.clamp_seconds(body.get("seconds", 30))
        image_style = body.get("image_style") if body.get("image_style") in sm.IMAGE_STYLES else None
        ugc_engine = body.get("ugc") if body.get("ugc") in ugclib.ENGINES else "off"
        if ugc_engine != "off" and not ugclib.has_creator(sm.SETTINGS_DIR, "shop"):
            return self.send_json({"error": "Add a creator photo first (the face that talks in the hook)."}, 400)
        s = sm.load_settings()
        if ugc_engine == "higgsfield" and not (s.get("higgsfield_key_id") and s.get("higgsfield_key_secret")):
            return self.send_json({"error": "Add your Higgsfield API key in Settings first, or pick the free creator."}, 400)
        self.start("shop", run_shop_batch, product, formats, cta, mode, seconds, image_style, ugc_engine,
                   message=f"Making {len(formats)} video(s)...")

    def post_clip_upload(self, url):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = 0
        name = unquote(parse_qs(url.query).get("name", ["video.mp4"])[0])
        try:
            meta = cliplib.add_source(self.rfile, length, name)
        except cliplib.ClipError as err:
            self.close_connection = True
            return self.send_json({"error": str(err)}, 400)
        self.send_json({"source": meta})

    def post_shapes(self, body):
        if not shapelib.status()["ready"]:
            return self.send_json({"error": "Shape Drops needs Blender (free). Click 'Set up Shape Drops' first."}, 400)
        try:
            count = max(1, min(30, int(body.get("count") or 5)))
        except (TypeError, ValueError):
            count = 5
        shapes = [x for x in body.get("shapes") or [] if x in shapelib.SHAPES]
        palettes = [x for x in body.get("palettes") or [] if x in shapelib.PALETTES]
        quality = body.get("quality") if body.get("quality") in shapelib.QUALITY else "hd"
        district = body.get("district") if body.get("district") in townlib.DISTRICTS else ""
        return self.start("shapes", run_shapes, count, shapes, palettes, quality, district,
                          message=f"Making {count} Shape Drop video{'s' if count > 1 else ''}...", pct=1)

    def post_clips(self, route, body):
        if route == "/api/clips/setup":
            return self.start("clipsetup", run_clip_setup, message="Getting Clip Studio ready...", pct=2)
        if route == "/api/clips/link":
            if body.get("rights") is not True:
                return self.send_json({"error": "Tick the box to confirm you own this video or have permission to clip it."}, 400)
            try:
                cliplib.resolve_link(body.get("url"))
            except cliplib.ClipError as err:
                return self.send_json({"error": str(err)}, 400)
            return self.start("cliplink", run_clip_link, str(body.get("url")).strip(), message="Opening the link...", pct=2)
        source_id = str(body.get("id", ""))
        if route == "/api/clips/delete":
            cliplib.delete_source(source_id)
            return self.send_json({"ok": True})
        meta = cliplib.load_source(source_id)
        if not meta:
            return self.send_json({"error": "That video is gone. Add it again."}, 404)
        if body.get("rights") is not True:
            return self.send_json({"error": "Tick the box to confirm you own this video or have permission to clip it."}, 400)
        if route == "/api/clips/find":
            if "faster-whisper" in cliplib.addons_missing():
                return self.send_json({"error": "Click \"Set up Clip Studio\" first (one time, free)."}, 400)
            try:
                count = max(1, min(12, int(body.get("count", 5))))
            except (TypeError, ValueError):
                count = 5
            length = body.get("length") if body.get("length") in cliplib.LENGTHS else "medium"
            quality = body.get("quality") if body.get("quality") in cliplib.QUALITIES else "fast"
            return self.start("clipfind", run_clip_find, source_id, count, length, quality,
                              message="Getting ready to listen...", pct=2)
        if route == "/api/clips/make":
            moments = meta.get("moments") or []
            picks = sorted({i for i in body.get("picks") or [] if isinstance(i, int) and 0 <= i < len(moments)})
            if not picks:
                return self.send_json({"error": "Tick at least one moment to make."}, 400)
            layout = body.get("layout") if body.get("layout") in cliplib.LAYOUTS else "auto"
            district = body.get("district") if body.get("district") in townlib.DISTRICTS else ""
            raw = body.get("titles") if isinstance(body.get("titles"), dict) else {}
            titles = {str(k): " ".join(str(v).split())[:70] for k, v in raw.items() if str(v).strip()}
            return self.start("clips", run_clip_make, source_id, picks, layout, body.get("captions") is not False,
                              body.get("title") is not False, district, titles,
                              message=f"Making {len(picks)} clip(s)...", pct=2)
        self.send_error(404)

    def post_resume(self, body):
        st = sm.get_unfinished(str(body.get("key", "")))
        if not st:
            return self.send_json({"error": "That unfinished video is no longer available."}, 404)
        if st.get("mode_arg") in ("ai_images", "mix") and not ai.ai_ready():
            return self.send_json({"error": "AI images aren't set up on this computer."}, 400)
        self.start("video", run_job, st.get("idea", ""), st.get("style", ""), st.get("mode_arg"), st.get("seconds"),
                   st["script"] if st.get("from_project") else None, st.get("image_arg"), st.get("story_arg"),
                   message="Picking up where it left off...")

    def post_reveal(self, body):
        name = os.path.basename(str(body.get("name", "")))
        path = os.path.join(sm.OUTPUT_DIR, name)
        if not name:   # just open the videos folder
            os.makedirs(sm.OUTPUT_DIR, exist_ok=True)
            folder = os.path.abspath(sm.OUTPUT_DIR)
            try:
                opener = "explorer" if sys.platform == "win32" else "open" if sys.platform == "darwin" else "xdg-open"
                subprocess.Popen([opener, os.path.normpath(folder)])
            except OSError as err:
                return self.send_json({"error": f"Couldn't open the folder ({err}). Your videos are in: {folder}"}, 500)
            return self.send_json({"ok": True})
        if not name.endswith(".mp4") or not os.path.isfile(path):
            return self.send_json({"error": "That video wasn't found."}, 404)
        try:  # show the file in File Explorer / Finder so it can be dragged onto an upload page
            if sys.platform == "win32":
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", path])
            else:
                subprocess.Popen(["xdg-open", os.path.dirname(path)])
        except OSError as err:
            return self.send_json({"error": f"Couldn't open the folder ({err}). The video is in: {os.path.dirname(path)}"}, 500)
        self.send_json({"ok": True})

    def post_delete(self, body):
        name = os.path.basename(str(body.get("name", "")))
        path = os.path.join(sm.OUTPUT_DIR, name)
        if not name.endswith(".mp4") or not os.path.isfile(path):
            return self.send_json({"error": "That video wasn't found."}, 404)
        try:
            os.remove(path)
            TOWN.remove_made(name)   # a deleted video can't be posted, so take it off the posting plan too
            notes = path[:-4] + ".txt"
            if os.path.isfile(notes):
                os.remove(notes)
        except OSError as err:
            return self.send_json({"error": f"Couldn't delete it ({err}). Close anything that is playing it and try again."}, 500)
        self.send_json({"ok": True})

    def post_settings(self, body):
        updates = {}
        for k in ("pexels_key", "pixabay_key", "higgsfield_key_id", "higgsfield_key_secret",
                  "tiktok_client_key", "tiktok_client_secret", "windsor_api_key"):
            if str(body.get(k, "")).strip():
                updates[k] = body[k]
        for k in ("ollama_model", "voice", "ai_image_quality", "visual_mode", "image_style"):
            if str(body.get(k, "")).strip():
                updates[k] = body[k]
        if body.get("ai_motion") in ("still", "video"):
            updates["ai_motion"] = body["ai_motion"]
        if body.get("voice_speed") in sm.VOICE_SPEEDS:
            updates["voice_speed"] = body["voice_speed"]
        if body.get("voice") in VOICE_KEYS and body.get("voice_picked"):
            updates["voice_picked"] = True
        if body.get("ai_memory") in ai.MEMORY_MODES:
            updates["ai_memory"] = body["ai_memory"]
            if body["ai_memory"] == "auto":   # back to normal: forget an earlier automatic switch
                try:
                    os.remove(ai.LOW_MARK)
                except OSError:
                    pass
        if body.get("story_format") in storylib.STORY_FORMATS:
            updates["story_format"] = body["story_format"]
        if body.get("story_tone") in storylib.TONES:
            updates["story_tone"] = body["story_tone"]
        if body.get("story_ending") in storylib.ENDINGS:
            updates["story_ending"] = body["story_ending"]
        sm.save_settings(updates)
        self.send_json({"ok": True})


def supervise():
    """A tiny parent process that keeps the real app running. When the app updates itself it exits with
    RESTART_CODE and is started again straight away, in the same window, without opening a new browser tab."""
    first = True
    while True:
        env = dict(os.environ, SHORTS_SUPERVISED="1")
        if not first:
            env["SHORTS_NO_BROWSER"] = "1"
        proc = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--serve"], env=env)
        try:
            code = proc.wait()
        except KeyboardInterrupt:
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()
            return
        if code != RESTART_CODE:
            sys.exit(code)
        first = False
        time.sleep(0.5)


def main():
    if "--serve" not in sys.argv and not os.environ.get("SHORTS_NO_SUPERVISOR"):
        return supervise()
    serve()


def serve():
    os.makedirs(sm.OUTPUT_DIR, exist_ok=True)
    server = None
    for _ in range(20):   # right after a restart the old copy may need a moment to let go of the port
        try:
            server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
            break
        except OSError:
            time.sleep(0.5)
    if not server:
        raise SystemExit(f"Port {PORT} is already in use. Is Shorts Maker already open in another window?")
    SERVER["httpd"] = server
    url = f"http://localhost:{PORT}"
    threading.Thread(target=town_loop, daemon=True).start()
    if os.environ.get("SHORTS_SUPERVISED") and not os.environ.get("SHORTS_NO_UPDATES"):
        threading.Thread(target=update_loop, daemon=True).start()
    print(f"\nShorts Maker is running at {url}" + (f"  (version {BUILD[:7]})" if not BUILD.startswith("local") else ""))
    print("Keep this window open while you use it. Press Ctrl+C (or close the window) to stop.\n")
    if not os.environ.get("SHORTS_NO_BROWSER"):
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
