
p='/root/hplip/prnt/hpcups/Mode10.cpp'
s=open(p).read()
old='''                unsigned short compressedPixel = ShortDelta (getPixel (curRowPtr, curPixel - replacementCount),
                                                             getPixel (seedRowPtr, curPixel - replacementCount));'''
assert old in s
new='''                unsigned short compressedPixel = ShortDelta (getPixel (curRowPtr, curPixel - replacementCount),
                                                             getPixel (seedRowPtr, curPixel - replacementCount));
                if (g_trace_cur == g_trace_want) fprintf(stderr, "P up=%d idx=%d cur=%06x seed=%06x d=%04x\\n", upwardPixelCount, (int)(curPixel - replacementCount), (unsigned)getPixel(curRowPtr, curPixel - replacementCount), (unsigned)getPixel(seedRowPtr, curPixel - replacementCount), (unsigned)compressedPixel);'''
s=s.replace(old,new)
open(p,'w').write(s)
print("ok")
