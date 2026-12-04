"""
Shorts Maker - AI creator (UGC) hooks.

The first scene of a video is the one that decides whether people keep watching. In UGC mode it shows a
creator talking straight to the camera instead of stock footage. Two engines:

  free        Runs on your computer. Your creator photo "talks": it moves and pulses with the voice, like a
              selfie video. No graphics card or account needed.
  higgsfield  Paid, top quality. Higgsfield's Kling 2.6 model turns your creator photo into a real video of the
              person holding up the product and saying the line, with their own voice and lip-sync.
              Needs a Higgsfield API key (console.higgsfield.ai) and uses credits for each video.

License: MIT (see LICENSE)
"""

import json
import math
import os
import re
import subprocess
import time
import urllib.error
import urllib.request

ENGINES = {
    "off": ("Off", "Stock footage or AI pictures, like before"),
    "free": ("Free creator", "Your creator photo talks along with the voice. Runs on your computer"),
    "higgsfield": ("Higgsfield creator", "A real AI video of your creator saying the hook. Uses Higgsfield credits"),
}

API_BASE = os.environ.get("HIGGSFIELD_API_BASE", "https://api.higgsfield.ai").rstrip("/")
HF_MODEL = "kling-video/v2.6/pro/image-to-video"   # image + prompt -> 5 or 10 s video with native speech
HF_TIMEOUT = 15 * 60


class UGCError(Exception):
    pass


def normalize(raw):
    """{'engine': ..., 'creator': district key} or None when UGC is off."""
    if not isinstance(raw, dict) or raw.get("engine") not in ("free", "higgsfield"):
        return None
    creator = str(raw.get("creator") or "")
    return {"engine": raw["engine"], "creator": creator if re.fullmatch(r"[a-z]{2,12}", creator) else "shop"}


# --------------------------------------------------------------------------- creator photos

def creators_dir(settings_dir):
    return os.path.join(settings_dir, "creators")


def creator_path(settings_dir, key):
    return os.path.join(creators_dir(settings_dir), f"{key}.jpg")


def has_creator(settings_dir, key):
    return os.path.isfile(creator_path(settings_dir, key))


# --------------------------------------------------------------------------- the prompt for Higgsfield

def hf_prompt(line, product=None, district="shop"):
    line = " ".join(line.split()).replace('"', "'")[:220]
    if product:
        action = f"holds up the {product['name'][:80]} close to the camera and says"
    elif district == "whatif":
        action = "leans in toward the camera, curious and amazed, and says"
    else:
        action = "looks straight into the camera and says"
    return (f"Vertical selfie-style TikTok video filmed on a phone. The person in the photo {action}, "
            f"in a natural, excited, friendly voice: \"{line}\". Authentic UGC creator style, handheld camera "
            f"with slight natural movement, natural light, clear speech with matching lip movement, no music, "
            f"no text on screen.")


def hf_payload(image_url, line, product=None, district="shop", seconds=5):
    return {"prompt": hf_prompt(line, product, district), "image_url": image_url,
            "duration": 10 if seconds > 6 else 5, "sound": "on", "aspect_ratio": "9:16"}

# --------------------------------------------------------------------------- talking to Higgsfield


class Higgsfield:
    """The few calls we need: upload a photo, start a video, wait for it, download it."""

    def __init__(self, key_id, key_secret, base=None):
        if not key_id or not key_secret:
            raise UGCError("Add your Higgsfield API key ID and secret in Settings (from console.higgsfield.ai).")
        self.auth = f"Key {key_id.strip()}:{key_secret.strip()}"
        self.base = (base or API_BASE).rstrip("/")

    def _call(self, method, url, body=None, timeout=60):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url if url.startswith("http") else self.base + url, data=data, method=method,
                                     headers={"Authorization": self.auth, "Content-Type": "application/json",
                                              "User-Agent": "ShortsMaker"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as err:
            detail = ""
            try:
                detail = json.loads(err.read()).get("detail", "")
            except Exception:
                pass
            if err.code == 401:
                raise UGCError("Higgsfield didn't accept the API key. Check the key ID and secret in Settings.")
            if err.code in (402, 403):
                raise UGCError("Higgsfield says the account can't run this (out of credits or no access). " + str(detail))
            raise UGCError(f"Higgsfield returned an error ({err.code}). {detail}".strip())
        except OSError as err:
            raise UGCError(f"Couldn't reach Higgsfield ({err}).")

    def upload(self, path, content_type="image/jpeg"):
        info = self._call("POST", "/files/generate-upload-url", {"content_type": content_type})
        with open(path, "rb") as f:
            data = f.read()
        headers = dict(info.get("upload_headers") or {})
        headers.setdefault("Content-Type", content_type)
        req = urllib.request.Request(info["upload_url"], data=data, method="PUT", headers=headers)
        try:
            urllib.request.urlopen(req, timeout=120).read()
        except OSError as err:
            raise UGCError(f"Couldn't upload the creator photo to Higgsfield ({err}).")
        return info["public_url"]

    def generate(self, model, payload, progress=None):
        job = self._call("POST", "/" + model, payload)
        status_url = job.get("status_url") or f"{self.base}/requests/{job.get('request_id')}/status"
        start, wait = time.time(), 4
        while time.time() - start < HF_TIMEOUT:
            st = self._call("GET", status_url)
            state = st.get("status")
            if state == "completed":
                video = (st.get("video") or {}).get("url")
                if not video:
                    raise UGCError("Higgsfield finished but sent no video.")
                return video
            if state in ("failed", "nsfw", "canceled"):
                why = "the content was flagged by moderation" if state == "nsfw" else (st.get("error") or state)
                raise UGCError(f"Higgsfield couldn't make the creator video ({why}).")
            if progress:
                progress(f"Higgsfield is filming the creator ({'in line' if state == 'queued' else 'filming'}, "
                         f"{int(time.time() - start)} s)...")
            time.sleep(wait)
            wait = min(wait + 2, 12)
        raise UGCError("Higgsfield took too long. Try again later.")


def download(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": "ShortsMaker"})
    with urllib.request.urlopen(req, timeout=300) as resp, open(path, "wb") as f:
        while True:
            chunk = resp.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)

# --------------------------------------------------------------------------- the free talking photo


def loudness(audio_path, ffmpeg, fps=30):
    """How loud the voice is in each video frame, 0..1 (smoothed)."""
    raw = subprocess.run([ffmpeg, "-v", "error", "-i", audio_path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    step = max(1, 8000 // fps)
    vals = []
    for i in range(0, len(raw) // 2, step):
        chunk = raw[i * 2:(i + step) * 2]
        n = len(chunk) // 2
        if not n:
            break
        total = 0
        for k in range(0, n * 2, 8):   # every 4th sample is plenty
            s = int.from_bytes(chunk[k:k + 2], "little", signed=True)
            total += s * s
        vals.append(math.sqrt(total / max(1, n / 4)))
    peak = max(vals) if vals else 1
    out, prev = [], 0.0
    for v in vals:
        x = min(1.0, v / (peak or 1))
        prev = prev * 0.6 + x * 0.4
        out.append(prev)
    return out


def talking_photo(photo, audio_path, duration, out_path, ffmpeg, size=(1080, 1920), fps=30):
    """A silent 9:16 clip of the creator photo moving with the voice: a gentle handheld sway, and a little
    push-in and lift on every word, like someone talking into their phone."""
    from PIL import Image
    img = Image.open(photo).convert("RGB")
    tw, th = size
    big = (int(tw * 1.12), int(th * 1.12))
    scale = max(big[0] / img.width, big[1] / img.height)
    img = img.resize((int(img.width * scale) + 1, int(img.height * scale) + 1), Image.LANCZOS)
    left, top = (img.width - big[0]) // 2, max(0, (img.height - big[1]) // 3)
    img = img.crop((left, top, left + big[0], top + big[1]))
    levels = loudness(audio_path, ffmpeg, fps)
    frames = int(duration * fps) + 1
    proc = subprocess.Popen([ffmpeg, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{tw}x{th}",
                             "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                             "-pix_fmt", "yuv420p", out_path], stdin=subprocess.PIPE)
    try:
        for f in range(frames):
            t = f / fps
            amp = levels[f] if f < len(levels) else 0.0
            zoom = 1.0 + 0.035 * amp + 0.01 * math.sin(t * 0.8)
            cw, ch = int(tw * 1.10 / zoom), int(th * 1.10 / zoom)
            cx = big[0] / 2 + 14 * math.sin(t * 1.3) + 6 * math.sin(t * 3.1)
            cy = big[1] / 2 + 10 * math.cos(t * 1.1) - 18 * amp
            box = (int(cx - cw / 2), int(cy - ch / 2), int(cx - cw / 2) + cw, int(cy - ch / 2) + ch)
            frame = img.crop(box).resize((tw, th), Image.BILINEAR)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise UGCError("Couldn't build the talking photo clip.")
    except BrokenPipeError:
        raise UGCError("Couldn't build the talking photo clip.")
    return out_path
