#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""假的板子：按 spool 协议应答，用来在电脑上验证 App/电脑版的客户端代码（不打印）。"""
import hashlib
import socket
import sys
import threading


def serve(port=19102, status_print_ms=120):
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(4)
    print("mock board on %d" % port, flush=True)
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle, args=(c,), daemon=True).start()


def readline(f):
    line = f.readline()
    if not line:
        return None
    return line.decode("ascii", "replace").strip()


def handle(c):
    f = c.makefile("rb")
    line = readline(f)
    if line is None:
        return
    if line.startswith("INFO"):
        c.sendall(b"INFO spool 1 sd=1 state=idle free_psram=8289000 ram_limit=4194304\n")
        c.close()
        return
    parts = line.split()
    total, npages = int(parts[1]), int(parts[2])
    lens = [int(x) for x in parts[5].split(",")]
    assert len(lens) == npages and sum(lens) == total, "manifest mismatch"
    c.sendall(("OK ram %d\n" % total).encode())
    h = hashlib.sha256()
    left = total
    while left:
        b = f.read(min(16384, left))
        if not b:
            print("client died mid upload", flush=True)
            c.close()
            return
        h.update(b)
        left -= len(b)
    c.sendall(("DONE OK %s\n" % h.hexdigest()).encode())

    line = readline(f)
    copies = int(line.split()[1])
    c.sendall(b"START\n")
    for cp in range(1, copies + 1):
        for pg in range(1, npages + 1):
            c.sendall(("P %d/%d %d/%d\n" % (cp, copies, pg, npages)).encode())
    c.sendall(b"END OK\n")
    print("mock: job %d bytes, %d pages, %d copies -> OK" % (total, npages, copies), flush=True)
    c.close()


if __name__ == "__main__":
    serve(int(sys.argv[1]) if len(sys.argv) > 1 else 19102)
