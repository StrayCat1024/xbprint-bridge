import socket, sys, threading, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

STATUS = """PCLBRIDGE status

printer ready : YES
  product     : DeskJet 2300 series
  serial      : CN492B28BM
  VID:PID     : 03f0:3654
  interface   : 1 (class 7)  ep_out=0x08  mps=64
  device id   : MFG:HP;MDL:DeskJet 2300 series;CMD:PCL3GUI,PJL,...
USB port status : 0x18 (notError=1 selected=1 paperEmpty=0)
--- printer says (@PJL INFO STATUS) ---
(no answer from printer)
"""

def serve_tcp(port):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", port)); s.listen(5)
    print("listen", port, flush=True)
    n = 0
    while True:
        c, a = s.accept()
        data = bytearray()
        while True:
            b = c.recv(65536)
            if not b: break
            data += b
        c.close()
        n += 1
        path = os.path.join(OUT, "android_job_%d.prn" % n)
        open(path, "wb").write(data)
        print("recv", port, len(data), "->", path, flush=True)

def serve_http(port):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("0.0.0.0", port)); s.listen(5)
    except Exception as e:
        print("http bind fail", e, flush=True); return
    print("listen http", port, flush=True)
    while True:
        c, a = s.accept()
        try:
            req = c.recv(4096)
            body = STATUS.encode()
            c.sendall(b"HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Length: "
                      + str(len(body)).encode() + b"\r\n\r\n" + body)
        except Exception:
            pass
        c.close()

threading.Thread(target=serve_tcp, args=(9100,), daemon=True).start()
threading.Thread(target=serve_http, args=(80,), daemon=True).start()
threading.Event().wait()
