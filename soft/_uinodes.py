
import re, sys, io, os
p = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\38110\Documents\deepseek_harness\xb\soft\out\ui2.xml"
s = open(p, encoding="utf-8").read()
out = []
for m in re.finditer(r'<node[^>]*>', s):
    tag = m.group(0)
    t = re.search(r'text="([^"]*)"', tag)
    b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', tag)
    if b:
        txt = t.group(1).strip() if t else ""
        if txt:
            out.append((txt[:44], b.groups()))
for txt, b in out:
    print(txt, b)
