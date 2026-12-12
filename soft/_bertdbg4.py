# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

W = 37
row = bytearray(b"\xff" * (W * 3))
for x in (0, 7, 14, 21, 28, 35):
    row[x*3:x*3+3] = bytes((128, 168, 128))
seed = bytearray(b"\xff" * (W * 3))

# 复制一份编码逻辑并打点
import types
src_lines = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bert.py"), encoding="utf-8").read()
src_lines = src_lines.replace("        if cb == 0x00:", "        print('seg pos', pos, 'cb', hex(cb), 'src', src, 'seedcopy', seed_copy, 'repl', repl)\n        if cb == 0x00:")
mod = types.ModuleType("bertdbg")
exec(compile(src_lines, "bertdbg", "exec"), mod.__dict__)
enc = mod.encode_row(bytearray(row), bytearray(seed))
print("enc", enc.hex())
