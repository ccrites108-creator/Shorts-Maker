"""Keeps Shorts Maker up to date: on start, fetches the newest code from GitHub and replaces the program files.
Your videos, settings and AI models are never touched. It stays quiet and harmless if there's no internet."""
import io
import json
import os
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE_FILE = os.path.join(HERE, "update_source.txt")   # contains: owner/repo   (optional :branch)
VERSION_FILE = os.path.join(HERE, ".version")
KEEP = {"update_source.txt"}                             # never overwritten
ALLOWED = (".py", ".md", ".txt", ".bat", ".command", ".gitignore")


def _get(url, timeout=20):
    try:
        import truststore
        truststore.inject_into_ssl()
    except Exception:
        pass
    req = urllib.request.Request(url, headers={"User-Agent": "ShortsMaker-updater"})
    return urllib.request.urlopen(req, timeout=timeout).read()


def _source():
    """(repo, branch) from update_source.txt, or None when updates are switched off."""
    try:
        spec = open(SOURCE_FILE, encoding="utf-8").read().strip()
    except OSError:
        return None
    if not spec or "/" not in spec:
        return None
    repo, _, branch = spec.partition(":")
    return repo, branch or "main"


def current_version():
    try:
        return open(VERSION_FILE, encoding="utf-8").read().strip()
    except OSError:
        return ""


def latest_version():
    """The newest commit on GitHub, or None if it can't be checked (offline, rate limited...)."""
    src = _source()
    if not src:
        return None
    try:
        return json.loads(_get(f"https://api.github.com/repos/{src[0]}/commits/{src[1]}", 10))["sha"]
    except Exception:
        return None


def update(sha=None, live=False):
    """Download version `sha` (default: the newest) and replace the program files.
    live=True is used while the app is running: the start-up scripts are left alone, because the one that is
    running right now must not change under its own feet (they update on the next start).
    Returns the list of changed file names, or None if nothing could be downloaded."""
    src = _source()
    sha = sha or latest_version()
    if not src or not sha:
        return None
    data = _get(f"https://codeload.github.com/{src[0]}/zip/{sha}", 60)
    z = zipfile.ZipFile(io.BytesIO(data))
    changed = []
    for info in z.infolist():
        parts = info.filename.split("/", 1)
        if info.is_dir() or len(parts) < 2:
            continue
        name = parts[1]
        if "/" in name:   # only the tests/ and docs/ folders, one level deep
            folder, _, base = name.partition("/")
            if folder not in ("tests", "docs") or "/" in base or not base.endswith((".py", ".md")):
                continue
            os.makedirs(os.path.join(HERE, folder), exist_ok=True)
        if name in KEEP or not (name.endswith(ALLOWED) or name in ("LICENSE",)):
            continue
        if live and name.endswith((".bat", ".command")):
            continue
        dest = os.path.join(HERE, name)
        new = z.read(info)
        try:
            if open(dest, "rb").read() == new:
                continue
        except OSError:
            pass
        tmp = dest + ".new"
        with open(tmp, "wb") as f:
            f.write(new)
        os.replace(tmp, dest)   # all at once, so a running program never reads half a file
        if name.endswith(".command") and sys.platform != "win32":
            os.chmod(dest, 0o755)
        changed.append(name)
    with open(VERSION_FILE, "w", encoding="utf-8") as f:
        f.write(sha)
    return changed


def main():
    if not _source():
        return
    sha = latest_version()
    if not sha:
        print("(Couldn't check for updates, carrying on with the current version.)")
        return
    if current_version() == sha:
        print("Shorts Maker is up to date.")
        return
    try:
        changed = update(sha)
        print(f"Updated Shorts Maker ({len(changed or [])} file(s) changed).")
    except Exception as err:
        print(f"(Update didn't finish: {err}. Carrying on with the current version.)")


if __name__ == "__main__":
    main()
