import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import pcl3gui, bert
w, h = pcl3gui.a4_dots(300)
page = open(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cat_page.prn", "rb").read()
start = page.find(b"\x1b*r1A")
start = page.index(b"Y", start + 3) + 1
rows = []
i = start
while i < len(page):
    if page[i:i+3] != b"\x1b*b":
        break
    j = i + 3
    num = b""
    while page[j:j+1].isdigit():
        num += page[j:j+1]
        j += 1
    cmd = page[j:j+1]; j += 1
    n = int(num) if num else 0
    if cmd == b"W":
        rows.append(page[j:j+n]); i = j + n
    elif cmd == b"V":
        i = j + n
    else:
        break
rows_src, info = pcl3gui.image_rgb_rows(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59", dpi=300, width_dots=w, height_dots=h, fit="fit")
off0 = info["y"]
seed = bytearray(b"\xff" * (w * 3))
maxd = 0; badrows = 0; worst = []
for y, payload in enumerate(rows):
    cur, _ = bert.decode_row(payload, 0, len(payload), seed, w)
    src = rows_src[off0 + y]
    d = 0
    if cur != src:
        for k in range(w):
            a = (cur[3*k] << 16) | (cur[3*k+1] << 8) | cur[3*k+2]
            b = (src[3*k] << 16) | (src[3*k+1] << 8) | src[3*k+2]
            if a != b:
                dd = max(abs(((a>>16)&255)-((b>>16)&255)), abs(((a>>8)&255)-((b>>8)&255)), abs((a&255)-(b&255)))
                d = max(d, dd)
    if d > 1:
        badrows += 1; worst.append((y, d))
    maxd = max(maxd, d)
    seed = bytearray(cur)
print("rows", len(rows), "max delta", maxd, "badrows", badrows, worst[:5])
