# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

CAP = r"C:\Users\38110\Documents\deepseek_harness\xb\soft\assets\driver_page.prn"
data = open(CAP, "rb").read()
i = data.find(b"\x1b*r1A") + 5
j = data.index(b"Y", i + 3)
i = j + 1
rows = []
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
        rows.append(data[j:j+n])
        i = j + n
    else:
        i = j

big = 0
for y, p in enumerate(rows):
    off = 0
    while off < len(p):
        cb = p[off]; off += 1
        roff = (cb >> 3) & 3
        if roff == 3:
            sc = 0
            n = 0
            while off < len(p):
                b = p[off]; off += 1
                sc += b; n += 1
                if b != 255:
                    break
            if sc > 200:
                big += 1
                if big < 5:
                    print("row", y, "seedCopy", sc + 3, "vli bytes", n)
        # 跳过这条命令的像素（粗略：不算了，只找 VLI 样本）
        break
print("rows", len(rows), "big seedcopy rows", big)
