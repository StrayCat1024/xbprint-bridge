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
        print("stop at", i, page[i:i+12]); break
    j = i + 3
    num = b""
    while page[j:j+1].isdigit():
        num += page[j:j+1]; j += 1
    cmd = page[j:j+1]; j += 1
    n = int(num) if num else 0
    if cmd == b"W":
        rows.append(page[j:j+n]); i = j + n
    elif cmd == b"V":
        i = j
    else:
        print("cmd", cmd, "n", n); break
print("rows", len(rows), "first lens", [len(r) for r in rows[:6]])

rows_src, info = pcl3gui.image_rgb_rows(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59", dpi=300, width_dots=w, height_dots=h, fit="fit")
off0 = info["y"]
seed = bytearray(b"\xff" * (w * 3))
for y in range(4):
    cur, _ = bert.decode_row(rows[y], 0, len(rows[y]), seed, w)
    src = rows_src[off0 + y]
    bad = [(k, src[3*k], src[3*k+1], src[3*k+2], cur[3*k], cur[3*k+1], cur[3*k+2]) for k in range(w)
           if (src[3*k], src[3*k+1], src[3*k+2]) != (cur[3*k], cur[3*k+1], cur[3*k+2])]
    print("row", y, "len", len(rows[y]), "bad", len(bad), bad[:3])
    seed = bytearray(cur)
