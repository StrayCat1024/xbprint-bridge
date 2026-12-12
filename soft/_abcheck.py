import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import bert
from PIL import Image

data = open(r"C:\Users\38110\Documents\deepseek_harness\xb\out\ab.prn", "rb").read()
i = data.find(b"\x1b*r1A")
i = data.index(b"Y", i + 3) + 1
W = 2410
rows = []
while i < len(data):
    if data[i:i+3] != b"\x1b*b":
        break
    j = i + 3
    num = b""
    while data[j:j+1].isdigit():
        num += data[j:j+1]; j += 1
    cmd = data[j:j+1]; j += 1
    n = int(num) if num else 0
    if cmd == b"W":
        rows.append(data[j:j+n]); i = j + n
    elif cmd == b"V":
        i = j
    else:
        break
print("rows", len(rows))
seed = bytearray(b"\xff" * (W * 3))
img = Image.new("RGB", (W, len(rows)), (255, 255, 255))
for y, p in enumerate(rows):
    cur, _ = bert.decode_row(p, 0, len(p), seed, W)
    img.paste(Image.frombytes("RGB", (W, 1), bytes(cur)), (0, y))
    seed = bytearray(cur)
img.resize((603, len(rows) * 603 // W)).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\ab_prev.png")
print("saved", img.size)
