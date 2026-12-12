p = '/root/hplip/prnt/hpcups/Mode10.cpp'
s = open(p).read()
if 'g_trace_cur, (int)curPixel' not in s:
    s = s.replace('"T %d %d %d %d %d %d\\n", g_trace_cur,', '"T %d %d %d %d %d %d %d\\n", g_trace_cur, (int)curPixel,')
    open(p,'w').write(s)
    print('ok')
else:
    print('already')
