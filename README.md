# The World in One Day — Sunday, 6 December 2026

[![news-image-20261206](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/c/news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/VonzyCelin/news-image-20261206/rank.svg)](https://make.fun/c/news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/VonzyCelin/news-image-20261206/reward.svg)](https://make.fun/c/news-image-20261206)

A program that draws one newspaper front page summing up the world's
news of Sunday, 6 December 2026, and writes it to `entry.png`.

![The front page](output/entry.png)

## The day, at a glance

- **Lead:** an Israeli overnight strike on Gaza City killed Hamas
  military chief Nafez Sbeih and three other commanders; six people
  died in all, two of them children.
- **Markets:** Friday's close (5 December was a Saturday) — Wall
  Street fell hard on AI worries, the Nikkei slid 2.7%, gold rose,
  and Bitcoin was down 25.6% in five days.
- **Around the world:** Schumer to retire in 2028, eight hostages
  killed at a mine in Pakistan, the Fort Hood gunman executed, a US
  jet down near Hormuz, the Bank of Japan set for a third rate rise,
  Eisenkot's midnight deadline in Israel, and a US admiral on
  China's orbital weapon test — plus seven more items in "Also today".

## How it is built

`main.py` (Python 3 standard library only) draws the whole page in
code: masthead, a night illustration of Gaza City, the market strip,
eight story cards with hand-drawn pictograms, and the "Also today"
strip. It reads no fonts at run time — the glyphs come from atlases
in `assets/`, rendered ahead of time by `tools/make_atlas.py` from
the system Liberation fonts. Nothing is read from the network, and
two runs write identical bytes.

## Run it

```sh
python3 tools/make_atlas.py   # rebuild the glyph atlases (build time)
python3 main.py               # writes output/entry.png
python3 main.py --verify      # determinism, limits, fit and badge checks
python3 tools/verify.py       # standalone: two runs, byte comparison, gate
```

## Files

- `main.py` — the entry program: canvas rasteriser, PNG codec,
  glyph atlas reader, page layout, `--verify` mode.
- `tools/make_atlas.py` — build-time atlas renderer (Pillow).
- `tools/verify.py` — standalone two-run verification.
- `assets/` — glyph atlas PNG + JSON pairs used by `main.py`.
- `METHODOLOGY.md` — how the stories were chosen and checked.
- `BUILD-LOG.md` — research notes, design decisions and checks.

## Licence

MIT — see `LICENSE`.
