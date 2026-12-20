# Caught Red-Handed: The Guilty Cat

[![make.fun](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)](https://make.fun/c/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/imusic-487/guilty-cat-20261221/rank.svg)](https://make.fun/c/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/imusic-487/guilty-cat-20261221/reward.svg)](https://make.fun/c/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)

A pure-stdlib Python program that procedurally draws one funny image:
a dramatically guilty orange tabby sitting beside a freshly knocked-over
coffee mug, paw still dripping, insisting "IT WAS LIKE THAT WHEN I GOT HERE."

`main.py` renders at 2x and box-downsamples for anti-aliasing, encodes the
PNG by hand (zlib + struct), uses a hand-drawn stroke font for the caption,
and writes `entry.png` (900x900) to `$MAKEFUN_OUTPUT_DIR`, else `/output`,
else the current directory. No network, no third-party libraries, fully
deterministic.

Run it with:

```sh
python3 -P -s main.py
```
