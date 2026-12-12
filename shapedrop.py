"""
Shorts Maker - Shape Drops.

Makes "4 Faces ... 1024 Faces" 3D videos in bulk: gold wire nets with more and more faces drop onto a shape,
drape over it with real cloth physics, slide off and fall away. Every video gets a different shape, colours,
camera angle and slide direction, so a batch never looks copy-pasted.

The 3D work is done by Blender (free and open source), either the Blender app or the "bpy" Python package.
The scene itself is built by shapedrop_scene.py; this file plans the batch, runs Blender, and turns the frames
into a finished TikTok video with FFmpeg.

The videos are silent on purpose: add a trending sound inside TikTok when you post.

License: MIT (see LICENSE)
"""

import glob
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import shorts_maker as sm

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.join(HERE, "shapedrop_scene.py")

SHAPES = {   # key: what the page and the caption call it
    "spheres": "5 chrome balls", "orb": "a giant ball", "pearls": "9 pearls", "cube": "a cube on its corner",
    "torus": "a donut", "pyramid": "a pyramid", "cylinder": "a cylinder", "gem": "a gem",
    "heart": "a heart", "rings": "two linked rings", "pillars": "three pillars",
    "steps": "a stack of steps",
}

PALETTES = {   # backdrop, nets, shape, box; plus how the shape is finished
    "teal": {"name": "Teal studio", "backdrop": "#35525b", "wire": "#d4882a", "shape": "#d9d9d9", "box": "#8f877d"},
    "plum": {"name": "Plum night", "backdrop": "#3e2a47", "wire": "#e6c27a", "shape": "#d9d9d9", "box": "#9a8f86"},
    "blush": {"name": "Blush", "backdrop": "#b88fa0", "wire": "#b87333", "shape": "#e0e0e0", "box": "#6e5240"},
    "midnight": {"name": "Midnight", "backdrop": "#1d2433", "wire": "#c0c6cf", "shape": "#e2b04a", "box": "#6d6d72"},
    "sage": {"name": "Sage", "backdrop": "#6f826c", "wire": "#d9a441", "shape": "#f2f2f2", "box": "#a39b8b",
             "shape_metal": 0.0, "shape_rough": 0.25, "shape_coat": 1.0},
    "sand": {"name": "Sand", "backdrop": "#b9a58b", "wire": "#3a3a3a", "shape": "#c0392b", "box": "#d8d0c4",
             "shape_metal": 0.0, "shape_rough": 0.2, "shape_coat": 1.0, "wire_rough": 0.35},
    "ocean": {"name": "Deep ocean", "backdrop": "#1f4e6b", "wire": "#e8a33d", "shape": "#f4f4f4", "box": "#b4aca3",
              "shape_metal": 0.0, "shape_rough": 0.15, "shape_coat": 1.0},
    "mint": {"name": "Mint", "backdrop": "#8fb8ab", "wire": "#b8732f", "shape": "#3c3c40", "box": "#d6d0c4"},
    "slate": {"name": "Slate", "backdrop": "#4a5059", "wire": "#d4af37", "shape": "#cfd6dd", "box": "#8a7f73"},
    "ember": {"name": "Ember", "backdrop": "#4a2620", "wire": "#f0b445", "shape": "#d9d9d9", "box": "#8c8279"},
}

LEVELS = [2, 4, 8, 16, 32]                 # grid cuts per side: 4, 16, 64, 256 and 1024 faces
SECONDS = [0.4, 3.5, 6.5, 11.0, 17.0]      # when each net starts to fall (taken from the reference video)
LENGTH = 24.0                              # seconds

QUALITY = {   # key: (width, height, samples, what the page calls it)
    "draft": (540, 960, 12, "Quick draft (half size, to check a batch)"),
    "hd": (1080, 1920, 40, "Full HD for posting"),
}

FIND_BLENDER = [
    r"C:\Program Files\Blender Foundation\Blender*\blender.exe",
    "/Applications/Blender.app/Contents/MacOS/Blender",
    "/usr/bin/blender", "/snap/bin/blender", "/usr/local/bin/blender",
]


class ShapeError(Exception):
    pass


# --------------------------------------------------------------------------- Blender

def find_blender():
    """How to run Blender: ["path/to/blender", ...] or [python] when the bpy package is installed; None if neither."""
    found = shutil.which("blender")
    if not found:
        for pattern in FIND_BLENDER:
            hits = sorted(glob.glob(pattern), reverse=True)   # newest version first
            if hits:
                found = hits[0]
                break
    if found:
        return [found, "-b", "--factory-startup", "-P", SCENE, "--"]
    if has_bpy():
        return [sys.executable, SCENE]
    return None


def has_bpy():
    try:
        r = subprocess.run([sys.executable, "-c", "import bpy"], capture_output=True, timeout=120)
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def install_bpy(progress):
    """Blender as a Python package (about 400 MB, one time only)."""
    if find_blender():
        progress(100, "Shape Drops is ready.")
        return
    progress(10, "Downloading Blender's 3D engine (about 400 MB, one time only)...")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "bpy"],
                       capture_output=True, text=True, errors="replace")
    if r.returncode != 0 or not has_bpy():
        raise ShapeError("Couldn't add Blender's 3D engine to this Python (it only works with some Python versions). "
                         "Install the free Blender app from blender.org instead, then come back and click Check again.\n\n"
                         + (r.stderr or "")[-500:])
    progress(100, "Shape Drops is ready.")


def status():
    cmd = find_blender()
    if not cmd:
        return {"ready": False, "how": ""}
    return {"ready": True, "how": "Blender app" if cmd[0] != sys.executable else "Blender package"}


# --------------------------------------------------------------------------- planning

def plan_batch(count, shapes=None, palettes=None, seed=None):
    """One spec per video. Shapes and colour themes are dealt like cards so a batch repeats as little as possible."""
    rng = random.Random(seed if seed is not None else time.time_ns())
    shapes = [s for s in (shapes or SHAPES) if s in SHAPES] or list(SHAPES)
    palettes = [p for p in (palettes or PALETTES) if p in PALETTES] or list(PALETTES)
    deck_s, deck_p, specs = [], [], []
    for _ in range(max(1, min(int(count), 30))):
        if not deck_s:
            deck_s = rng.sample(shapes, len(shapes))
        if not deck_p:
            deck_p = rng.sample(palettes, len(palettes))
        specs.append({
            "shape": deck_s.pop(), "palette": deck_p.pop(),
            "slide_dir": rng.choice([225, 45]) + rng.uniform(-20, 20),     # off to the left or the right
            "shape_turn": rng.uniform(0, 90), "net_turn": rng.choice([0, 0, rng.uniform(-12, 12)]),
            "cam_az": -45 + rng.uniform(-10, 10), "seed": rng.randrange(1, 10 ** 6),
        })
    return specs


def job_for(spec, quality, frames_dir, engine):
    w, h, samples, _ = QUALITY.get(quality, QUALITY["hd"])
    pal = dict(PALETTES[spec["palette"]])
    pal.pop("name", None)
    fps = sm.FPS
    return {
        "shape": spec["shape"], "palette": pal, "slide_dir": spec["slide_dir"], "shape_turn": spec["shape_turn"],
        "net_turn": spec["net_turn"], "cam_az": spec["cam_az"], "seed": spec["seed"],
        "starts": [max(2, int(round(s * fps))) for s in SECONDS], "end": int(LENGTH * fps), "fps": fps,
        "levels": LEVELS, "width": w, "height": h, "samples": samples, "engine": engine,
        "cam_dist": 9, "lens": 38, "cam_z": 4.6, "aim_z": 0.3, "frames_dir": frames_dir,
    }


def caption_for(spec):
    what = SHAPES[spec["shape"]]
    title = f"4 to 1024 faces vs {what}"
    caption = (f"Which net wraps {what} best? 4 → 1024 faces 🤯 Comment the shape I should drop it on next 👇 "
               "#satisfying #oddlysatisfying #3danimation #blender #clothsimulation #fyp")
    return title, caption


# --------------------------------------------------------------------------- labels

def label_font(size):
    for path in ("C:/Windows/Fonts/seguisb.ttf", "C:/Windows/Fonts/arialbd.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
                 "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return sm.load_font(size)


def render_label(text, path, width):
    """White "64 Faces" with a soft shadow, sized for the top of the frame."""
    size = int(width * 0.085)
    font = label_font(size)
    h = int(size * 1.9)
    shadow = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((width / 2 + size * 0.04, h / 2 + size * 0.06), text, font=font,
                                fill=(0, 0, 0, 150), anchor="mm")
    shadow = shadow.filter(ImageFilter.GaussianBlur(size * 0.08))
    ImageDraw.Draw(shadow).text((width / 2, h / 2), text, font=font, fill=(255, 255, 255, 255), anchor="mm")
    shadow.save(path)
    return h


# --------------------------------------------------------------------------- one video

def run_blender(cmd, job, job_path, say, lo, hi, timeout=None):
    with open(job_path, "w", encoding="utf-8") as f:
        json.dump(job, f)
    with tempfile.TemporaryFile() as log:
        proc = subprocess.Popen(cmd + [job_path], stdout=subprocess.PIPE, stderr=log, text=True, errors="replace")
        tail = []
        try:
            for line in proc.stdout:
                tail = (tail + [line])[-40:]
                parts = line.split()
                if line.startswith("SHAPEDROP sim"):
                    say(lo + (hi - lo) * 0.1 * int(parts[2]) / int(parts[3]), "Simulating the nets...")
                elif line.startswith("SHAPEDROP frame"):
                    done = int(parts[2]) / int(parts[3])
                    say(lo + (hi - lo) * (0.1 + 0.9 * done), f"Rendering frame {parts[2]} of {parts[3]}...")
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            return False, "Blender took too long."
        if proc.returncode != 0:
            log.seek(0)
            return False, ("".join(tail) + log.read().decode(errors="replace"))[-1500:]
    return True, ""


def pick_engine(cmd, tmp):
    """EEVEE (fast, needs a graphics card) if it works on this computer, otherwise Cycles (works everywhere)."""
    probe_dir = os.path.join(tmp, "probe")
    os.makedirs(probe_dir, exist_ok=True)
    spec = plan_batch(1, ["orb"], ["teal"], seed=1)[0]
    job = job_for(spec, "draft", probe_dir, "eevee")
    job.update(width=96, height=170, samples=4, end=3, starts=[2, 3, 3, 3, 3], only_frames=[1])
    ok, _ = run_blender(cmd, job, os.path.join(tmp, "probe.json"), lambda *a: None, 0, 0, timeout=300)
    return "eevee" if ok and glob.glob(os.path.join(probe_dir, "*.png")) else "cycles"


def make_video(spec, quality="hd", progress=None, engine=None, tmp_root=None):
    """Render one Shape Drop into the output folder. Returns the library entry."""
    say = progress or (lambda pct, msg: None)
    cmd = find_blender()
    if not cmd:
        raise ShapeError("Shape Drops needs Blender (free). Click 'Set up Shape Drops' first.")
    tmp = tempfile.mkdtemp(prefix="shapedrop-", dir=tmp_root)
    try:
        engine = engine or pick_engine(cmd, tmp)
        frames = os.path.join(tmp, "frames")
        os.makedirs(frames)
        job = job_for(spec, quality, frames, engine)
        say(2, "Building the scene...")
        ok, err = run_blender(cmd, job, os.path.join(tmp, "job.json"), say, 2, 92)
        if not ok:
            raise ShapeError("Blender stopped while making the video:\n" + err)
        if len(glob.glob(os.path.join(frames, "f_*.png"))) < job["end"] * 0.9:
            raise ShapeError("Blender didn't render all the frames.")
        say(93, "Adding the labels...")
        w = job["width"]
        inputs = ["-framerate", str(job["fps"]), "-start_number", "1", "-i", os.path.join(frames, "f_%05d.png")]
        chain, last = f"[0:v]scale={sm.WIDTH}:{sm.HEIGHT}:flags=lanczos,setsar=1[v0]", "v0"
        starts = [s / job["fps"] for s in job["starts"]]
        for i, cuts in enumerate(LEVELS):
            png = os.path.join(tmp, f"label{i}.png")
            render_label(f"{cuts * cuts} Faces", png, sm.WIDTH)
            a = 0 if i == 0 else starts[i] - 0.15      # the label changes as the next net peels off
            b = LENGTH + 1 if i + 1 == len(LEVELS) else starts[i + 1] - 0.15
            inputs += ["-loop", "1", "-t", f"{LENGTH:.2f}", "-i", png]
            chain += f";[{last}][{i + 1}:v]overlay=0:{int(sm.HEIGHT * 0.075)}:enable='between(t,{a:.2f},{b:.2f})'[v{i + 1}]"
            last = f"v{i + 1}"
        title, caption = caption_for(spec)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        name = f"{stamp}-shape-{sm.slugify(spec['shape'] + '-' + spec['palette'])}"
        os.makedirs(sm.OUTPUT_DIR, exist_ok=True)
        out = os.path.join(sm.OUTPUT_DIR, name + ".mp4")
        say(95, "Encoding the video...")
        r = subprocess.run([sm.FFMPEG, "-y", *inputs, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                            "-filter_complex", chain, "-map", f"[{last}]", "-map", f"{len(LEVELS) + 1}:a",
                            "-t", f"{LENGTH:.2f}", "-r", str(job["fps"]), "-c:v", "libx264", "-preset", "medium",
                            "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
                            "-movflags", "+faststart", out], capture_output=True, text=True, errors="replace")
        if r.returncode != 0:
            raise ShapeError("A video step failed (encoding):\n" + r.stderr[-1200:])
        with open(os.path.join(sm.OUTPUT_DIR, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(title + "\n\n" + caption + "\n\n--- shape drop ---\n"
                    f"Shape: {SHAPES[spec['shape']]}\nColours: {PALETTES[spec['palette']]['name']}\n"
                    f"Quality: {QUALITY.get(quality, QUALITY['hd'])[3]}\n"
                    "Sound: none. Add a trending sound in TikTok when you post.\n")
        say(100, "Done.")
        return {"name": name + ".mp4", "title": title, "description": caption, "shape": spec["shape"],
                "palette": spec["palette"]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
