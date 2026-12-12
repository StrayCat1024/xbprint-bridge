import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import pcl3gui, bert
w, h = pcl3gui.a4_dots(300)
rows_src, info = pcl3gui.image_rgb_rows(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59", dpi=300, width_dots=w, height_dots=h, fit="fit")
off0 = info["y"]
seed_raw = bytes([255]) * (w * 3)
seed_dec = bytearray(b"\xff" * (w * 3))
for y in range(6):
    row = rows_src[off0 + y]
    enc = bert.encode_row(row, seed_raw)
    dec, _ = bert.decode_row(enc, 0, len(enc), seed_dec, w)
    diffs = []
    for k in range(w):
        a = (dec[3*k] << 16) | (dec[3*k+1] << 8) | dec[3*k+2]
        b = (row[3*k] << 16) | (row[3*k+1] << 8) | row[3*k+2]
        if a != b:
            diffs.append((k, (b>>16)&255, (b>>8)&255, b&255, (a>>16)&255, (a>>8)&255, a&255))
    print("row", y, "enc", len(enc), "diffs", len(diffs), diffs[:4])
    seed_raw = bytes(row)
    seed_dec = bytearray(dec)
