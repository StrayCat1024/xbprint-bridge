# -*- coding: utf-8 -*-
import os, re, sys, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcl3gui as P
D = os.path.abspath(os.path.join(HERE, "..", "out", "cmp"))
os.makedirs(D, exist_ok=True)

W, H = 2410, 3508
rows = []
for y in range(H):
    if 300 <= y < 600:
        r = bytearray()
        for x in range(W):
            r += bytes(((x * 255) // (W - 1), 128, 255 - (x * 255) // (W - 1)))
        rows.append(r)
    else:
        rows.append(bytearray(b"\xff" * (W * 3)))
p = P.job_bytes([P.page_bytes_rgb(rows, W, dpi=300)], job_name="cmp")
open(os.path.join(D, "ours.prn"), "wb").write(p)
print("ours size", len(p))

cmd = ["wsl", "-d", "Ubuntu", "-u", "root", "--", "bash", "-lc",
       "cp /root/work/a4.prn /mnt/c/Users/38110/Documents/deepseek_harness/xb/out/cmp/ref.prn"]
env = dict(os.environ); env["WSL_UTF8"] = "1"
subprocess.run(cmd, env=env, capture_output=True)

ESC = re.compile(rb"\x1b[^\x1b]{0,24}")
def skeleton(data):
    out = []
    i = 0
    while True:
        j = data.find(b"\x1b", i)
        if j < 0: break
        m = re.match(rb"\x1b(?:&|\*)?[a-zA-Z0-9]{0,3}[a-zA-Z]?", data[j:j+12])
        out.append(m.group(0)[:8] if m else data[j:j+4])
        i = j + 1
    return out

a = skeleton(open(os.path.join(D, "ours.prn"), "rb").read())
b = skeleton(open(os.path.join(D, "ref.prn"), "rb").read())
print("ours cmds", len(a), "ref cmds", len(b))
print("first 14 ours:", a[:14])
print("first 14 ref :", b[:14])
