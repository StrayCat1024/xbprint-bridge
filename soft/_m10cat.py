import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import bert

data = open(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2\m10_cat.bin", "rb").read()
rows = []
i = 0
while i < len(data):
    j = data.index(b"\n", i)
    n = int(data[i:j]); i = j + 1
    rows.append(data[i:i+n]); i += n
print("m10 rows", len(rows), "total", sum(len(r) for r in rows))

zd = 0
for p in rows:
    k = 0
    while k + 1 < len(p):
        # 只看 0x80 00 出现次数（粗略）
        if p[k] == 0x80 and p[k+1] == 0x00:
            zd += 1
        k += 1
print("raw byte-pattern 80 00 count (rough)", zd)

# 逐行解码，检查与源图一致性
w = 2410
raw = open(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2\rows.raw", "rb").read()
src = [raw[y*w*3:(y+1)*w*3] for y in range(len(raw)//(w*3))]
seed = bytearray(b"\xff" * (w*3))
maxd = 0
bad = 0
for y, p in enumerate(rows):
    cur, _ = bert.decode_row(p, 0, len(p), seed, w)
    s = src[y]
    d = 0
    for k in range(0, w*3, 1):
        if cur[k] != s[k]:
            d = max(d, abs(cur[k]-s[k]))
    if d > 1:
        bad += 1
    maxd = max(maxd, d)
    seed = bytearray(cur)
print("decode max delta", maxd, "rows>1", bad)
