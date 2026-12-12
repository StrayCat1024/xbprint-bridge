# -*- coding: utf-8 -*-
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcl3gui as P

H = 2400
t0 = time.time()
rows = P.rgb_test_rows(P.A4_600_WIDTH, H)
print("render", round(time.time() - t0, 1), "s", len(rows), "rows")
t1 = time.time()
page = P.page_bytes_rgb(rows)
job = P.job_bytes([page], "xb color test")
print("encode", round(time.time() - t1, 1), "s")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "color_rgb.prn")
open(out, "wb").write(job)
print("bytes", len(job), "page", len(page))
