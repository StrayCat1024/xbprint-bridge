# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

data = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "emu_capture.prn"), "rb").read()
i = data.find(b"\x1b*r1A") + 5
i = data.index(b"Y", i + 3) + 1
rows = []
width = 2410
while i < len(data):
    if data[i:i+3] != b"\x1b*b":
        break
    j = i + 3
    num = b""
    while data[j:j+1].isdigit():
        num += data[j:j+1]
        j += 1
    cmd = data[j:j+1]
    j += 1
    n = int(num)
    if cmd == b"W":
        rows.append(data[j:j+n]); i = j + n
    else:
        i = j
seed = bytearray(b"\xff" * (width * 3))
for y in range(902):
    p = rows[y]
    if not p:
        continue
    cur, _ = bert.decode_row(p, 0, len(p), seed, width)
    seed = bytearray(cur)

p = rows[902]
print("payload", len(p), p.hex())
off = 0
pos = 0
while off < len(p) and pos < width:
    cb = p[off]; off += 1
    roff = (cb >> 3) & 3
    sc = roff
    if roff == 3:
        v = 0
        while off < len(p):
            b = p[off]; off += 1
            v += b
            if b != 255:
                break
        sc = v + 3
    src = (cb >> 5) & 3
    cnt = cb & 7
    print("cb=%02x pos=%d src=%d cnt=%d seedcopy=%d off=%d" % (cb, pos, src, cnt, sc, off))
    pos += sc
    if (cb & 0x80) == 0:
        count = cnt + 1
        up = 1
        if src != 0:
            up = 2
            pos += 1
        while up <= count and off <= len(p):
            if off + 2 > len(p):
                print("  payload exhausted, pos", pos, "up", up)
                break
            if p[off] & 0x80:
                off += 2
            else:
                off += 3
            pos += 1
            if ((up - 8) % 255) == 0:
                count = up + p[off]; off += 1
            up += 1
    else:
        if src == 0:
            off += 2 if p[off] & 0x80 else 3
        if cnt < 7:
            count = cnt + 2
        else:
            v = 0
            while off < len(p):
                b = p[off]; off += 1
                v += b
                if b != 255:
                    break
            count = v + 9
        pos += count
    print("   -> pos now", pos, "off", off)
print("end pos", pos, "off", off, "len", len(p))
