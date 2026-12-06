# Glyph atlases

The `atlas_*.png` + `atlas_*.json` pairs are pre-rendered glyph atlases for
the 10 typefaces/sizes `main.py` uses. They were generated at build time by
`tools/make_atlas.py` (Pillow) from the Liberation fonts installed on the
builder's machine, and are committed so the graded run needs no fonts and
no network.

**Font licence:** Liberation Serif and Liberation Sans are licensed under
the SIL Open Font License, Version 1.1
(https://scripts.sil.org/OFL). The atlas PNGs contain only rasterised
glyphs; the font files themselves are not distributed in this repository.
