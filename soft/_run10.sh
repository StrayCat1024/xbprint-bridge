#!/bin/bash
cd /root/hplip
echo "== run =="
./m10dbg 300 /root/work/small.raw /root/work/s2.bin > /root/work/run.log 2>&1
echo "rc=$?"
echo "== log =="
cat /root/work/run.log | head -30
echo "== out =="
ls -l /root/work/s2.bin
xxd /root/work/s2.bin | head -3
