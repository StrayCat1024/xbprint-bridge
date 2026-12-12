# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert
D = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "m10t"))
raw = open(os.path.join(D, "raw.bin"), "rb").read()
data = open(os.path.join(D, "ref.bin"), "rb").read()
W = 2410
refs = []
i = 0
while i < len(data):
    j = data.index(b"\n", i); n = int(data[i:j]); i = j + 1
    refs.append(data[i:i+n]); i += n
rows = [raw[y*3*W:(y+1)*3*W] for y in range(len(refs))]
seed = bytearray([255]*(W*3))
for y, r in enumerate(refs):
    cur, off = bert.decode_row(data=bytearray(r)+b"\x00"*8, off=0, end=len(r), seed=seed, n=W)
    orig = rows[y]
    diff = sum(1 for k in range(W*3) if cur[k] != orig[k])
    maxd = 0
    if diff:
        for k in range(W*3):
            if cur[k] != orig[k]:
                maxd = max(maxd, abs(cur[k]-orig[k]))
    print(f"row {y:2d} len={len(r):5d} decodedDiffBytes={diff:5d} maxDelta={maxd}")
    seed = bytearray(cur)
