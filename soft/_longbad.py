import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import pcl3gui, bert
w, h = pcl3gui.a4_dots(300)
rows, info = pcl3gui.image_rgb_rows(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59", dpi=300, width_dots=w, height_dots=h, fit="fit")
seed = bytearray(b"\xff" * (w * 3))
dec = bytearray(b"\xff" * (w * 3))
for y in range(len(rows)):
    row = bytearray(rows[y])
    enc = bert.encode_row(row, seed)
    seed = bytearray(row)
    cur, off = bert.decode_row(enc, 0, len(enc), dec, w)
    dmax = 0
    for k in range(w*3):
        if cur[k] != row[k]:
            dmax = max(dmax, abs(cur[k]-row[k]))
    if dmax > 1:
        print("first bad row", y, "delta", dmax, "enc", len(enc), "consumed", off)
        # 找出第一个错像素
        for k in range(w):
            if bytes(cur[3*k:3*k+3]) != bytes(row[3*k:3*k+3]):
                print("px", k, "got", cur[3*k:3*k+3].hex(), "want", row[3*k:3*k+3].hex())
                break
        break
    dec = bytearray(cur)
else:
    print("all rows ok")
