
p='/root/hplip/prnt/hpcups/Mode10.cpp'
s=open(p).read()
old='''    dr = GetRed (lastPixel) - GetRed (lastUpperPixel);
    dg = GetGreen (lastPixel) - GetGreen (lastUpperPixel);
    db = GetBlue (lastPixel) - GetBlue (lastUpperPixel);'''
assert old in s
new=old+'''
    if (g_trace_cur == g_trace_want && g_sd_dbg) fprintf(stderr, "S last=%08x upper=%08x dr=%d dg=%d db=%d r=%d/%d g=%d/%d b=%d/%d\\n", (unsigned)lastPixel, (unsigned)lastUpperPixel, dr, dg, db, GetRed(lastPixel), GetRed(lastUpperPixel), GetGreen(lastPixel), GetGreen(lastUpperPixel), GetBlue(lastPixel), GetBlue(lastUpperPixel));'''
s=s.replace(old,new)
s=s.replace('int g_trace_want = -1;','int g_trace_want = -1;\nint g_sd_dbg = 0;')
open(p,'w').write(s)
print("ok")
