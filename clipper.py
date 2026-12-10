"""
Shorts Maker - Clip Studio.

Turns one long video (a podcast, a stream, a vlog) into short vertical clips:

1. Transcribe: faster-whisper writes down every word with its time, on your own computer.
2. Find the best moments: the local Ollama model reads the transcript and picks the parts that work on their
   own as a short, with a hook title for each. Without Ollama a simple word-based score is used instead.
3. Cut: FFmpeg cuts each moment, turns it into a 9:16 vertical video (following the speaker's face when it can
   find one, or fitting the whole picture on a blurred background), burns in word-by-word captions and puts
   the hook title on top for the first seconds.

Only clip videos you made yourself or have permission to use. Nothing here downloads videos from the internet.

License: MIT (see LICENSE)
"""

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

from PIL import Image, ImageDraw

import shorts_maker as sm

CLIP_DIR = os.path.join(sm.SETTINGS_DIR, "clips")
SOURCE_DIR = os.path.join(CLIP_DIR, "sources")
VIDEO_EXTS = (".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi")
MAX_SOURCES = 12
MAX_UPLOAD = 20 * 1024 ** 3   # 20 GB

LENGTHS = {   # key: (shortest, longest, what the page calls it)
    "short": (15, 30, "15-30 seconds"),
    "medium": (25, 60, "25-60 seconds"),
    "long": (45, 90, "45-90 seconds"),
}
QUALITIES = {"fast": "base", "better": "small"}   # faster-whisper model sizes
LAYOUTS = ("auto", "face", "center", "fit")
TITLE_SECONDS = 4.0
TITLE_Y = 250
ADDONS = [("faster_whisper", "faster-whisper"), ("cv2", "opencv-python-headless<5")]   # OpenCV 5 dropped the face finder used here


class ClipError(Exception):
    pass


# --------------------------------------------------------------------------- add-ons

def addons_missing():
    """pip names of the free add-ons Clip Studio still needs (transcripts need faster-whisper; face
    following needs OpenCV)."""
    missing = []
    for module, pip_name in ADDONS:
        try:
            __import__(module)
        except ImportError:
            missing.append(pip_name)
    return missing


def install_addons(progress):
    missing = addons_missing()
    if not missing:
        progress(100, "Clip Studio is ready.")
        return
    progress(10, "Downloading the clipping add-ons (about 200 MB, one time only)...")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", *missing],
                       capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        raise ClipError("Couldn't install the clipping add-ons. Close Shorts Maker, open a terminal and run:\n"
                        f"python -m pip install {' '.join(missing)}\n\n{r.stderr[-600:]}")
    import importlib
    importlib.invalidate_caches()
    progress(100, "Clip Studio is ready.")


# --------------------------------------------------------------------------- source videos

def _meta_path(source_id):
    return os.path.join(SOURCE_DIR, source_id + ".json")


def id_ok(source_id):
    return bool(re.fullmatch(r"[a-f0-9]{10}", str(source_id or "")))


def load_source(source_id):
    if not id_ok(source_id):
        return None
    try:
        with open(_meta_path(source_id), encoding="utf-8") as f:
            meta = json.load(f)
    except (OSError, ValueError):
        return None
    meta["path"] = os.path.join(SOURCE_DIR, meta["file"])
    return meta if os.path.isfile(meta["path"]) else None


def save_source(meta):
    data = {k: v for k, v in meta.items() if k != "path"}
    os.makedirs(SOURCE_DIR, exist_ok=True)
    tmp = _meta_path(meta["id"]) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, _meta_path(meta["id"]))


def list_sources():
    out = []
    if os.path.isdir(SOURCE_DIR):
        for f in os.listdir(SOURCE_DIR):
            if f.endswith(".json") and id_ok(f[:-5]):
                meta = load_source(f[:-5])
                if meta:
                    meta.pop("path", None)
                    meta.pop("transcripts", None)
                    out.append(meta)
    return sorted(out, key=lambda m: m.get("added", 0), reverse=True)


def delete_source(source_id):
    if not id_ok(source_id):
        return
    for f in os.listdir(SOURCE_DIR) if os.path.isdir(SOURCE_DIR) else []:
        if f.startswith(source_id):
            try:
                os.remove(os.path.join(SOURCE_DIR, f))
            except OSError:
                pass


def add_source(stream, length, filename, progress=None, link=""):
    """Save a video (read straight from the request or a download, in pieces, so huge files are fine).
    length can be None when the size isn't known ahead of time (some download links)."""
    name = os.path.basename(str(filename or "video.mp4"))[:120] or "video.mp4"
    ext = os.path.splitext(name)[1].lower()
    if ext not in VIDEO_EXTS:
        raise ClipError("That doesn't look like a video. Use an MP4, MOV, MKV, WEBM or M4V file.")
    if length is not None and (length <= 0 or length > MAX_UPLOAD):
        raise ClipError("That file is empty or bigger than 20 GB.")
    os.makedirs(SOURCE_DIR, exist_ok=True)
    olds = list_sources()
    for old in olds[MAX_SOURCES - 1:]:   # keep the folder from filling up the disk
        delete_source(old["id"])
    source_id = uuid.uuid4().hex[:10]
    path = os.path.join(SOURCE_DIR, source_id + ext)
    got, shown = 0, 0.0
    try:
        with open(path, "wb") as f:
            while length is None or got < length:
                chunk = stream.read(1 << 20 if length is None else min(1 << 20, length - got))
                if not chunk:
                    if length is None:
                        break
                    raise ClipError("The video stopped before the whole file arrived. Try again.")
                f.write(chunk)
                got += len(chunk)
                if got > MAX_UPLOAD:
                    raise ClipError("That file is bigger than 20 GB.")
                if progress and time.time() - shown > 1:
                    shown = time.time()
                    progress(got, length)
        if not got:
            raise ClipError("That link gave an empty file.")
        info = probe(path)
    except Exception:
        try:
            os.remove(path)
        except OSError:
            pass
        raise
    meta = {"id": source_id, "file": source_id + ext, "name": name, "size": got, "added": time.time(),
            "duration": info["duration"], "width": info["width"], "height": info["height"], "moments": []}
    if link:
        meta["link"] = link
    save_source(meta)
    meta.pop("file")
    return meta


# --------------------------------------------------------------------------- videos from a link

APP_HOSTS = re.compile(r"(^|\.)(youtube\.com|youtu\.be|tiktok\.com|instagram\.com|facebook\.com|fb\.watch|"
                       r"twitter\.com|x\.com|twitch\.tv|kick\.com|vimeo\.com|snapchat\.com|reddit\.com|redd\.it|"
                       r"threads\.net|rumble\.com|dailymotion\.com)$", re.I)
APP_LINK_HELP = ("Links to YouTube, TikTok, Instagram and other apps can't be clipped: saving videos from those apps "
                 "breaks their rules, and it's how accounts get banned for reposting. If it's your own video, download "
                 "it from the app (YouTube Studio > Download, or TikTok > Save video) and add the file here, or put it "
                 "in Google Drive or Dropbox and paste that link.")
TYPE_EXT = {"video/mp4": ".mp4", "video/quicktime": ".mov", "video/webm": ".webm", "video/x-matroska": ".mkv",
            "video/x-m4v": ".m4v", "video/x-msvideo": ".avi"}


def resolve_link(url):
    """Turn a share link into a direct download link. Returns (download_url, kind)."""
    from urllib.parse import urlparse, parse_qs, urlencode, urlunparse
    url = str(url or "").strip()
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ClipError("Paste a full link that starts with https://")
    host = u.hostname.lower()
    if APP_HOSTS.search(host):
        raise ClipError(APP_LINK_HELP)
    if host in ("drive.google.com", "docs.google.com"):
        m = re.search(r"/d/([\w-]{10,})", u.path)
        file_id = m.group(1) if m else (parse_qs(u.query).get("id") or [""])[0]
        if not re.fullmatch(r"[\w-]{10,}", file_id or ""):
            raise ClipError("That Google Drive link isn't a link to one file. In Drive, right-click the video, "
                            "choose Share > Copy link, and paste that.")
        return f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t", "drive"
    if host.endswith("dropbox.com"):
        q = parse_qs(u.query)
        q.pop("dl", None)
        q["dl"] = ["1"]
        return urlunparse(u._replace(query=urlencode(q, doseq=True))), "dropbox"
    return url, "direct"


def _name_from(resp, url):
    from urllib.parse import unquote, urlparse
    cd = resp.headers.get("Content-Disposition") or ""
    m = re.search(r"filename\*=UTF-8''([^;]+)", cd, re.I) or re.search(r'filename="?([^";]+)"?', cd, re.I)
    name = unquote(m.group(1)).strip() if m else os.path.basename(unquote(urlparse(url).path))
    name = re.sub(r'[\\/:*?"<>|]+', " ", name).strip() or "video"
    if os.path.splitext(name)[1].lower() not in VIDEO_EXTS:
        ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        name = os.path.splitext(name)[0] + TYPE_EXT.get(ctype, ".mp4")
    return name


def add_from_link(url, progress=None):
    """Download a video from a direct link, Google Drive or Dropbox and add it like an upload."""
    say = progress or (lambda pct, msg: None)
    direct, kind = resolve_link(url)
    say(3, "Opening the link...")
    try:
        resp = sm._http_get(direct, timeout=60)
    except Exception as err:
        code = getattr(err, "code", None)
        if code in (401, 403, 404):
            raise ClipError("That link is private or gone. Set sharing to \"Anyone with the link\" and try again.")
        raise ClipError(f"Couldn't open that link ({err}).")
    with resp:
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if "text/html" in ctype:
            raise ClipError("That link opens a web page, not a video file. "
                            + ("Check that sharing is set to \"Anyone with the link\"." if kind != "direct" else
                               "Use a link that goes straight to the video file (it usually ends in .mp4), "
                               "or a Google Drive or Dropbox share link."))
        try:
            length = int(resp.headers.get("Content-Length") or 0) or None
        except ValueError:
            length = None
        name = _name_from(resp, direct)

        def report(got, total):
            mb = got / 1e6
            if total:
                say(5 + int(90 * got / total), f"Downloading {name}: {mb:,.0f} of {total / 1e6:,.0f} MB")
            else:
                say(50, f"Downloading {name}: {mb:,.0f} MB so far")
        return add_source(resp, length, name, progress=report, link=url.strip())


def probe(path):
    """Length and picture size of a video, read from FFmpeg's report."""
    r = subprocess.run([sm.FFMPEG, "-hide_banner", "-i", path], capture_output=True, text=True, errors="replace")
    dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", r.stderr)
    size = re.search(r"Stream #[^\n]*Video:[^\n]*?\b(\d{2,5})x(\d{2,5})\b", r.stderr)
    if not dur or not size:
        raise ClipError("Couldn't read that video. Try exporting it again as an MP4.")
    if not re.search(r"Stream #[^\n]*Audio:", r.stderr):
        raise ClipError("That video has no sound, so there's nothing to transcribe.")
    w, h = int(size.group(1)), int(size.group(2))
    if re.search(r"rotate\s*:\s*-?(90|270)", r.stderr) or re.search(r"rotation of -?(90|270)", r.stderr):
        w, h = h, w   # phone videos filmed upright
    seconds = int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3))
    if seconds < 20:
        raise ClipError("That video is shorter than 20 seconds. Clip Studio is for longer videos.")
    return {"duration": round(seconds, 2), "width": w, "height": h}


def clock(seconds):
    s = int(max(0, seconds))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


# --------------------------------------------------------------------------- 1. transcript

def transcribe(meta, quality="fast", progress=None):
    """Every word with its start and end time. Saved next to the video so it's only done once."""
    model_name = QUALITIES.get(quality, "base")
    cache = os.path.join(SOURCE_DIR, f"{meta['id']}.words-{model_name}.json")
    try:
        with open(cache, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        pass
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise ClipError("Clip Studio needs its free add-ons first. Click \"Set up Clip Studio\".")
    say = progress or (lambda pct, msg: None)
    say(3, f"Loading the speech-to-text model ({model_name}). The first time it downloads it...")
    try:
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
    except Exception as err:
        raise ClipError(f"Couldn't load the speech-to-text model: {err}")
    total = max(1.0, float(meta.get("duration") or 1))
    segments, info = model.transcribe(meta["path"], word_timestamps=True, vad_filter=True, beam_size=1)
    words = []
    started = time.time()
    for seg in segments:
        for w in seg.words or []:
            text = w.word.strip()
            if text:
                words.append({"w": text, "s": round(float(w.start), 2), "e": round(float(w.end), 2)})
        done = min(1.0, seg.end / total)
        left = (time.time() - started) / done * (1 - done) if done > 0.02 else 0
        say(3 + int(done * 72), f"Writing down what's said: {clock(seg.end)} of {clock(total)}"
            + (f" (about {max(1, round(left / 60))} min left)" if left > 60 else ""))
    if not words:
        raise ClipError("No speech was found in that video. Clip Studio works on videos where people talk.")
    data = {"language": getattr(info, "language", ""), "words": words}
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return data


def sentences(words, longest=14.0):
    """Group words into sentences (by punctuation, long pauses, or a length cap)."""
    out, cur = [], []
    for i, w in enumerate(words):
        if cur and (w["s"] - words[i - 1]["e"] > 1.2 or w["e"] - words[cur[0]]["s"] > longest):
            out.append(cur)
            cur = []
        cur.append(i)
        if re.search(r"[.!?]$", w["w"]):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [{"s": words[c[0]]["s"], "e": words[c[-1]]["e"], "first": c[0], "last": c[-1],
             "text": " ".join(words[i]["w"] for i in c)} for c in out]


# --------------------------------------------------------------------------- 2. the best moments

MOMENT_PROMPT = """You are a top short-form video editor. Below is part of a video transcript, one sentence per line:
[line number] (time) text

Pick the {count} best moments to post as separate TikTok clips. A great clip:
- opens with a line that grabs attention right away (a bold claim, a question, a surprise, a strong emotion)
- makes sense on its own, without the rest of the video
- has a payoff: a story that lands, a useful tip, a funny or shocking moment, a strong opinion
- is {shortest} to {longest} seconds long (check the times)

For each moment give:
- start and end: the first and last line numbers (a run of lines)
- title: a hook title for the top of the clip, under 9 words, that makes people want to watch. Use only what is said.
- caption: a short TikTok caption with 3 to 5 hashtags
- score: 1 to 100, how likely it is to do well
- why: one short reason

Transcript:
{lines}

Return ONLY valid JSON: {{"moments": [{{"start": 12, "end": 20, "title": "...", "caption": "...", "score": 85, "why": "..."}}]}}"""

HOOK_WORDS = re.compile(r"\b(secret|never|always|worst|best|crazy|insane|actually|truth|mistake|money|"
                        r"million|nobody|everyone|stop|why|how|wrong|shocking|honestly|literally|wild|"
                        r"craziest|favorite|hate|love|lesson|realized|story)\b", re.I)


def ask_ollama(prompt, settings):
    """Ollama with a bigger memory window than usual, because transcripts are long."""
    body = json.dumps({"model": settings["ollama_model"], "messages": [{"role": "user", "content": prompt}],
                       "format": "json", "stream": False,
                       "options": {"num_ctx": 8192, "temperature": 0.3}}).encode()
    req = urllib.request.Request(settings["ollama_url"].rstrip("/") + "/api/chat", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=900) as resp:
            return json.loads(resp.read())["message"]["content"]
    except urllib.error.HTTPError as err:
        raise ClipError(f"Ollama returned an error ({err.code}). Is the model '{settings['ollama_model']}' pulled?")
    except OSError:
        raise ClipError("Couldn't reach Ollama.")


def blocks(sents, max_words=1300, overlap=6):
    """Split a long transcript into pieces the model can read at once (with a little overlap)."""
    out, start = [], 0
    while start < len(sents):
        n, end = 0, start
        while end < len(sents) and (n == 0 or n + len(sents[end]["text"].split()) <= max_words):
            n += len(sents[end]["text"].split())
            end += 1
        out.append((start, end))
        if end >= len(sents):
            break
        start = max(start + 1, end - overlap)
    return out


def _fit(sents, a, b, shortest, longest):
    """Grow or trim a run of sentences [a..b] so it lasts between shortest and longest seconds."""
    a, b = max(0, min(a, len(sents) - 1)), max(0, min(b, len(sents) - 1))
    if b < a:
        a, b = b, a
    while sents[b]["e"] - sents[a]["s"] < shortest and (b + 1 < len(sents) or a > 0):
        if b + 1 < len(sents):
            b += 1
        else:
            a -= 1
    while sents[b]["e"] - sents[a]["s"] > longest and b > a:
        b -= 1
    return a, b


def clean_moments(data, sents, shortest, longest, offset=0):
    """Check the model's picks: real line numbers, sensible lengths, a title and a caption."""
    raw = data.get("moments") if isinstance(data, dict) else data
    if not isinstance(raw, list):
        raw = next((v for v in data.values() if isinstance(v, list)), []) if isinstance(data, dict) else []
    out = []
    for m in raw:
        if not isinstance(m, dict):
            continue
        try:
            a, b = int(m.get("start")), int(m.get("end", m.get("start")))
        except (TypeError, ValueError):
            continue
        a, b = a - offset, b - offset
        if not (0 <= a < len(sents)) or b < 0:
            continue
        a, b = _fit(sents, a, min(b, len(sents) - 1), shortest, longest)
        title = " ".join(str(m.get("title") or "").split()).strip().strip('"')[:70] or _title_from(sents[a]["text"])
        caption = " ".join(str(m.get("caption") or "").split())[:300]
        try:
            score = max(1, min(100, int(float(m.get("score", 60)))))
        except (TypeError, ValueError):
            score = 60
        out.append({"a": a, "b": b, "title": title, "caption": caption, "score": score,
                    "why": " ".join(str(m.get("why") or "").split())[:200]})
    return out


def _title_from(text):
    words = re.sub(r"[^\w' ?!-]", "", text).split()
    return (" ".join(words[:8]) + ("..." if len(words) > 8 else "")) or "Watch this"


def heuristic_moments(sents, shortest, longest, count):
    """No AI available: score windows by talk speed, questions, exclamations and hook words."""
    target = (shortest + longest) / 2
    found = []
    for a in range(len(sents)):
        b = a
        while b + 1 < len(sents) and sents[b]["e"] - sents[a]["s"] < target:
            b += 1
        dur = sents[b]["e"] - sents[a]["s"]
        if dur < shortest:
            continue
        text = " ".join(s["text"] for s in sents[a:b + 1])
        n = len(text.split())
        first = sents[a]["text"]
        score = (n / max(dur, 1)) * 10 + text.count("?") * 3 + text.count("!") * 3 + len(HOOK_WORDS.findall(text)) * 2
        score += 8 if "?" in first or HOOK_WORDS.search(first) else 0
        found.append({"a": a, "b": b, "title": _title_from(first), "caption": "", "score": score,
                      "why": "Lots of talking and strong words"})
    if not found:
        return []
    top = max(f["score"] for f in found) or 1
    for f in found:
        f["score"] = max(1, min(99, int(40 + 55 * f["score"] / top)))
    return pick_best(found, sents, count)


def pick_best(found, sents, count):
    """Highest scores first, without two clips that mostly overlap."""
    chosen = []
    for m in sorted(found, key=lambda m: -m["score"]):
        s, e = sents[m["a"]]["s"], sents[m["b"]]["e"]
        clash = False
        for c in chosen:
            cs, ce = sents[c["a"]]["s"], sents[c["b"]]["e"]
            if min(e, ce) - max(s, cs) > 0.3 * min(e - s, ce - cs):
                clash = True
                break
        if not clash:
            chosen.append(m)
        if len(chosen) >= count:
            break
    return chosen


def finish_moments(chosen, sents, words, source_name=""):
    out = []
    for m in chosen:
        s = max(0.0, sents[m["a"]]["s"] - 0.15)
        e = sents[m["b"]]["e"] + 0.35
        text = " ".join(x["text"] for x in sents[m["a"]:m["b"] + 1])
        caption = m["caption"] or f"{m['title']} #fyp #podcast #clips #foryou"
        out.append({"start": round(s, 2), "end": round(e, 2), "title": m["title"], "caption": caption,
                    "score": m["score"], "why": m["why"], "text": text[:600],
                    "first": sents[m["a"]]["first"], "last": sents[m["b"]]["last"]})
    return out


def find_moments(meta, settings, count=5, length="medium", quality="fast", progress=None, ask=None):
    """Transcribe the video and pick the best clips. Returns (moments, warnings)."""
    say = progress or (lambda pct, msg: None)
    shortest, longest, _ = LENGTHS.get(length, LENGTHS["medium"])
    count = max(1, min(12, int(count)))
    data = transcribe(meta, quality, say)
    words = data["words"]
    sents = sentences(words)
    warnings = []
    found = []
    pieces = blocks(sents)
    ask = ask or ask_ollama
    try:
        per = max(2, min(5, -(-count * 2 // len(pieces))))
        for n, (a, b) in enumerate(pieces):
            say(76 + int(20 * n / len(pieces)), f"Reading the transcript for the best moments ({n + 1} of {len(pieces)})...")
            lines = "\n".join(f"[{i}] ({clock(sents[i]['s'])}) {sents[i]['text']}" for i in range(a, b))
            prompt = MOMENT_PROMPT.format(count=per, shortest=shortest, longest=longest, lines=lines)
            reply = ask(prompt, settings)
            try:
                picked = clean_moments(sm._first_json(re.sub(r"```(?:json)?", "", reply)), sents, shortest, longest)
            except ValueError:
                picked = []
            found += [m for m in picked if a <= m["a"] < b]
        if not found:
            raise ClipError("The AI didn't pick any moments.")
        chosen = pick_best(found, sents, count)
    except (ClipError, sm.PipelineError) as err:
        warnings.append(f"{err} Picked moments by how lively the talking is instead. Start Ollama for smarter picks.")
        chosen = heuristic_moments(sents, shortest, longest, count)
    if not chosen:
        raise ClipError(f"The video is too short for {LENGTHS.get(length, LENGTHS['medium'])[2]} clips. Try a shorter clip length.")
    return finish_moments(chosen, sents, words, meta.get("name", "")), warnings


# --------------------------------------------------------------------------- 3. framing (9:16)

def _frames(path, start, dur, src_w, src_h, fps=2, width=320):
    """Small gray frames from part of a video, as numpy arrays (decoded by FFmpeg, so any format works)."""
    import numpy as np
    h = max(2, int(round(width * src_h / src_w / 2)) * 2)
    r = subprocess.run([sm.FFMPEG, "-v", "error", "-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", path,
                        "-vf", f"fps={fps},scale={width}:{h},format=gray", "-f", "rawvideo", "-"],
                       capture_output=True)
    n = len(r.stdout) // (width * h)
    if not n:
        return []
    return list(np.frombuffer(r.stdout, dtype=np.uint8)[: n * width * h].reshape(n, h, width))


def face_centers(path, start, dur, src_w, src_h, fps=2):
    """Where the main face is (0..1 across the picture) in each sampled frame, or None when there isn't one.
    Returns None if OpenCV isn't installed."""
    try:
        import cv2
        det = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
        if det.empty():
            return None
    except Exception:   # not installed, or a version without the face finder
        return None
    frames = _frames(path, start, dur, src_w, src_h, fps)
    if not frames:
        return None
    out, last = [], None
    for f in frames:
        faces = det.detectMultiScale(f, scaleFactor=1.15, minNeighbors=5, minSize=(max(16, f.shape[1] // 20),) * 2)
        if len(faces) == 0:
            out.append(None)
            continue
        # the biggest face, but stick with the one we were following if it's still about as big
        faces = sorted(faces, key=lambda r: -r[2] * r[3])
        best = faces[0]
        if last is not None:
            near = min(faces, key=lambda r: abs((r[0] + r[2] / 2) / f.shape[1] - last))
            if near[2] * near[3] >= 0.6 * best[2] * best[3]:
                best = near
        last = (best[0] + best[2] / 2) / f.shape[1]
        out.append(last)
    return out


def plan_camera(centers, fps=2, dead_zone=0.10, hold=2):
    """Turn face positions into calm camera moves: stay put while the face is near the middle of the
    frame, and glide over only when it has clearly moved for a moment. Returns [(time, center)]."""
    seen = [c for c in centers if c is not None]
    if not seen:
        return [(0.0, 0.5)]
    first = sorted(seen[:6])[len(seen[:6]) // 2]
    keys, cur, away = [(0.0, first)], first, []
    for i, c in enumerate(centers):
        if c is None or abs(c - cur) <= dead_zone:
            away = []
            continue
        away.append(c)
        if len(away) >= hold:
            cur = sorted(away)[len(away) // 2]
            keys.append((max(0.0, (i - hold + 1) / fps), cur))
            away = []
    return keys


def crop_x_expr(keys, src_w, crop_w, glide=0.4):
    """An FFmpeg expression for the crop's left edge over time: a sum of short glides between key points."""
    def left(c):
        return max(0, min(src_w - crop_w, int(round(c * src_w - crop_w / 2))))
    expr = str(left(keys[0][1]))
    for (_, c0), (t, c1) in zip(keys, keys[1:]):
        d = left(c1) - left(c0)
        if d:
            expr += f"+({d})*clip((t-{t:.2f})/{glide},0,1)"
    return expr


def choose_layout(layout, centers):
    if layout in ("center", "fit"):
        return layout
    if centers is None:
        return "center" if layout == "face" else "fit"
    found = sum(c is not None for c in centers) / max(1, len(centers))
    if layout == "face":
        return "face" if found > 0 else "center"
    return "face" if found >= 0.35 else "fit"


# --------------------------------------------------------------------------- 4. captions and title

def render_title(text, path):
    """The hook title: bold black words on a white card, like the top clipping accounts use."""
    W = sm.WIDTH
    size = 64
    while True:
        font = sm.load_font(size)
        words, lines, cur = text.split(), [], ""
        for w in words:
            test = (cur + " " + w).strip()
            if cur and font.getlength(test) > W - 220:
                lines.append(cur)
                cur = w
            else:
                cur = test
        lines.append(cur)
        if len(lines) <= 3 or size <= 40:
            break
        size -= 6
    line_h = int(size * 1.22)
    pad = 30
    box_w = int(max(font.getlength(line) for line in lines)) + pad * 2
    box_h = line_h * len(lines) + pad * 2 - int(size * 0.15)
    img = Image.new("RGBA", (W, box_h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0 = (W - box_w) // 2
    d.rounded_rectangle((x0, 10, x0 + box_w, 10 + box_h), radius=28, fill=(255, 255, 255, 245))
    y = 10 + pad
    for line in lines:
        d.text((W / 2, y), line, font=font, fill=(12, 12, 18), anchor="ma")
        y += line_h
    img.save(path)


def caption_track(words, start, end, tmp):
    """Word-by-word captions as one picture track (an FFmpeg concat list of PNGs with durations)."""
    inside = [w for w in words if w["e"] > start + 0.05 and w["s"] < end - 0.05]
    blank = os.path.join(tmp, "blank.png")
    Image.new("RGBA", (sm.WIDTH, sm.CAPTION_H), (0, 0, 0, 0)).save(blank)
    entries, t = [], 0.0
    texts = [w["w"] for w in inside]
    for chunk in sm.chunk_words(texts):
        chunk_end = min(end, inside[chunk[-1]]["e"] + 0.25) - start
        nxt = chunk[-1] + 1
        if nxt < len(inside):
            chunk_end = min(chunk_end, inside[nxt]["s"] - start)
        for k, wi in enumerate(chunk):
            ws = max(0.0, inside[wi]["s"] - start)
            we = inside[chunk[k + 1]]["s"] - start if k + 1 < len(chunk) else chunk_end
            if ws > t + 0.01:
                entries.append((blank, ws - t))
                t = ws
            we = max(we, t + 0.05)
            png = os.path.join(tmp, f"cap{wi}.png")
            sm.render_caption([texts[j] for j in chunk], chunk.index(wi), png)
            entries.append((png, we - t))
            t = we
    total = end - start
    if t < total:
        entries.append((blank, total - t))
    listfile = os.path.join(tmp, "captions.txt")
    with open(listfile, "w", encoding="utf-8") as f:
        f.write("ffconcat version 1.0\n")
        for png, d in entries:
            f.write("file '" + png.replace("\\", "/").replace("'", "'\\''") + f"'\nduration {d:.3f}\n")
        f.write("file '" + entries[-1][0].replace("\\", "/").replace("'", "'\\''") + "'\n")
    return listfile


# --------------------------------------------------------------------------- 5. cutting a clip

def run_with_progress(cmd, total, report):
    """Run FFmpeg and report how far along it is (0..1) every second or so."""
    import tempfile
    with tempfile.TemporaryFile() as log:
        proc = subprocess.Popen(cmd[:1] + ["-nostats", "-progress", "pipe:1"] + cmd[1:], stdout=subprocess.PIPE,
                                stderr=log, text=True, errors="replace")
        last = 0.0
        for line in proc.stdout:
            if line.startswith(("out_time_us=", "out_time_ms=")):
                try:
                    done = min(1.0, int(line.split("=", 1)[1]) / 1e6 / max(total, 0.1))
                except ValueError:
                    continue
                if done - last >= 0.04:
                    last = done
                    report(done)
        proc.wait()
        if proc.returncode != 0:
            log.seek(0)
            raise ClipError("A video step failed (cutting the clip):\n" + log.read().decode(errors="replace")[-1200:])


def make_clip(meta, moment, words, layout="auto", captions=True, title=True, progress=None, tmp_root=None):
    """Cut one moment into a finished vertical clip in the output folder. Returns the library entry."""
    import shutil
    import tempfile
    say = progress or (lambda pct, msg: None)
    start, end = float(moment["start"]), float(moment["end"])
    dur = end - start
    src_w, src_h = int(meta["width"]), int(meta["height"])
    tmp = tempfile.mkdtemp(prefix="clip-", dir=tmp_root)
    try:
        say(None, "Finding the speaker's face...")
        centers = face_centers(meta["path"], start, dur, src_w, src_h) if layout in ("auto", "face") else []
        mode = choose_layout(layout, centers)
        vertical = src_w / src_h <= 9 / 16 + 0.02
        crop_w = min(src_w, int(src_h * 9 / 16) // 2 * 2)
        inputs = ["-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", meta["path"]]
        if vertical:
            chain = f"[0:v]scale={sm.WIDTH}:{sm.HEIGHT}:force_original_aspect_ratio=increase,crop={sm.WIDTH}:{sm.HEIGHT}"
        elif mode == "fit":
            chain = (f"[0:v]split[a][b];[a]scale={sm.WIDTH}:{sm.HEIGHT}:force_original_aspect_ratio=increase,"
                     f"crop={sm.WIDTH}:{sm.HEIGHT},boxblur=28:2,eq=brightness=-0.12[bgb];"
                     f"[b]scale={sm.WIDTH}:-2[fg];[bgb][fg]overlay=(W-w)/2:(H-h)/2-110")
        else:
            keys = plan_camera(centers) if mode == "face" else [(0.0, 0.5)]
            chain = f"[0:v]crop={crop_w}:{src_h // 2 * 2}:x='{crop_x_expr(keys, src_w, crop_w)}':y=0,scale={sm.WIDTH}:{sm.HEIGHT}"
        chain += f",setsar=1,fps={sm.FPS},{sm.GRADE}[v0]"
        last, n = "v0", 1
        if captions:
            say(None, "Writing the captions...")
            inputs += ["-f", "concat", "-safe", "0", "-i", caption_track(words, start, end, tmp)]
            chain += f";[v0][{n}:v]overlay=0:{sm.CAPTION_Y}:format=auto[v1]"
            last, n = "v1", n + 1
        if title and moment.get("title"):
            png = os.path.join(tmp, "title.png")
            render_title(moment["title"], png)
            inputs += ["-loop", "1", "-t", f"{min(dur, TITLE_SECONDS):.2f}", "-i", png]
            chain += (f";[{n}:v]format=rgba,fade=t=out:st={max(0.1, min(dur, TITLE_SECONDS) - 0.4):.2f}:d=0.4:alpha=1[tt]"
                      f";[{last}][tt]overlay=0:{TITLE_Y}:format=auto:eof_action=pass[v2]")
            last = "v2"
        chain += (f";[0:a]loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=in:d=0.08,"
                  f"afade=t=out:st={max(0, dur - 0.25):.2f}:d=0.25,aresample=44100[aout]")
        stamp = time.strftime("%Y%m%d-%H%M%S")
        name = f"{stamp}-clip-{sm.slugify(moment.get('title') or 'clip')}"
        out = os.path.join(sm.OUTPUT_DIR, name + ".mp4")
        os.makedirs(sm.OUTPUT_DIR, exist_ok=True)
        say(None, "Cutting the clip...")
        run_with_progress([sm.FFMPEG, "-y", *inputs, "-filter_complex", chain, "-map", f"[{last}]", "-map", "[aout]",
                           "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-movflags", "+faststart", out], dur,
                          lambda done: say(None, f"Cutting the clip... {int(done * 100)}%"))
        with open(os.path.join(sm.OUTPUT_DIR, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(moment["title"] + "\n\n" + moment.get("caption", "") + "\n\n--- clip ---\n"
                    f"From: {meta.get('name', 'your video')}, {clock(start)} to {clock(end)}\n"
                    f"Framing: {'vertical video' if vertical else {'face': 'follows the face', 'center': 'center', 'fit': 'whole picture on a blurred background'}[mode]}\n\n"
                    f"What's said:\n{moment.get('text', '')}\n")
        return {"name": name + ".mp4", "title": moment["title"], "description": moment.get("caption", ""),
                "layout": "vertical" if vertical else mode}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def words_for(meta, quality="fast"):
    return transcribe(meta, quality)["words"]
