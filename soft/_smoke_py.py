import sys, os
sys.path.insert(0, r'C:\Users\38110\Documents\deepseek_harness\xb\soft')
import pcl3gui as P
rows, meta = P.image_rgb_rows(r'C:\Users\38110\Documents\deepseek_harness\xb\out\xbtest.jpg', 300)
page = P.page_bytes_rgb(rows, P.a4_dots(300)[0], dpi=300)
job = P.job_bytes([page], 'smoke')
print('rows', len(rows), 'page', len(page), 'job', len(job), 'meta', meta)
print('crd both ok:', b'\x1b*g20W' in page, 'v rows:', page.count(b'\x1b*b0V'))
