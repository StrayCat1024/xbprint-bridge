
import re,io
p='/root/hplip/prnt/hpcups/Mode10.cpp'
s=open(p).read()
# remove existing debug prints
s=re.sub(r'\n *if \(g_trace_cur == 461 && curPixel >= 440 && curPixel <= 450\)[^\n]*\n','\n',s)
s=re.sub(r'\n *if \(g_trace_cur == 461\) fprintf\(stderr, "T [^\n]*\n','\n',s)
s=s.replace('static int g_trace_cur = 0;','static int g_trace_cur = 0;\nint g_trace_want = -1;')
s=s.replace('        // Write out compressed data next.\n        if (eLiteral == CMDByte)',
 '        if (g_trace_cur == g_trace_want) fprintf(stderr, "T row=%d cp=%d off=%d cmd=%d sc=%d rc=%d src=%d\\n", g_trace_cur, (int)curPixel, (int)(compressedDataPtr - compressedDataStart), (int)CMDByte, (int)seedRowPixelCopyCount, replacementCount, (int)pixelSource);\n        // Write out compressed data next.\n        if (eLiteral == CMDByte)')
s=s.replace('static int g_trace_cur','static int g_trace_cur')
open(p,'w').write(s)
print(s[s.find('Write out compressed')-260:s.find('Write out compressed')+120])
