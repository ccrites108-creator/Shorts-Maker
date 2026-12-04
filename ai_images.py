"""
Open-source AI image generation for Shorts Maker, running on your own computer.

  * Program:  stable-diffusion.cpp (MIT license), the Vulkan build, which works on
              AMD, Intel and NVIDIA graphics (including built-in graphics).
  * Model:    Z-Image-Turbo (Apache 2.0) in a compressed (GGUF) form, plus its text
              encoder (Qwen3, Apache 2.0) and image decoder (the FLUX.1 autoencoder, Apache 2.0).

Everything is downloaded once into the "ai" folder next to this file.

License: MIT (see LICENSE)
"""

import hashlib
import json
import os
import random
import shutil
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile

try:  # use the Windows certificate store, so downloads work behind antivirus/VPN/school/work HTTPS scanning
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass


HERE = os.path.dirname(os.path.abspath(__file__))
AI_DIR = os.environ.get("SHORTS_AI_DIR") or os.path.join(HERE, "ai")
SD_DIR = os.path.join(AI_DIR, "sd")
SD_CPU_DIR = os.path.join(AI_DIR, "sd-cpu")  # plain-processor build, used if the graphics chip runs out of memory
CPU_MARK = os.path.join(AI_DIR, "use_cpu.txt")
CLIP_MARK = os.path.join(AI_DIR, "clip_on_cpu.txt")
LOW_MARK = os.path.join(AI_DIR, "low_memory.txt")   # written after a picture only worked in low-memory mode
LOW_FLAGS = ["--clip-on-cpu", "--vae-on-cpu", "--offload-to-cpu", "--vae-tiling"]
MEMORY_MODES = {"auto": "Automatic", "low": "Low memory", "cpu": "Processor only"}
MODEL_DIR = os.path.join(AI_DIR, "models")

SD_RELEASE_API = os.environ.get(
    "SD_RELEASE_API", "https://api.github.com/repos/leejet/stable-diffusion.cpp/releases/latest")
HF = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")
PROGRESS_EVERY = float(os.environ.get("SD_PROGRESS_SECONDS", "10"))
GENERATE_TIMEOUT = 40 * 60  # give up on a single picture after 40 minutes

# Picture sizes (width, height). Smaller is faster. All are 9:16 and divisible by 16.
SIZES = {"fast": (384, 672), "standard": (512, 896), "high": (640, 1120)}

# What to download. "prefer" lists compression levels from best fit to worst fit.
MODELS = [
    {"file": "zimage.gguf", "repo": "leejet/Z-Image-Turbo-GGUF", "ext": ".gguf",
     "prefer": ["Q4_K", "Q4_0", "Q5_K", "Q5_0", "Q3_K", "Q8_0"], "label": "the picture model", "band": (6, 56)},
    {"file": "qwen3.gguf", "repo": "unsloth/Qwen3-4B-Instruct-2507-GGUF", "ext": ".gguf",
     "prefer": ["Q4_K_M", "Q4_K_S", "Q5_K_M", "Q8_0"], "label": "the language model", "band": (56, 92)},
    # The decoder is the same small file in several places. Some of them ask for a login, so try
    # the ones that don't first and move on if one says no.
    {"file": "ae.safetensors", "label": "the image decoder", "band": (92, 100),
     "sources": [("Comfy-Org/z_image_turbo", "split_files/vae/ae.safetensors"),
                 ("receptektas/black-forest-labs-ae_safetensors", "ae.safetensors"),
                 ("black-forest-labs/FLUX.1-schnell", "ae.safetensors")]},
]


# Smooth AI video clips (Wan 2.1, 1.3B: the small text-to-video model that fits 8 GB graphics cards)
VIDEO_MODELS = [
    {"file": "wan_t2v_1.3b.safetensors", "label": "the video model", "band": (2, 40),
     "sources": [("Comfy-Org/Wan_2.1_ComfyUI_repackaged", "split_files/diffusion_models/wan2.1_t2v_1.3B_fp16.safetensors")]},
    {"file": "wan_2.1_vae.safetensors", "label": "the video decoder", "band": (40, 46),
     "sources": [("Comfy-Org/Wan_2.1_ComfyUI_repackaged", "split_files/vae/wan_2.1_vae.safetensors")]},
    {"file": "umt5_xxl.gguf", "repo": "city96/umt5-xxl-encoder-gguf", "ext": ".gguf",
     "prefer": ["Q4_K_M", "Q5_K_M", "Q4_K_S", "Q6_K", "Q8_0"], "label": "the video text model", "band": (46, 100)},
]
VIDEO_SIZE = (480, 832)        # 9:16-ish, multiples of 16; scaled up to 1080x1920 later
VIDEO_FRAMES = 33              # about 2 seconds at 16 fps; slowed down and smoothed afterwards
VIDEO_TIMEOUT = 30 * 60
VIDEO_NEGATIVE = ("blurry, low quality, distorted, deformed, ugly, text, watermark, logo, subtitles, static, "
                  "still frame, jpeg artifacts, extra limbs, bad anatomy")


class AIError(Exception):
    """A problem we can explain to the user in plain words."""


# --------------------------------------------------------------------------- what's installed

def _find_in(folder):
    names = ("sd-cli.exe",) if sys.platform == "win32" else ("sd-cli",)
    for root, _, files in os.walk(folder):
        for n in names:
            if n in files:
                return os.path.join(root, n)
    return None


def using_cpu():
    """True once the graphics chip has failed and we switched to the processor-only program."""
    if sys.platform != "win32":
        return False  # only Windows has a separate processor-only program; Macs use their own chip
    try:
        with open(CPU_MARK, encoding="utf-8") as f:
            wanted = f.read().startswith("The graphics")  # a file that says "off" turns this back off
    except OSError:
        return False
    return wanted and bool(_find_in(SD_CPU_DIR))


def find_sd_cli():
    if using_cpu():
        return _find_in(SD_CPU_DIR)
    return _find_in(SD_DIR)


def mode_note():
    return " (using your computer's processor because the graphics chip ran out of memory)" if using_cpu() else ""


def model_path(name):
    return os.path.join(MODEL_DIR, name)


def ai_ready():
    return bool(find_sd_cli()) and all(os.path.exists(model_path(m["file"])) for m in MODELS)


def video_ready():
    return bool(find_sd_cli()) and all(os.path.exists(model_path(m["file"])) for m in VIDEO_MODELS)


# --------------------------------------------------------------------------- downloading

def _open(url, headers=None, timeout=60):
    h = {"User-Agent": "ShortsMaker/1.0"}
    h.update(headers or {})
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout)


def _size(n):
    return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB"


def _download(url, dest, on_progress):
    """Download with resume: if it stops half way, run it again and it carries on."""
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    try:
        try:
            r = _open(url, {"Range": f"bytes={have}-"} if have else None)
        except urllib.error.HTTPError as err:
            if err.code == 416 and have:  # we already have all of it
                os.replace(part, dest)
                return
            raise
        with r:
            resumed = have > 0 and getattr(r, "status", 200) == 206
            if have and not resumed:
                have = 0
            total = int(r.headers.get("Content-Length") or 0) + have or None
            done, last = have, 0.0
            with open(part, "ab" if resumed else "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    if time.time() - last > 1:
                        on_progress(done, total)
                        last = time.time()
            on_progress(done, total)
            if total and done < total:  # the connection closed early: keep what we have so it can continue
                raise AIError("The download stopped early (the connection dropped). "
                              "Click the button again and it will continue where it left off.")
    except OSError as err:
        raise AIError("The download stopped (check your internet connection). "
                      f"Click the button again and it will continue where it left off. Details: {err}") from err
    os.replace(part, dest)


def _asset_pattern(cpu=False):
    if cpu:
        if sys.platform == "win32":
            return r"bin-win-cpu-x64\.zip$"
        return r"bin-Linux-Ubuntu-[\d.]+-x86_64\.zip$"
    if sys.platform == "win32":
        return r"bin-win-vulkan-x64\.zip$"
    if sys.platform == "darwin":
        return r"bin-Darwin-.*arm64\.zip$"
    return r"bin-Linux-Ubuntu-.*x86_64-vulkan\.zip$"


def check_supported():
    """Intel Macs have no usable build of the picture program and too little graphics memory."""
    import platform
    if sys.platform == "darwin" and platform.machine() == "x86_64":
        raise AIError("AI pictures can't run on this Mac (it has an Intel chip, and the picture program only supports "
                      "Apple-chip Macs or Windows). Choose 'Stock footage' for pictures here, and make AI-picture "
                      "videos on your Windows gaming PC.")


def _find_program_url(cpu=False):
    check_supported()
    try:
        with _open(SD_RELEASE_API) as r:
            release = json.loads(r.read())
    except (OSError, ValueError) as err:
        raise AIError(f"Couldn't look up the image program on GitHub. Check your internet connection. ({err})")
    for asset in release.get("assets", []):
        if re.search(_asset_pattern(cpu), asset.get("name", "")):
            return asset["browser_download_url"]
    raise AIError("Couldn't find the right image program download for this computer in the latest release.")


def switch_to_cpu():
    """Download the processor-only image program (small) and use it from now on."""
    if not _find_in(SD_CPU_DIR):
        os.makedirs(SD_CPU_DIR, exist_ok=True)
        zip_path = os.path.join(AI_DIR, "program-cpu.zip")
        _download(_find_program_url(cpu=True), zip_path, lambda d, t: None)
        try:
            with zipfile.ZipFile(zip_path) as z:
                z.extractall(SD_CPU_DIR)
        except zipfile.BadZipFile:
            os.remove(zip_path)
            raise AIError("The processor-only program download was damaged. Please try again.")
        os.remove(zip_path)
        exe = _find_in(SD_CPU_DIR)
        if not exe:
            raise AIError("The processor-only download didn't contain the image program.")
        if sys.platform != "win32":
            os.chmod(exe, 0o755)
    with open(CPU_MARK, "w", encoding="utf-8") as f:
        f.write("The graphics chip ran out of memory, so pictures are made with the processor. Replace the text with the word off to try the graphics chip again.\n")


GPU_MEMORY_PROBLEM = re.compile(
    r"alloc.*buffer failed|failed during weight preparation|out of memory|vk::|vulkan.*(error|fail)|"
    r"ErrorOutOfDeviceMemory|device lost|workspace capacity check|prompt encoding failed|failed to encode prompt", re.I)


def _pick_model_file(spec):
    if spec.get("exact"):
        return spec["exact"]
    try:
        with _open(f"{HF}/api/models/{spec['repo']}") as r:
            names = [s["rfilename"] for s in json.loads(r.read()).get("siblings", [])]
    except (OSError, ValueError, KeyError) as err:
        raise AIError(f"Couldn't look up {spec['label']} on Hugging Face. Check your internet connection. ({err})")
    names = [n for n in names if n.lower().endswith(spec["ext"]) and "mmproj" not in n.lower()]
    for token in spec["prefer"]:
        for n in names:
            if token.lower() in n.lower():
                return n
    if names:
        return names[0]
    raise AIError(f"Couldn't find {spec['label']} in its Hugging Face download page.")


def setup_ai(progress):
    """One-time download of the image program and models. progress(percent, message)."""
    os.makedirs(SD_DIR, exist_ok=True)
    os.makedirs(MODEL_DIR, exist_ok=True)

    if not find_sd_cli():
        progress(1, "Finding the image program...")
        url = _find_program_url()
        zip_path = os.path.join(AI_DIR, "program.zip")
        _download(url, zip_path, lambda d, t: progress(2, f"Downloading the image program... {_size(d)}"))
        progress(5, "Unpacking the image program...")
        try:
            with zipfile.ZipFile(zip_path) as z:
                z.extractall(SD_DIR)
        except zipfile.BadZipFile:
            os.remove(zip_path)
            raise AIError("The program download was damaged. Please click the button to try again.")
        os.remove(zip_path)
        exe = find_sd_cli()
        if not exe:
            raise AIError("The download didn't contain the image program. Please tell Claude about this.")
        if sys.platform != "win32":
            os.chmod(exe, 0o755)

    _download_models(MODELS, progress)
    progress(100, "AI images are ready!")


def _get_program(progress):
    os.makedirs(SD_DIR, exist_ok=True)
    if find_sd_cli():
        return
    progress(1, "Finding the image program...")
    url = _find_program_url()
    zip_path = os.path.join(AI_DIR, "program.zip")
    _download(url, zip_path, lambda d, t: progress(1, f"Downloading the image program... {_size(d)}"))
    try:
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(SD_DIR)
    except zipfile.BadZipFile:
        os.remove(zip_path)
        raise AIError("The program download was damaged. Please click the button to try again.")
    os.remove(zip_path)
    exe = find_sd_cli()
    if not exe:
        raise AIError("The download didn't contain the image program. Please tell Claude about this.")
    if sys.platform != "win32":
        os.chmod(exe, 0o755)


def _supports_video(exe):
    try:
        r = subprocess.run([exe, "--help"], capture_output=True, text=True, errors="replace", timeout=60,
                           cwd=os.path.dirname(exe))
        return "vid_gen" in (r.stdout + r.stderr)
    except (OSError, subprocess.SubprocessError):
        return False


def setup_video(progress):
    """One-time download of the AI video models (about 7 GB). progress(percent, message)."""
    check_supported()
    os.makedirs(MODEL_DIR, exist_ok=True)
    exe = find_sd_cli()
    if exe and not _supports_video(exe):   # an older copy of the program: get the newest, which makes videos
        progress(1, "Updating the image program so it can make videos...")
        shutil.rmtree(os.path.dirname(exe) if os.path.dirname(exe) != SD_DIR else SD_DIR, ignore_errors=True)
        shutil.rmtree(SD_DIR, ignore_errors=True)
    _get_program(progress)
    _download_models(VIDEO_MODELS, progress)
    progress(100, "AI video is ready!")


def _download_models(models, progress):
    for spec in models:
        dest = model_path(spec["file"])
        lo, hi = spec["band"]
        if os.path.exists(dest):
            progress(hi, f"Already have {spec['label']}.")
            continue
        progress(lo, f"Looking up {spec['label']}...")

        def on_progress(done, total, lo=lo, hi=hi, label=spec["label"]):
            pct = lo + (hi - lo) * (done / total if total else 0)
            progress(int(pct), f"Downloading {label}... {_size(done)}" + (f" of {_size(total)}" if total else ""))

        if spec.get("sources"):
            last_err = None
            for repo, name in spec["sources"]:
                try:
                    _download(f"{HF}/{repo}/resolve/main/{name}", dest, on_progress)
                    last_err = None
                    break
                except AIError as err:
                    code = getattr(err.__cause__, "code", None)
                    if code not in (401, 403, 404):  # a real network problem: stop and say so
                        raise
                    last_err = err
            if last_err:
                raise AIError(f"None of the download sites would give out {spec['label']} "
                              "(they asked for a login). Please tell Claude about this.")
        else:
            name = _pick_model_file(spec)
            _download(f"{HF}/{spec['repo']}/resolve/main/{name}", dest, on_progress)



# --------------------------------------------------------------------------- making pictures

def _run(cmd, cwd, progress):
    start = time.time()
    try:
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, errors="replace")
    except OSError as err:
        raise AIError("The image program can't run on this computer (it was probably copied from a different kind of "
                      "computer). Delete the folders ai/sd and ai/sd-cpu and the file ai/use_cpu.txt, then try again "
                      f"and the right one will download. Details: {err}")
    while True:
        try:
            out, err = proc.communicate(timeout=PROGRESS_EVERY)
            return proc.returncode, (out or "") + (err or "")
        except subprocess.TimeoutExpired:
            elapsed = time.time() - start
            if elapsed > GENERATE_TIMEOUT:
                proc.kill()
                proc.communicate()
                raise AIError("The picture was taking far too long, so I stopped it.")
            if progress:
                progress(int(elapsed))


# ---- remembering pictures, so re-making a video only repaints what changed
CACHE_DIR = os.path.join(AI_DIR, "cache")
CACHE_KEEP = 300  # how many pictures to remember


def _cache_file(prompt, quality):
    width, height = SIZES.get(quality, SIZES["standard"])
    key = hashlib.sha1(f"{prompt}|{width}x{height}".encode("utf-8")).hexdigest()
    return os.path.join(CACHE_DIR, key + ".png")


def _remember(prompt, quality, src):
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        shutil.copyfile(src, _cache_file(prompt, quality))
        files = sorted((os.path.join(CACHE_DIR, f) for f in os.listdir(CACHE_DIR)), key=os.path.getmtime)
        for old in files[:-CACHE_KEEP]:
            os.remove(old)
    except OSError:
        pass  # remembering is a bonus; never let it break a video


def _command(exe, prompt, out_path, width, height, seed, cpu):
    base = [exe, "--diffusion-model", model_path("zimage.gguf"), "--vae", model_path("ae.safetensors"),
            "--llm", model_path("qwen3.gguf"), "-p", prompt, "--cfg-scale", "1.0", "--steps", "8",
            "-H", str(height), "-W", str(width), "-o", out_path, "--diffusion-fa"]
    if os.path.exists(CLIP_MARK) and "--clip-on-cpu" not in base:
        base.append("--clip-on-cpu")  # the text part runs on the processor: it is what a small graphics chip couldn't fit
    if not cpu:
        base.append("--offload-to-cpu")  # keeps most of the model in normal memory, helps small graphics chips
    return base, ["--vae-tiling", "-s", str(seed)]


def _repair_truncated_model(log):
    """The image program says a model file is cut short. Turn it back into a partial download so the
    setup button finishes it (the download resumes from where the file ends). True if it did."""
    if not re.search(r"extends beyond its model file|not in model metadata|model metadata validation failed", log):
        return False
    name = "qwen3.gguf" if "text_encoders" in log else "zimage.gguf"
    path = model_path(name)
    try:
        if os.path.exists(path):
            part = path + ".part"
            if os.path.exists(part):
                os.remove(part)
            os.replace(path, part)
            return True
    except OSError:
        pass
    return False


def generate_clip(prompt, out_dir, progress=None, memory="auto", seed=None):
    """Make a short AI video clip (about 2 s, 16 fps) on this computer. Returns the path of what the program
    wrote: a video file, or the first of a numbered set of frames. Raises AIError when it doesn't work."""
    check_supported()
    if not video_ready():
        raise AIError("AI video isn't set up yet (Settings > AI scenes).")
    shutil.rmtree(out_dir, ignore_errors=True)   # a clean folder, so only what this run writes is picked up
    os.makedirs(out_dir, exist_ok=True)
    before = set()
    exe = find_sd_cli()
    w, h = VIDEO_SIZE
    seed = random.randint(1, 2 ** 31 - 1) if seed is None else seed
    cmd = [exe, "-M", "vid_gen", "--diffusion-model", model_path(VIDEO_MODELS[0]["file"]),
           "--vae", model_path(VIDEO_MODELS[1]["file"]), "--t5xxl", model_path(VIDEO_MODELS[2]["file"]),
           "-p", prompt, "-n", VIDEO_NEGATIVE, "--cfg-scale", "6.0", "--sampling-method", "euler",
           "--steps", "20", "-W", str(w), "-H", str(h), "--video-frames", str(VIDEO_FRAMES), "--flow-shift", "3.0",
           "--diffusion-fa", "-s", str(seed), "-o", os.path.join(out_dir, "clip.avi")]
    low = memory in ("low", "cpu") or low_memory_remembered()
    light = ["--offload-to-cpu", "--vae-tiling", "--clip-on-cpu"]
    old_timeout = globals().get("GENERATE_TIMEOUT")
    globals()["GENERATE_TIMEOUT"] = VIDEO_TIMEOUT
    try:
        code, log = _run(cmd + (light if low else ["--offload-to-cpu"]), os.path.dirname(exe), progress)
        if code != 0 and not low:   # usually out of graphics memory: once more, lighter
            code, log = _run(cmd + light, os.path.dirname(exe), progress)
    finally:
        globals()["GENERATE_TIMEOUT"] = old_timeout
    made = sorted(f for f in set(os.listdir(out_dir)) - before
                  if f.lower().endswith((".avi", ".mp4", ".webm", ".gif", ".png")) and os.path.getsize(os.path.join(out_dir, f)) > 0)
    if code != 0 or not made:
        try:
            with open(os.path.join(AI_DIR, "last_video_error.log"), "w", encoding="utf-8") as f:
                f.write(f"exit code: {code}\ncommand: {' '.join(cmd)}\n\n{log}")
        except OSError:
            pass
        lines = [l.strip() for l in log.strip().splitlines() if l.strip()]
        raise AIError(f"The AI video clip didn't work (code {code}). " + " | ".join(lines[-4:])[:400]
                      + "  (Full report saved as ai\\last_video_error.log)")
    vids = [f for f in made if not f.lower().endswith(".png")]
    return os.path.join(out_dir, vids[0] if vids else made[0])


def low_memory_remembered():
    return os.path.exists(LOW_MARK)


def _remember_low_memory():
    try:
        with open(LOW_MARK, "w", encoding="utf-8") as f:
            f.write("Pictures only worked in low-memory mode on this computer, so it is used from now on. "
                    "Delete this file to try the normal mode again.\n")
    except OSError:
        pass


def generate_image(prompt, out_path, quality="standard", seed=None, progress=None, use_cache=True, memory="auto"):
    """Paint one AI picture into out_path (a .png). progress(seconds_so_far) is called while waiting.
    memory: "auto" (normal, and retries in low-memory mode if the program crashes), "low" (smaller picture,
    the text, VAE and most of the model kept in normal memory) or "cpu" (no graphics chip at all).
    Returns True if an earlier picture for the very same prompt was reused instead of painting a new one."""
    check_supported()
    if not find_sd_cli() or not ai_ready():
        raise AIError("AI images aren't set up yet.")
    memory = memory if memory in MEMORY_MODES else "auto"
    if memory == "cpu" and sys.platform == "win32" and not using_cpu():
        switch_to_cpu()
    low = memory in ("low", "cpu") or low_memory_remembered()
    if low:
        quality = "fast"
    cached = _cache_file(prompt, quality)
    if use_cache and os.path.exists(cached):
        try:
            shutil.copyfile(cached, out_path)
            os.utime(cached, None)
            return True
        except OSError:
            pass
    seed = random.randint(1, 2 ** 31 - 1) if seed is None else seed

    def attempt(more=(), size=None):
        width, height = SIZES.get(size or quality, SIZES["standard"])
        exe = find_sd_cli()
        base, extras = _command(exe, prompt, out_path, width, height, seed, using_cpu())
        base = base + [m for m in more if m not in base]
        cwd = os.path.dirname(exe)
        code, log = _run(base + extras, cwd, progress)
        if code != 0 and re.search(r"unknown|unrecogni[sz]ed|invalid (argument|option)", log, re.I):
            code, log = _run(base, cwd, progress)  # try again with only the essential settings
        return code, log, base + extras

    failed = lambda: code != 0 or not os.path.exists(out_path)
    code, log, cmd = attempt(LOW_FLAGS if low else ())
    if code != 0 and _repair_truncated_model(log):
        raise AIError("One of the AI model files was only partly downloaded, so it couldn't be used. "
                      "I've set it up to finish downloading. Click \"Set up AI pictures\" once more and keep "
                      "the window open until it says AI pictures are ready, then click Continue.")
    if failed() and not low:
        # usually the computer ran out of memory (graphics or normal): try again smaller and lighter
        code, log, cmd = attempt(LOW_FLAGS, "fast")
        if not failed():
            _remember_low_memory()
    if failed() and sys.platform == "win32" and not using_cpu() and (GPU_MEMORY_PROBLEM.search(log) or memory != "auto"
                                                                    or low_memory_remembered()):
        try:
            switch_to_cpu()  # still too big for the graphics chip: use the processor instead
            code, log, cmd = attempt(LOW_FLAGS, "fast")
        except AIError:
            pass
    if failed():
        try:  # keep the whole report so it can be sent to Claude
            with open(os.path.join(AI_DIR, "last_error.log"), "w", encoding="utf-8") as f:
                f.write(f"exit code: {code}\ncommand: {' '.join(cmd)}\n\n{log}")
        except OSError:
            pass
        lines = [l.strip() for l in log.strip().splitlines() if l.strip()]
        raise AIError(f"The image program stopped (code {code}), even in low-memory mode. Last lines of its report: "
                      + " | ".join(lines[-6:])[:700] + "  (Full report saved as ai\\last_error.log)")
    _remember(prompt, quality, out_path)
    return False
