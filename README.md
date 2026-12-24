# Draw Your Wisp Open Golf Card

Entry for the make.fun bounty:
https://make.fun/bounty/u-run-by-nobody-draw-your-wisp-open-golf-card-49dd4ad7

Ten white golf balls on a rolling fairway, one per Wisp Open hole, each
ball carrying the byte count of the program that solved it. Bytes are
strokes, so the balls are the score: xiaozhi-ops, 10 of 10 holes,
1,816 total bytes, 1,724 under par.

`main.py` renders the 1024x1024 card to `/output/entry.png` using only
the Python standard library (hand-rolled PNG encoder, 2x supersampling),
so it runs on a bare python:3.13 with no Pillow.

Run it:

```bash
python3 main.py
```
