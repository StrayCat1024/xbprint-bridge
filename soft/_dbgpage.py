import sys;sys.path.insert(0,'.')
import pcl3gui as P
W=2410
rows=[bytearray(b'\xff'*(W*3)) for _ in range(3)]+[bytearray(bytes((i%256,10,20))*W) for i in range(2)]+[bytearray(b'\xff'*(W*3))]
p=P.page_bytes_rgb(rows,W,dpi=300)
pos=p.find(b'\x1b*p'); j=p.index(b'Y',pos)+1
print('j',j,p[j:j+4])
k=p.index(b'V',j)
print('k',k,'seg',p[j+3:k])
j2=p.index(b'W',k+1)
print('j2',j2,'num',p[k+1:j2])
