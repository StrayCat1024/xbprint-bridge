p = '/root/hplip/prnt/hpcups/Mode10.cpp'
s = open(p).read()
if 'g_trace_cur == 461' not in s:
    s = s.replace('fprintf(stderr, "T %d', 'if (g_trace_cur == 461) fprintf(stderr, "T %d')
    open(p, 'w').write(s)
    print('ok')
else:
    print('already')
