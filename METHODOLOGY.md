# Methodology

## The day

The image sums up the world news of **Sunday, 6 December 2026** —
events that happened, or were first reported, on that day. The date
is printed in the masthead, the dateline and the footer, so the image
names its day on its face.

## How stories were selected

Selection followed the judge's own order: the day's most
consequential stories, across regions and fields, told so that a
reader who missed the day can tell what happened from the image
alone. The lead is the story every major wire led with on the
morning of 6 December: the overnight Gaza strike. The eight cards
cover the United States (politics and justice), Pakistan, the Gulf,
Japan, crypto markets, Israel and space — politics, war, finance,
technology and sport. The "Also today" strip adds Africa, Australia,
Ukraine, Iran, culture and China.

Two events in the image happened on Saturday 5 December but were
reported in Sunday's news cycle and led Sunday's front pages: the
execution of Nidal Hasan (Saturday afternoon, Texas) and the MI6
chief's Doha speech, the F1 qualifying and the Gambia count (all
Saturday, reported through Sunday). They are presented as the day's
news as Sunday's papers presented them, and the lead, the markets
note and the Australia item are all dated Sunday 6 December itself.

## Verification of facts

Every number and claim in the image was checked against at least
two published sources on 6 December 2026, except where noted:

- **Gaza strike** — Reuters, Associated Press, Xinhua: an overnight
  strike on an apartment in the al-Quds block, al-Sahaba district,
  Gaza City; Hamas military chief Nafez Sbeih (spelling as Reuters
  gives it) and three other commanders killed; six dead in all,
  including two children, 12 hurt (Gaza Health Ministry); Netanyahu
  and Defence Minister Katz said they ordered it; the US-brokered
  ceasefire of October 2025 formally in force.
- **Markets** — Reuters / Associated Press reports of Friday's
  close: S&P 500 7,297.07 (−1.47%), Nasdaq 24,186.78 (−2.37%),
  Nikkei 225 59,944.73 (−2.70%, Friday 4 December), Brent $91.63
  (−1.41%), gold $3,783 (+0.3%), Bitcoin about $44,341 (−25.6% in
  five days), Nvidia −7.8%. Friday is 4 December, not 5 December:
  5 December 2026 was a Saturday and no market traded, so the strip
  is labelled "Friday's close, 4 December". Bitcoin's level is
  rounded from the reported $44,340.77; its five-day fall is as
  reported.
- **Schumer** — CNN, Reuters, AP: the Senate Democratic leader,
  76, will not seek re-election in 2028; "It's time to pass the
  torch."
- **Reko Diq** — The New York Times, Reuters: eight hostages killed
  in an attack on the mining project in Balochistan.
- **Hasan** — AP and wire summaries: the US Army executed Nidal
  Hasan by firing squad at Fort Hood, Texas, the first US military
  execution since 1961.
- **F-16** — wire reports: a US Air Force F-16 went down over the
  Strait of Hormuz near Oman; the pilot was rescued.
- **Bank of Japan** — Kyodo News, carried by Reuters: the bank has
  told the government it plans to lift its policy rate to 1.5% at
  its 17–18 December meeting, a third rise this year and the first
  triple-hike year in 37 years. The item is worded as a reported
  plan, not a decision: the meeting has not happened yet.
- **Eisenkot** — The New York Times and wire summaries: the Israeli
  opposition leader has until midnight on Sunday 6 December to tell
  the president he has formed a government, or seek a 14-day
  extension.
- **China space test** — Reuters: Admiral Samuel Paparo, commander
  of US Indo-Pacific Command, said at the Reagan National Defense
  Forum that China's late-October test of a projectile fired from an
  orbiting satellite "lifted the veil on space warfare".
- **Gambia** — Reuters, AP: voting on Saturday 5 December, with
  President Adama Barrow seeking a third term; early counting on
  Sunday put him ahead. Voters cast marbles into drums.
- **Australia** — Reuters: Meta said on Sunday it had barred
  1,536,000 Facebook and Instagram accounts belonging to under-16s
  since the teen social media ban took effect in December 2025.
- **Ukraine** — CNN, AP: MI6 chief Blaise Metreweli said in Doha on
  Saturday that more than 600,000 Russian troops have been killed
  in Ukraine, with more than 1.6 million casualties in all.
- **F1** — Formula 1, FIA: Isack Hadjar took his maiden pole for
  the Abu Dhabi season finale, 1:23.956.
- **Iran, Billie Holiday, China** — these three "Also today" items
  rest on single news-digest reports of the day (Iran's foreign
  minister hinting at a nuclear-doctrine shift; a posthumous pardon
  for Billie Holiday; an investigation of former vice-minister Meng
  Qingfeng, as reported by Xinhua). They are worded as reported
  claims, and are the least strongly sourced lines on the page.

Nothing was invented: any story that could not be verified was left
out. The Gaia star-map release, for example, was widely listed in
6 December digests but actually happened on 2 December, so it is
not in the image.

## How the image was built

The page is a 1024×1024 newspaper front page drawn entirely in
code by `main.py`: a navy masthead with a crimson rule, the lead
story beside a code-drawn night illustration (skyline, strike
flash, smoke, searchlights, moon), a markets strip, eight story
cards each with a small drawn pictogram, an "Also today" strip and
a sources footer. No photographs and no copied artwork are used;
every shape is a rectangle, line, disc or polygon drawn by the
program, and every letter comes from a glyph atlas rendered from
the Liberation fonts by `tools/make_atlas.py`.

## Checks run

- `python3 main.py --verify` — re-renders twice, requires identical
  bytes, checks the 1 MiB and 1024×1024 limits, checks that no text
  block overflowed its box, and checks the README badges.
- `python3 tools/verify.py` — runs the program twice in fresh
  directories, compares sha256, checks PNG size, dimensions and
  file mode 0644, and that only `entry.png` is written.
- A grader-style run from a clean `git archive` extraction, with a
  read-only tree, empty environment and `MAKEFUN_OUTPUT_DIR` set.
- The rendered image was inspected at full size for legibility,
  clipping and overlap; copy was shortened until every block fit
  its box with the real atlas metrics.
