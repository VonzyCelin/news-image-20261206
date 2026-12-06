#!/usr/bin/env python3
"""Standalone check for the news front page entry.

Runs main.py twice into two fresh directories and compares the two
entry.png files byte for byte, then checks the gate limits (PNG,
1024x1024, at most 1 MiB, file mode 0644, only entry.png written) and
runs main.py --verify for the in-process checks. Exits non-zero on
any failure.

Usage:
    python3 tools/verify.py
"""

import hashlib
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAIN = os.path.join(ROOT, "main.py")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(33)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    width, height = struct.unpack(">II", head[16:24])
    return width, height


def main():
    problems = []
    hashes = []
    with tempfile.TemporaryDirectory() as tmp:
        for n in (1, 2):
            outdir = os.path.join(tmp, "run%d" % n)
            env = dict(os.environ, MAKEFUN_OUTPUT_DIR=outdir)
            proc = subprocess.run([sys.executable, MAIN], env=env,
                                  capture_output=True, text=True)
            if proc.returncode != 0:
                problems.append("run %d exited %d: %s" %
                                (n, proc.returncode, proc.stderr.strip()))
                continue
            names = sorted(os.listdir(outdir))
            if names != ["entry.png"]:
                problems.append("run %d wrote %r, expected only entry.png"
                                % (n, names))
                continue
            path = os.path.join(outdir, "entry.png")
            mode = os.stat(path).st_mode & 0o777
            if mode != 0o644:
                problems.append("run %d entry.png mode is %o, expected 644"
                                % (n, mode))
            size = os.path.getsize(path)
            if size > 1048576:
                problems.append("run %d entry.png is %d bytes, over 1 MiB"
                                % (n, size))
            try:
                w, h = png_size(path)
            except ValueError as exc:
                problems.append("run %d: %s" % (n, exc))
            else:
                if (w, h) != (1024, 1024):
                    problems.append("run %d image is %dx%d" % (n, w, h))
            hashes.append((sha256(path), size))

    if len(hashes) == 2 and hashes[0][0] != hashes[1][0]:
        problems.append("two runs wrote different bytes")
    if len(hashes) == 2:
        print("entry.png sha256: %s (%d bytes)" % hashes[0])

    proc = subprocess.run([sys.executable, MAIN, "--verify"],
                          capture_output=True, text=True)
    print(proc.stdout.strip())
    if proc.returncode != 0:
        problems.append("main.py --verify failed: %s" % proc.stderr.strip())

    if problems:
        for problem in problems:
            print("FAIL: %s" % problem)
        return 1
    print("PASS: two runs identical, gate limits met")
    return 0


if __name__ == "__main__":
    sys.exit(main())
