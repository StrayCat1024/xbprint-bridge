import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import pcl3gui
w, h = pcl3gui.a4_dots(300)
rows, info = pcl3gui.image_rgb_rows(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59", dpi=300, width_dots=w, height_dots=h, fit="fit")
with open(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2\rows.raw", "wb") as f:
    for r in rows:
        f.write(r)
print("dumped", len(rows), w)
