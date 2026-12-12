# -*- coding: utf-8 -*-
import socket, sys, os, time
outdir = sys.argv[1] if len(sys.argv) > 1 else "out"
port = int(sys.argv[2]) if len(sys.argv) > 2 else 9100
os.makedirs(outdir, exist_ok=True)
s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", port)); s.listen(8)
print("listening", port, flush=True)
n = 0
while True:
    conn, addr = s.accept()
    n += 1
    conn.settimeout(20)
    buf = bytearray(); t0 = time.time()
    while True:
        try:
            d = conn.recv(65536)
        except socket.timeout:
            break
        if not d:
            break
        buf += d
        if time.time() - t0 > 180:
            break
    conn.close()
    print("conn", n, "bytes", len(buf), flush=True)
    if buf:
        p = os.path.join(outdir, "cap_%02d.prn" % n)
        open(p, "wb").write(bytes(buf))
        print("saved", p, flush=True)
