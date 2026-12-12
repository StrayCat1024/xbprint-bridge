# -*- coding: utf-8 -*-
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcl3gui as P

W, H = 2410, 1200
rows = P.rgb_test_rows(W, H, dpi=300)
page = P.page_bytes_rgb(rows, W, dpi=300)
job = P.job_bytes([page], "xb color 300")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "color_rgb300.prn")
open(out, "wb").write(job)
print("bytes", len(job))
