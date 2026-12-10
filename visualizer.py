"""Song Visualizer: a "wait for 0" ring-escape video timed to a song.

Hundreds to thousands of thin neon rings surround a glowing ball. Each ring has an opening that
slowly turns. The ball hits the wall on every beat of the song. On many beats it lands right in the
opening and smashes through a burst of rings (more on stronger beats), and the number in the middle
(rings left) drops; otherwise it bounces. Viewers stay to see it hit 0.

Sound: your song file goes in the video. With just a BPM the video has no sound, and you add the
song from TikTok's licensed sound library when you post. Optional (--sounds): original bounce
"bloops", a rising "tink" run as rings break and a chime at 0.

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


FEELS = ("chill", "medium", "hype")


def make_beat(bpm, seconds, path, feel="medium"):
    """A plain drum loop at the song's tempo, used only to time the visuals (it isn't put in the video).
    feel shapes it: chill = soft and sparse, medium = a steady groove, hype = hard hits and fills."""
    n = int((seconds + 1) * SR)
    out = np.zeros(n, np.float32)
    beat = 60.0 / bpm
    rng = np.random.default_rng(7)
    kick_amp = {"chill": 0.45, "medium": 0.8, "hype": 1.0}.get(feel, 0.8)
    for i in range(int(seconds / beat) + 2):
        s0 = int(i * beat * SR)
        if s0 >= n:
            break
        intro = i < 4  # quiet first bar, then the drop
        bar = i // 4
        seg = np.arange(min(int(0.35 * SR), n - s0)) / SR
        build = 0.6 + 0.4 * (0.5 + 0.5 * math.sin(bar * 0.9))       # sections get louder and softer
        kick_here = not intro and (feel != "chill" or i % 2 == 0)
        if kick_here:
            out[s0:s0 + seg.size] += (np.sin(2 * np.pi * (50 + 90 * np.exp(-seg * 30)) * seg) * np.exp(-seg * 9)
                                      * kick_amp * build)
        if i % 2 == 1:  # snare / clap
            k = seg[:int(0.2 * SR)]
            out[s0:s0 + k.size] += rng.standard_normal(k.size) * np.exp(-k * 18) * (0.2 if intro else 0.5 * kick_amp)
        hats = (0, 0.5) if feel != "hype" else (0, 0.25, 0.5, 0.75)
        for half in hats:
            h0 = s0 + int(half * beat * SR)
            k = seg[:int(0.05 * SR)][:max(0, n - h0)]
            out[h0:h0 + k.size] += rng.standard_normal(k.size) * np.exp(-k * 90) * (0.08 if feel == "chill" else 0.15)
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

SUBSTEPS = 8              # physics steps per frame

# Two looks. "rainbow": a couple of hundred thin rainbow rings with swirling crescent openings and a small
# glowing ball, counting down steadily. "tunnel": thousands of rings in one color streaming past like a
# tunnel, a white comet ball and a fast countdown.
STYLES = {
    "rainbow": {"total": (140, 240), "twist": (0.010, 0.018), "wave": (0.2, 0.45), "spacing": 6.0,
                "open": (0.16, 0.16), "ball": 9, "trail": 3},
    "tunnel": {"total": (1800, 3200), "twist": (0.0015, 0.003), "wave": (0.4, 0.9), "spacing": 7.0,
               "open": (0.42, 0.45), "ball": 13, "trail": 6},
}
DEFAULT_STYLE = "rainbow"


class Rings:
    """Where each ring's opening is, and how wide it is."""

    def __init__(self, rng, style=DEFAULT_STYLE):
        st = STYLES[style]
        self.style = style
        self.twist = rng.uniform(*st["twist"]) * rng.choice((-1, 1))  # how the openings spiral outward
        self.wave = rng.uniform(*st["wave"])
        self.wave_len = rng.uniform(250, 450) if style == "tunnel" else rng.uniform(60, 120)
        self.base = rng.uniform(0, 2 * math.pi)
        self.open_base, self.open_loud = st["open"]
        self.jitter = np.array([rng.uniform(-1, 1) for _ in range(20000)], np.float32)
        self.jit_a = 0.03 if style == "tunnel" else 0.01

    def center(self, k, spin):
        k = np.asarray(k, np.float32)
        return (self.base + k * self.twist + self.wave * np.sin(k / self.wave_len * 2 * math.pi)
                + spin + self.jit_a * self.jitter[np.asarray(k, int) % self.jitter.size])

    def half_width(self, k, open_amount):
        k = np.asarray(k, int)
        return open_amount * (1 + 0.12 * self.jitter[(k * 7 + 3) % self.jitter.size])

    def opening(self, energy):
        """Half width of the openings (radians) for a given loudness."""
        return self.open_base + self.open_loud * float(energy)


def opening(energy):
    """Tunnel-style opening width (kept for older callers)."""
    return 0.42 + 0.45 * energy


def detect_beats(onset, seconds, bpm=None):
    """Beat times (seconds). With a bpm it's an exact grid (for adding the song in TikTok);
    otherwise the tempo and beats are found in the song's onsets."""
    if bpm:
        step = 60.0 / bpm
        while step < 0.33:          # very fast songs: hit on every other beat
            step *= 2
        return [k * step for k in range(1, int(seconds / step) + 1)]
    o = np.asarray(onset, np.float64)
    o = o - o.mean()
    lo, hi = int(FPS * 60 / 180), int(FPS * 60 / 60)
    best, period = -1e9, FPS * 0.5
    for lag in range(lo, min(hi, o.size // 2) + 1):
        bpm_here = 60 * FPS / lag
        score = np.dot(o[:-lag], o[lag:]) * math.exp(-0.5 * (math.log2(bpm_here / 115)) ** 2 / 0.6 ** 2)
        if score > best:
            best, period = score, float(lag)
    # finer tempo: try fractional periods near the best lag
    cands = np.linspace(period - 0.9, period + 0.9, 37)
    env = np.asarray(onset, np.float64)

    def grid_score(p, ph):
        idx = np.round(np.arange(ph, env.size, p)).astype(int)
        idx = idx[idx < env.size]
        return env[idx].sum() / max(1, idx.size)
    best = (-1, period, 0.0)
    for p in cands:
        for ph in np.arange(0, p, 0.5):
            sc = grid_score(p, ph)
            if sc > best[0]:
                best = (sc, p, ph)
    _, period, phase = best
    while period / FPS < 0.33:
        period *= 2
    beats, t = [], phase
    while t < env.size:
        lo_i, hi_i = max(0, int(t) - 2), min(env.size, int(t) + 3)
        peak = lo_i + int(np.argmax(env[lo_i:hi_i])) if hi_i > lo_i else int(t)
        if env[peak] > 0.25 and abs(peak - t) <= 2:
            t = 0.7 * t + 0.3 * peak       # follow small tempo drift
        if t > 0.1 * FPS:
            beats.append(t / FPS)
        t += period
    return beats


def _wall_distance(p, v, wall):
    """How far the ball travels from p along unit direction v before it reaches the wall."""
    b = float(np.dot(p, v))
    c = float(np.dot(p, p)) - wall * wall
    return -b + math.sqrt(max(0.0, b * b - c))


def simulate(feat, rd, rng, rings, quiet_until=2.5, beats=None, total=None):
    """Plan the whole video's ball, the way the format plays:

    * Flying: the ball shoots across the inside in straight lines, with a long comet tail, and each wall
      hit lands on a beat (its speed is set so it reaches the wall exactly on the next beat).
    * Riding: when it hits the wall right where the opening is, it slips into it and rides there while
      the rings stream past and shatter one after another (faster when the song is louder, with a
      surge on every beat). It drops back inside on a beat and goes looking for the opening again.
    * Nothing breaks before quiet_until; the last ride runs to the end and lands exactly on 0.
    * total: how many rings there are (the starting number).

    Returns (path, broken_at, spins, hits, riding): ball positions (SUBSTEPS per frame), rings broken
    by each frame, the openings' spin per frame, wall hits [(frame, position, strength)] and, per
    frame, 0 when flying or +1/-1 (direction it slides) when riding."""
    n = feat["frames"]
    energy = np.asarray(feat["energy"], np.float64)
    onset = np.asarray(feat.get("onset", energy), np.float64)
    spins = np.cumsum((0.3 + 0.8 * energy) / FPS)
    end_t = n / FPS
    if beats is None:
        beats = [k * 0.5 for k in range(1, int(end_t / 0.5) + 1)]
    beats = [b for b in beats if 0.2 < b < end_t - 0.05]
    if not beats:
        beats = [end_t / 2]
    beat_frames = {min(n - 1, int(round(b * FPS))) for b in beats}

    def strength(t):
        f = min(n - 1, int(round(t * FPS)))
        return min(1.0, 0.5 * onset[f] + 0.6 * energy[f])

    def next_beat(t, min_gap=0.22):
        for b in beats:
            if b >= t + min_gap:
                return b
        return None

    total = total or 200
    wall = rd - 13
    ride_r = rd + 3
    path = np.zeros((n * SUBSTEPS, 2))
    broken_f = np.zeros(n)
    riding = np.zeros(n, np.int8)
    hits = []
    finish_from = max(quiet_until + 1.0, end_t - 4.5)   # from here on it rides to the end
    stop_t = end_t - 0.9                                # the count is 0 here
    rides_done, beats_since_ride = 0, 99
    ride_time = 0.0
    # base breaking speed, so that riding about half the time from the first drop uses up all the rings
    mean_level = float(np.mean(0.4 + 1.2 * energy ** 1.2))
    base_rate = total / max(1.0, (stop_t - quiet_until) * 0.55 * mean_level)

    # start: a gentle shot from just above the middle toward the wall, landing on the first beat
    p = np.array([0.0, -rd * 0.25])
    t = 0.0
    a = rng.uniform(0, 2 * math.pi)
    target_t = beats[0]
    target_is_beat = True
    mode = "fly"
    broken = 0.0
    ride_until, ride_angle, ride_dir = 0.0, 0.0, 1
    dt = 1.0 / (FPS * SUBSTEPS)
    v = np.array([math.cos(a), math.sin(a)])
    dist = _wall_distance(p, v, wall)
    speed = dist / max(0.05, target_t - t)

    for i in range(n * SUBSTEPS):
        t = (i + 1) * dt
        f = min(n - 1, int(t * FPS))
        spin = spins[f]
        if mode == "fly":
            p = p + v * speed * dt
            if np.hypot(*p) >= wall or t >= target_t:
                p = p / max(1e-6, np.hypot(*p)) * wall
                hit_a = math.atan2(p[1], p[0])
                k = int(broken)
                c = float(rings.center(k, spin))
                half = float(rings.half_width(k, rings.opening(energy[f])))
                diff = (hit_a - c + math.pi) % (2 * math.pi) - math.pi
                if target_is_beat:
                    hits.append((f, p.copy(), strength(t)))
                beats_since_ride += 1
                if t >= quiet_until and abs(diff) < half * 0.9 and t < stop_t:
                    mode = "ride"
                    ride_angle = hit_a
                    ride_dir = 1 if rng.random() < 0.5 else -1
                    loud = float(energy[f])
                    nb = int(rng.uniform(4, 9) + 10 * loud)          # ride for this many beats
                    later = [b for b in beats if b > t]
                    ride_until = later[min(nb, len(later) - 1)] if later else end_t
                    if t >= finish_from:
                        ride_until = end_t
                    rides_done += 1
                    beats_since_ride = 0
                else:
                    # bounce: pick where to land on the next beat
                    tb = next_beat(t)
                    target_is_beat = tb is not None
                    tb = tb or end_t + 1.0
                    f_b = min(n - 1, int(tb * FPS))
                    want_opening = t >= quiet_until - 0.6 and (beats_since_ride >= rng.choice((1, 2, 2, 3))
                                                                or t >= finish_from - 0.6)
                    if want_opening:
                        land = float(rings.center(int(broken), spins[f_b])) + rng.uniform(-0.4, 0.4) * float(
                            rings.half_width(int(broken), rings.opening(energy[f_b])))
                    else:
                        land = hit_a + math.pi + rng.uniform(-1.2, 1.2)
                        c_b = float(rings.center(int(broken), spins[f_b]))
                        h_b = float(rings.half_width(int(broken), rings.opening(energy[f_b])))
                        d_b = (land - c_b + math.pi) % (2 * math.pi) - math.pi
                        if abs(d_b) < h_b + 0.2 and t < quiet_until - 0.6:
                            land = c_b + math.copysign(h_b + 0.5, d_b or 1.0)
                    if abs((land - hit_a + math.pi) % (2 * math.pi) - math.pi) < 0.6:
                        land = hit_a + math.pi
                    q = np.array([math.cos(land), math.sin(land)]) * wall
                    v = (q - p) / np.hypot(*(q - p))
                    speed = float(np.hypot(*(q - p))) / max(0.08, tb - t)
                    if speed > 2600 and next_beat(tb):  # too far for one beat: take two
                        tb2 = next_beat(tb)
                        speed = float(np.hypot(*(q - p))) / max(0.08, tb2 - t)
                        tb = tb2
                    target_t = tb
                    p = p - v * 0.5
        else:  # riding the opening while the rings stream past
            k = int(broken)
            c = float(rings.center(k, spin))
            ride_angle += ((c - ride_angle + math.pi) % (2 * math.pi) - math.pi) * 0.04
            p = np.array([math.cos(ride_angle), math.sin(ride_angle)]) * ride_r
            if t < stop_t:
                if t >= finish_from:                         # last ride: spread what's left to land on 0
                    rate = max(0.0, (total - broken) / max(dt, stop_t - t))
                else:
                    # spread what's left (keeping ~15% for the finish) over the riding still to come
                    elapsed = max(0.5, t - quiet_until)
                    ride_frac = min(0.95, max(0.3, ride_time / elapsed))
                    left = max(0.0, 0.85 * total - broken)
                    base_rate = left / max(0.5, (finish_from - t) * ride_frac * mean_level)
                    rate = base_rate * (0.4 + 1.2 * energy[f] ** 1.2)
                ride_time += dt
                broken += rate * dt
                if t < finish_from and f in beat_frames and int((t - dt) * FPS) != f:
                    broken += base_rate * 0.08 * strength(t)  # a surge on each beat
                broken = min(broken, total - 1 if t < finish_from else total)
            else:
                broken = total
            riding[f] = ride_dir if ride_dir else 1
            if t >= ride_until and t < end_t - 0.05:
                # drop back inside on this beat
                mode = "fly"
                inward = -np.array([math.cos(ride_angle), math.sin(ride_angle)])
                tw = rng.uniform(-0.9, 0.9)
                v = np.array([inward[0] * math.cos(tw) - inward[1] * math.sin(tw),
                              inward[0] * math.sin(tw) + inward[1] * math.cos(tw)])
                p = p / np.hypot(*p) * (wall - 1)
                tb = next_beat(t)
                target_is_beat = tb is not None
                tb = tb or end_t + 1.0
                speed = _wall_distance(p, v, wall) / max(0.08, tb - t)
                speed = min(speed, 2600)
                target_t = tb
                hits.append((f, p.copy(), strength(t)))
        path[i] = p
        broken_f[f] = broken
    broken_at = np.floor(np.maximum.accumulate(broken_f)).astype(np.int64)
    # if the ball never made it back into the opening at the end, finish the count over the last moments
    stop_f = min(n - 1, int(stop_t * FPS))
    if broken_at[stop_f] < total:
        f0 = max(0, stop_f - int(0.8 * FPS))
        broken_at[f0:stop_f + 1] = np.linspace(broken_at[f0], total, stop_f + 1 - f0).astype(np.int64)
    broken_at[stop_f:] = total
    # land exactly on 0 at stop_t: whatever is left breaks in the last ride's final moments
    return path.reshape(n, SUBSTEPS, 2), broken_at, spins, hits, riding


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

def _hsv(h, s=0.85, v=1.0):
    """hue (0..1 array) -> rgb floats."""
    h = np.asarray(h, np.float32) % 1.0
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], axis=-1).astype(np.float32)


class Scene:
    def __init__(self, palette, rng, rings, total, width=WIDTH, height=HEIGHT, style=DEFAULT_STYLE):
        self.w, self.h = width, height
        self.style = style
        self.st = STYLES[style]
        self.k = width / WIDTH  # scale for smaller test renders
        self.cx, self.cy = width / 2, height * 0.5
        self.rd = width * 0.215
        self.sp = self.st["spacing"] * self.k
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
        self.particles = []   # [x, y, vx, vy, life, max_life, size, (r,g,b)]
        self.visible = int((self.rmax - self.rd) / self.sp) + 3
        self.hue0 = rng.random()
        self.hue_step = 1.0 / max(60, min(total, 240)) * 0.9
        self.wall_rgb = (255, 255, 255)
        grain = np.random.default_rng(rng.randint(0, 10 ** 6)).random((height, width)).astype(np.float32)
        self.grain = (grain > 0.985).astype(np.float32) * 0.5

    def ring_colors(self, ks, t):
        if self.style == "rainbow":
            return _hsv(self.hue0 + ks * self.hue_step + t * 0.01, 0.75, 1.0)
        return np.broadcast_to(self.ring_c, (len(ks), 3))

    def background(self, broken, spin, open_amt, bass, energy, fade, flash=0.0, t=0.0):
        self.view += (broken - self.view) * 0.45
        rd = self.rd
        u = (self.radius - rd) / self.sp                       # rings out from the wall
        frac = np.abs(u - np.round(u))
        width = 2.4 if self.style == "tunnel" else 2.0
        line = np.clip(1 - frac * width, 0, 1) ** 1.6
        local = np.clip(np.round(u + (self.view - broken)), 0, self.visible - 1).astype(np.int32)
        ks = broken + np.arange(self.visible)
        exists = ks < self.total
        if self.style == "tunnel":
            env = 0.5 + 0.5 * (0.5 + 0.5 * np.sin(u * self.sp / (self.w * 0.42) * 2 * math.pi + 1.2))
            env = env * (0.75 + 0.45 * bass + 0.6 * flash)
        else:
            env = (0.55 + 0.25 * bass + 0.4 * flash) * (0.65 + 0.35 * np.exp(-np.clip(u, 0, None) / 60))
        env = env * fade * np.clip(u + 0.5, 0, 1)
        ring_val = (line * env).astype(np.float32)
        loc = local[self.ri]
        centers = self.rings.center(ks, spin).astype(np.float32)
        halves = (self.rings.half_width(ks, open_amt) + 0.004).astype(np.float32)
        diff = np.abs((self.theta - centers[loc] + math.pi) % (2 * math.pi) - math.pi)
        solid = (diff > halves[loc]) & exists[loc]
        a = np.where(solid, ring_val[self.ri], 0)
        cols = self.ring_colors(ks, t)
        wall_col = cols[0] if exists[0] else np.array([0.4, 0.4, 0.4], np.float32)
        glow_col = self.glow_c if self.style == "tunnel" else np.clip(wall_col * 0.8 + 0.25, 0, 1)
        self.wall_rgb = tuple(int(c * 255) for c in np.clip(wall_col * 0.6 + 0.45, 0, 1))
        glow = np.exp(-((self.radius - rd) / (8 + 8 * bass)) ** 2) * (0.7 + 0.5 * bass + 0.5 * flash) * fade
        halo = np.exp(-((self.radius - rd) / (40 + 30 * bass)) ** 2) * (0.18 + 0.3 * flash) * fade
        glow_px = glow[self.ri]
        wall_open = np.abs((self.theta - centers[0] + math.pi) % (2 * math.pi) - math.pi) < halves[0]
        glow_px = np.where(wall_open | ~exists[0], glow_px * 0.08, glow_px)
        if self.style == "rainbow":
            img = a[..., None] * cols[loc]
        else:
            img = a[..., None] * self.ring_c
        img += glow_px[..., None] * glow_col + halo[self.ri][..., None] * glow_col
        inside = self.ri < rd - 4
        if self.style == "tunnel":
            base = np.array([0.05, 0.015, 0.04], np.float32) * (1 + 0.6 * bass)
            lilac = np.array([0.5, 0.45, 0.58], np.float32)
            disc = base * (1 - flash) + lilac * flash
        else:
            disc = np.array([0.02, 0.02, 0.04], np.float32) + 0.05 * flash * wall_col
        img[inside] = disc + self.grain[inside][:, None] * (0.25 + 0.5 * flash) * (disc + 0.1)
        return (np.clip(img, 0, 1) * 255).astype(np.uint8), centers[0], halves[0]

    def shatter(self, count, gap_center, gap_half):
        """A ring broke: a puff of dust from where its opening was."""
        for _ in range(min(14, 4 + 2 * count)):
            a = gap_center + self.rng.uniform(-1, 1) * (gap_half + 0.3)
            rr = self.rd + self.rng.uniform(-4, 30) * self.k
            out = self.rng.uniform(20, 140) * self.k
            life = self.rng.uniform(0.8, 2.2)
            self.particles.append([self.cx + rr * math.cos(a), self.cy + rr * math.sin(a),
                                   math.cos(a) * out, math.sin(a) * out, life, life, self.rng.choice((1, 1, 2)),
                                   self.wall_rgb])
        if len(self.particles) > 2500:
            self.particles = self.particles[-2500:]

    def spark(self, x, y, strength):
        for _ in range(int(6 + 16 * strength)):
            a, s = self.rng.uniform(0, 2 * math.pi), self.rng.uniform(60, 360) * self.k
            life = self.rng.uniform(0.25, 0.7)
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s, life, life, 2, self.wall_rgb])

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
                base = p[7] if self.style == "rainbow" else self.accent255
                c = tuple(int(v * k) for v in base)
                if p[6] == 1:
                    d.point((p[0], p[1]), fill=c)
                else:
                    d.rectangle((p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1), fill=c)
                alive.append(p)
        self.particles = alive
        if trail is not None and len(trail):
            pts = [(cx + x, cy + y) for x, y in trail]
            ball = self.accent255 if self.style == "tunnel" else self.wall_rgb
            size = self.st["ball"] * self.k
            for i in range(1, len(pts)):
                k = i / len(pts)
                c = tuple(int(v * k * 0.9) for v in ball)
                d.line((pts[i - 1], pts[i]), fill=c, width=max(1, int(size * 1.2 * k)))
            bx, by = pts[-1]
            for rad, k in ((2.4, 0.15), (1.6, 0.4), (1.0, 1.0)):
                rr = size * rad
                c = tuple(int(v * k) for v in ball) if k < 1 else (255, 255, 255)
                d.ellipse((bx - rr, by - rr, bx + rr, by + rr), fill=c)
        shade = int(255 * fade)
        font = int(self.w * (0.125 if self.style == "tunnel" else 0.1))
        d.text((cx, cy), str(value), font=load_font(font), fill=(shade, shade, shade), anchor="mm")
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
           start_value=None, progress=None, size=(WIDTH, HEIGHT), bpm=None, sounds=False, style=DEFAULT_STYLE,
           feel="medium"):
    """Make the video. Returns (video path, caption text).

    The ball's moves follow the song: wall hits land on beats, it rides the openings longer and breaks
    rings faster in loud parts, and everything flashes on strong beats. Give a song file to find its
    beats and loudness and put the song in the video, or just a bpm and a feel (chill, medium or hype)
    for a silent video you add the song to in TikTok. sounds=True adds bounce/break sound effects.
    style: "rainbow" or "tunnel". start_value: how many rings (default: picked for the style)."""
    progress = progress or (lambda pct, msg: None)
    has_song = song is not None
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    if not has_song:
        if not bpm:
            raise VisualizerError("Pick a song file, or enter the song's BPM.")
        feel = feel if feel in FEELS else "medium"
        song = make_beat(float(bpm), seconds, os.path.join(OUTPUT_DIR, f"beat-{int(bpm)}-{feel}.wav"), feel)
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
    style = style if style in STYLES else DEFAULT_STYLE
    rings = Rings(rng, style)
    rd = size[0] * 0.215
    n = feat["frames"]
    beats = detect_beats(feat["onset"], seconds, bpm if not has_song else None)
    if not has_song and feel == "chill":
        beats = beats[1::2]                            # chill songs: the ball moves on every other beat
    beats = [b for b in beats if b <= seconds - 0.9]   # the count hits 0 about a second before the end
    total = int(start_value or rng.randint(*STYLES[style]["total"]))
    path, broken_at, spins, bounces, riding = simulate(feat, rd, rng, rings, quiet_until=2.5, beats=beats,
                                                       total=total)
    # a flash that pops on each beat and fades, bigger on strong beats and on the first drop
    flash = np.zeros(n, np.float32)
    first_break = int(np.argmax(broken_at > 0)) if broken_at[-1] > 0 else -1
    for b in beats:
        f0 = int(round(b * FPS))
        if f0 >= n:
            continue
        amp = 0.25 + 0.45 * float(feat["onset"][f0])
        if abs(f0 - first_break) <= 2:
            amp = 1.0
        k = np.arange(min(n - f0, int(0.6 * FPS)))
        flash[f0:f0 + k.size] = np.maximum(flash[f0:f0 + k.size], amp * np.exp(-k / (0.12 * FPS)))
    zero_at = int(np.argmax(broken_at >= total))
    play = n

    if not out_path:
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        out_path = os.path.join(OUTPUT_DIR, f"{stamp}-visualizer-{slug(title)}.mp4")
    # sound: the song when you gave one, plus the bounce/break effects only if you switched them on
    fx_path = os.path.splitext(out_path)[0] + "-fx.wav"
    if sounds:
        fx, fx_sr = sound_effects(n, broken_at, bounces, zero_at)
        subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "f32le", "-ar", str(fx_sr), "-ac", "1", "-i", "-", fx_path],
                       input=fx.tobytes(), check=True)
    fade_out = 0.8
    song_chain = f"afade=t=in:d=0.25,afade=t=out:st={seconds - fade_out:.3f}:d={fade_out:.3f}"
    if has_song and sounds:
        audio_in = ["-ss", f"{start:.3f}", "-t", f"{seconds:.3f}", "-i", song, "-i", fx_path]
        audio_map = ["-filter_complex", f"[1:a]{song_chain},volume=0.9[s];[2:a]volume=0.6[f];"
                     "[s][f]amix=inputs=2:duration=first:normalize=0[a]", "-map", "0:v", "-map", "[a]"]
    elif has_song:
        audio_in = ["-ss", f"{start:.3f}", "-t", f"{seconds:.3f}", "-i", song]
        audio_map = ["-map", "0:v", "-map", "1:a", "-af", song_chain]
    elif sounds:
        audio_in = ["-i", fx_path]
        audio_map = ["-map", "0:v", "-map", "1:a", "-af", f"atrim=0:{seconds:.3f}"]
    else:
        audio_in, audio_map = [], ["-map", "0:v", "-an"]
    audio_codec = ["-c:a", "aac", "-b:a", "192k"] if audio_in else []
    cmd = [FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
           "-r", str(FPS), "-i", "-", *audio_in, *audio_map, *audio_codec, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
           "-pix_fmt", "yuv420p", "-shortest", "-movflags", "+faststart", out_path]
    scene = Scene(palette, rng, rings, total, *size, style=style)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    bounce_at = {}
    for f, p, e in bounces:
        bounce_at.setdefault(f, []).append((p, e))
    flat = path.reshape(-1, 2)
    trail_len = STYLES[style]["trail"] * SUBSTEPS
    ride_angle = None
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
            open_amt = rings.opening(float(feat["energy"][fi]))
            frame, gap_c, gap_h = scene.background(broken, float(spins[fi]), open_amt, bass, e, 1.0,
                                                   flash=float(flash[f]) * (0 if done else 1), t=f / FPS)
            if broken > prev:
                scene.shatter(broken - prev, float(gap_c), float(gap_h))
            if f == zero_at:
                scene.spark(scene.cx, scene.cy, 2.5)
            prev = broken
            for p, s in bounce_at.get(f, []):
                scene.spark(scene.cx + p[0], scene.cy + p[1], s)
            hi = (fi + 1) * SUBSTEPS
            trail = flat[max(0, hi - trail_len):hi] if live and not done else None
            if trail is not None and riding[fi]:
                # riding: the ball sits in the opening as drawn, and its tail curves back along the wall
                ra = math.atan2(flat[hi - 1][1], flat[hi - 1][0])
                ride_angle = ra if ride_angle is None else ra
                rr = rd + 3 * scene.k
                arc = 0.05 + 0.02 * STYLES[style]["trail"] * (0.5 + e)
                trail = [(rr * math.cos(ride_angle - riding[fi] * arc * (1 - j / 8)),
                          rr * math.sin(ride_angle - riding[fi] * arc * (1 - j / 8))) for j in range(9)]
            else:
                ride_angle = None
            show_hook = hook if f / FPS < 3.0 else ""
            im = scene.overlay(frame, trail, max(0, total - broken), show_hook, bass, max(0.4, fade))
            proc.stdin.write(im.tobytes())
            if f % 15 == 0:
                progress(6 + int(90 * f / n), f"Drawing frame {f + 1} of {n}...")
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace")
        proc.stderr.close()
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
        if has_song:
            note = "Uses the song you picked; the ball hits the wall on its beats.\n"
        else:
            note = (f"No song in the video: the ball hits on the beat at {bpm:g} BPM. When you post, tap Add sound, "
                    "pick the song, and drag its start so a strong beat lands as the ball first hits the wall.\n")
        fh.write(f"{title} (wait for 0)\n\n{caption}\n\n--- song visualizer ---\n" + note)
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
    ap.add_argument("--sounds", action="store_true", help="add bounce and break sound effects")
    ap.add_argument("--style", default=DEFAULT_STYLE, choices=list(STYLES))
    ap.add_argument("--feel", default="medium", choices=FEELS, help="with --bpm: how energetic the song is")
    ap.add_argument("--rings", type=int, default=None, help="how many rings (the starting number)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    out, caption = render(a.song, a.out, a.seconds, a.start, a.palette, a.hook, a.title, start_value=a.rings, bpm=a.bpm, sounds=a.sounds, style=a.style, feel=a.feel,
                          progress=lambda p, m: print(f"{p:3d}% {m}", end="\r"))
    print(f"\nSaved {out}\n\n{caption}")


if __name__ == "__main__":
    main()
