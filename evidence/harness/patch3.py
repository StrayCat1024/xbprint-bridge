
p='/root/hplip/prnt/hpcups/Mode10.cpp'
s=open(p).read()
# revert patch2
new='''                while ((g_trace_cur == g_trace_want && fprintf(stderr, "L cp=%d cache=%06x next=%06x seed=%06x\\n", (int)curPixel, (unsigned)cachePixel, (unsigned)nextPixel, (unsigned)getPixel(seedRowPtr, curPixel))) ||
                       ((cachePixel != (nextPixel = getPixel (curRowPtr, curPixel+1))) &&
                       (cachePixel != getPixel (seedRowPtr, curPixel))));'''
old='''                while ((cachePixel != (nextPixel = getPixel (curRowPtr, curPixel+1))) &&
                       (cachePixel != getPixel (seedRowPtr, curPixel)));'''
s=s.replace(new,old)
# add a row-start dump
anchor='''    unsigned int curPixel = 0;
    unsigned int seedRowPixelCopyCount;'''
assert anchor in s
add='''    if (g_trace_cur == g_trace_want) {
        for (int z = 440; z < 452; z++)
            fprintf(stderr, "D %d cur=%06x seed=%06x\\n", z, (unsigned)getPixel(curRowPtr, z), (unsigned)getPixel(seedRowPtr, z));
    }
''' + anchor
s=s.replace(anchor, add)
open(p,'w').write(s)
print("patched")
