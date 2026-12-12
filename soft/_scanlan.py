
import socket, concurrent.futures
def probe(ip):
    out = []
    for port in (80, 9100, 9102):
        s = socket.socket()
        s.settimeout(0.35)
        try:
            s.connect((ip, port))
            out.append(port)
            if port == 80:
                s.sendall(b"GET / HTTP/1.0\r\n\r\n")
                data = s.recv(400)
                return (ip, out, data[:120].decode("latin1").replace("\r"," ").replace("\n"," "))
        except OSError:
            pass
        finally:
            s.close()
    return (ip, out, "")
ips = ["192.168.1.%d" % i for i in range(1, 255)]
with concurrent.futures.ThreadPoolExecutor(max_workers=128) as ex:
    for ip, ports, banner in ex.map(probe, ips):
        if ports:
            print(ip, ports, banner)
