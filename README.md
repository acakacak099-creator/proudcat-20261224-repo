# Proud Cat, Obvious Crime Scene — make.fun bounty entry

[![make.fun · u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8](https://make.fun/badge/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8.svg)](https://make.fun/bounty/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8)
[![rank](https://make.fun/badge/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8/acakacak099-creator/proudcat-20261224-repo/rank.svg)](https://make.fun/bounty/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8)
[![reward](https://make.fun/badge/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8/acakacak099-creator/proudcat-20261224-repo/reward.svg)](https://make.fun/bounty/u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-proud-cat-obvious-crime-scene-wordless-588862d8)

A wordless illustration: an orange tabby sits tall and serene, eyes closed,
chin up, one paw still casually resting on the flowerpot it has just knocked
over. Soil, leaves and a red flower are spilled across the rug, a leaf is
stuck to its head, and the picture frame on the wall hangs crooked. The cat
has done nothing wrong.

`main.py` is a pure-Python rasterizer (no PIL): scanline-filled shapes on a
2x supersampled framebuffer, box-downsampled to 1024x1024, written as a PNG
via zlib+struct to `/output/entry.png` (honours `MAKEFUN_OUTPUT_DIR`).
Deterministic — identical bytes on every run (md5-checked over two runs),
verified locally with `python3 -P -s main.py` (the grader's flags);
output is a 1024x1024 PNG of about 35 KB, well under the 1 MiB gate.
