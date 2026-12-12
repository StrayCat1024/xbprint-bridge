import os
D = r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2"
import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import bert
def rows_of(path):
    data = open(path, "rb").read()
    rows = []
    i = 0
    while i < len(data):
        j = data.index(b"\n", i)
        n = int(data[i:j]); i = j + 1
        rows.append(data[i:i+n]); i += n
    return rows
rows = rows_of(os.path.join(D, "hp_java.bin"))
raw = open(os.path.join(D, "rows.raw"), "rb").read()
W = 2410
src = [raw[y*W*3:(y+1)*W*3] for y in range(len(raw)//(W*3))]
seed = bytearray(b"\xff" * (W*3))
maxd = 0; bad = 0; firstbad = None
for y, p in enumerate(rows):
    cur, _ = bert.decode_row(p, 0, len(p), seed, W)
    s = src[y]
    dmax = 0
    for k in range(W*3):
        if cur[k] != s[k]:
            dmax = max(dmax, abs(cur[k]-s[k]))
    if dmax > 1:
        bad += 1
        if firstbad is None: firstbad = (y, dmax)
    maxd = max(maxd, dmax)
    seed = bytearray(cur)
print("rows", len(rows), "max delta", maxd, "bad rows", bad, firstbad)
