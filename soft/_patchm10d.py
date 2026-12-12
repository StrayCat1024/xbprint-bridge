p = '/root/hplip/prnt/hpcups/Mode10.cpp'
s = open(p).read()
if 'fprintf(stderr, "P ' not in s:
    anchor = 'CMDByte = eLiteral;'
    add = ('if (g_trace_cur == 461 && curPixel >= 440 && curPixel <= 450) '
           'fprintf(stderr, "P %d cur=%06x %06x %06x seed=%06x %06x %06x\\n", (int)curPixel, '
           '(unsigned)getPixel(curRowPtr, curPixel), (unsigned)getPixel(curRowPtr, curPixel+1), (unsigned)getPixel(curRowPtr, curPixel+2), '
           '(unsigned)getPixel(seedRowPtr, curPixel), (unsigned)getPixel(seedRowPtr, curPixel+1), (unsigned)getPixel(seedRowPtr, curPixel+2));\n            ')
    # 只替换第一次出现（literal 分支）
    s = s.replace(anchor, add + anchor, 1)
    open(p,'w').write(s)
    print('ok')
else:
    print('already')
