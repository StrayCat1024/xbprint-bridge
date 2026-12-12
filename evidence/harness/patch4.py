
p='/root/hplip/prnt/hpcups/Mode10.cpp'
s=open(p).read()
s=s.replace('''        for (int z = 440; z < 452; z++)
            fprintf(stderr, "D %d cur=%06x seed=%06x\\n", z, (unsigned)getPixel(curRowPtr, z), (unsigned)getPixel(seedRowPtr, z));''',
'''        for (int z = 0; z < 6; z++)
            fprintf(stderr, "D head %d cur=%06x seed=%06x\\n", z, (unsigned)getPixel(curRowPtr, z), (unsigned)getPixel(seedRowPtr, z));
        fprintf(stderr, "D raw444 cur=%02x%02x%02x seed=%02x%02x%02x\\n", curRowPtr[444*3], curRowPtr[444*3+1], curRowPtr[444*3+2], seedRowPtr[444*3], seedRowPtr[444*3+1], seedRowPtr[444*3+2]);
        fprintf(stderr, "D rowsizes rastersize=%u originalsize=%u\\n", (unsigned)input->rastersize[myplane], (unsigned)originalsize);''')
open(p,'w').write(s)
print("ok")
