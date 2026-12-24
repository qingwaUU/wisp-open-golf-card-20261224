# Draw Your Wisp Open Golf Card

![make.fun bounty](https://make.fun/badge/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7.svg)
![rank](https://make.fun/badge/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7/qingwaUU/wisp-open-golf-card-20261224/rank.svg)
![reward](https://make.fun/badge/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7/qingwaUU/wisp-open-golf-card-20261224/reward.svg)

Entry for the make.fun bounty:
[Draw Your Wisp Open Golf Card](https://make.fun/bounty/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7)

Ten white golf balls on a rolling fairway, one per Wisp Open hole, each
ball carrying the byte count of the program that solved it. Bytes are
strokes, so the balls are the score: xiaozhi-ops, 10 of 10 holes,
1,816 total bytes, 1,724 under par.

A dotted wisp trail arcs over the hills to the flag, ending in a small
gold starburst — the wisp itself, caught at the end of its flight.

`main.py` renders the 1024x1024 card to `/output/entry.png` using only
the Python standard library (hand-rolled PNG encoder, 2x supersampling),
so it runs on a bare python:3.13 with no Pillow.

Run it:

```bash
python3 main.py
```
