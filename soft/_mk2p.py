
import hashlib, os
page = open(r"C:/Users/38110/Documents/deepseek_harness/xb/soft/assets/driver_page.prn","rb").read()
pages = [page, page]
total = sum(len(p) for p in pages)
lens = ",".join(str(len(p)) for p in pages)
head = ("JOB %d %d - auto %s\r\n" % (total, len(pages), lens)).encode()
tail = b"PRINT 1\r\n"
blob = head + b"".join(pages) + tail
out = r"C:/Users/38110/Documents/deepseek_harness/xb/soft/out/spool_2p.bin"
open(out,"wb").write(blob)
print("wrote", out, len(blob), "job", total)
