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
import urllib.request

API = "https://api.github.com/repos/{repo}/releases/latest"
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


def check(job, repo, current):
    """The newest release if it is newer than `current`, else None."""
    try:
        with _get(API.format(repo=repo)) as r:
            rel = json.load(r)
    except urllib.error.HTTPError as ex:
        if ex.code == 404:   # no published release yet, or the repository is private
            raise LookupError("no-release") from None
        raise RuntimeError(f"GitHub answered HTTP {ex.code}") from None
    tag = rel.get("tag_name", "")
    if rel.get("draft") or rel.get("prerelease") or parse_version(tag) <= parse_version(current):
        return None
    assets = {a["name"]: a["browser_download_url"] for a in rel.get("assets", [])}
    return {"tag": tag, "version": tag.lstrip("vV"), "notes": (rel.get("body") or "").strip(),
            "page": rel.get("html_url", f"https://github.com/{repo}/releases/latest"),
            "setup": assets.get(SETUP_NAME), "sums": assets.get(SUMS_NAME)}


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
