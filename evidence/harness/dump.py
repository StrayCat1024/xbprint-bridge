
import sys
W=2410; RS=W*3
f=open(r'C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2\rows.raw','rb')
def row(i):
    f.seek(i*RS); d=f.read(RS)
    return [ (d[3*x]<<16)|(d[3*x+1]<<8)|d[3*x+2] for x in range(W)]
c=row(462); s=row(461)
for x in range(440,452):
    print(x, '%06x'%c[x], '%06x'%s[x], 'EQ' if c[x]==s[x] else '')
