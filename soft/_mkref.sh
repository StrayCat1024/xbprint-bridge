#!/bin/bash
cd /root/hplip
python3 t.py 2410 3508 > /root/work/a4.raw 2>/dev/null || true
ls -l /root/work/a4.raw
./mkras 2410 3508 300 /root/work/a4.raw > /root/work/a4.ras
ls -l /root/work/a4.ras
PPD=/root/hplip/ppd/hpcups/hp-deskjet_2300_series.ppd ./hpcups 1 root t 1 'PageSize=A4' /root/work/a4.ras > /root/work/a4.prn 2>/root/work/a4.err
ls -l /root/work/a4.prn
tail -c 60 /root/work/a4.prn | xxd
echo "=== page start (offset 500) ==="
dd if=/root/work/a4.prn bs=1 skip=560 count=200 2>/dev/null | xxd
