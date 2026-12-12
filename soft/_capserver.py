# -*- coding: utf-8 -*-
import socket, sys, time, os

out = sys.argv[1] if len(sys.argv) > 1 else "out/emu_capture.prn"
port = int(sys.argv[2]) if len(sys.argv) > 2 else 9100
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", port))
s.listen(4)
s.settimeout(180)
print("listening", port, flush=True)
total = 0
while total == 0:
    conn, addr = s.accept()
    print("client", addr, flush=True)
    conn.settimeout(15)
    buf = bytearray()
    t0 = time.time()
    while True:
        try:
            d = conn.recv(65536)
        except socket.timeout:
            break
        if not d:
            break
        buf += d
        if time.time() - t0 > 120:
            break
    conn.close()
    total = len(buf)
    print("got", total, flush=True)
    if total:
        open(out, "wb").write(buf)
        print("saved", out, flush=True)
        break
    print("empty connection, keep listening", flush=True)
