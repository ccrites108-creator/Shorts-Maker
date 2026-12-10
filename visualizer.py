"""Song Visualizer: a "wait for 0" ring-escape video timed to a song.

Hundreds to thousands of thin neon rings surround a glowing ball. Each ring has an opening that
slowly turns. The ball bounces inside the innermost ring; when it hits the wall where the opening is,
it slips through, that ring shatters into dust and the number in the middle (rings left) drops.
When openings line up the ball tears through hundreds of rings in a rush. The music sets the pace:
louder parts make the ball faster and the openings wider. Viewers stay to see it hit 0.

Sound: original bounce "bloops", a rising "tink" run as rings break and a chime at 0, mixed under
your song file, or on their own so you can add the song from TikTok's licensed sound library.

Everything is drawn here with numpy + Pillow and encoded with FFmpeg, so it is free and runs offline.

    python visualizer.py song.mp3                       # 30 seconds from the loudest part of the song
    python visualizer.py --bpm 110 --title "Song name"  # no file: timed to the tempo, sounds only
"""
import argparse, datetime, functools, math, os, random, re, subprocess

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
    # loudness that holds between beats (fast rise, slow fall), so a drum loop reads as "loud" between hits
    level = np.zeros(n, np.float32)
    for f in range(n):
        level[f] = max(rms[f], (level[f - 1] * 0.94) if f else 0)
    return {"spec": smooth, "bass": bass, "energy": norm(level, 90), "onset": norm(flux, 98), "frames": n}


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


# --------------------------------------------------------------------------- simulation
#
# The game: hundreds to thousands of thin rings sit around a ball. Every ring has an opening that
# turns slowly. The ball bounces around inside the innermost ring; when it hits the wall right where
# the opening is, it slips through, that ring shatters, the count drops by one and the next ring
# becomes the wall. When the openings of many rings line up, the ball tears through them in a rush.
# The music sets the pace: louder = faster ball and wider openings, so the drops follow the song.

RING_SPACING = 7.0        # pixels between rings on screen (at 1080 wide)
SUBSTEPS = 8              # physics steps per frame; also the most rings that can break in one frame


class Rings:
    """Where each ring's opening is, and how wide it is."""

    def __init__(self, rng):
        self.twist = rng.uniform(0.0015, 0.003) * rng.choice((-1, 1))  # how the openings spiral outward
        self.wave = rng.uniform(0.4, 0.9)
        self.wave_len = rng.uniform(250, 450)
        self.base = rng.uniform(0, 2 * math.pi)
        self.jitter = np.array([rng.uniform(-1, 1) for _ in range(20000)], np.float32)

    def center(self, k, spin):
        k = np.asarray(k, np.float32)
        return (self.base + k * self.twist + self.wave * np.sin(k / self.wave_len * 2 * math.pi)
                + spin + 0.03 * self.jitter[np.asarray(k, int) % self.jitter.size])

    def half_width(self, k, open_amount):
        k = np.asarray(k, int)
        return open_amount * (1 + 0.12 * self.jitter[(k * 7 + 3) % self.jitter.size])


def opening(energy):
    """How wide the openings are (radians, half width) for a given loudness."""
    return 0.42 + 0.45 * energy


def simulate(feat, rd, rng, rings, quiet_until=0.0):
    """Run the whole video's physics first. Returns per-frame ball positions, ring count broken by
    each frame, the openings' spin per frame, and the wall bounces."""
    n = feat["frames"]
    pos = np.array([0.0, rd * 0.3])
    ang = rng.uniform(0, 2 * math.pi)
    vel = np.array([math.cos(ang), math.sin(ang)])
    wall = rd - 13
    spin, broken = 0.0, 0
    path = np.zeros((n, SUBSTEPS, 2))
    broken_at = np.zeros(n, np.int64)
    spins = np.zeros(n)
    bounces = []
    for f in range(n):
        e = float(feat["energy"][f])
        spin += (0.35 + 0.9 * e) / FPS
        spins[f] = spin
        speed = 700 + 1500 * e
        open_amt = opening(e)
        for s in range(SUBSTEPS):
            pos = pos + vel * speed / (FPS * SUBSTEPS)
            d = math.hypot(*pos)
            if d > wall:
                a = math.atan2(pos[1], pos[0])
                c = float(rings.center(broken, spin))
                half = float(rings.half_width(broken, open_amt))
                diff = (a - c + math.pi) % (2 * math.pi) - math.pi
                # now and then a ring's edge catches the ball and it bounces back in (more often in quiet parts)
                caught = f / FPS < quiet_until or rng.random() < 0.003 + 0.03 * (1 - e) ** 2
                if abs(diff) < half and not caught:
                    broken += 1          # through the opening: this ring breaks, the next one is the wall
                    a -= 0.2 * diff             # drawn toward the middle of the opening
                    normal = np.array([math.cos(a), math.sin(a)])
                    vel = vel + 0.25 * normal   # it keeps flying outward, so lined-up openings make a rush
                    vel /= np.linalg.norm(vel)
                    pos = normal * (wall - 1)
                else:
                    normal = pos / d
                    vel = vel - 2 * np.dot(vel, normal) * normal
                    t = rng.uniform(-0.3, 0.3)
                    vel = np.array([vel[0] * math.cos(t) - vel[1] * math.sin(t),
                                    vel[0] * math.sin(t) + vel[1] * math.cos(t)])
                    if np.dot(vel, normal) > -0.25:
                        vel = -normal * 0.8 + vel * 0.2
                    vel /= np.linalg.norm(vel)
                    pos = normal * wall
                    bounces.append((f, pos.copy(), e))
            path[f, s] = pos
        broken_at[f] = broken
    return path, broken_at, spins, bounces


# --------------------------------------------------------------------------- sound
#
# Original sound effects, made here: a soft "tink" that climbs a scale as rings break (one per frame
# at most, so a fast rush turns into a rising run of notes), a round "bloop" on each wall bounce, and
# a chime when the count hits 0. The song itself is either your file or added in TikTok.

SCALE = [0, 2, 4, 7, 9]  # major pentatonic: any run of it sounds pleasant over most songs


def sound_effects(n_frames, broken_at, bounces, zero_frame, sr=44100):
    total = int((n_frames / FPS + 1.5) * sr)
    out = np.zeros(total, np.float32)

    def add(start, wave):
        end = min(total, start + wave.size)
        if end > start:
            out[start:end] += wave[:end - start]

    tink_t = np.arange(int(0.09 * sr)) / sr
    note = 0
    prev = 0
    for f in range(n_frames):
        b = int(broken_at[f]) - prev
        prev = int(broken_at[f])
        if b <= 0:
            continue
        note += 1
        step = SCALE[note % 5] + 12 * ((note // 5) % 3)
        freq = 880 * 2 ** (step / 12)
        amp = 0.10 + 0.06 * min(1.0, b / SUBSTEPS)
        wave = (np.sin(2 * math.pi * freq * tink_t) + 0.3 * np.sin(4 * math.pi * freq * tink_t)) * np.exp(-tink_t * 45) * amp
        add(int(f / FPS * sr), wave.astype(np.float32))
    bloop_t = np.arange(int(0.16 * sr)) / sr
    for f, _, e in bounces:
        freq = 190 + 140 * e
        phase = 2 * math.pi * np.cumsum(freq * (1 - 0.45 * bloop_t / bloop_t[-1])) / sr
        add(int(f / FPS * sr), (np.sin(phase) * np.exp(-bloop_t * 22) * (0.28 + 0.2 * e)).astype(np.float32))
    if zero_frame is not None:
        ct = np.arange(int(1.4 * sr)) / sr
        chord = sum(np.sin(2 * math.pi * 523.25 * r * ct) for r in (1, 1.25, 1.5, 2))
        add(int(zero_frame / FPS * sr), (chord * np.exp(-ct * 2.6) * 0.12).astype(np.float32))
    return np.clip(out, -1, 1), sr


# --------------------------------------------------------------------------- drawing

class Scene:
    def __init__(self, palette, rng, rings, total, width=WIDTH, height=HEIGHT):
        self.w, self.h = width, height
        self.k = width / WIDTH  # scale for smaller test renders
        self.cx, self.cy = width / 2, height * 0.5
        self.rd = width * 0.215
        self.sp = RING_SPACING * self.k
        y, x = np.mgrid[0:height, 0:width].astype(np.float32)
        dx, dy = x - self.cx, y - self.cy
        r = np.hypot(dx, dy)
        self.ri = r.astype(np.int32)
        self.rmax = int(r.max()) + 2
        self.theta = np.arctan2(dy, dx).astype(np.float32)
        self.radius = np.arange(self.rmax, dtype=np.float32)
        self.ring_c, self.glow_c, _ = (np.array(c, np.float32) / 255 for c in PALETTES[palette])
        self.accent255 = tuple(PALETTES[palette][2])
        self.rings, self.total, self.rng = rings, total, rng
        self.view = 0.0       # smoothed ring index shown at the wall (rings slide in as they break)
        self.particles = []   # [x, y, vx, vy, life, max_life, size]
        self.visible = int((self.rmax - self.rd) / self.sp) + 3

    def background(self, broken, spin, open_amt, bass, energy, fade):
        self.view += (broken - self.view) * 0.45
        rd = self.rd
        u = (self.radius - rd) / self.sp                       # rings out from the wall
        frac = np.abs(u - np.round(u))
        line = np.clip(1 - frac * 2.4, 0, 1) ** 1.6
        local = np.clip(np.round(u + (self.view - broken)), 0, self.visible - 1).astype(np.int32)
        ks = broken + np.arange(self.visible)
        exists = ks < self.total
        env = 0.5 + 0.5 * (0.5 + 0.5 * np.sin(u * self.sp / (self.w * 0.42) * 2 * math.pi + 1.2))
        env = env * (0.75 + 0.45 * bass) * fade * np.clip(u + 0.5, 0, 1)
        ring_val = (line * env).astype(np.float32)
        # per pixel: which ring, is it still there, and is this pixel in its opening
        loc = local[self.ri]
        centers = self.rings.center(ks, spin).astype(np.float32)
        halves = (self.rings.half_width(ks, open_amt) + 0.004).astype(np.float32)
        diff = np.abs((self.theta - centers[loc] + math.pi) % (2 * math.pi) - math.pi)
        solid = (diff > halves[loc]) & exists[loc]
        a = np.where(solid, ring_val[self.ri], 0)
        glow = np.exp(-((self.radius - rd) / (8 + 8 * bass)) ** 2) * (0.7 + 0.5 * bass) * fade
        glow_px = glow[self.ri]
        # the wall ring itself also has its opening cut out of the glow
        wall_open = np.abs((self.theta - centers[0] + math.pi) % (2 * math.pi) - math.pi) < halves[0]
        glow_px = np.where(wall_open | ~exists[0], glow_px * 0.08, glow_px)
        img = a[..., None] * self.ring_c + glow_px[..., None] * self.glow_c
        inside = self.ri < rd - 4
        img[inside] = np.array([0.04, 0.012, 0.035], np.float32) * (1 + 0.6 * bass)
        return (np.clip(img, 0, 1) * 255).astype(np.uint8), centers[0], halves[0]

    def shatter(self, count, gap_center, gap_half):
        """A ring broke: a puff of dust from where its opening was."""
        for _ in range(min(14, 4 + 2 * count)):
            a = gap_center + self.rng.uniform(-1, 1) * (gap_half + 0.3)
            rr = self.rd + self.rng.uniform(-4, 30) * self.k
            out = self.rng.uniform(20, 140) * self.k
            life = self.rng.uniform(0.8, 2.2)
            self.particles.append([self.cx + rr * math.cos(a), self.cy + rr * math.sin(a),
                                   math.cos(a) * out, math.sin(a) * out, life, life, self.rng.choice((1, 1, 2))])
        if len(self.particles) > 2500:
            self.particles = self.particles[-2500:]

    def spark(self, x, y, strength):
        for _ in range(int(6 + 16 * strength)):
            a, s = self.rng.uniform(0, 2 * math.pi), self.rng.uniform(60, 360) * self.k
            life = self.rng.uniform(0.25, 0.7)
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s, life, life, 2])

    def overlay(self, frame, trail, value, hook, bass, fade):
        im = Image.fromarray(frame)
        d = ImageDraw.Draw(im)
        cx, cy = self.cx, self.cy
        alive = []
        for p in self.particles:
            p[0] += p[2] / FPS
            p[1] += p[3] / FPS
            p[2] *= 0.95
            p[3] *= 0.95
            p[4] -= 1 / FPS
            if p[4] > 0:
                k = min(1.0, p[4] / p[5] * 1.5)
                c = tuple(int(v * k) for v in self.accent255)
                if p[6] == 1:
                    d.point((p[0], p[1]), fill=c)
                else:
                    d.rectangle((p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1), fill=c)
                alive.append(p)
        self.particles = alive
        if trail is not None:
            pts = [(cx + x, cy + y) for x, y in trail]
            for i in range(1, len(pts)):
                k = i / len(pts)
                c = tuple(int(v * k) for v in self.accent255)
                d.line((pts[i - 1], pts[i]), fill=c, width=max(1, int(16 * k * self.k)))
            bx, by = pts[-1]
            for rad, k in ((32, 0.14), (20, 0.4), (13, 1.0)):
                rad *= self.k
                c = tuple(int(v * k) for v in self.accent255)
                d.ellipse((bx - rad, by - rad, bx + rad, by + rad), fill=c)
        shade = int(255 * fade)
        d.text((cx, cy), str(value), font=load_font(int(self.w * 0.125)), fill=(shade, shade, shade), anchor="mm")
        if hook:
            d.text((cx, self.h * 0.16), hook, font=load_font(int(self.w * 0.058)), fill=(255, 255, 255),
                   anchor="mm", stroke_width=max(1, int(5 * self.k)), stroke_fill=(0, 0, 0))
        return im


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

    Give a song file to time it to that song and mix it in under the bounce sounds, or just a bpm
    (no song) to time it to that tempo with the bounce sounds only: then add the song in TikTok's
    sound picker when you post. start_value is ignored (the count is however many rings break)."""
    progress = progress or (lambda pct, msg: None)
    has_song = song is not None
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not has_song:
        if not bpm:
            raise VisualizerError("Pick a song file, or enter the song's BPM.")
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
    progress(5, "Bouncing the ball...")
    rings = Rings(rng)
    rd = size[0] * 0.215
    # the last second and a half is the finish: the openings swing wide and the ball clears the rest
    n_full = feat["frames"]
    play = max(1, n_full - int(1.0 * FPS))
    sim_feat = {k: (v[:play] if isinstance(v, np.ndarray) else v) for k, v in feat.items()}
    sim_feat["frames"] = play
    sim_feat["energy"] = sim_feat["energy"].copy()
    ramp = min(play, int(1.2 * FPS))
    sim_feat["energy"][-ramp:] = np.maximum(sim_feat["energy"][-ramp:], np.linspace(0.6, 1.0, ramp))
    path, broken_at, spins, bounces = simulate(sim_feat, rd, rng, rings, quiet_until=2.5)
    total = int(broken_at[-1]) or 1
    zero_at = int(np.argmax(broken_at >= total))
    n = n_full

    if not out_path:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        out_path = os.path.join(OUTPUT_DIR, f"{stamp}-visualizer-{slug(title)}.mp4")
    # sound: bounce/break effects, plus the song when you gave one
    fx, fx_sr = sound_effects(n, np.concatenate([broken_at, np.full(n - play, total)]), bounces, zero_at)
    fx_path = os.path.splitext(out_path)[0] + "-fx.wav"
    subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "f32le", "-ar", str(fx_sr), "-ac", "1", "-i", "-", fx_path],
                   input=fx.tobytes(), check=True)
    fade_out = 0.8
    if has_song:
        audio_in = ["-ss", f"{start:.3f}", "-t", f"{seconds:.3f}", "-i", song, "-i", fx_path]
        mix = (f"[1:a]afade=t=in:d=0.25,afade=t=out:st={seconds - fade_out:.3f}:d={fade_out:.3f},volume=0.85[s];"
               f"[2:a]volume=0.8[f];[s][f]amix=inputs=2:duration=first:normalize=0[a]")
    else:
        audio_in = ["-i", fx_path]
        mix = f"[1:a]atrim=0:{seconds:.3f}[a]"
    cmd = [FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
           "-r", str(FPS), "-i", "-", *audio_in, "-filter_complex", mix, "-map", "0:v", "-map", "[a]",
           "-c:a", "aac", "-b:a", "192k", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
           "-pix_fmt", "yuv420p", "-shortest", "-movflags", "+faststart", out_path]
    scene = Scene(palette, rng, rings, total, *size)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    bounce_at = {}
    for f, p, e in bounces:
        bounce_at.setdefault(f, []).append((p, e))
    flat = path.reshape(-1, 2)
    trail_len = 9
    try:
        prev = 0
        for f in range(n):
            live = f < play
            fi = min(f, play - 1)
            broken = int(broken_at[fi])
            e = float(feat["energy"][f])
            bass = float(feat["bass"][f])
            done = f >= zero_at and broken >= total
            fade = 1.0 if not done else max(0.0, 1 - (f - zero_at) / (0.8 * FPS))
            open_amt = opening(float(sim_feat["energy"][fi]))
            frame, gap_c, gap_h = scene.background(broken, float(spins[fi]), open_amt, bass, e, 1.0)
            if broken > prev:
                scene.shatter(broken - prev, float(gap_c), float(gap_h))
            if f == zero_at:
                scene.spark(scene.cx, scene.cy, 2.5)
            prev = broken
            for p, s in bounce_at.get(f, []):
                scene.spark(scene.cx + p[0], scene.cy + p[1], s)
            hi = (fi + 1) * SUBSTEPS
            trail = flat[max(0, hi - trail_len):hi] if live and not done else None
            show_hook = hook if f / FPS < 3.0 else ""
            im = scene.overlay(frame, trail, max(0, total - broken), show_hook, bass, max(0.4, fade))
            proc.stdin.write(im.tobytes())
            if f % 15 == 0:
                progress(6 + int(90 * f / n), f"Drawing frame {f + 1} of {n}...")
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise VisualizerError("FFmpeg couldn't save the video:\n" + err[-600:])
    except BrokenPipeError:
        raise VisualizerError("FFmpeg stopped early:\n" + proc.stderr.read().decode("utf-8", "replace")[-600:])
    finally:
        try:
            os.remove(fx_path)
        except OSError:
            pass
    caption = caption_for(title, hook)
    with open(os.path.splitext(out_path)[0] + ".txt", "w", encoding="utf-8") as fh:
        fh.write(f"{title} (wait for 0)\n\n{caption}\n\n--- song visualizer ---\n"
                 + (f"Timed to {bpm:g} BPM, with bounce sounds only. When you post, tap Add sound, pick the song, "
                    "start it on a strong beat (the chorus is a good bet), and set Original sound to about 30%.\n"
                    if not has_song else "Uses the song you picked, with the bounce sounds mixed in.\n"))
    progress(100, "Done")
    return out_path, caption


def main():
    ap = argparse.ArgumentParser(description="Turn a song into a countdown visualizer short.")
    ap.add_argument("song", nargs="?", help="song file; leave out and give --bpm to add the song in TikTok")
    ap.add_argument("--bpm", type=float, default=None, help="tempo to time it to when you'll add the song in TikTok")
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
