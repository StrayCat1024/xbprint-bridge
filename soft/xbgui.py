#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xbgui.py — 净印打印桥 · 桌面版（双击即用）

左边选内容、右边看预览，底下选份数和编码方式，点「打印」直接发到板子。
不用命令行、不用记参数。

打包成 exe：
    pyinstaller --noconfirm --onefile --windowed --name 净印打印桥 xbgui.py
"""
from __future__ import annotations

import hashlib
import json
import os
import queue
import socket
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcl3gui as P

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except Exception:
    HAS_PIL = False

APP = "净印打印桥"
DEFAULT_HOST = "192.168.4.1"
HERE = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
ASSET = os.path.join(HERE, "assets", "driver_page.prn")
STATE_DIR = os.path.join(os.environ.get("APPDATA", HERE), "XBPrint")
STATE_PATH = os.path.join(STATE_DIR, "state.json")


def load_state():
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(d):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(STATE_PATH, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
    except Exception:
        pass


class App:
    def __init__(self, root):
        self.root = root
        self.state = load_state()
        self.q = queue.Queue()
        self.pages = []          # 每页：[bytes] 已编码 / 或整份作业
        self.page_encoded = None
        self.job_size = 0
        self.raw_job = None
        self.thumbs = []         # PIL 缩略图（可能为空）
        self.skip = []           # 每页是否「不打印」
        self._info_lines = []
        self.page_index = 0
        self.job_no = int(self.state.get("job_no", 0)) + 1
        self.uris = []
        self.kind = "text"
        self.busy = False
        self._photo = None

        root.title(APP + " 1.5")
        root.geometry("1000x760")
        root.minsize(900, 680)
        self.build()

    # ------------------------------------------------------------------ UI
    def build(self):
        pad = dict(padx=10, pady=6)
        head = tk.Frame(self.root)
        head.pack(fill="x", padx=14, pady=(12, 2))
        tk.Label(head, text=APP, font=("Microsoft YaHei UI", 18, "bold")).pack(side="left")
        tk.Label(head, text="  ESP32-S3 打印桥 → HP DeskJet 2380",
                 fg="#666", font=("Microsoft YaHei UI", 10)).pack(side="left", pady=(6, 0))

        # 连接条（先连热点，这是最关键的一步）
        bar = tk.LabelFrame(self.root, text="第一步：找到打印桥")
        bar.pack(fill="x", padx=14, pady=6)
        tk.Label(bar,
                 text="板子两种连法：① 板子开热点 PCLBRIDGE（密码 12345678，地址 192.168.4.1）；\n"
                      "② 板子接了你家 WiFi 的话，电脑也连同一个 WiFi，点「自动找板子」。",
                 fg="#B3261E", justify="left",
                 font=("Microsoft YaHei UI", 10)).grid(
                     row=0, column=0, columnspan=7, sticky="w", padx=12, pady=(6, 0))
        tk.Label(bar, text="板子地址").grid(row=1, column=0, sticky="w", **pad)
        self.host = tk.StringVar(value=self.state.get("host", DEFAULT_HOST))
        tk.Entry(bar, textvariable=self.host, width=16).grid(row=1, column=1, sticky="w", **pad)
        btns = tk.Frame(bar)
        btns.grid(row=1, column=2, sticky="w", padx=(10, 4), pady=6)
        tk.Button(btns, text="自动找板子", command=self.discover_async).pack(side="left")
        tk.Button(btns, text="检查", command=self.check_async, width=6).pack(side="left", padx=(6, 0))
        tk.Button(bar, text="打开 WiFi 设置", command=self.open_wifi_settings).grid(row=1, column=3, **pad)
        tk.Button(bar, text="看状态原文", command=self.show_raw).grid(row=1, column=4, **pad)
        self.status = tk.StringVar(value="未检查")
        self.status_label = tk.Label(bar, textvariable=self.status, fg="#12805C",
                 font=("Microsoft YaHei UI", 10, "bold"))
        self.status_label.grid(row=1, column=5, sticky="w", **pad)
        self.netinfo = tk.StringVar(value="本机网络：检测中…")
        tk.Label(bar, textvariable=self.netinfo, fg="#555",
                 font=("Consolas", 9)).grid(row=2, column=0, columnspan=7, sticky="w", padx=12, pady=(0, 8))

        # 主体
        body = tk.Frame(self.root)
        body.pack(fill="both", expand=True, padx=14, pady=6)

        left = tk.LabelFrame(body, text="内容")
        left.pack(side="left", fill="both", expand=False, padx=(0, 8))
        self.kind_var = tk.StringVar(value="text")
        for text, val in (("文字", "text"), ("图片", "image"), ("PDF", "pdf"),
                          ("内置测试页", "test"), ("彩色测试页（300dpi）", "colortest"),
                          ("作业文件 .prn", "file")):
            tk.Radiobutton(left, text=text, value=val, variable=self.kind_var,
                           command=self.on_kind).pack(anchor="w", padx=10, pady=2)
        self.text = tk.Text(left, width=34, height=14, font=("Microsoft YaHei UI", 11),
                            wrap="word", relief="solid", bd=1)
        self.text.pack(padx=10, pady=6, fill="both", expand=True)
        self.text.insert("1.0", self.state.get("text", ""))
        row = tk.Frame(left)
        row.pack(fill="x", padx=10, pady=(0, 8))
        tk.Button(row, text="选择文件…", command=self.pick_files).pack(side="left")
        self.file_label = tk.Label(row, text="未选择", fg="#777", anchor="w")
        self.file_label.pack(side="left", padx=8, fill="x", expand=True)

        right = tk.LabelFrame(body, text="预览")
        right.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(right, bg="#EDEDF0", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=8, pady=8)
        nav = tk.Frame(right)
        nav.pack(fill="x", padx=8, pady=(0, 8))
        self.prev_btn = tk.Button(nav, text="上一页", command=lambda: self.show_page(self.page_index - 1))
        self.prev_btn.pack(side="left")
        self.page_label = tk.Label(nav, text="第 1 / 1 页")
        self.page_label.pack(side="left", expand=True)
        self.next_btn = tk.Button(nav, text="下一页", command=lambda: self.show_page(self.page_index + 1))
        self.next_btn.pack(side="right")
        tk.Button(nav, text="全部页总览…", command=self.show_overview).pack(side="right", padx=(0, 8))
        self.skip_var = tk.BooleanVar(value=False)
        self.skip_chk = tk.Checkbutton(nav, text="这一页不打印", variable=self.skip_var,
                                       command=self.toggle_skip)
        self.skip_chk.pack(side="right", padx=(0, 10))

        # 选项
        opt = tk.LabelFrame(self.root, text="这一份作业")
        opt.pack(fill="x", padx=14, pady=6)
        self.info = tk.StringVar(value="选择内容后自动生成预览")
        tk.Label(opt, textvariable=self.info, justify="left", font=("Consolas", 10)).grid(
            row=0, column=0, columnspan=6, sticky="w", padx=10, pady=(4, 6))

        tk.Label(opt, text="份数").grid(row=1, column=0, sticky="e", padx=(10, 2), pady=4)
        self.copies = tk.IntVar(value=1)
        tk.Spinbox(opt, from_=1, to=8, width=4, textvariable=self.copies).grid(row=1, column=1, sticky="w", pady=4)
        tk.Label(opt, text="压缩").grid(row=1, column=2, sticky="e", padx=(16, 2), pady=4)
        self.mode = tk.StringVar(value=self.state.get("mode", "2"))
        ttk.Combobox(opt, textvariable=self.mode, values=["2", "0", "9"], width=4,
                     state="readonly").grid(row=1, column=3, sticky="w", pady=4)
        tk.Label(opt, text="CRD").grid(row=1, column=4, sticky="e", padx=(16, 2), pady=4)
        self.crd = tk.StringVar(value=self.state.get("crd", "2"))
        ttk.Combobox(opt, textvariable=self.crd, values=["2", "6"], width=4,
                     state="readonly").grid(row=1, column=5, sticky="w", pady=4)
        self.color = tk.BooleanVar(value=bool(self.state.get("color", False)))
        tk.Checkbutton(opt, text="彩色 300dpi", variable=self.color,
                       command=self.build_async).grid(row=1, column=6, padx=(14, 0))
        self.fill = tk.BooleanVar(value=bool(self.state.get("fill", False)))
        tk.Checkbutton(opt, text="图片铺满整页", variable=self.fill,
                       command=self.build_async).grid(row=1, column=7, padx=(10, 0))
        tk.Button(opt, text="重新预览", command=self.build_async).grid(row=1, column=8, padx=10)

        act = tk.Frame(self.root)
        act.pack(fill="x", padx=14)
        self.print_btn = tk.Button(act, text="打印", command=self.print_async,
                                   bg="#2F6FED", fg="white", height=2,
                                   font=("Microsoft YaHei UI", 13, "bold"))
        self.print_btn.pack(fill="x", pady=(4, 6))
        self.progress = ttk.Progressbar(self.root, maximum=1000)
        self.progress.pack(fill="x", padx=14)
        self.log = tk.Text(self.root, height=7, font=("Consolas", 9), state="disabled",
                           relief="flat", bg="#F7F7F9")
        self.log.pack(fill="x", padx=14, pady=(6, 12))

        self.on_kind()
        self.root.after(200, self.check_async)

    def logline(self, s):
        self.log.configure(state="normal")
        self.log.insert("end", s + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def on_kind(self):
        self.kind = self.kind_var.get()
        for w in (self.text,):
            w.configure(state="normal" if self.kind == "text" else "disabled")
        if self.kind in ("image", "pdf", "file"):
            self.file_label.configure(text="未选择")
            self.uris = []
        self.pages = []
        self.page_encoded = None
        self.thumbs = []
        self.raw_job = None
        self.page_index = 0
        self.canvas.delete("all")
        self.page_label.configure(text="第 1 / 1 页")
        self.info.set("点「选择文件…」或在左边输入文字，然后点「重新预览」")

    # ------------------------------------------------------------- 网络
    def check_async(self):
        host = self.host.get().strip()
        self.status.set("正在检查…")
        self.status_label.configure(fg="#555555")
        threading.Thread(target=self._check, args=(host,), daemon=True).start()

    def _check(self, host):
        import xbtool
        local = self.local_ip_for(host)
        raw = xbtool.http_get(host, "/", 5.0)
        self.q.put(("status", host, raw, local))

    def local_ip_for(self, host):
        """不真发包也能知道走哪块网卡出去，用来判断电脑在不在板子的网段里。"""
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.settimeout(0.6)
            s.connect((host, 9100))
            return s.getsockname()[0]
        except OSError:
            return ""
        finally:
            s.close()

    def local_prefix(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.settimeout(0.6)
            s.connect(("223.5.5.5", 53))
            ip = s.getsockname()[0]
        except OSError:
            return ""
        finally:
            s.close()
        return ip.rsplit(".", 1)[0] + "."

    def discover_async(self):
        self.status.set("正在找板子…")
        self.status_label.configure(fg="#555555")
        self.logline("开始扫本机所在网段…")
        threading.Thread(target=self._discover, daemon=True).start()

    def _discover(self):
        import xbtool
        from concurrent.futures import ThreadPoolExecutor
        base = self.local_prefix()
        if not base:
            self.q.put(("discover", [], "没有可用的局域网地址 —— 电脑先连 WiFi"))
            return

        def one(i):
            ip = base + str(i)
            raw = xbtool.http_get(ip, "/", 0.6) or ""
            return ip if "PCLBRIDGE" in raw else None

        found = []
        with ThreadPoolExecutor(max_workers=64) as ex:
            for r in ex.map(one, range(1, 255)):
                if r:
                    found.append(r)
        self.q.put(("discover", found, base + "1-254"))

    def net_text(self, host, local):
        if not local:
            return "本机网络：没有通向 %s 的网卡 —— 电脑没连热点？" % host
        a, b = local.split("."), host.split(".")
        same = len(a) == 4 and len(b) == 4 and a[:3] == b[:3]
        return "本机 %s → 板子 %s    %s" % (
            local, host, "同一网段 ✓" if same else "不同网段 ✗ 电脑没连 PCLBRIDGE")

    def open_wifi_settings(self):
        for uri in ("ms-settings:network-wifi", "ms-availablenetworks:"):
            try:
                os.startfile(uri)
                return
            except Exception:
                continue
        messagebox.showinfo(
            APP,
            "请手动打开：设置 → 网络和 Internet → WLAN\n"
            "连接热点 PCLBRIDGE（密码 12345678），再点「检查」。")

    def show_raw(self):
        import xbtool
        raw = xbtool.http_get(self.host.get().strip(), "/", 5.0)
        messagebox.showinfo("GET /", raw or "没有响应")

    # ------------------------------------------------------------- 文件
    def pick_files(self):
        if self.kind == "image":
            paths = filedialog.askopenfilenames(
                title="选择图片（可多选，每张一页）",
                filetypes=[("图片", "*.png *.jpg *.jpeg *.bmp *.gif *.webp"), ("全部", "*.*")])
        elif self.kind == "pdf":
            paths = filedialog.askopenfilenames(title="选择 PDF",
                                                filetypes=[("PDF", "*.pdf"), ("全部", "*.*")])[:1]
        else:
            paths = filedialog.askopenfilenames(title="选择 .prn 作业",
                                                filetypes=[("PCL 作业", "*.prn"), ("全部", "*.*")])[:1]
        if not paths:
            return
        self.uris = list(paths)
        name = os.path.basename(paths[0]) if len(paths) == 1 else "共 %d 个文件" % len(paths)
        self.file_label.configure(text=name)
        self.build_async()

    # ------------------------------------------------------------- 预览
    def build_async(self):
        if self.busy:
            return
        self.set_busy(True)
        self.info.set("正在准备…")
        threading.Thread(target=self._build, daemon=True).start()

    def _build(self):
        try:
            kind = self.kind
            mode = int(self.mode.get())
            crd = int(self.crd.get())
            if kind == "test":
                with open(ASSET, "rb") as f:
                    data = f.read()
                self.q.put(("raw", data, "内置测试页（真驱动输出）"))
                return
            if kind == "colortest":
                cw, ch = P.a4_dots(300)
                rows = P.rgb_test_rows(cw, min(ch, 2400), dpi=300)
                page = P.page_bytes_rgb(rows, cw, dpi=300)
                self.q.put(("enc", [page], {"type": "彩色测试页（300dpi）", "color": True}))
                return
            if kind == "file":
                with open(self.uris[0], "rb") as f:
                    data = f.read()
                self.q.put(("raw", data, os.path.basename(self.uris[0])))
                return
            if kind == "text":
                txt = self.text.get("1.0", "end").rstrip()
                if not txt.strip():
                    txt = "净印打印桥\n请在左边输入要打印的内容。"
                pages, meta = P.text_pages(txt, font_pt=11.0)
                self.q.put(("pages", pages, mode, crd, {"type": "文字", "meta": meta}))
                return
            if kind == "image" and self.color.get():
                fit = "fill" if self.fill.get() else "fit"
                cw, ch = P.a4_dots(300)
                enc = []
                for p2 in self.uris:
                    rows, meta = P.image_rgb_rows(p2, dpi=300, width_dots=cw,
                                                  height_dots=ch, fit=fit)
                    enc.append(P.page_bytes_rgb(rows, cw, dpi=300))
                self.q.put(("enc", enc,
                            {"type": "彩色图片 %d 张（300dpi）" % len(enc), "color": True}))
                return
            if kind == "image":
                rows_list = []
                fit = "fill" if self.fill.get() else "fit"
                for p in self.uris:
                    rows, meta = P.image_rows(p, dither=True, fit=fit)
                    rows_list.append(rows)
                self.q.put(("pages", rows_list, mode, crd,
                            {"type": "图片 %d 张" % len(rows_list), "meta": {}}))
                return
            # PDF
            rows_list = self._pdf_pages(self.uris[0])
            self.q.put(("pages", rows_list, mode, crd,
                        {"type": "PDF %d 页" % len(rows_list), "meta": {}}))
        except Exception as e:
            self.q.put(("error", str(e)))

    def _pdf_pages(self, path):
        try:
            import pypdfium2 as pdfium
        except Exception:
            pdfium = None
        out = []
        if pdfium is not None:
            doc = pdfium.PdfDocument(path)
            for i in range(min(len(doc), 30)):
                page = doc[i]
                bmp = page.render(scale=600 / 72.0)
                img = bmp.to_pil().convert("L")
                out.append(P.image_to_rows(self._fit_page(img)))
            return out
        try:
            import fitz
        except Exception:
            raise RuntimeError("PDF 需要 pypdfium2 或 PyMuPDF：pip install pypdfium2")
        doc = fitz.open(path)
        for page in doc:
            pix = page.get_pixmap(dpi=600)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("L")
            out.append(P.image_to_rows(self._fit_page(img)))
        return out

    def _fit_page(self, img):
        from PIL import Image as I
        w, h = P.A4_600_WIDTH, P.A4_600_HEIGHT
        margin = int(10 / 25.4 * 600)
        scale = min((w - 2 * margin) / img.width, (h - 2 * margin) / img.height)
        nw, nh = max(1, int(img.width * scale)), max(1, int(img.height * scale))
        img = img.resize((nw, nh), I.LANCZOS).convert("1")
        canvas = I.new("1", (w, h), 1)
        canvas.paste(img, ((w - nw) // 2, margin))
        return canvas

    def _thumb(self, rows):
        if not HAS_PIL:
            return None
        try:
            im = P.rows_to_image(P.crop_to_content(rows))
            im.thumbnail((760, 760))
            return im
        except Exception:
            return None

    def show_page(self, i):
        n = max(1, len(self.pages))
        i = max(0, min(i, n - 1))
        self.page_index = i
        sk = i < len(self.skip) and self.skip[i]
        self.page_label.configure(text="第 %d / %d 页%s" % (i + 1, n, "（不打印）" if sk else ""))
        if hasattr(self, "skip_var"):
            self.skip_var.set(bool(sk))
        self.prev_btn.configure(state="normal" if i > 0 else "disabled")
        self.next_btn.configure(state="normal" if i < n - 1 else "disabled")
        self.canvas.delete("all")
        cw = max(200, self.canvas.winfo_width())
        ch = max(200, self.canvas.winfo_height())
        if self.raw_job is not None:
            self.canvas.create_text(cw // 2, ch // 2, text="作业文件（不预览内容）", fill="#666")
            return
        if i < len(self.thumbs) and self.thumbs[i] is not None and HAS_PIL:
            img = self.thumbs[i].copy()
            img.thumbnail((cw - 24, ch - 24))
            self._photo = ImageTk.PhotoImage(img)
            self.canvas.create_image(cw // 2, ch // 2, image=self._photo)

    def toggle_skip(self):
        i = self.page_index
        if i >= len(self.skip):
            return
        want = bool(self.skip_var.get())
        keep = sum(1 for k, s in enumerate(self.skip) if not s)
        if want and keep <= 1:
            self.skip_var.set(False)
            messagebox.showinfo(APP, "至少要留一页才能打印。")
            return
        self.skip[i] = want
        self.show_page(i)
        self._refresh_info_pages()
        self.logline("第 %d 页%s" % (i + 1, "不打印" if want else "恢复打印"))

    def _refresh_info_pages(self):
        if not self._info_lines:
            return
        n = max(1, len(self.pages))
        keep = sum(1 for i in range(n) if not (i < len(self.skip) and self.skip[i]))
        out = []
        for ln in self._info_lines:
            if ln.startswith("页数"):
                ln = "页数       %d 页（每份）" % keep
                if keep != n:
                    ln += "  —— 共 %d 页，删掉 %d 页" % (n, n - keep)
            out.append(ln)
        self.info.set("\n".join(out))

    def show_overview(self):
        """总览：所有页缩略图铺一格一格，点哪张跳哪页。"""
        if not self.thumbs:
            messagebox.showinfo(APP, "先选好内容并生成预览，再点总览。")
            return
        win = tk.Toplevel(self.root)
        win.title("全部页总览（%d 页）" % len(self.thumbs))
        win.configure(bg="#F7F7F9")
        self._ov_refs = []
        cols = 4 if len(self.thumbs) > 4 else max(1, len(self.thumbs))
        for i, im in enumerate(self.thumbs):
            f = tk.Frame(win, bd=1, relief="solid", bg="white")
            f.grid(row=i // cols, column=i % cols, padx=8, pady=8, sticky="n")
            if im is not None and HAS_PIL:
                t = im.copy()
                t.thumbnail((230, 320))
                ph = ImageTk.PhotoImage(t)
                self._ov_refs.append(ph)
                preview = tk.Label(f, image=ph, bg="white")
            else:
                preview = tk.Label(f, text="（无可预览内容）", width=26, height=10, bg="white", fg="#888")
            preview.pack()
            sk = i < len(self.skip) and self.skip[i]
            cap = tk.Label(f, text="第 %d 页%s" % (i + 1, "（不打印）" if sk else ""),
                           bg="white", fg=("#B3261E" if sk else "#222222"),
                           font=("Microsoft YaHei UI", 9))
            cap.pack(pady=(2, 4))
            for w in (f, preview, cap):
                w.bind("<Button-1>", lambda e, k=i: self._jump_from_overview(k, win))
        tk.Label(win, text="点缩略图跳到那一页", fg="#666",
                 font=("Microsoft YaHei UI", 9), bg="#F7F7F9").grid(
                     row=(len(self.thumbs) + cols - 1) // cols, column=0,
                     columnspan=cols, pady=(2, 10))

    def _jump_from_overview(self, i, win):
        self.show_page(i)
        win.destroy()

    # ------------------------------------------------------------- 打印
    def print_async(self):
        if self.busy:
            return
        if not self.pages and self.raw_job is None:
            messagebox.showwarning(APP, "还没有可以打印的内容，先点「重新预览」")
            return
        self.set_busy(True)
        threading.Thread(target=self._print, daemon=True).start()

    def _print(self):
        try:
            host = self.host.get().strip()
            copies = max(1, int(self.copies.get()))
            # 每页一份作业；份数交给板子的作业仓重复，电脑只传一次
            if self.raw_job is not None:
                jobs = [self.raw_job]
            else:
                if self.page_encoded is None:
                    self.raise_(RuntimeError("内容还没编码"))
                keep = [p for i, p in enumerate(self.page_encoded)
                        if not (i < len(self.skip) and self.skip[i])]
                if not keep:
                    self.raise_(RuntimeError("所有页都被删掉了，至少留一页"))
                jobs = [P.job_bytes([pg], job_name="xb #%04d-%d" % (self.job_no, k + 1))
                        for k, pg in enumerate(keep)]
            total = sum(len(j) for j in jobs)

            if self._spool_available(host):
                self.q.put(("progress_text", "先整套传到板子（%d KB），核对哈希…"
                            % (total // 1024)))
                self._spool_print(host, jobs, copies, total)
            else:
                # 老固件没有作业仓：一页一条连接，按份数重复发
                grand = total * copies
                self.q.put(("progress_text", "共 %d 页 × %d 份，发送 %d KB → %s:9100"
                            % (len(jobs), copies, grand // 1024, host)))
                sent_total = 0
                for c in range(copies):
                    for k, job in enumerate(jobs):
                        s = socket.create_connection((host, 9100), timeout=5)
                        s.settimeout(60)
                        try:
                            sent = 0
                            while sent < len(job):
                                chunk = job[sent:sent + 16384]
                                s.sendall(chunk)
                                sent += len(chunk)
                                self.q.put(("progress",
                                            int((sent_total + sent) * 1000 / max(1, grand))))
                            try:
                                s.shutdown(socket.SHUT_WR)
                            except OSError:
                                pass
                        finally:
                            s.close()
                        sent_total += len(job)
                        self.q.put(("progress_text", "第 %d/%d 页已发完（第 %d/%d 份）"
                                    % (k + 1, len(jobs), c + 1, copies)))
                        if k + 1 < len(jobs) or c + 1 < copies:
                            time.sleep(1.5)
            self.q.put(("done", self.job_no, total))
        except Exception as e:
            self.q.put(("error", str(e)))

    # ------------------------------------------------------------- 作业仓（9102）
    @staticmethod
    def _spool_info(host, timeout=1.5):
        try:
            s = socket.create_connection((host, 9102), timeout=timeout)
            try:
                s.sendall(b"INFO\r\n")
                line = s.makefile("rb").readline().decode("utf-8", "replace").strip()
                return line
            finally:
                s.close()
        except OSError:
            return ""

    def _spool_available(self, host):
        return self._spool_info(host).startswith("INFO spool")

    @staticmethod
    def _spool_err(line):
        t = (line or "").strip()
        if not t:
            return "板子没有回应"
        if "no-sd" in t:
            return "作业太大，板子又没认出 SD 卡（插好卡再试）"
        if "no-mem" in t:
            return "板子内存不够接这一包（少打几页）"
        if "busy" in t:
            return "板子还在打上一个作业"
        if "sd-open" in t:
            return "SD 卡打不开作业文件"
        if "upload-aborted" in t:
            return "上传中断了，板子已丢掉这包数据"
        if "DONE BAD" in t:
            return "板子算出的哈希和电脑的不一样，已丢弃"
        if "END ERR" in t:
            body = t.split("END ERR", 1)[1].strip()
            if "paper" in body:
                return "打印机没纸了：放好纸再打一次"
            if "not ready" in body:
                return "打印机掉线了：检查 USB 线和电源"
            return "打印失败：" + body
        return t

    def _spool_print(self, host, jobs, copies, total):
        lens = ",".join(str(len(j)) for j in jobs)
        s = socket.create_connection((host, 9102), timeout=5)
        try:
            s.settimeout(180)
            f = s.makefile("rb")

            def rd():
                line = f.readline().decode("utf-8", "replace").strip()
                if not line:
                    raise RuntimeError("板子断开了连接")
                return line

            s.sendall(("JOB %d %d - auto %s\r\n" % (total, len(jobs), lens)).encode("ascii"))
            r = rd()
            if not r.startswith("OK "):
                raise RuntimeError(self._spool_err(r))

            h = hashlib.sha256()
            sent = 0
            for j in jobs:
                h.update(j)
                off = 0
                while off < len(j):
                    part = j[off:off + 16384]
                    s.sendall(part)
                    off += len(part)
                    sent += len(part)
                    self.q.put(("progress", int(sent * 500 / max(1, total))))

            r = rd()
            if not r.startswith("DONE OK "):
                raise RuntimeError(self._spool_err(r))
            board_sha = r.split()[-1]
            mine = h.hexdigest()
            if board_sha != mine:
                raise RuntimeError("哈希对不上：板子 %s… 电脑 %s…"
                                   % (board_sha[:12], mine[:12]))

            s.sendall(("PRINT %d\r\n" % copies).encode("ascii"))
            r = rd()
            if not r.startswith("START"):
                raise RuntimeError(self._spool_err(r))

            s.settimeout(1800)
            while True:
                line = rd()
                if line.startswith("P "):
                    try:
                        c, pg = line[2:].split()
                        cc, cn = c.split("/")
                        pc, pn = pg.split("/")
                        done_pages = (int(cc) - 1) * int(pn) + int(pc)
                        all_pages = int(cn) * int(pn)
                        self.q.put(("progress", 500 + int(done_pages * 500 / max(1, all_pages))))
                        self.q.put(("progress_text", "板子在打：第 %s/%s 份，第 %s/%s 页"
                                    % (cc, cn, pc, pn)))
                    except (ValueError, IndexError):
                        pass
                elif line.startswith("END OK"):
                    return
                elif line.startswith("END"):
                    raise RuntimeError(self._spool_err(line))
        finally:
            s.close()

    def raise_(self, e):
        raise e

    # ------------------------------------------------------------- 消息泵
    def set_busy(self, b):
        self.busy = b
        self.print_btn.configure(state="disabled" if b else "normal",
                                 text="处理中…" if b else "打印")

    def pump(self):
        try:
            while True:
                msg = self.q.get_nowait()
                self.handle(msg)
        except queue.Empty:
            pass
        self.root.after(80, self.pump)

    def handle(self, msg):
        kind = msg[0]
        if kind == "status":
            _, host, raw, local = msg
            self.netinfo.set(self.net_text(host, local))
            if not raw:
                self.status.set("连不上 %s —— 电脑还没连 PCLBRIDGE" % host)
                self.status_label.configure(fg="#B3261E")
                self.logline("连不上 %s。电脑要先连热点 PCLBRIDGE（密码 12345678），"
                             "或确认板子已上电。" % host)
                return
            ready = "printer ready : YES" in raw
            self.status.set(("打印机就绪 · " if ready else "打印机未就绪 · ") + host)
            self.status_label.configure(fg="#12805C" if ready else "#B26A00")
            self.logline("状态: " + ("就绪" if ready else "未就绪"))
        elif kind == "discover":
            _, found, where = msg
            if not found:
                self.status.set("没找到板子（扫了 %s）" % where)
                self.status_label.configure(fg="#B3261E")
                self.logline("没找到：板子断电了？还是它连的是别的 WiFi？")
                return
            self.host.set(found[0])
            self.state["host"] = found[0]
            save_state(self.state)
            self.logline("找到板子: " + "  ".join(found))
            self.check_async()
        elif kind == "raw":
            self.raw_job = msg[1]
            self.pages = [msg[1]]
            self.page_encoded = None
            self.thumbs = []
            self.skip = [False]
            self.job_size = len(msg[1])
            self._info_lines = ["打印编号   #%04d" % self.job_no,
                                "内容       %s" % msg[2],
                                "页数       1 页（每份）",
                                "作业大小   约 %d KB" % (len(msg[1]) // 1024),
                                "发送到     %s:9100" % self.host.get().strip()]
            self.info.set("\n".join(self._info_lines))
            self.show_page(0)
            self.set_busy(False)
        elif kind == "enc":
            _, enc_pages, extra = msg
            self.raw_job = None
            self.page_encoded = enc_pages
            self.pages = enc_pages
            self.thumbs = [None] * len(enc_pages)
            self.skip = [False] * len(enc_pages)
            total = sum(len(p) for p in enc_pages)
            self.job_size = total
            lines = ["打印编号   #%04d" % self.job_no,
                     "内容       %s" % extra["type"],
                     "页数       %d 页（每份）" % len(enc_pages),
                     "幅面       A4  600dpi  彩色 3 平面（C/M/Y，实验）",
                     "编码       mode 2 · CRD 2",
                     "作业大小   约 %d KB" % (total // 1024),
                     "发送到     %s:9100" % self.host.get().strip(),
                     "",
                     "彩色页没有本地预览，直接打一张看颜色。"]
            self._info_lines = lines
            self.info.set("\n".join(lines))
            self.show_page(0)
            self.set_busy(False)
            self.logline("彩色作业就绪: %d 页, %d KB" % (len(enc_pages), total // 1024))
        elif kind == "pages":
            _, rows_list, mode, crd, extra = msg
            self.raw_job = None
            self.page_encoded = [P.page_bytes(r, mode=mode, crd_format=crd) for r in rows_list]
            self.pages = self.page_encoded
            self.thumbs = [self._thumb(r) for r in rows_list]
            self.skip = [False] * len(self.page_encoded)
            total = sum(len(p) for p in self.page_encoded)
            self.job_size = total
            lines = ["打印编号   #%04d" % self.job_no,
                     "内容       %s" % extra["type"],
                     "页数       %d 页（每份）" % len(rows_list),
                     "幅面       A4  600dpi  黑白 1-bit（彩色还没做）",
                     "编码       mode %d · CRD %d" % (mode, crd),
                     "作业大小   约 %d KB" % (total // 1024),
                     "发送到     %s:9100" % self.host.get().strip()]
            self._info_lines = lines
            self.info.set("\n".join(lines))
            self.show_page(0)
            self.set_busy(False)
            self.logline("预览就绪: %d 页, %d KB" % (len(rows_list), total // 1024))
        elif kind == "progress":
            self.progress.configure(value=msg[1])
        elif kind == "progress_text":
            self.logline(msg[1])
        elif kind == "done":
            self.progress.configure(value=1000)
            self.logline("已发送 #%04d（%d KB）。看打印机出纸。" % (msg[1], msg[2] // 1024))
            self.job_no += 1
            self.state["job_no"] = self.job_no
            self.state["color"] = bool(self.color.get())
            self.state["fill"] = bool(self.fill.get())
            save_state(self.state)
            self.set_busy(False)
        elif kind == "error":
            self.logline("失败: " + msg[1])
            self.info.set("失败：" + msg[1])
            low = msg[1].lower()
            if any(k in low for k in ("timed out", "refused", "unreachable", "10060", "10061", "unreachable host")):
                self.status.set("发不出去 —— 电脑没连 PCLBRIDGE？")
                self.status_label.configure(fg="#B3261E")
            else:
                self.status.set("出错，见下方日志")
            self.set_busy(False)


def main():
    root = tk.Tk()
    app = App(root)
    root.after(80, app.pump)
    root.mainloop()


if __name__ == "__main__":
    main()