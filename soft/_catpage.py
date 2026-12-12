import sys, os, time
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import pcl3gui, bert
from PIL import Image

cat = r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59"
w, h = pcl3gui.a4_dots(300)
rows, info = pcl3gui.image_rgb_rows(cat, dpi=300, width_dots=w, height_dots=h, fit="fit")
print("info", info)
t = time.time()
page = pcl3gui.page_bytes_rgb(rows, width_dots=w)
print("page bytes", len(page), "MB", round(len(page)/1048576, 2), "enc sec", round(time.time()-t, 1))
open(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cat_page.prn", "wb").write(page)

# 把行载荷拆出来，统计
off = 0
lens = []
while True:
    i = page.find(b"\x1bb", off)
    if i < 0:
        break
    j = page.find(b"W", i)
    if j < 0:
        break
    try:
        n = int(page[i+2:j])
    except ValueError:
        off = i + 2
        continue
    if i + 2 + len(str(n)) == j:
        lens.append(n)
    off = j + 1
print("rows with W:", len(lens), "max", max(lens), "avg", sum(lens)//len(lens))
print("over 2048:", sum(1 for x in lens if x > 2048), "over 4096:", sum(1 for x in lens if x > 4096))
