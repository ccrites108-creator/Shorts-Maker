"""Song Visualizer: turn a song into a looping, music-reactive vertical video.

The look: a dark disc in the middle with a big number that counts down to 0, a glowing ball bouncing
around inside the disc (every bounce knocks the number down, harder on loud beats), neon rings that
pulse with the bass, and rotating light wedges and a spectrum crown that dance with the music.
Viewers stay to see the number hit 0, which is what makes this format loop and rack up watch time.

Everything is drawn here with numpy + Pillow and encoded with FFmpeg, so it is free and runs offline.

    python visualizer.py song.mp3                 # 30 second video from the loudest part of the song
    python visualizer.py song.mp3 --seconds 45 --palette magenta --hook "wait for 0..."
"""
import argparse, datetime, functools, hashlib, math, os, random, re, subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:  # pragma: no cover - imageio-ffmpeg is in requirements.txt
    FFMPEG = "ffmpeg"

HERE = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(HERE, "output")
WIDTH, HEIGHT, FPS = 1080, 1920, 30
SR = 22050  # audio analysis sample rate
LENGTHS = (15, 30, 45, 60)

# name: (ring color, glow color, accent for the ball and sparks)
PALETTES = {
    "teal":    ((64, 196, 182), (190, 255, 245), (255, 255, 255)),
    "magenta": ((222, 64, 178), (255, 200, 240), (255, 240, 250)),
    "amber":   ((246, 160, 52), (255, 228, 180), (255, 250, 235)),
    "violet":  ((140, 104, 255), (215, 200, 255), (245, 240, 255)),
    "ice":     ((110, 180, 255), (210, 235, 255), (255, 255, 255)),
    "lime":    ((132, 236, 96), (220, 255, 200), (250, 255, 245)),
    "crimson": ((236, 58, 82), (255, 196, 204), (255, 245, 246)),
}
HOOKS = ["wait for 0...", "don't skip until 0", "watch it hit 0", "how fast does it hit 0?", ""]


class VisualizerError(Exception):
    pass


@functools.lru_cache(maxsize=None)
def load_font(size):
    for path in ("C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/arialbd.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Black.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


# --------------------------------------------------------------------------- audio

def load_audio(path):
    """Decode any audio/video file to mono float32 samples at SR."""
    r = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-vn", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True)
    samples = np.frombuffer(r.stdout, dtype=np.float32)
    if r.returncode != 0 or samples.size < SR:
        raise VisualizerError("Couldn't read that song. Try an MP3, WAV or M4A file that's at least a few seconds long.\n"
                              + r.stderr.decode("utf-8", "replace")[-400:])
    return samples


def pick_start(samples, seconds):
    """Start a little before the loudest stretch of the song (usually the chorus or the drop)."""
    total = samples.size / SR
    if total <= seconds + 0.5:
        return 0.0
    hop = SR // 2
    rms = np.sqrt(np.convolve(samples ** 2, np.ones(hop) / hop, mode="valid")[::hop])
    win = max(1, int(seconds * 2))
    score = np.convolve(rms, np.ones(win), mode="valid")
    best = int(np.argmax(score)) / 2.0
    return float(max(0.0, min(best - 2.0, total - seconds)))


def analyse(samples, start, seconds, bands=64):
    """Per video frame: spectrum bands (0..1), bass, energy and onset strength."""
    n = int(seconds * FPS)
    win = 2048
    window = np.hanning(win).astype(np.float32)
    freqs = np.fft.rfftfreq(win, 1 / SR)
    edges = np.geomspace(40, 11000, bands + 1)
    idx = [np.where((freqs >= edges[b]) & (freqs < edges[b + 1]))[0] for b in range(bands)]
    idx = [i if i.size else np.array([np.searchsorted(freqs, edges[b])]) for b, i in enumerate(idx)]
    pad = np.concatenate([np.zeros(win, np.float32), samples, np.zeros(win, np.float32)])
    spec = np.zeros((n, bands), np.float32)
    rms = np.zeros(n, np.float32)
    for f in range(n):
        c = int((start + f / FPS) * SR) + win
        chunk = pad[c - win // 2:c + win // 2]
        if chunk.size < win:
            chunk = np.pad(chunk, (0, win - chunk.size))
        mag = np.abs(np.fft.rfft(chunk * window))
        spec[f] = [np.log1p(mag[i].mean()) for i in idx]
        rms[f] = np.sqrt(np.mean(chunk ** 2))
    flux = np.maximum(np.diff(spec, axis=0, prepend=spec[:1]), 0).sum(axis=1)
    norm = lambda a, q=97: np.clip(a / (np.percentile(a, q) + 1e-6), 0, 1)
    spec = spec - np.percentile(spec, 20, axis=0)
    spec = np.clip(spec / (np.percentile(spec, 98, axis=0) + 1e-6), 0, 1)
    smooth = np.zeros_like(spec)  # fast attack, slow release so the bars feel springy
    for f in range(n):
        smooth[f] = np.maximum(spec[f], (smooth[f - 1] * 0.82) if f else 0)
    bass = norm(smooth[:, :8].mean(axis=1))
    return {"spec": smooth, "bass": bass, "energy": norm(rms), "onset": norm(flux, 98), "frames": n}


# --------------------------------------------------------------------------- simulation

def simulate(feat, rd, rng, steps=4):
    """Ball bouncing inside the disc. Returns per-frame ball positions and the list of bounces."""
    n = feat["frames"]
    pos = np.array([0.0, -rd * 0.4])
    ang = rng.uniform(0, 2 * math.pi)
    vel = np.array([math.cos(ang), math.sin(ang)])
    limit = rd - 16
    path, bounces = np.zeros((n, steps, 2)), []
    for f in range(n):
        e = float(feat["energy"][f])
        speed = 520 + 1700 * e ** 1.5
        for s in range(steps):
            pos = pos + vel * speed / (FPS * steps)
            d = math.hypot(*pos)
            if d > limit:
                normal = pos / d
                vel = vel - 2 * np.dot(vel, normal) * normal
                a = rng.uniform(-0.35, 0.35)  # a little spin so the path never repeats
                vel = np.array([vel[0] * math.cos(a) - vel[1] * math.sin(a), vel[0] * math.sin(a) + vel[1] * math.cos(a)])
                if np.dot(vel, normal) > -0.2:  # always head back inside
                    vel = -normal * 0.8 + vel * 0.2
                vel /= np.linalg.norm(vel)
                pos = normal * limit
                bounces.append((f, pos.copy(), e + 0.6 * float(feat["onset"][f])))
            path[f, s] = pos
    return path, bounces


def countdown(n, bounces, start_value, end_frame):
    """Number shown each frame: starts at start_value and lands on exactly 0 at the last counted bounce."""
    counted = [(f, w ** 2 + 0.02) for f, _, w in bounces if f <= end_frame]
    total = sum(w for _, w in counted) or 1.0
    values, cum, i = np.zeros(n, np.int64), 0.0, 0
    zero_at = counted[-1][0] if counted else end_frame
    for f in range(n):
        while i < len(counted) and counted[i][0] <= f:
            cum += counted[i][1]
            i += 1
        values[f] = 0 if f >= zero_at else max(1, round(start_value * (1 - cum / total)))
    return values, zero_at


# --------------------------------------------------------------------------- drawing

class Scene:
    def __init__(self, palette, rng, width=WIDTH, height=HEIGHT):
        self.w, self.h = width, height
        self.cx, self.cy = width / 2, height * 0.5
        self.rd = width * 0.215
        y, x = np.mgrid[0:height, 0:width].astype(np.float32)
        dx, dy = x - self.cx, y - self.cy
        r = np.hypot(dx, dy)
        self.ri = r.astype(np.int32)
        self.rmax = int(r.max()) + 2
        self.na = 1440
        theta = np.arctan2(dy, dx)
        self.ai = (((theta + math.pi) / (2 * math.pi)) * self.na).astype(np.int32) % self.na
        self.ring_c, self.glow_c, self.accent = (np.array(c, np.float32) / 255 for c in PALETTES[palette])
        self.accent255 = tuple(PALETTES[palette][2])
        self.rot = rng.uniform(0, 2 * math.pi)
        self.phase = 0.0
        self.rng = rng
        self.particles = []  # [x, y, vx, vy, life, max_life]
        self.dust = [(rng.uniform(0, 2 * math.pi), rng.uniform(-6, 26), rng.uniform(0, 6.28)) for _ in range(260)]
        self.radius = np.arange(self.rmax, dtype=np.float32)
        self.angle = np.arange(self.na, dtype=np.float32) / self.na * 2 * math.pi - math.pi
        self.bar_of_angle = (np.abs(((self.angle + math.pi / 2) % (2 * math.pi)) - math.pi) / math.pi * 63.999).astype(int)

    def background(self, spec, bass, energy, fade):
        rd = self.rd * (1 + 0.07 * bass)
        r = self.radius
        self.phase += (25 + 140 * bass) / FPS
        lines = (0.5 + 0.5 * np.cos(2 * math.pi * (r - self.phase) / 7.5)) ** 4
        env = 0.45 + 0.55 * (0.5 + 0.5 * np.sin((r - rd) / (self.w * 0.55) * 2 * math.pi - 0.9))
        env *= np.clip((r - rd - 6) / 40, 0, 1) * (0.8 + 0.6 * bass)
        rings = (lines * env * fade).astype(np.float32)
        glow = (np.exp(-((r - rd) / (9 + 10 * bass)) ** 2) * (0.75 + 0.6 * bass)
                + np.exp(-((r - rd) / 60) ** 2) * 0.25 * bass) * fade
        haze = np.exp(-((r - rd * 1.6) / (self.w * 0.5)) ** 2) * (0.10 + 0.12 * energy) * fade
        # two light wedges that spin with the energy; their edges are chopped up by the spectrum
        self.rot += (0.25 + 1.6 * energy ** 2) / FPS
        bars = spec[self.bar_of_angle]
        step = (np.floor(self.angle * 90 / math.pi) * math.pi / 90).astype(np.float32)  # 2 degree steps
        gate = np.cos(2 * (step - self.rot)) > (0.15 - 0.9 * bars)
        crown = (rd + 14 + bars * self.rd * 1.25 * (0.6 + 0.6 * energy)).astype(np.int32)
        vis = gate[self.ai] | (self.ri < crown[self.ai])
        a = np.where(vis, rings[self.ri], rings[self.ri] * 0.04) + haze[self.ri]
        img = a[..., None] * self.ring_c + glow[self.ri][..., None] * self.glow_c
        inside = self.ri < rd
        img[inside] = np.array([0.035, 0.012, 0.03], np.float32) + 0.04 * bass
        return (np.clip(img, 0, 1) * 255).astype(np.uint8), rd

    def burst(self, x, y, strength):
        for _ in range(int(10 + 40 * strength)):
            a, s = self.rng.uniform(0, 2 * math.pi), self.rng.uniform(80, 520) * (0.5 + strength)
            life = self.rng.uniform(0.4, 1.3)
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s, life, life])

    def overlay(self, frame, rd, trail, value, hook, t, bass, fade, final):
        im = Image.fromarray(frame)
        d = ImageDraw.Draw(im)
        cx, cy = self.cx, self.cy
        # sparkling dust that clings to the edge of the disc
        for ang, off, ph in self.dust:
            b = 0.5 + 0.5 * math.sin(t * 6 + ph)
            if b < 0.35:
                continue
            rr = rd + off * (1 + bass)
            x, y = cx + rr * math.cos(ang + t * 0.15), cy + rr * math.sin(ang + t * 0.15)
            c = int(255 * b * fade)
            d.point((x, y), fill=(c, c, c))
        # spark particles from bounces
        alive = []
        for p in self.particles:
            p[0] += p[2] / FPS
            p[1] += p[3] / FPS
            p[2] *= 0.93
            p[3] *= 0.93
            p[4] -= 1 / FPS
            if p[4] > 0:
                k = p[4] / p[5]
                c = tuple(int(v * k * fade) for v in self.accent255)
                rad = 1 + 2 * k
                d.ellipse((p[0] - rad, p[1] - rad, p[0] + rad, p[1] + rad), fill=c)
                alive.append(p)
        self.particles = alive
        # the ball and its comet tail
        if trail is not None and fade > 0:
            pts = [(cx + x, cy + y) for x, y in trail]
            for i in range(1, len(pts)):
                k = i / len(pts)
                c = tuple(int(v * k * fade) for v in self.accent255)
                d.line((pts[i - 1], pts[i]), fill=c, width=max(1, int(18 * k)))
            bx, by = pts[-1]
            for rad, k in ((34, 0.16), (23, 0.42), (14, 1.0)):
                c = tuple(int(v * k * fade) for v in self.accent255)
                d.ellipse((bx - rad, by - rad, bx + rad, by + rad), fill=c)
        # the countdown
        size = int(self.w * 0.135 * (1 + 0.04 * bass))
        txt = str(value)
        shade = int(255 * (fade if not final else max(0.35, fade)))
        d.text((cx, cy), txt, font=load_font(size), fill=(shade, shade, shade), anchor="mm")
        if hook:
            d.text((cx, self.h * 0.16), hook, font=load_font(int(self.w * 0.058)), fill=(255, 255, 255),
                   anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
        return im


def make_beat(bpm, seconds, path):
    """A plain drum loop at the song's tempo. Used to time the visuals when you'll add the real song
    in TikTok (its sound library is licensed, so it's the safe way to use famous songs)."""
    n = int((seconds + 1) * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, np.float32)
    beat = 60.0 / bpm
    rng = np.random.default_rng(7)
    for i in range(int(seconds / beat) + 2):
        s0 = int(i * beat * SR)
        intro = i < 4  # quiet first bar, then the drop
        seg = np.arange(min(int(0.35 * SR), n - s0)) / SR
        if seg.size == 0:
            break
        if not intro:  # kick
            out[s0:s0 + seg.size] += np.sin(2 * np.pi * (50 + 90 * np.exp(-seg * 30)) * seg) * np.exp(-seg * 9) * 0.9
        if i % 2 == 1:  # snare / clap
            k = seg[:int(0.2 * SR)]
            out[s0:s0 + k.size] += rng.standard_normal(k.size) * np.exp(-k * 18) * (0.25 if intro else 0.55)
        for half in (0, 0.5):  # hats
            h0 = s0 + int(half * beat * SR)
            k = seg[:int(0.05 * SR)][:max(0, n - h0)]
            out[h0:h0 + k.size] += rng.standard_normal(k.size) * np.exp(-k * 90) * 0.15
    out = np.clip(out, -1, 1)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", path],
                   input=out.tobytes(), check=True)
    return path


# --------------------------------------------------------------------------- render

def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "song"


def choose(seed_text, palette, hook):
    rng = random.Random(seed_text)
    if palette in (None, "", "auto"):
        palette = rng.choice(list(PALETTES))
    if hook == "auto":
        hook = rng.choice(HOOKS[:-1])
    return palette, hook or ""


def caption_for(title, hook):
    tags = "#satisfying #music #visualizer #fyp #foryou #oddlysatisfying"
    name = f"{title} " if title else ""
    first = "Wait for 0 \U0001F92F" if not hook else hook[0].upper() + hook[1:]
    return f"{first} {name}\U0001F3B5\n\n{tags}"


def render(song=None, out_path=None, seconds=30, start=None, palette="auto", hook="auto", title=None,
           start_value=None, progress=None, size=(WIDTH, HEIGHT), bpm=None):
    """Make the video. Returns (video path, caption text).

    Give a song file to time it to that song and keep its audio, or just a bpm (no song) to make a
    silent video timed to that tempo: then add the song in TikTok's sound picker when you post."""
    progress = progress or (lambda pct, msg: None)
    silent = song is None
    if silent:
        if not bpm:
            raise VisualizerError("Pick a song file, or enter the song's BPM to make a silent video.")
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        song = make_beat(float(bpm), seconds, os.path.join(OUTPUT_DIR, f"beat-{int(bpm)}.wav"))
        start = 0.0
    title = title or os.path.splitext(os.path.basename(song))[0]
    seed = f"{title}|{datetime.date.today().isoformat()}"
    palette, hook = choose(seed, palette, hook)
    rng = random.Random(seed)
    progress(3, "Listening to the song...")
    samples = load_audio(song)
    seconds = float(min(seconds, samples.size / SR))
    if start is None:
        start = pick_start(samples, seconds)
    feat = analyse(samples, start, seconds)
    n = feat["frames"]
    scene = Scene(palette, rng, *size)
    path, bounces = simulate(feat, scene.rd, rng)
    end_frame = max(1, n - int(1.3 * FPS))
    values, zero_at = countdown(n, bounces, start_value or rng.randint(1500, 3200), end_frame)
    bounce_at = {}
    for f, p, w in bounces:
        bounce_at.setdefault(f, []).append((p, w))

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not out_path:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        out_path = os.path.join(OUTPUT_DIR, f"{stamp}-visualizer-{slug(title)}.mp4")
    fade_out = max(0.3, min(1.0, seconds / 20))
    cmd = [FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
           "-r", str(FPS), "-i", "-", "-ss", f"{start:.3f}", "-t", f"{seconds:.3f}", "-i", song,
           "-map", "0:v", *([] if silent else ["-map", "1:a", "-af",
           f"afade=t=in:d=0.25,afade=t=out:st={seconds - fade_out:.3f}:d={fade_out:.3f}", "-c:a", "aac", "-b:a", "192k"]),
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
           "-shortest", "-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    trail_len = 10
    flat = path.reshape(-1, 2)
    try:
        for f in range(n):
            t = f / FPS
            final = f >= zero_at
            fade = 1.0 if not final else max(0.0, 1 - (f - zero_at) / (0.9 * FPS))
            bass = float(feat["bass"][f])
            if f == zero_at:
                scene.burst(scene.cx, scene.cy, 2.5)
            for p, w in bounce_at.get(f, []):
                if not final:
                    scene.burst(scene.cx + p[0], scene.cy + p[1], w)
            frame, rd = scene.background(feat["spec"][f], bass if not final else bass * fade,
                                         float(feat["energy"][f]), fade if not final else 0.15 + 0.85 * fade)
            hi = (f + 1) * path.shape[1]
            trail = flat[max(0, hi - trail_len):hi] if not final else None
            show_hook = hook if t < 3.0 else ""
            im = scene.overlay(frame, rd, trail, int(values[f]), show_hook, t, bass, 1.0 if not final else max(fade, 0.35), final)
            proc.stdin.write(im.tobytes())
            if f % 15 == 0:
                progress(5 + int(90 * f / n), f"Drawing frame {f + 1} of {n}...")
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise VisualizerError("FFmpeg couldn't save the video:\n" + err[-600:])
    except BrokenPipeError:
        raise VisualizerError("FFmpeg stopped early:\n" + proc.stderr.read().decode("utf-8", "replace")[-600:])
    caption = caption_for(title, hook)
    with open(os.path.splitext(out_path)[0] + ".txt", "w", encoding="utf-8") as fh:
        fh.write(f"{title} (wait for 0)\n\n{caption}\n\n--- song visualizer ---\n"
                 + (f"Silent video timed to {bpm:g} BPM. When you post, tap Add sound, pick the song and start it "
                    "on a strong beat (the chorus is a good bet).\n" if silent else "Uses the song you picked.\n"))
    progress(100, "Done")
    return out_path, caption


def main():
    ap = argparse.ArgumentParser(description="Turn a song into a countdown visualizer short.")
    ap.add_argument("song", nargs="?", help="song file; leave out and give --bpm for a silent video")
    ap.add_argument("--bpm", type=float, default=None, help="tempo for a silent video (add the song in TikTok)")
    ap.add_argument("--seconds", type=float, default=30)
    ap.add_argument("--start", type=float, default=None, help="where in the song to start (seconds); default: the loudest part")
    ap.add_argument("--palette", default="auto", choices=["auto", *PALETTES])
    ap.add_argument("--hook", default="auto", help='text at the top for the first 3 seconds, "" for none')
    ap.add_argument("--title", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    out, caption = render(a.song, a.out, a.seconds, a.start, a.palette, a.hook, a.title, bpm=a.bpm,
                          progress=lambda p, m: print(f"{p:3d}% {m}", end="\r"))
    print(f"\nSaved {out}\n\n{caption}")


if __name__ == "__main__":
    main()
