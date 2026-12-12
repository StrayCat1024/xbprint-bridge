p = '/root/hplip/prnt/hpcups/Mode10.cpp'
s = open(p).read()
if 'g_trace_cur' in s:
    print('already')
else:
    s = s.replace('#include "Mode10.h"', '#include "Mode10.h"\n#include <stdio.h>\nstatic int g_trace_row = 0;\nstatic int g_trace_cur = 0;', 1)
    old = '*compressedDataPtr++ = CMDByte;'
    new = 'fprintf(stderr, "T %d %d %d %d %d %d\\n", g_trace_cur, (int)(compressedDataPtr - compressedDataStart), CMDByte, (int)seedRowPixelCopyCount, replacementCount, (int)pixelSource);\n            *compressedDataPtr++ = CMDByte;'
    s = s.replace(old, new)
    s = s.replace('memcpy (SeedRow, input->rasterdata[myplane], originalsize);',
                  'memcpy (SeedRow, input->rasterdata[myplane], originalsize);\n    g_trace_cur = g_trace_row++;')
    open(p, 'w').write(s)
    print('patched', s.count('g_trace_cur'))
