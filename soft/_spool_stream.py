#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把一份 PCL 作业包成「作业仓」的一次性流，方便用 nc 从手机侧测试。

生成的 stream = JOB 头 + 数据 + PRINT 行，整个文件 cat 给 192.168.4.1:9102 即可：
    adb push out/spool_auto.bin /data/local/tmp/
    adb shell "cat /data/local/tmp/spool_auto.bin | nc -w 120 192.168.4.1 9102"
"""
import argparse
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", help="单页 PCL 作业（.prn）")
    ap.add_argument("--mode", default="auto", choices=["auto", "ram", "sd"])
    ap.add_argument("--copies", type=int, default=1)
    ap.add_argument("--sha", action="store_true", help="把头里填上真哈希（板子自己核对）")
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    data = open(a.file, "rb").read()
    sha = hashlib.sha256(data).hexdigest() if a.sha else "-"
    head = "JOB %d 1 %s %s %d\r\n" % (len(data), sha, a.mode, len(data))
    tail = "PRINT %d\r\n" % a.copies
    blob = head.encode("ascii") + data + tail.encode("ascii")

    out = a.out or os.path.join(HERE, "out", "spool_%s.bin" % a.mode)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "wb").write(blob)
    print("wrote %s (%d bytes, job %d bytes, sha %s)" % (out, len(blob), len(data), sha[:12]))


if __name__ == "__main__":
    main()
