#!/usr/bin/env python3
"""Standalone verifier for the news-image-20261206 entry.

Runs the same checks as `python3 main.py --verify`, but from outside the
renderer, so the entry can be checked without importing its code:

1. Render the image twice into temporary directories and compare digests.
2. Check the PNG header is 1024x1024.
3. Check every atlas index in assets/ parses as JSON.
4. Check the README carries the make.fun badge marker.

Usage: python3 tools/verify.py
Exit code 0 means every check passed.
"""

import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = os.path.join(BASE, "main.py")
ASSETS = os.path.join(BASE, "assets")
BADGE_MARKER = "make.fun/badge/news-image-20261206"


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def render_once(out_dir):
    env = dict(os.environ)
    env["MAKEFUN_OUTPUT_DIR"] = out_dir
    proc = subprocess.run(
        [sys.executable, MAIN],
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if proc.returncode != 0:
        raise RuntimeError("render failed: " + (proc.stderr or proc.stdout))
    return os.path.join(out_dir, "entry.png")


def png_size(path):
    with open(path, "rb") as handle:
        head = handle.read(33)
    if len(head) < 33 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    if head[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", head[16:24])


def main():
    checks = []
    try:
        with tempfile.TemporaryDirectory() as first:
            with tempfile.TemporaryDirectory() as second:
                png_a = render_once(first)
                png_b = render_once(second)
                checks.append(("deterministic",
                               sha256_file(png_a) == sha256_file(png_b),
                               "two renders byte-identical"))
                checks.append(("size-1024x1024",
                               png_size(png_a) == (1024, 1024),
                               "got %r" % (png_size(png_a),)))
                checks.append(("nonempty",
                               os.path.getsize(png_a) > 100000,
                               "%d bytes" % os.path.getsize(png_a)))
    except Exception as exc:  # noqa: BLE001 - report, do not crash
        checks.append(("render", False, str(exc)))
    broken = []
    for name in sorted(os.listdir(ASSETS)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(ASSETS, name), encoding="utf-8") as handle:
                json.load(handle)
        except Exception:
            broken.append(name)
    checks.append(("atlases-parse", not broken, "broken: %s" % (broken or "none",)))
    with open(os.path.join(BASE, "README.md"), encoding="utf-8") as handle:
        readme = handle.read()
    checks.append(("readme-badges", BADGE_MARKER in readme, "badge marker present"))
    ok = True
    for name, passed, detail in checks:
        print(("PASS " if passed else "FAIL ") + name + ": " + detail)
        ok = ok and passed
    print("verify: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
