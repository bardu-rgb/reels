import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageFont
from model import *
S=1000 # px/m
def catm(P,n=24):
    P=np.array(P,float);P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);o=[]
    for i in range(1,len(P)-2):
        for t in np.linspace(0,1,n,endpoint=False):
            a,b,c,d=P[i-1:i+3];o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[P[-2]])
def draw(fn,W,Hh,x0,z0,lines,w=5):
    k=2;im=Image.new('L',(int(W*S*k),int(Hh*S*k)),255);d=ImageDraw.Draw(im)
    for P in lines:
        q=[((x-x0)*S*k,(Hh-(z-z0))*S*k) for x,z in P];d.line(q,fill=0,width=w*k,joint='curve')
    im=im.resize((int(W*S),int(Hh*S)),Image.LANCZOS).filter(ImageFilter.GaussianBlur(.7));im.save(fn)
fd=[(1.60,.95),(1.485,.93),(1.435,.80),(1.425,.55),(1.44,.36),(1.47,.262)]
bp=[(2.655,.97),(2.66,.80),(2.645,.5),(2.62,.262)]
rd=[(3.60,1.01),(3.57,.93),(3.48,.80),(3.335,.655),(3.235,.50),(3.17,.36),(3.10,.262)]
sill=[(1.47,.262),(3.10,.262)]
fb=[(.62,.655),(.56,.60),(.50,.545)]
rb=[(4.36,.80),(4.25,.745),(4.12,.70),(4.03,.62)]
fuel=curve([(3.80,.90),(3.98,.91),(3.97,.765),(3.80,.755)])
fuel=np.vstack([fuel,fuel[:1]])
draw('side.png',4.8,1.45,0,0,[catm(fd),catm(bp),catm(rd),sill,catm(fb),catm(rb)])
# rear: trunk outline (y,z)
tr=[(.0,.62),(.46,.62),(.545,.65),(.60,.74),(.615,.80),(.612,1.02)]
draw('rear.png',1.0,1.45,0,0,[catm(tr),[(0,.42),(.30,.42)]])
# twill
n=256;t=4;y,x=np.mgrid[0:n,0:n]/n*t;i=np.floor(x).astype(int);j=np.floor(y).astype(int)
over=((i+j)%4<2)
u=np.where(over,x%1,y%1)-.5;l=np.where(over,y%1,x%1)
hgt=np.sqrt(np.clip(1-(u*1.9)**2,0,1));
rng=np.random.default_rng(1);fib=rng.normal(size=(n,));f2=np.where(over,fib[(x/t*n).astype(int)%n],fib[(y/t*n).astype(int)%n])
Image.fromarray((np.clip(hgt*.85+.03*f2,0,1)*255).astype('u1')).save('tw_h.png')
Image.fromarray(np.where(over,255,30).astype('u1')).filter(ImageFilter.GaussianBlur(1)).save('tw_m.png')
# roundel
k=1024;im=Image.new('RGB',(k,k),(4,4,5));d=ImageDraw.Draw(im)
d.ellipse((6,6,k-6,k-6),fill=(150,150,155));d.ellipse((30,30,k-30,k-30),fill=(6,6,7));d.ellipse((222,222,k-222,k-222),fill=(170,170,175))
c=(240,240,k-240,k-240);d.pieslice(c,0,90,fill=(12,70,150));d.pieslice(c,180,270,fill=(12,70,150));d.pieslice(c,90,180,fill=(215,215,220));d.pieslice(c,270,360,fill=(215,215,220));im.save('rnd.png')
