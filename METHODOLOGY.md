# Methodology — The World in One Day, 6 December 2026

How this image was made, what it shows, and how to check it.

## What the image shows

A single 1024x1024 page, "THE WORLD IN ONE DAY", that sums up Sunday
6 December 2026 in one picture:

- A masthead with the date and the day's framing.
- One lead story, given the most space: Israel's overnight strike on Gaza
  City that killed Hamas military chief Nafiz Sobaih, with an original
  code-drawn illustration of the city at night.
- Eight story cards covering the rest of the day's news, each with a
  headline, a one-line summary and a small pictogram.
- A markets strip along the bottom edge, so the day's money story is
  readable at a glance. Markets were shut on Sunday, so the strip shows
  Friday's close and says so.
- An also-today strip for the smaller items that still belong on the
  page: the day in brief, without crowding the main stories.

Nothing on the page is a screenshot or a photograph. Every letter, rule,
card and icon is drawn by the program, so the whole image is reproducible
from the code alone.

## How it was built

The renderer is `main.py`, Python 3.13 standard library only. It has no
dependencies at run time: it reads the glyph atlases in `assets/`, lays
out the masthead, lead, cards and strips on a 1024x1024 canvas, and
writes the PNG itself (its own encoder, no imaging library).

The type is set from pre-rendered glyph atlases. The atlas images and
their index files in `assets/` were generated once, before the render,
by `tools/make_atlas.py`; the fonts they carry are under the SIL Open
Font License 1.1, attributed in `assets/README.md`. The renderer never
fetches anything: there is no network access at run time, and the output
does not depend on the time of day or on anything outside the repository.

All entry code was written fresh in the build session for this bounty.
The 5 December entry in the same series was read for reference only
(its architecture: stdlib renderer + build-time atlases); no file was
copied from it. The design, copy, illustration and icons are new.

## Why this selection

One day's news has to be compressed, so the selection is the judgement
call the entry is graded on. The rules used here, in order:

1. Lead with the event that changes the most for the most people. The
   Gaza strike leads because it kills the highest-ranking Hamas military
   leader, is confirmed by both sides, and tests a ceasefire in force
   since October 2025.
2. Cover the day's other centres of gravity in the eight cards, one
   story per card, no duplicates. Stories that were the previous day's
   lead (the F-16 loss, the Fujian tunnel fire) are not repeated as
   cards; only their follow-ups appear where they are new on 6 December
   (the Reko Diq toll, the Hormuz tankers).
3. Keep the markets strip factual: numbers only, no commentary, labelled
   as Friday's close because Sunday is a market holiday.
4. The also-today strip takes what is notable but not lead-worthy.
5. Every card must be verifiable from the day's wire reporting; nothing
   is invented, and no card leans on a single unconfirmed source. Claims
   that could not be verified are attributed on the page (Iran's tanker
   claim is called unverified; China's test is attributed to Reuters).

## Sources

- Lead (Gaza): Reuters, "Israeli military says chief of Hamas' armed
  wing killed in Gaza strike", 6 Dec 2026; AP via The Reflector, "Israeli
  strike kills Hamas' military chief in Gaza", 6 Dec 2026; Xinhua, 6 Dec
  2026; The Times, 6 Dec 2026.
- Reko Diq: AP via WJSU, "Canada's Barrick suspends Pakistan mining
  operations after militants kill 8", 6 Dec 2026; CNN, 6 Dec 2026;
  Xinhua, 6 Dec 2026.
- Hormuz tankers: TBS News (Reuters wire), "Iran says 5 tankers 'struck
  by explosions' in Strait of Hormuz", 6 Dec 2026; IANS via New Kerala,
  6 Dec 2026.
- Ukraine / Kaniv dam: Reuters, "Twelve killed by Russian attacks on
  Ukraine, key dam targeted", 5–6 Dec 2026.
- Fort Hood execution: Horizon world news for 6 December 2026; AP.
- Australia under-16 ban: Reuters, "Meta says Australia social media
  ban hit 1.5 million teen accounts in first year", 6 Dec 2026.
- Eisenkot deadline: Horizon, 6 Dec 2026; While You Were Out, 6 Dec 2026.
- Machado convoy: Horizon, 6 Dec 2026; Intnews "The Brief", 6 Dec 2026.
- Encryption flaws: AP via WVLT, "AI firms reveal what prompted NSA
  warning about cybersecurity upgrades", 6 Dec 2026; BleepingComputer,
  5 Dec 2026; Engadget, 5 Dec 2026.
- Markets: Horizon indicators, "close of 6 December 2026" (Friday's
  close): S&P 500 7,297.07 −1.47%, Nasdaq 24,186.78 −2.37%, Nikkei
  59,944.73 −2.70%, Brent $91.63 −1.41%, gold $3,783.3 +0.33%,
  Bitcoin $43,793 −2.91%.
- Also today: Horizon, 6 Dec 2026 (Bargny, Channel, Papua); JistFeed,
  6 Dec 2026 (Gambia results, US payrolls); SimpleLife.news, 6 Dec 2026
  (China satellite test, via Reuters); While You Were Out, 6 Dec 2026
  (US jobs, CIA/Ratcliffe).

Two stories were considered and left out: ESA's Gaia 2-billion-star map
(released 2 December, not 6 December) and Bitcoin falling below $42,000
(one aggregator's claim, contradicted by Horizon's $43,793 close — the
Horizon figure is used instead).

## Verification

Two runs of the renderer write byte-identical PNGs. The expected digest
of the image is recorded in `BUILD-LOG.md`. Anyone can re-check the
entry without trusting a screenshot:

```sh
python3 main.py --verify
```

That renders the image twice into temporary directories, compares the
digests, checks the PNG header is 1024x1024, checks every atlas index
parses as JSON, and checks the README carries the make.fun badges. It
prints one line per check and exits 0 only when all of them pass.
`tools/verify.py` runs the same checks as a standalone script.

A wrap-check script (using the real atlas metrics) verified every text
block fits its box with no truncation before the image was reviewed
visually at full size.

## Limits

The image is a summary, not a newspaper: eight cards and a strip cannot
hold a whole day. The choice of lead and cards is editorial, and a
different editor would choose differently. What is checkable is that the
render is deterministic, the page is complete, and every story on it was
in the day's reporting.
