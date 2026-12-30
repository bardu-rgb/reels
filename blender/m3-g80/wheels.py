import numpy as np, sys
from skimage.measure import marching_cubes
from model import smax,smin,ss,F
def grid(b,h):
    a=[np.arange(b[i],b[i+1]+h,h,dtype=F) for i in(0,2,4)]
    return a,a[0][:,None,None],a[1][None,:,None],a[2][None,None,:]
def pol(x,z):return np.hypot(x,z),np.arctan2(z,x)
def rim(x,y,z):
    r,t=pol(x,z)
    bar=smax(np.abs(r-.2555+.010*(1-ss(-.02,.06,np.abs(y))))-.005,np.abs(y)-.126,.004)
    lip=smax(np.abs(r-.2665)-.0080,np.abs(y-.121)-.0095,.004)
    f=.110-.040*(1-np.clip(r/.258,0,1))**1.4
    n=10;s=2*np.pi/n;a=(t+s/2)%s-s/2
    u=r*np.cos(a);v=np.abs(r*np.sin(a))
    k=np.clip((u-.060)/.200,0,1)
    d=np.abs(v-(.0035+.0300*k**.85))-(.0088-.0022*k)
    dep=smax(y-f+.35*np.maximum(d+.006,0),f-.030-.012*(1-k)-y,.004)
    sp=smax(smax(d,dep,.005),np.maximum(r-.261,.04-r),.004)
    hub=smax(r-.070,np.abs(y-.045)-.037,.012)
    s5=2*np.pi/5;b=(t+s5/2)%s5-s5/2
    hub=smax(hub,-np.maximum(np.hypot(r*np.cos(b)-.0525,r*np.sin(b))-.0105,.062-y),.003)
    cap=smax(r-.031,np.abs(y-.075)-.012,.004)
    q=smin(sp,hub,.008);q=np.minimum(q,cap)
    return smin(smin(q,lip,.005),bar,.004)
def lugs(x,y,z):
    r,t=pol(x,z);s5=2*np.pi/5;b=(t+s5/2)%s5-s5/2
    return smax(np.hypot(r*np.cos(b)-.0525,r*np.sin(b))-.0082,np.abs(y-.062)-.010,.003)
def tyre(x,y,z):
    r,t=pol(x,z);ay=np.abs(y)
    q=smax(r-.338+.25*np.maximum(ay-.10,0)**1.6,ay-(.139+.004*np.cos((r-.305)*45)),.028)
    q=smax(q,.262-r,.008)
    for g in(.022,.066):q=smax(q,-np.maximum(np.abs(ay-g)-.005,.330-r),.003)
    lat=np.abs(((t*.338+.25*ay)/.034)%1-.5)*.034-.0022
    q=smax(q,-np.maximum(np.maximum(lat,.074-ay),.332-r),.002)
    ring=np.maximum(np.abs(r-.287)-.0012,ay-9);q=smax(q,-np.maximum(ring,.1405-ay),.002)
    return q
def disc(x,y,z):
    r,t=pol(x,z);q=np.maximum(np.maximum(r-.200,.105-r),np.abs(y-.005)-.016)
    n=36;s=2*np.pi/n
    for i,rr in enumerate((.130,.150,.170,.188)):
        b=(t+i*.045+s/2)%s-s/2;q=np.maximum(q,-(np.hypot(r*np.cos(b)-rr,r*np.sin(b))-.0038))
    return q
def bell(x,y,z):
    r,t=pol(x,z);return smax(np.maximum(r-.108,-9+r),np.abs(y-.018)-.022,.006)
def cal(x,y,z):
    r,t=pol(x,z);a=np.abs((t-np.pi+0.15+np.pi)%(2*np.pi)-np.pi)*.17-.128
    q=smax(smax(np.abs(r-.168)-.046,a,.03),np.abs(y-.020)-.046,.016)
    return smax(q,-smax(smax(np.abs(r-.150)-.02,a+.095,.02),.058-y,.004),.004)
P=dict(rim=(rim,(-.285,.285,-.14,.14,-.285,.285),1),tyre=(tyre,(-.345,.345,-.15,.15,-.345,.345),1.15),disc=(disc,(-.21,.21,-.02,.03,-.21,.21),.9),bell=(bell,(-.12,.12,-.01,.05,-.12,.12),1.2),cal=(cal,(-.23,.0,-.04,.08,-.2,.2),1),lugs=(lugs,(-.07,.07,.045,.08,-.07,.07),.6))
def go(n):
    f,b,k=P[n];h=float(sys.argv[1])*k;(xs,ys,zs),x,y,z=grid(b,h);V=np.pad(np.broadcast_to(f(x,y,z),(len(xs),len(ys),len(zs))),1,constant_values=.01)
    v,fa,_,_=marching_cubes(V,0);v=(v-1)*h+[xs[0],ys[0],zs[0]];np.savez(f'm/w_{n}.npz',v=v.astype(F),f=fa[:,::-1].astype(np.int32));print(n,len(v))
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(4) as p:p.map(go,P)
