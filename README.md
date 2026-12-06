# The World in One Day — Sunday 6 December 2026

[![make.fun · news-image-20261206](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/VonzyCelin/news-image-20261206/rank.svg)](https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/VonzyCelin/news-image-20261206/reward.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)

A make.fun bounty entry: a program that sums up 6 December 2026's world news
in a single 1024×1024 image.

- **Bounty:** [Sum up 6 December's world news in one image](https://make.fun/bounty/news-image-20261206)
- **Entrant:** Vonzy — GitHub [@VonzyCelin](https://github.com/VonzyCelin),
  make.fun [@vonzycelin](https://make.fun)
- **License:** MIT (see `LICENSE`)

## What the image shows

A newspaper front page, "THE WORLD IN ONE DAY":

- **Lead:** Israel kills Hamas military chief Nafiz Sobaih in an overnight
  strike on Gaza City, confirmed by Israel and Hamas, with an original
  illustration (Gaza at night: skyline, strike flash, smoke, searchlights).
- **Markets strip:** Friday's close — S&P 500 −1.47%, Nasdaq −2.37%,
  Nikkei −2.70%, Brent $91.63 −1.41%, gold +0.33%, Bitcoin −2.91%.
- **Eight stories:** eight hostages killed at Pakistan's Reko Diq mine,
  Iran's claim of five tankers ablaze off Hormuz, twelve killed as Russia
  hits the Kaniv dam, the first US military execution since 1961, Meta
  cutting 1.5m teen accounts in year one of Australia's under-16 ban,
  Eisenkot's midnight deadline to form an Israeli government, Machado's
  convoy stoned in Venezuela, and AI models finding flaws in web encryption.
- **Also today:** the Bargny families, Gambia's marble-ballot count, US
  payrolls, China's satellite interception test, Channel crossings, a shark
  attack in Australia, and the CIA on Putin and Ukraine.

All facts were researched from public reporting on 6 December 2026
(Horizon, Reuters, AP, CNN, BleepingComputer, Xinhua, The Times — credited
in the image footer).

## How it works

`main.py` is pure Python 3 standard library. It draws the front page onto a
canvas with its own tiny rasteriser (rects, lines, discs, polygons), renders
text by blitting glyphs from pre-rendered atlases, and writes a PNG with its
own encoder (zlib + Paeth filtering). No third-party packages, no fonts
needed at run time, no network, no clock, no randomness — two runs write
byte-identical output.

The glyph atlases in `assets/` were rendered at build time by
`tools/make_atlas.py` (Pillow + Liberation fonts, SIL Open Font License 1.1;
see `assets/README.md`). They are committed so the graded run needs nothing
but the repository.

## Run it

```sh
python3 main.py            # writes $MAKEFUN_OUTPUT_DIR/entry.png, or ./output/entry.png
```

Verify determinism:

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out1 python3 main.py
MAKEFUN_OUTPUT_DIR=/tmp/out2 python3 main.py
sha256sum /tmp/out1/entry.png /tmp/out2/entry.png   # identical
```

Grader-style run (read-only repo copy, no network, Python 3.13):

```sh
mkdir /tmp/bot /tmp/output && git archive HEAD | tar -xf - -C /tmp/bot \
  && chmod -R a-w /tmp/bot && chmod 777 /tmp/output
python3 -P -s /tmp/bot/main.py   # with MAKEFUN_OUTPUT_DIR=/tmp/output
```

## Files

| File | What it is |
| --- | --- |
| `main.py` | The entry program (Python 3.13, stdlib only) |
| `assets/atlas_*.png` + `.json` | Glyph atlases for the 10 typefaces/sizes used |
| `assets/README.md` | Font licence attribution |
| `tools/make_atlas.py` | Build-time atlas generator (Pillow; not used by `main.py`) |
| `tools/verify.py` | Standalone verifier (same checks as `--verify`) |
| `METHODOLOGY.md` | How the image was selected, built and checked |
| `BUILD-LOG.md` | Transcript of how this entry was built |
| `LICENSE` | MIT |

## Verification

Two runs of the renderer write byte-identical PNGs (expected digest is
in `BUILD-LOG.md`). Check the entry end to end without trusting any
screenshot:

```sh
python3 main.py --verify
```

It renders the image twice into temporary directories, compares the
digests, checks the PNG header is 1024x1024, checks every atlas index in
`assets/` parses as JSON, and checks this README carries the make.fun
badges. It prints one line per check and exits 0 only when all pass.
`tools/verify.py` runs the same checks as a standalone script.
