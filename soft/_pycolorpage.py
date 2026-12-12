# -*- coding: utf-8 -*-
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcl3gui as P
W, N = 2410, 120
rows = []
for y in range(N):
    r = bytearray()
    for x in range(W):
        if y < 10:
            r += b"\xff\xff\xff"
        else:
            r += bytes(((x*7 + y*13) & 0xFF, (x*3) & 0xFF, (y*5) & 0xFF))
    rows.append(r)
page = P.page_bytes_rgb(rows, W, dpi=300)
out = os.path.join(HERE, "..", "out", "cmp", "py_page.bin")
os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, "wb").write(page)
print("python page bytes=%d" % len(page))
