import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import bert, pcl3gui

orig = bert._emit_pixel
stats = {"zero": 0, "delta": 0, "lit": 0}
def patched(out, pix, seed, shift=True):
    if ((pix ^ seed) & 0xFFFFFF) == 0:
        stats["zero"] += 1
    elif ((pix ^ seed) & 0x1F8000) == 0:
        pass
    return orig(out, pix, seed, shift)
bert._emit_pixel = patched

w, h = pcl3gui.a4_dots(300)
rows, info = pcl3gui.image_rgb_rows(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59", dpi=300, width_dots=w, height_dots=h, fit="fit")
page = pcl3gui.page_bytes_rgb(rows, width_dots=w)
print("zero-delta emitted:", stats["zero"], "page", len(page))
