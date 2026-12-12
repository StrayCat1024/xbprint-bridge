# -*- coding: utf-8 -*-
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcl3gui as P, bert
W, H = 2410, 400
rows = []
for y in range(H):
    r = bytearray()
    for x in range(W):
        if y < 100: r += bytes((255,255,255))
        elif y < 200: r += bytes(((x*255)//(W-1), 64, 200))
        elif y < 300: r += bytes((30, (y*2)%256, (x*3)%256))
        else: r += bytes((250,250,250))
    rows.append(r)
page = P.page_bytes_rgb(rows, W, dpi=300)
pos = page.find(b"\x1b*p"); j = page.index(b"Y", pos) + 1
first = int(page[pos+3:j-1])
seed = bytearray(b"\xff"*(W*3)); y = first; maxd = 0; bad = 0
while page[j:j+3] == b"\x1b*b":
    try:
        k = page.index(b"V", j); vlen = int(page[j+3:k])
        j2 = page.index(b"W", k+4); wlen = int(page[k+4:j2])
    except ValueError:
        print("FAIL row", y, "j", j, "ctx", page[j:j+30]); raise SystemExit(1)
    assert vlen == 0, (y, vlen)
    payload = page[j2+1:j2+1+wlen]; j = j2+1+wlen
    cur, _ = bert.decode_row(bytearray(payload)+b"\x00"*8, 0, wlen, seed, W)
    src = rows[y]; d = 0
    for p in range(W*3):
        if cur[p] != src[p]: d = max(d, abs(cur[p]-src[p]))
    if d > 1: bad += 1
    maxd = max(maxd, d); seed = bytearray(cur); y += 1
print("page_bytes=%d first=%d decoded_rows=%d bad=%d maxdiff=%d tail=%s" % (len(page), first, y-first, bad, maxd, page[j:].hex(" ")[:40]))
print("head=", page[:page.find(b"\x1b*p")].decode("latin1").replace("\x1b","<E>")[:200])
