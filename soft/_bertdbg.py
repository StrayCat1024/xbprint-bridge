# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

for W in (6, 8, 9, 10, 37, 40, 100):
    pix = (255, 39, 253)
    row = bytearray(bytes(pix) * W)
    seed = bytearray(b"\xff" * (W * 3))
    enc = bert.encode_row(bytearray(row), bytearray(seed))
    dec, off = bert.decode_row(enc, 0, bytearray(seed), W)
    ok = all(tuple(dec[i*3:i*3+3]) == (255, 39, 252) for i in range(W))
    print(W, "enc", enc.hex(), "off", off, "ok", ok)
