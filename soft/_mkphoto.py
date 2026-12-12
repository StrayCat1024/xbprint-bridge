# -*- coding: utf-8 -*-
import sys, os, time, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcl3gui as P

src = sys.argv[1]
dpi = int(sys.argv[2]) if len(sys.argv) > 2 else 300
fit = sys.argv[3] if len(sys.argv) > 3 else "fit"
w, h = P.a4_dots(dpi)
t0 = time.time()
rows, meta = P.image_rgb_rows(src, dpi, w, h, 10.0, fit)
print("render", round(time.time() - t0, 1), "s", meta)
t1 = time.time()
page = P.page_bytes_rgb(rows, w, dpi=dpi)
print("encode", round(time.time() - t1, 1), "s")
job = P.job_bytes([page], "xb color photo")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "color_photo.prn")
open(out, "wb").write(job)
print("bytes", len(job), "KB", len(job) // 1024)
