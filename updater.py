"""Checks GitHub for a newer Cupcake and installs it. Standard library only.

Network work runs on a background thread and never touches tkinter; the app polls `job.done` from its own loop.
"""
import hashlib
import json
import os
import re
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com/repos/{repo}/releases/latest"
WEB = "https://github.com"
SETUP_NAME = "Cupcake-setup.exe"
SUMS_NAME = "SHA256SUMS.txt"


def parse_version(v):
    """'v1.2.0' -> (1, 2, 0). Anything after the numbers (like '-test') is ignored."""
    nums = re.findall(r"\d+", v or "")
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


class Job:
    """A background task: `done` turns True when it finishes, then read `result` or `error`."""
    def __init__(self, fn, *args):
        self.done = False
        self.result = None
        self.error = None
        self.progress = 0.0
        threading.Thread(target=self._run, args=(fn,) + args, daemon=True).start()

    def _run(self, fn, *args):
        try:
            self.result = fn(self, *args)
        except Exception as ex:   # no network, GitHub down, rate limit...
            self.error = str(ex) or ex.__class__.__name__
        self.done = True


def _get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Cupcake-desktop-cat",
                                               "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def latest_tag_web(repo):
    """The latest release's tag, read from github.com's own redirect. This isn't limited like the API
    (which allows only 60 requests an hour per network), so it always works on a public repo."""
    final = None
    for method in ("HEAD", "GET"):        # some networks refuse HEAD; GET works everywhere
        req = urllib.request.Request(f"{WEB}/{repo}/releases/latest", method=method,
                                     headers={"User-Agent": "Cupcake-desktop-cat"})
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                final = r.geturl()
            break
        except urllib.error.HTTPError as ex:
            if ex.code == 404:   # private repository (or no such repository)
                raise LookupError("no-release") from None
            if method == "GET":
                raise RuntimeError(f"GitHub answered HTTP {ex.code}") from None
    m = re.search(r"/releases/tag/([^/?#]+)", final)
    if not m:                # redirected to the releases list: nothing published yet
        raise LookupError("no-release")
    return urllib.parse.unquote(m.group(1))


def check(job, repo, current):
    """The newest release if it is newer than `current`, else None.
    The tag comes from github.com's redirect; the API is only asked for the release notes (optional)."""
    tag = latest_tag_web(repo)
    if parse_version(tag) <= parse_version(current):
        return None
    base = f"https://github.com/{repo}/releases"
    info = {"tag": tag, "version": tag.lstrip("vV"), "notes": "", "page": f"{base}/tag/{tag}",
            "setup": f"{base}/download/{tag}/{SETUP_NAME}", "sums": f"{base}/download/{tag}/{SUMS_NAME}"}
    try:   # nice to have: the notes; fine to skip if the API is busy or rate-limited
        with _get(f"https://api.github.com/repos/{repo}/releases/tags/{tag}", timeout=10) as r:
            rel = json.load(r)
        info["notes"] = (rel.get("body") or "").strip()
        names = {a["name"] for a in rel.get("assets", [])}
        if SETUP_NAME not in names:
            info["setup"] = None          # release exists but has no installer (yet)
        if SUMS_NAME not in names:
            info["sums"] = None
    except Exception:
        pass
    return info


def download(job, info):
    """Download the installer to a temp folder and check its SHA-256. Returns the file path."""
    folder = tempfile.mkdtemp(prefix="cupcake-update-")
    path = os.path.join(folder, SETUP_NAME)
    sha = hashlib.sha256()
    with _get(info["setup"], timeout=60) as r, open(path, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        got = 0
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            sha.update(chunk)
            got += len(chunk)
            if total:
                job.progress = got / total
    if info.get("sums"):
        with _get(info["sums"]) as r:
            sums = r.read().decode("utf-8", "replace")
        want = None
        for line in sums.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[-1].lstrip("*") == SETUP_NAME:
                want = parts[0].lower()
        if want and want != sha.hexdigest():
            os.remove(path)
            raise ValueError("the download doesn't match its SHA-256 checksum, so it was deleted")
    return path
