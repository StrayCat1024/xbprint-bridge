
import sys, os
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import tkinter as tk
import xbgui, pcl3gui as P

root = tk.Tk()
app = xbgui.App(root)
app.host.set("127.0.0.1")
rows = [bytes(603) for _ in range(7016)]
page = P.page_bytes(rows)
app.page_encoded = [page, page, page]
app.pages = app.page_encoded
app.thumbs = [None, None, None]
app.skip = [False, True, False]
app.copies.set(1)
print("keep:", sum(1 for s in app.skip if not s))
app._print()
msgs = []
while not app.q.empty():
    m = app.q.get()
    msgs.append(m[0] if m[0] != "progress" else "progress")
print("msgs:", msgs)
