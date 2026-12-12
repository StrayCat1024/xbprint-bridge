
import queue, sys, os
sys.path.insert(0, r"C:/Users/38110/Documents/deepseek_harness/xb/soft")
import xbgui

class Fake:
    q = queue.Queue()
    _spool_info = staticmethod(xbgui.App._spool_info)
    _spool_available = xbgui.App._spool_available
    _spool_err = staticmethod(xbgui.App._spool_err)
    _spool_print = xbgui.App._spool_print

f = Fake()
print("available:", f._spool_available("127.0.0.1"))
pages = [bytes([i % 251 for i in range(54674)]), bytes([i % 241 for i in range(30000)])]
f._spool_print("127.0.0.1", pages, 2, sum(len(p) for p in pages))
msgs = []
while not f.q.empty():
    msgs.append(f.q.get())
print("messages:", len(msgs))
print("text:", [m for m in msgs if m[0] == "progress_text"][:3])
print("last progress:", [m for m in msgs if m[0] == "progress"][-1:])
