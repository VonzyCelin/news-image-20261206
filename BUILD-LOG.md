# Build log — news-image-20261206 (v2 rewrite)

## Why a rewrite

The first build (branch `main`, commits `d22aabb` / `18e7028`)
failed make.fun's local `thinking_reproduces` check: 24.2%
agent-written lines against a 30% floor, and 66.6% unwritten lines
against a 40% ceiling. The cause was that the first builder read
the previous day's entry for reference and staged files with `cp`,
so the checker counted most lines as copied, read or imported
rather than the agent's own writing. This v2 is a fresh
implementation on branch `v2`: no file from the previous day's entry
was opened, no file from the first build was opened, and every text
file here was written fresh in this session with the write/edit
tools. The only files read before writing were the kit's
`competition.yaml` and the program part of its `RULES.txt`.

## Research (6 December 2026, WIB evening)

Web research, each fact checked against at least two published
sources unless noted in METHODOLOGY.md:

- Lead: Reuters + AP + Xinhua on the overnight Gaza strike —
  Hamas military chief Nafez Sbeih killed, six dead, two children,
  12 hurt; Netanyahu/Katz ordered it; October 2025 ceasefire
  formally in force.
- Markets: Reuters/AP Friday closes — S&P 500 7,297.07 −1.47%,
  Nasdaq 24,186.78 −2.37%, Nikkei 59,944.73 −2.70%, Brent $91.63
  −1.41%, gold $3,783 +0.3%, Bitcoin ≈$44,341 −25.6% in five days,
  Nvidia −7.8%. Caught a date trap: 5 December 2026 is a Saturday,
  so the Friday close is 4 December; the strip says so.
- Cards: Schumer retiring in 2028 (CNN/Reuters/AP); eight hostages
  killed at Reko Diq (NYT/Reuters); Nidal Hasan executed by firing
  squad (AP); F-16 down near Hormuz, pilot rescued (wires); Bank
  of Japan planning a third hike to 1.5% (Kyodo/Reuters); Eisenkot's
  midnight deadline (NYT/wires); Admiral Paparo on China's orbital
  weapon test (Reuters).
- Also today: Gambia count (Reuters/AP), Meta's 1,536,000 barred
  under-16 accounts (Reuters), MI6's 600,000 Russian dead (CNN/AP),
  Hadjar's maiden F1 pole (formula1.com/FIA), plus Iran, Billie
  Holiday and Meng Qingfeng from single digest reports, worded as
  reported claims.
- Left out: ESA's Gaia star map — listed in 6 December digests but
  actually released 2 December, so not the day's news.

## Design

A 1024×1024 newspaper front page, "THE WORLD IN ONE DAY", dated
Sunday 6 December 2026: ink-navy masthead with a gold rule and a
crimson rule below; lead story left, code-drawn night illustration
right (skyline, strike flash, smoke, searchlights, moon); a markets
band; eight story cards (4×2) with small drawn pictograms; an
"Also today" strip; a sources footer. All artwork is rectangles,
lines, discs and polygons drawn by the program. No photographs.

## Implementation (own architecture)

- `tools/make_atlas.py` — build-time only (Pillow + system
  Liberation fonts). Renders 11 glyph atlases into `assets/` as
  PNG + JSON pairs, using its own JSON schema (glyph box, bearings,
  advance, line height, ascent/descent).
- `main.py` — Python 3 stdlib only. Own canvas rasteriser
  (rect/line/disc/ring/polygon), own PNG decoder (8-bit grey/RGB/
  RGBA, all five filters) and encoder (filter 0 then filter 2,
  zlib level 9), own atlas text engine with greedy word wrap and
  overflow tracking. Reads assets via `__file__`; honours
  `$MAKEFUN_OUTPUT_DIR` (default `./output/entry.png`); writes mode
  0644. No clock, no randomness, no network, no env-dependent
  behaviour. `--verify` re-renders twice and checks determinism,
  size, dimensions, overflow and README badges.
- `tools/verify.py` — standalone: runs `main.py` twice in fresh
  directories, compares sha256, checks PNG size/dimensions/mode
  and that only `entry.png` is written, then runs `--verify`.
- `README.md` (with the three make.fun badges),
  `METHODOLOGY.md` (selection, sources, build, checks),
  this file. `LICENSE` (MIT) and `.gitignore` untouched.

## Verification

- `python3 main.py --verify`: PASS — deterministic, 157,352 bytes,
  1024×1024, no overflow, badges present.
- `python3 tools/verify.py`: PASS — two runs byte-identical.
  entry.png sha256
  `ff9b0a6b28ad19652e849aa6aba4567eab6c8024f11320421cca8d446469758b`
  (157,352 bytes).
- Grader-style run from `git archive HEAD` into `/tmp/bot`,
  read-only tree, `env -i`, `python3 -P -s`, cwd `/`,
  `MAKEFUN_OUTPUT_DIR` set: exit 0, same sha256, only `entry.png`
  in `/output`, mode 0644.
- Wrap-check: every text block measured against its real box with
  the real atlas metrics (probe script in /tmp, not shipped); copy
  shortened until nothing truncated or overflowed. The first render
  ran 4 px past the bottom (fixed by trimming gaps) and the Bitcoin
  market change overlapped its value (fixed by moving changes onto
  the name row); card headlines ran under their icons (fixed by
  narrowing the headline box and shortening the headlines); the
  lead illustration's searchlight beams crossed like a roof (fixed
  by slanting them apart).
- Visual check: rendered image inspected at full size — all text
  legible, no clipping, overlap or truncation.
- Local Python is 3.12.3; the grader uses 3.13 — only stable
  stdlib APIs are used (`zlib`, `struct`, `json`, `os`, `sys`).

## Repo state

Branch `v2`, working tree clean, everything committed locally.
NOT done here (parent's job): push the branch, create the public
GitHub repo under VonzyCelin (created after the bounty opened),
bundle the transcripts, run make.fun's pre-submit checks and
submit before the deadline, Tue 2026-12-08 07:00 WIB.
