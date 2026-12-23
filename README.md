# Shiba Barista Latte Art Sprint

[![make.fun · u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)
[![rank](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/atu098/shiba-barista-image/rank.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/leaderboard)
[![reward](https://make.fun/badge/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f/atu098/shiba-barista-image/reward.svg)](https://make.fun/bounty/u-anhtan7d123-shiba-barista-latte-art-sprint-ef81c17f)

One original picture of a focused Shiba Inu barista pouring latte art into a
ceramic cup, drawn entirely in code. The dog wears a teal cap and apron with a
paw-print pocket, tongue out in concentration, tilting a steel milk pitcher so
a thin stream falls into a big foreground cup with a rosetta-and-heart latte
art pattern. Around them: a warm cafe with an arched window, chalk menu, shelf
of mugs, pendant lamps, string lights, a croissant and a tip jar.

`main.py` is pure Python standard library: it scanline-fills flat shapes on a
2x supersampled canvas, box-downsamples for clean edges, and encodes the PNG
by hand with `zlib` and `struct`. No image libraries.

Run it with:

```sh
python3 main.py
```

It writes a 1024x1024 `entry.png` to `$MAKEFUN_OUTPUT_DIR` (default
`/output`), well under the 1 MiB gate.
