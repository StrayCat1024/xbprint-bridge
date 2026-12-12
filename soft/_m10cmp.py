# -*- coding: utf-8 -*-
"""Compare our bert.encode_row against hpcups Mode10 (compiled in WSL)."""
import os, subprocess, sys, random, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

W = 2410
ROWS = 40
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "m10t")
D = os.path.abspath(D)
os.makedirs(D, exist_ok=True)
rawp = os.path.join(D, "raw.bin")
refp = os.path.join(D, "ref.bin")

random.seed(7)
rows = []
# 0-9 all white
for y in range(10):
    rows.append(bytearray([255] * (W * 3)))
# 10-19 horizontal gradient
for y in range(10):
    r = bytearray()
    for x in range(W):
        r += bytes(((x * 255) // (W - 1), 128, 255 - (x * 255) // (W - 1)))
    rows.append(r)
# 20-29 noise
for y in range(10):
    rows.append(bytearray(random.getrandbits(8) for _ in range(W * 3)))
# 30-39 photo-like: smooth blobs + one sharp edge
for y in range(10):
    r = bytearray()
    for x in range(W):
        if 1200 <= x < 1240:
            r += bytes((0, 0, 0))
        else:
            v = (x * 3 + y * 40) % 256
            r += bytes(((v * 2) % 256, (v + 60) % 256, (v + 120) % 256))
    rows.append(r)

with open(rawp, "wb") as f:
    for r in rows:
        f.write(r)

cmd = ["wsl", "-d", "Ubuntu", "-u", "root", "--",
       "bash", "-lc",
       "/root/hplip/m10 2410 /mnt/c/Users/38110/Documents/deepseek_harness/xb/out/m10t/raw.bin /mnt/c/Users/38110/Documents/deepseek_harness/xb/out/m10t/ref.bin"]
env = dict(os.environ); env["WSL_UTF8"] = "1"
p = subprocess.run(cmd, capture_output=True, env=env)
print("m10 rc", p.returncode, p.stderr.decode(errors="replace")[:300])
if p.returncode != 0:
    sys.exit(1)

data = open(refp, "rb").read()
ref = []
i = 0
while i < len(data):
    j = data.index(b"\n", i)
    n = int(data[i:j])
    i = j + 1
    ref.append(data[i:i + n]); i += n
print("ref rows", len(ref), "sizes", [len(r) for r in ref[:12]])

seed = bytearray([255] * (W * 3))
bad = 0
for y, cur in enumerate(rows):
    ours = bert.encode_row(cur, seed)
    r = ref[y]
    if bytes(ours) == r:
        print(f"row {y:2d}: OK  ({len(ours)} B)")
    else:
        bad += 1
        k = 0
        while k < min(len(ours), len(r)) and ours[k] == r[k]:
            k += 1
        print(f"row {y:2d}: DIFF at byte {k}  ours={len(ours)}B ref={len(r)}B")
        print("   ref :", r[max(0,k-6):k+14].hex(" "))
        print("   ours:", bytes(ours[max(0,k-6):k+14]).hex(" "))
    seed = bytearray(cur)
print("bad rows:", bad)
