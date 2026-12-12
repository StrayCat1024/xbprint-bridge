import sys, os, subprocess
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import pcl3gui, bert
from PIL import Image

W, H = 2410, 3508
page = Image.new("RGB", (W, H), (255, 255, 255))

cat = Image.open(r"C:\Users\38110\Documents\deepseek_harness\xb\soft\android\assets\diag_cat.jpg").convert("RGB")
cat = cat.resize((620, int(cat.height * 620 / cat.width)), Image.LANCZOS)
forest = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\fe\fe5a130b6c5e59f51ff93299bbb55af00a9e49513a69206ea9c954775acc77d5").convert("RGB")
forest = forest.resize((620, int(forest.height * 620 / forest.width)), Image.LANCZOS)
tex = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\12\125f75154452a7bc7993889131e7aaeb3d3c620ac3db083c28eaa65f2792c887").convert("RGB")
tex = tex.resize((620, int(tex.height * 620 / tex.width)), Image.LANCZOS)

for top in (160, 1880):
    page.paste(cat, (120, top))
    page.paste(forest, (1250, top))
    page.paste(tex, (1250, top + forest.height + 40))
page.save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\ab_page.png")
print("page img ok", cat.size, forest.size, tex.size)

rows = [page.crop((0, y, W, y + 1)).tobytes() for y in range(H)]
white = b"\xff" * (W * 3)
first = 0
while first < H and rows[first] == white:
    first += 1
last = H
while last > first and rows[last - 1] == white:
    last -= 1
print("first", first, "last", last)

# 我们的编码
ours = []
seed = bytearray(b"\xff" * (W * 3))
for y in range(H):
    ours.append(bert.encode_row(bytearray(rows[y]), seed))
    seed = bytearray(rows[y])

# hpcups 的编码
raw = r"C:\Users\38110\Documents\deepseek_harness\xb\out\ab.raw"
with open(raw, "wb") as f:
    for r in rows:
        f.write(r)
dst = r"C:\Users\38110\Documents\deepseek_harness\xb\out\ab_m10.bin"
p = subprocess.run(["wsl", "-d", "Ubuntu", "-u", "root", "--", "bash", "-lc",
     "/root/hplip/m10 2410 /mnt/c/Users/38110/Documents/deepseek_harness/xb/out/ab.raw "
     "/mnt/c/Users/38110/Documents/deepseek_harness/xb/out/ab_m10.bin"],
     capture_output=True)
print("m10 rc", p.returncode, p.stderr.decode(errors="replace")[:200])
data = open(dst, "rb").read()
hp = []
i = 0
while i < len(data):
    j = data.index(b"\n", i)
    n = int(data[i:j]); i = j + 1
    hp.append(data[i:i+n]); i += n
print("hp rows", len(hp))

out = bytearray()
out += b"\x1b&l0H\x1b&l0M\x1b&l26A\x1b*o0M"
out += b"\x1b*o5W\x0d\x03\x00\x00\x00"
out += pcl3gui.crd_rgb(300)
out += b"\x1b&u300D\x1b*t300R\x1b*r2410S"
out += b"\x1b*o5W\x0e\x0d\x00\x00\x01"
out += b"\x1b&l-2H\x1b*r1A"
out += b"\x1b*p%dY" % first
SPLIT = 1300
for y in range(first, last):
    enc = ours[y] if y < SPLIT else hp[y]
    out += b"\x1b*b0V" + b"\x1b*b%dW" % len(enc) + enc
out += b"\x1b*rC\x0c"
job = pcl3gui.job_bytes([bytes(out)], "ab ours-vs-hp")
open(r"C:\Users\38110\Documents\deepseek_harness\xb\out\ab.prn", "wb").write(job)
print("job bytes", len(job))
