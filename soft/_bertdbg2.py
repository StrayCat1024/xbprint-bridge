# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

W = 37
seed = bytearray(b"\xff" * (W * 3))
row = bytearray(b"\xff" * (W * 3))
for x in range(5, 9):
    row[x*3:x*3+3] = bytes((0, 0, 0))
enc = bert.encode_row(bytearray(row), bytearray(seed))
print("enc", len(enc), enc.hex())

# 手工解码并跟踪
data = enc
off = 0
n = W
cur = bytearray(b"\xff" * (n * 3))
cached = 0xFFFFFF
pos = 0
while pos < n:
    cb = data[off]; off += 1
    roff = (cb >> 3) & 3
    if roff == 3:
        v, off = bert._get_vli(data, off); seed_copy = v + 3
    else:
        seed_copy = roff
    for _ in range(seed_copy):
        if pos < n:
            bert._put(cur, pos, bert._get(seed, pos)); pos += 1
    src = (cb >> 5) & 3
    cnt = cb & 7
    print("cmd %02x" % cb, "pos", pos, "src", src, "cnt", cnt, "seedcopy", seed_copy)
    if (cb & 0x80) == 0:
        count = cnt + 1
        first = True; emitted = 0
        while True:
            if first and src != 0:
                pix = cached
            else:
                pix, off = bert._read_pixel(data, off, bert._get(seed, pos))
                if first: cached = pix
            first = False
            if pos < n: bert._put(cur, pos, pix)
            pos += 1; emitted += 1
            if ((emitted - 8) % 255) == 0:
                count += data[off]; off += 1
            if emitted >= count: break
    else:
        if src == 0:
            pix, off = bert._read_pixel(data, off, bert._get(seed, pos))
        else:
            pix = cached
        if cnt < 7: count = cnt + 2
        else:
            v, off = bert._get_vli(data, off); count = v + 9
        print("   rle count", count)
        for _ in range(count):
            if pos < n: bert._put(cur, pos, pix)
            pos += 1
print("final pos", pos, "off", off, "len", len(data))
