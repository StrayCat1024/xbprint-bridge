#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
xbtool — 打印桥命令行工具（PC 端）

板子（ESP32-S3 打印桥）对外只有三个口：
  9100  TCP 裸流，收到的字节原样灌进打印机 USB bulk OUT
  9101  TCP 日志流
  80    HTTP 状态页 /ota

常用：
  python xbtool.py status
  python xbtool.py print --text "你好，世界"
  python xbtool.py print 我的作业.prn
  python xbtool.py print --image a.jpg --dither
  python xbtool.py job --text "abc" -o a.prn --preview a.png
  python xbtool.py ota firmware.bin
  python xbtool.py log
  python xbtool.py modes            # 生成 6 种编码组合各一页，用于真机探测

默认 host = 192.168.4.1（板子自己的热点）。开发期用 --host 192.168.10.7。
"""
from __future__ import annotations

import argparse
import os
import socket
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcl3gui as P

DEFAULT_HOST = "192.168.4.1"
HERE = os.path.dirname(os.path.abspath(__file__))
TEST_PAGE = os.path.join(HERE, "assets", "driver_page.prn")


# --------------------------------------------------------------------------
# HTTP（只用标准库，且只做板子需要的那点事）
# --------------------------------------------------------------------------
def http_get(host: str, path: str = "/", timeout: float = 5.0) -> str:
    try:
        return _http_get(host, path, timeout)
    except OSError as e:
        return ""


def _http_get(host: str, path: str = "/", timeout: float = 5.0) -> str:
    with socket.create_connection((host, 80), timeout=timeout) as s:
        s.settimeout(timeout)
        req = "GET %s HTTP/1.0\r\nHost: %s\r\nConnection: close\r\n\r\n" % (path, host)
        s.sendall(req.encode())
        chunks = []
        while True:
            try:
                b = s.recv(65536)
            except socket.timeout:
                break
            if not b:
                break
            chunks.append(b)
    raw = b"".join(chunks)
    if b"\r\n\r\n" in raw:
        head, body = raw.split(b"\r\n\r\n", 1)
    else:
        head, body = b"", raw
    return body.decode("utf-8", "replace")


def http_post(host: str, path: str, data: bytes, timeout: float = 10.0) -> str:
    with socket.create_connection((host, 80), timeout=timeout) as s:
        s.settimeout(120)
        hdr = ("POST %s HTTP/1.0\r\nHost: %s\r\nContent-Length: %d\r\n"
               "Content-Type: application/octet-stream\r\nConnection: close\r\n\r\n"
               % (path, host, len(data)))
        s.sendall(hdr.encode())
        s.sendall(data)
        chunks = []
        while True:
            try:
                b = s.recv(65536)
            except socket.timeout:
                break
            if not b:
                break
            chunks.append(b)
    raw = b"".join(chunks)
    return raw.decode("utf-8", "replace")


# --------------------------------------------------------------------------
# 9100 发送
# --------------------------------------------------------------------------
def send_job(host: str, data: bytes, port: int = 9100, timeout: float = 20.0,
             quiet: bool = False) -> float:
    t0 = time.time()
    total = len(data)
    with socket.create_connection((host, port), timeout=timeout) as s:
        s.settimeout(timeout)
        sent = 0
        chunk = 32 * 1024
        while sent < total:
            part = data[sent:sent + chunk]
            s.sendall(part)
            sent += len(part)
            if not quiet and total > 0:
                pct = sent * 100.0 / total
                sys.stdout.write("\r  发送 %6.1f KB / %.1f KB  %5.1f%%" %
                                 (sent / 1024.0, total / 1024.0, pct))
                sys.stdout.flush()
        try:
            s.shutdown(socket.SHUT_WR)
        except OSError:
            pass
        # 板子不会回数据，读到 EOF 或超时即算发送完成
        try:
            while s.recv(4096):
                pass
        except socket.timeout:
            pass
        except OSError:
            pass
    dt = time.time() - t0
    if not quiet and total:
        sys.stdout.write("\r  发送完成: %.1f KB, 用时 %.2fs, %.1f KB/s\n" %
                         (total / 1024.0, dt, total / 1024.0 / max(dt, 1e-6)))
    return dt


def stream_log(host: str, port: int = 9101, out_file: str = None):
    with socket.create_connection((host, port), timeout=10) as s:
        s.settimeout(None)
        f = open(out_file, "ab") if out_file else None
        try:
            while True:
                b = s.recv(4096)
                if not b:
                    break
                sys.stdout.write(b.decode("utf-8", "replace"))
                sys.stdout.flush()
                if f:
                    f.write(b)
                    f.flush()
        except KeyboardInterrupt:
            pass
        finally:
            if f:
                f.close()


# --------------------------------------------------------------------------
# 状态
# --------------------------------------------------------------------------
def cmd_status(args):
    txt = http_get(args.host, "/", timeout=args.timeout)
    if not txt.strip():
        print("板子没有返回内容（%s:80）" % args.host)
        return 1
    print("=" * 60)
    print(txt.rstrip())
    print("=" * 60)
    ready = "printer ready : YES" in txt
    print("结论: " + ("打印机就绪，可以打印" if ready else "打印机未就绪，先检查 USB 与打印机电源"))
    return 0 if ready else 2


# --------------------------------------------------------------------------
# 生成作业
# --------------------------------------------------------------------------
def build_job(args) -> tuple[bytes, list]:
    """按参数渲染内容并编码成 PCL3GUI 作业。返回 (bytes, rows_of_first_page)。"""
    pages = []
    first_rows = None
    if args.test_page:
        with open(TEST_PAGE, "rb") as f:
            return f.read(), None
    if getattr(args, "color_test", False):
        cw, ch = P.a4_dots(300)
        rows = P.rgb_test_rows(cw, min(ch, 2400), dpi=300)
        page = P.page_bytes_rgb(rows, cw, paper=args.paper, dpi=300)
        print("  彩色测试页: 300dpi RGB, 页面 %.1f KB" % (len(page) / 1024.0))
        return P.job_bytes([page], job_name=args.name,
                           leading_zeros=getattr(args, "lead_zeros", 0)), None
    if getattr(args, "color", False) and args.image:
        cw, ch = P.a4_dots(300)
        rows, meta = P.image_rgb_rows(args.image, dpi=300, width_dots=cw, height_dots=ch,
                                      margin_mm=args.margin, fit=getattr(args, "fit", "fit"))
        page = P.page_bytes_rgb(rows, cw, paper=args.paper, dpi=300)
        print("  彩色图片: %dx%d 点, 300dpi RGB, 页面 %.1f KB" % (meta["w"], meta["h"], len(page) / 1024.0))
        return P.job_bytes([page], job_name=args.name,
                           leading_zeros=getattr(args, "lead_zeros", 0)), None
    if args.text is not None:
        rows, meta = P.text_rows(args.text, dpi=args.dpi, font_pt=args.font_pt,
                                 font_path=args.font, margin_mm=args.margin)
        print("  文本: %d 行, 字体 %s %.0fpx" % (meta["lines"], os.path.basename(meta["font"]), meta["px"]))
        pages.append(rows)
        first_rows = rows
    elif args.image:
        rows, meta = P.image_rows(args.image, dpi=args.dpi, margin_mm=args.margin,
                                  dither=args.dither, fit=getattr(args, "fit", "fit"))
        print("  图片: %dx%d 点" % (meta["w"], meta["h"]))
        pages.append(rows)
        first_rows = rows
    elif args.pdf:
        pages = pdf_pages(args.pdf, args.dpi, args.margin)
    elif args.file_in:
        with open(args.file_in, "rb") as f:
            return f.read(), None
    else:
        raise SystemExit("没给内容：用 --text / --image / --pdf / --test-page 或直接给文件")

    enc = [P.page_bytes(rows, width_dots=P.A4_600_WIDTH, paper=args.paper, dpi=args.dpi,
                        mode=args.mode, crd_format=args.crd, media_subtype=args.subtype,
                        quality=args.quality) for rows in pages]
    return P.job_bytes(enc, job_name=args.name,
                       leading_zeros=getattr(args, "lead_zeros", 0)), first_rows


def pdf_pages(path, dpi, margin):
    """PDF → 页面行（需要 pypdfium2 或 PyMuPDF；都没有就报错）。"""
    try:
        import pypdfium2 as pdfium
    except Exception:
        pdfium = None
    if pdfium is not None:
        doc = pdfium.PdfDocument(path)
        out = []
        for i in range(len(doc)):
            page = doc[i]
            scale = dpi / 72.0
            bmp = page.render(scale=scale)
            pil = bmp.to_pil().convert("L")
            out.append(P.image_to_rows(_fit(pil, dpi, margin)))
        return out
    try:
        import fitz
    except Exception:
        raise SystemExit("PDF 需要 pypdfium2 或 PyMuPDF：pip install pypdfium2")
    doc = fitz.open(path)
    out = []
    for page in doc:
        pix = page.get_pixmap(dpi=dpi)
        from PIL import Image
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("L")
        out.append(P.image_to_rows(_fit(img, dpi, margin)))
    return out


def _fit(img, dpi, margin_mm):
    from PIL import Image
    w = P.A4_600_WIDTH if dpi == 600 else int(P.A4_600_WIDTH * dpi / 600)
    h = P.A4_600_HEIGHT if dpi == 600 else int(P.A4_600_HEIGHT * dpi / 600)
    margin = int(margin_mm * dpi / 25.4)
    scale = min((w - 2 * margin) / img.width, (h - 2 * margin) / img.height)
    nw, nh = max(1, int(img.width * scale)), max(1, int(img.height * scale))
    img = img.resize((nw, nh), Image.LANCZOS).convert("1")
    canvas = Image.new("1", (w, h), 1)
    canvas.paste(img, ((w - nw) // 2, margin))
    return canvas


def cmd_job(args):
    data, rows = build_job(args)
    out = args.output or "job.prn"
    with open(out, "wb") as f:
        f.write(data)
    print("已生成 %s: %d 字节" % (out, len(data)))
    if rows and args.preview:
        P.rows_to_png(rows[:2000], args.preview)
        print("预览 %s" % args.preview)
    return 0


def cmd_print(args):
    data, rows = build_job(args)
    if rows and args.preview:
        P.rows_to_png(rows[:2000], args.preview)
        print("预览 %s" % args.preview)
    if args.dry_run:
        out = args.output or "job.prn"
        with open(out, "wb") as f:
            f.write(data)
        print("dry-run: 写入 %s (%d 字节)" % (out, len(data)))
        return 0
    print("→ %s:9100  作业 %.1f KB (mode=%d crd=%d)" %
          (args.host, len(data) / 1024.0, args.mode, args.crd))
    try:
        send_job(args.host, data, port=args.port, quiet=args.quiet)
    except OSError as e:
        print("发不出去: %s" % e)
        print("检查：手机/电脑是否连着 PCLBRIDGE 热点？板子是否上电？地址对不对？")
        return 1
    print("已发送。请检查打印机是否出纸；没出纸就先跑  python xbtool.py status")
    return 0


def cmd_ota(args):
    with open(args.bin, "rb") as f:
        data = f.read()
    print("推固件 %s (%.1f KB) → %s/ota" % (args.bin, len(data) / 1024.0, args.host))
    try:
        resp = http_post(args.host, "/ota", data, timeout=10)
    except OSError as e:
        print("推不上去: %s" % e)
        return 1
    print(resp.strip() or "(无响应体)")
    return 0


def cmd_modes(args):
    """生成一组"编码组合探测页"，逐个打，看哪种组合真的出纸。"""
    outdir = args.outdir or "modes"
    os.makedirs(outdir, exist_ok=True)
    text = args.text or ("XB PRINT BRIDGE 编码探测页\n"
                         "如果你看到这一行，说明这个组合可用。\n"
                         "ABC abc 0123456789\n"
                         "中文：净印打印桥")
    rows, meta = P.text_rows(text, font_pt=11.0)
    combos = [(2, 2), (0, 2), (2, 6), (0, 6)]
    made = []
    for mode, crdf in combos:
        page = P.page_bytes(rows, mode=mode, crd_format=crdf)
        data = P.job_bytes([page], job_name="probe_m%d_c%d" % (mode, crdf))
        path = os.path.join(outdir, "probe_mode%d_crd%d.prn" % (mode, crdf))
        with open(path, "wb") as f:
            f.write(data)
        made.append((path, mode, crdf, len(data)))
    print("已生成 %d 个探测作业（文本 %d 行）:" % (len(made), meta["lines"]))
    for path, mode, crdf, n in made:
        print("  %-34s mode=%d crd=%d  %6.1f KB" % (os.path.basename(path), mode, crdf, n / 1024.0))
    print("\n按顺序打，每打一个就看一下有没有出纸：")
    for path, mode, crdf, n in made:
        print("  python xbtool.py print %s --host %s" % (path, args.host))
    print("\n最后一个一定能出的对照是黄金作业（真驱动输出）：")
    print("  python xbtool.py print --test-page --host %s" % args.host)
    return 0


def cmd_log(args):
    print("连接 %s:9101（Ctrl+C 退出）" % args.host)
    stream_log(args.host, out_file=args.save)
    return 0


# --------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(prog="xbtool", description="ESP32-S3 打印桥命令行")
    ap.add_argument("--host", default=DEFAULT_HOST, help="板子地址，默认 192.168.4.1")
    sub = ap.add_subparsers(dest="cmd")

    def add_common(p):
        p.add_argument("--host", default=argparse.SUPPRESS)
        p.add_argument("--dpi", type=int, default=600)
        p.add_argument("--paper", default="A4")
        p.add_argument("--mode", type=int, default=2, choices=[0, 2, 9], help="压缩方式")
        p.add_argument("--crd", type=int, default=2, choices=[2, 6], help="CRD 格式")
        p.add_argument("--subtype", type=int, default=0, help="介质子类型")
        p.add_argument("--lead-zeros", type=int, default=0,
                       help="作业最前面的 0x00 填充字节数（真驱动是 11000，一般不用）")
        p.add_argument("--quality", type=int, default=0)
        p.add_argument("--margin", type=float, default=12.0, help="页边距 mm")
        p.add_argument("--font-pt", type=float, default=11.0)
        p.add_argument("--font", default=None, help="字体文件路径")
        p.add_argument("--color", action="store_true", help="彩色：300dpi RGB（打印机自己做半色调）")
        p.add_argument("--color-test", action="store_true", help="彩色测试页（色块）")
        p.add_argument("--fit", default="fit", choices=["fit", "fill", "top"],
                       help="图片适配：fit 完整显示 / fill 铺满裁切 / top 靠上")

    p = sub.add_parser("status", help="读板子状态页")
    p.add_argument("--host", default=argparse.SUPPRESS)
    p.add_argument("--timeout", type=float, default=5.0)
    p.set_defaults(func=lambda a: cmd_status(_with_host(a)))

    p = sub.add_parser("print", help="打印")
    p.add_argument("file_in", nargs="?")
    p.add_argument("--text")
    p.add_argument("--image")
    p.add_argument("--pdf")
    p.add_argument("--test-page", action="store_true", help="打印内置黄金作业")
    p.add_argument("--dither", action="store_true", default=True)
    p.add_argument("--no-dither", dest="dither", action="store_false")
    p.add_argument("--port", type=int, default=9100)
    p.add_argument("--output")
    p.add_argument("--preview")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--name", default="xb print")
    add_common(p)
    p.set_defaults(func=lambda a: cmd_print(_with_host(a)))

    p = sub.add_parser("job", help="只生成作业文件，不发送")
    p.add_argument("file_in", nargs="?")
    p.add_argument("--text")
    p.add_argument("--image")
    p.add_argument("--pdf")
    p.add_argument("--test-page", action="store_true")
    p.add_argument("--dither", action="store_true", default=True)
    p.add_argument("-o", "--output", default="job.prn")
    p.add_argument("--preview")
    p.add_argument("--name", default="xb job")
    add_common(p)
    p.set_defaults(func=lambda a: cmd_job(_with_host(a)))

    p = sub.add_parser("ota", help="推固件")
    p.add_argument("bin")
    p.add_argument("--host", default=argparse.SUPPRESS)
    p.set_defaults(func=lambda a: cmd_ota(_with_host(a)))

    p = sub.add_parser("log", help="看板子日志")
    p.add_argument("--host", default=argparse.SUPPRESS)
    p.add_argument("--save")
    p.set_defaults(func=lambda a: cmd_log(_with_host(a)))

    p = sub.add_parser("modes", help="生成编码组合探测页")
    p.add_argument("--host", default=argparse.SUPPRESS)
    p.add_argument("--outdir", default=None)
    p.add_argument("--text", default=None)
    p.set_defaults(func=lambda a: cmd_modes(_with_host(a)))

    args = ap.parse_args(argv)
    if not getattr(args, "func", None):
        ap.print_help()
        return 0
    return args.func(args)


def _with_host(a):
    if getattr(a, "host", None) is None or not a.host:
        a.host = DEFAULT_HOST
    return a


if __name__ == "__main__":
    sys.exit(main())