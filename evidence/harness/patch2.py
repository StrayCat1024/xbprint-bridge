
p='/root/hplip/prnt/hpcups/Mode10.cpp'
s=open(p).read()
old='''                while ((cachePixel != (nextPixel = getPixel (curRowPtr, curPixel+1))) &&
                       (cachePixel != getPixel (seedRowPtr, curPixel)));'''
assert old in s, "pattern not found"
new='''                while ((g_trace_cur == g_trace_want && fprintf(stderr, "L cp=%d cache=%06x next=%06x seed=%06x\\n", (int)curPixel, (unsigned)cachePixel, (unsigned)nextPixel, (unsigned)getPixel(seedRowPtr, curPixel))) ||
                       ((cachePixel != (nextPixel = getPixel (curRowPtr, curPixel+1))) &&
                       (cachePixel != getPixel (seedRowPtr, curPixel))));'''
s=s.replace(old,new)
open(p,'w').write(s)
print("ok")
