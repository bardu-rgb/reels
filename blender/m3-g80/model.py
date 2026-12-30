import numpy as np, sys, time
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from skimage.measure import marching_cubes
from multiprocessing import Pool
F=np.float32
def tab(pts,s=.03,lo=-.6,hi=5.4):
    p=np.array(pts,float);g=np.arange(lo,hi,.001)
    v=PchipInterpolator(p[:,0],p[:,1],extrapolate=False)(np.clip(g,p[0,0],p[-1,0]))
    v=gaussian_filter1d(v,s/.001,mode='nearest').astype(F)
    return lambda x:np.interp(x,g,v).astype(F)
def smax(a,b,k):
    h=np.clip(.5+.5*(a-b)/k,0,1);return b+(a-b)*h+k*h*(1-h)
def smin(a,b,k):return -smax(-a,-b,k)
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def poly(P,X,Y,r=0):
    P=np.array(P,float);d=None;s=None
    X,Y=np.broadcast_arrays(X,Y);X=X.astype(F);Y=Y.astype(F)
    d=np.full(X.shape,1e9,F);ins=np.zeros(X.shape,bool)
    for i in range(len(P)):
        a=P[i-1];b=P[i];e=b-a;t=np.clip(((X-a[0])*e[0]+(Y-a[1])*e[1])/(e@e),0,1)
        d=np.minimum(d,(X-a[0]-t*e[0])**2+(Y-a[1]-t*e[1])**2)
        c=((a[1]>Y)!=(b[1]>Y))
        if e[1]!=0: ins^=c&(X<e[0]*(Y-a[1])/e[1]+a[0])
    d=np.sqrt(d);return np.where(ins,-d,d)-r
def line(P,X,Y):
    P=np.array(P,float);X,Y=np.broadcast_arrays(X,Y);d=np.full(X.shape,1e9,F)
    for a,b in zip(P[:-1],P[1:]):
        e=b-a;t=np.clip(((X-a[0])*e[0]+(Y-a[1])*e[1])/(e@e),0,1)
        d=np.minimum(d,(X-a[0]-t*e[0])**2+(Y-a[1]-t*e[1])**2)
    return np.sqrt(d).astype(F)
def curve(P,n=60):
    P=np.array(P,float)
    for _ in range(3):
        q=[];N=len(P)
        for i in range(N):
            a,b=P[i],P[(i+1)%N];q+=[a*.75+b*.25,a*.25+b*.75]
        P=np.array(q)
    return P
def corner(P,d=.03):
    P=np.array(P,float);o=[]
    for i in range(len(P)):
        a,b,c=P[i-1],P[i],P[(i+1)%len(P)]
        for q in(a,c):
            l=np.linalg.norm(q-b);o.append(b+(q-b)/l*min(d,l*.45))
    # order: each corner gives entry, exit ; quadratic bezier between
    r=[]
    for i in range(len(P)):
        e,x=o[2*i],o[2*i+1]
        for t in np.linspace(0,1,7):r.append(e*(1-t)**2+2*P[i]*t*(1-t)+x*t*t)
    return np.array(r)
AF,AR=.83,3.687;RT=.338
Pp=tab([(0,.86),(.3,.892),(.83,.908),(1.4,.880),(2.3,.874),(3,.882),(3.69,.908),(4.3,.895),(4.8,.86)],.08)
Sz=tab([(0,-.07),(.15,-.05),(.25,-.030),(.36,-.008),(.42,-.012),(.5,-.012),(.62,-.004),(.75,0),(.835,0),(.86,-.004),(.95,-.045),(1.05,-.10),(1.2,-.2)],.012)
H=tab([(0,.785),(.1,.815),(.3,.862),(.6,.915),(1,.972),(1.4,1.012),(2.5,1.02),(3.3,1.055),(4,1.092),(4.4,1.108),(4.72,1.125),(5,1.12)],.05)
Cr=tab([(0,.11),(.3,.10),(1,.085),(2,.075),(3.3,.075),(4.4,.055),(5,.05)],.1)
Pf=tab([(-.2,.0),(0,0),(.2,.006),(.35,.022),(.5,.062),(.62,.115),(.74,.20),(.83,.32),(.9,.50),(.95,.78),(1.1,1.2)],.03)
Zf=tab([(0,.11),(.1,.075),(.2,.035),(.3,.012),(.45,0),(.65,.0),(.74,.010),(.82,.05),(.9,.13),(1.1,.4)],.02)
Pr=tab([(-.2,.0),(0,0),(.4,.02),(.6,.052),(.74,.115),(.84,.21),(.91,.38),(.95,.60),(1.1,1.)],.03)
Zr_=tab([(0,.24),(.1,.19),(.2,.12),(.3,.05),(.42,.006),(.52,0),(.62,.004),(.68,.030),(.74,.055),(.9,.064),(1.02,.058),(1.1,.040),(1.2,.03)],.012)
Q=tab([(1.2,.77),(1.6,.79),(2.1,.80),(2.8,.80),(3.4,.775),(4,.705),(4.4,.64)],.08)
R=tab([(1,1.36),(1.9,1.405),(2.3,1.428),(2.55,1.433),(2.9,1.427),(3.3,1.402),(3.8,1.345),(4.4,1.25)],.08)
def Xf(y,z):
    return Pf(y)+Zf(z)-.014*(1-ss(.33,.37,y))*ss(.20,.27,z)
def Xr(y,z): return 4.794-Pr(y)-Zr_(z)
def Zt(x,y):
    h=H(x)-Cr(x)*np.abs(y/.85)**2.3
    hood=(1-ss(1.25,1.45,x))*ss(.03,.22,x)
    yr=.285+.17*np.clip((x-.05)/1.3,0,1)
    h=h+hood*(.021*np.exp(-np.sqrt((y-yr)**2+.004**2)/.05))
    pan=ss(yr-.05,yr-.075,y)*ss(.07,.095,y)*ss(.38,.44,x)*(1-ss(.92,1.0,x))
    h=h-.009*pan
    h=h+.012*np.exp(-np.sqrt((y-.80)**2+.01**2)/.06)*(1-ss(1.3,1.6,x))
    return h
def Ys(x,z):
    y=Pp(x)+Sz(z)
    zf=ss(.10,.45,z)*(1-ss(.735,.86,z))
    y=y+.046*np.exp(-(np.abs(x-AF)/.455)**4)*zf
    zr=ss(.10,.42,z)*(1-ss(.80,.935,z))
    y=y+.048*np.exp(-(np.abs(x-AR+.02)/.54)**4)*zr
    door=ss(1.35,1.6,x)*(1-ss(2.9,3.25,x))
    y=y-.013*door*np.exp(-((z-.50-.02*(x-2.3))/.09)**2)
    return y
def body(x,y,z):
    ay=np.abs(y)
    a=smax(ay-Ys(x,z),(z-Zt(x,ay))*.97,.075)
    a=smax(a,Xf(ay,z)-x,.055)
    a=smax(a,x-Xr(ay,z),.035)
    return smax(a,.165-z,.02)
def house(x,y,z):
    ay=np.abs(y);dz=z-.98
    side=(ay-(Q(x)-.40*dz-.30*np.maximum(dz,0)**2))*.92
    roof=z-(R(x)-.045*(ay/.6)**2-.007*np.exp(-(ay/.24)**6))
    ws=(z-(1.015+(x-1.41-.17*(ay/.7)**2)*.515))*.89
    rg=(z-(1.095+(4.20-.13*(ay/.65)**2-x)*.375))*.936
    a=smax(roof,ws,.07);a=smax(a,rg,.14);a=smax(a,side,.075)
    return smax(a,.9-z,.02)
def car(x,y,z): return smin(body(x,y,z),house(x,y,z),.022)
def arch(x,z,r=.372):
    a=np.sqrt((x-AF)**2+(z-RT-.004)**2)-r;b=np.sqrt((x-AR)**2+(z-RT-.004)**2)-r-.004
    return np.minimum(a,b)
# --- masks
KID=corner([(.036,.768),(.258,.782),(.326,.66),(.305,.45),(.225,.272),(.070,.272),(.034,.35)],.045)
INT=corner([(.362,.222),(.392,.33),(.455,.418),(.715,.425),(.800,.335),(.775,.222)],.022)
INS=corner([(.338,.195),(.358,.36),(.425,.462),(.70,.475),(.846,.545),(.850,.40),(.822,.195)],.035)
RIN=corner([(-.7,.64),(.44,.64),(.545,.67),(.62,.70),(.74,.70),(.78,.60),(.70,.475),(-.7,.475)],.03)
RVE=corner([(.800,.40),(.800,.60),(.835,.63),(.850,.40)],.012)
CUR=[(.868,.235),(.893,.245),(.915,.44),(.905,.545),(.885,.50),(.862,.34)]
HL=curve([(.385,.672),(.44,.655),(.52,.626),(.66,.622),(.78,.645),(.862,.700),(.905,.752),(.87,.762),(.76,.746),(.60,.722),(.46,.708)])
TL=curve([(.40,.905),(.42,.955),(.60,.962),(.78,.958),(.92,.930),(.97,.88),(.94,.80),(.84,.775),(.74,.79),(.70,.83),(.60,.862),(.46,.868)])
SW=curve([(1.60,.952),(1.78,1.055),(2.0,1.185),(2.24,1.315),(2.42,1.366),(2.75,1.378),(3.08,1.358),(3.36,1.295),(3.58,1.205),(3.735,1.115),(3.70,1.06),(3.585,1.018),(3.40,.995),(2.6,.968),(1.9,.952)])
DIF=[(.0,.10),(.0,.40),(.36,.40),(.40,.385),(.70,.385),(.79,.33),(.84,.20),(.84,.10)]
def g2(f):return f
def m_ws(x,y):
    ay=np.abs(y);b=.17*(ay/.7)**2
    m=smax(1.435+b-x,x-(2.055+b*.55),.06)
    return smax(m,ay-(.735-.155*np.clip((x-1.5)/.6,0,1.2)),.06)
def m_rg(x,y):
    ay=np.abs(y);b=.13*(ay/.65)**2
    m=smax(3.50-b*.4-x,x-(4.13-b),.06)
    return smax(m,ay-(.565+.075*np.clip((x-3.5)/.6,0,1.2)),.07)
def m_hood(x,y): # carbon hood panel in plan
    ay=np.abs(y)
    m=smax(.055+Pf(ay)*.9-x,x-(1.40+.17*(ay/.7)**2),.03)
    return smax(m,ay-(.60+.13*ss(.3,1.3,x)),.05)
def cut(a,b,k=.006): return smax(a,-b,k)
def cap(a,b,k=.006): return smax(a,b,k)
VENT=[(.70,.17),(.82,.155),(1.04,.20),(1.10,.34),(1.02,.355),(.80,.29)]
def inset(c,m,d,k=.018): return smax(c,-np.maximum(m,-(c+d)),k)
def paint0(x,y,z):
    ay=np.abs(y);c=car(x,y,z)
    c=np.where(x<.8,inset(c,np.maximum(poly(INS,ay,z),x-.7),.026),c)
    c=np.where(x>4.2,inset(c,poly(RIN,ay,z),.020,.012),c)
    c=cut(c,smax(arch(x,z),.50-ay,.02),.008)
    return c
def holes(c,x,y,z):
    ay=np.abs(y)
    fr=x-1.0; rr=3.9-x
    kid=poly(KID,ay,z);c=cut(c,np.maximum(kid,x-.32),.008)
    it=poly(INT,ay,z);c=cut(c,np.maximum(it,x-.6),.010)
    cu=poly(CUR,ay,z);c=cut(c,np.maximum(cu,fr),.005)
    hl=poly(HL,ay,z);c=cut(c,np.maximum(hl,fr),.004)
    tl=poly(TL,ay,z);c=cut(c,np.maximum(tl,rr),.004)
    rv=poly(RVE,ay,z);c=np.where(x>4.1,cut(c,rv,.005),c)
    df=poly(DIF,ay,z);c=cut(c,np.maximum(df,4.13-x),.006)
    return c
def sidecut(c,x,y,z,off=.014):
    ay=np.abs(y)
    sw=poly(SW,x,z,off);c=cut(c,np.maximum(sw,.45-ay),.004)
    c=cut(c,np.maximum(m_ws(x,y),.93-z),.004)
    c=cut(c,np.maximum(m_rg(x,y),.93-z),.004)
    gl=poly([(1.265,.60),(1.30,.775),(1.335,.785),(1.325,.62)],x,z,.004);c=cut(c,np.maximum(gl,.80-ay),.004)
    c=cut(c,np.maximum(z-.225+0*x,np.maximum(1.15-x,x-3.36)),.006)
    return c
def f_shell(x,y,z):
    c=sidecut(holes(paint0(x,y,z),x,y,z),x,y,z)
    # plate recess rear
    pl=np.maximum(np.maximum(np.abs(y)-.275,np.abs(z-.755)-.068),4.735-.022-x) 
    return cut(c,pl,.012)
def roofmask(x,y):
    ay=np.abs(y);b=.17*(ay/.7)**2
    m=smax(2.075+b*.55-x,x-(3.47-.05*(ay/.6)**2),.05)
    return smax(m,ay-.535+.02*ss(2.8,3.5,x),.05)
def f_ins(x,y,z):
    return smax(f_shell(x,y,z)+.0005,np.maximum(poly(INS,np.abs(y),z)+.0045,x-.62),.003)
def f_paint(x,y,z):
    c=f_shell(x,y,z)
    c=np.where(x<.8,cut(c,np.maximum(poly(INS,np.abs(y),z)-.0005,x-.62),.003),c)
    c=cut(c,np.maximum(m_hood(x,y)-.0025,np.maximum(.55-z,1.18-z-9)),.003) if 1 else c
    c=cut(c,np.maximum(roofmask(x,y)-.0025,1.2-z),.003)
    return c
def f_hood(x,y,z):
    c=f_shell(x,y,z);c=smax(c+.0005,np.maximum(m_hood(x,y)+.0025,.62-z),.005)
    v=poly(VENT,x,np.abs(y))
    v=np.maximum(v,.5-z);return cut(c,np.maximum(v,-(car(x,y,z)+.06)),.008)
def f_ventfins(x,y,z):
    ay=np.abs(y);v=poly(VENT,x,ay)
    c=car(x,y,z);u=(x*.94+ay*.34)
    fin=np.abs(((u+.35*(c+.012))/.052)%1-.5)*.052-.007
    return np.maximum(np.maximum(v,np.abs(c+.022)-.018),fin)
def f_roof(x,y,z):
    return smax(car(x,y,z)+.0005,np.maximum(roofmask(x,y)+.0025,1.2-z),.004)
def f_glass(x,y,z):
    ay=np.abs(y);c=car(x,y,z)+.005
    sw=poly(SW,x,z);bp=np.abs(x-2.69-.16*(z-1.0))-.050;qp=np.abs(x-3.405+.12*(z-1.))-.014
    s=np.maximum(np.maximum(sw,-np.minimum(bp,qp)),.45-ay)
    w=np.minimum(m_ws(x,y),m_rg(x,y));w=np.maximum(w+.004,.94-z)
    return np.maximum(c,np.minimum(s,w))
def f_trim(x,y,z):
    ay=np.abs(y);c=car(x,y,z)+.0025
    sw=poly(SW,x,z);bp=np.abs(x-2.69-.16*(z-1.0))-.047;qp=np.abs(x-3.405+.12*(z-1.))-.011
    ring=np.maximum(sw-.0125,-(sw+.002));s=np.minimum(ring,np.maximum(sw,np.minimum(bp,qp)))
    s=np.maximum(s,.45-ay)
    w=np.minimum(m_ws(x,y),m_rg(x,y));w=np.maximum(np.maximum(w,-(w+.03)),.94-z)
    return np.maximum(c,np.minimum(s,w))
def f_core(x,y,z): # inner black body
    ay=np.abs(y);c=car(x,y,z)
    c=np.where(x<1.,c+.075,c+.05)
    c=np.maximum(c,-(np.maximum(arch(x,z)-.004,.52-ay)));return np.maximum(c,z-.93)
def f_liner(x,y,z): # wheel wells
    ay=np.abs(y);a=arch(x,z)
    return np.maximum(np.maximum(np.maximum(a-.03,-a),car(x,y,z)+.012),np.maximum(.45-ay,.2-z))
def f_slats(x,y,z):
    ay=np.abs(y);kid=poly(KID,ay,z);d=x-(Xf(ay,z)+.032)
    p=.0555;zz=((z-.275)/p)%1
    s=np.minimum(np.abs(zz-.38)*p-.0065,np.abs(zz-.66)*p-.0045)
    b=np.maximum(s-.12*np.abs(d)*0,np.abs(d)-.022)
    return np.maximum(b,kid-.002)
def f_kframe(x,y,z):
    ay=np.abs(y);kid=poly(KID,ay,z);c=car(x,y,z)
    r=smax(np.abs(kid+.004)-.0085,np.maximum(c-.005,-(c+.05)),.004)
    it=poly(INT,ay,z);r2=np.maximum(np.abs(it+.004)-.006,np.maximum(c-.001,-(c+.075)))
    # intake blade
    bl=np.maximum(np.abs((ay-.60)*.80-(z-.32)*.60)-.007,np.maximum(it,np.maximum(c+.012,-(c+.10))))
    bl=np.minimum(bl,np.maximum(np.abs(z-.318)-.005,np.maximum(it,np.maximum(c+.045,-(c+.08)))))
    return np.where(x<.75,np.minimum(r,bl),1)
def f_hlbase(x,y,z):
    ay=np.abs(y);hl=poly(HL,ay,z);c=car(x,y,z)
    r=np.maximum(np.maximum(hl-.001,-(hl+.007)),np.maximum(c+.003,-(c+.07)))
    f=np.maximum(hl,np.maximum(np.abs(c+.058)-.012,0*x-1))
    # inner step shelf
    st=np.maximum(np.maximum(hl,np.abs(z-.652-.16*np.maximum(ay-.6,0))-.004),np.maximum(c+.018,-(c+.06)))
    return np.where(x<.95,np.minimum(np.minimum(r,f),st),1)
D1=[(.475,.688),(.505,.655),(.575,.648),(.618,.700)]
D2=[(.655,.700),(.675,.660),(.755,.672),(.812,.728)]
def f_drl(x,y,z):
    ay=np.abs(y);c=car(x,y,z);d=np.minimum(line(D1,ay,z),line(D2,ay,z))-.0062
    return np.where(x<.95,np.maximum(d,np.abs(c+.026)-.010),1)
def f_lens(x,y,z):
    ay=np.abs(y);c=car(x,y,z)
    d=np.minimum(np.hypot(ay-.555,z-.681),np.hypot(ay-.735,z-.703))-.017
    return np.where(x<.95,np.maximum(d,np.abs(c+.036)-.012),1)
def f_tlbase(x,y,z):
    ay=np.abs(y);c=car(x,y,z);tl=poly(TL,ay,z)
    r=np.maximum(tl-.001,np.maximum(np.abs(c+.035)-.010,-1+0*x))
    r=np.minimum(r,np.maximum(np.maximum(tl-.001,-(tl+.007)),np.maximum(c+.002,-(c+.04))))
    return np.where(x>3.9,r,1)
T1=[(.455,.925),(.60,.932),(.78,.928),(.885,.905),(.925,.868),(.905,.825),(.84,.808),(.765,.818),(.735,.850)]
T2=[(.475,.895),(.62,.900),(.78,.894),(.86,.876),(.875,.855),(.845,.842),(.79,.852)]
def f_tl(x,y,z):
    ay=np.abs(y);c=car(x,y,z);d=np.minimum(line(T1,ay,z)-.0065,line(T2,ay,z)-.0045)
    return np.where(x>3.9,np.maximum(d,np.abs(c+.016)-.008),1)
def f_diff(x,y,z):
    ay=np.abs(y);c=car(x,y,z);df=poly(DIF,ay,z)
    c=smax(c,.135-z,.01)
    ex=np.minimum(np.hypot(ay-.455,z-.285),np.hypot(ay-.590,z-.285))-.064
    r=cut(np.maximum(c-.002,df+.003),np.maximum(ex,4.3-x),.006)
    # tunnel + fins
    tun=np.maximum(np.maximum(ay-.345,z-(.325)),4.25-x+0*z);r=cut(r,np.maximum(tun,-(c+.16)),.01)
    sl=np.clip((x-4.25)/.5,0,1)
    fin=np.minimum(np.minimum(np.abs(ay-.10)-.006,np.abs(ay-.215)-.006),np.abs(ay-.325)-.006)
    fz=np.maximum(np.maximum(.105-z,z-.33),np.maximum(4.25-x,x-(Xr(ay,.30)-.02+.12*(.30-z))))
    r=np.minimum(r,np.maximum(fin,fz))
    r=np.minimum(r,np.maximum(np.maximum(.327-z,z-.345),np.maximum(ay-.35,np.maximum(4.25-x,c+.03))))
    return np.where(x>4.13,r,1)
def f_pipes(x,y,z):
    ay=np.abs(y);r=np.minimum(np.hypot(ay-.455,z-.285),np.hypot(ay-.590,z-.285))
    e=x-(Xr(ay,.30)+.012);xx=np.maximum(4.42-x,np.where(ay<.5225,x-4.782,x-4.765))
    return smax(np.abs(r-.050)-.0035,xx,.003)
def f_pipein(x,y,z):
    ay=np.abs(y);r=np.minimum(np.hypot(ay-.455,z-.285),np.hypot(ay-.590,z-.285))
    return np.maximum(r-.048,np.maximum(4.42-x,x-4.62))
def lipplan(x,ay,o): # outline offset
    a=smax(ay-(Ys(x,np.float32(.30))+o*.4),Pf(ay)+.03-o-x,.05);return a
def f_split(x,y,z):
    ay=np.abs(y)
    o=.052+.018*ss(.55,.85,ay)
    zc=.128+.05*ss(.70,.93,ay)**2-.02*(1-ss(.0,.35,ay))*0
    s=smax(lipplan(x,ay,o),np.abs(z-zc)-.007,.006);s=np.maximum(s,x-.50+0*z)
    # upturned second blade
    zc2=.165+.075*ss(.62,.94,ay)
    b=smax(lipplan(x,ay,.030),np.abs(z-zc2)-.006,.005);b=np.maximum(b,np.maximum(.52-ay,x-.50))
    j=np.maximum(np.maximum(np.abs(ay-.545)-.006,lipplan(x,ay,.030)),np.maximum(.125-z,z-.185));j=np.maximum(j,x-.45)
    # canards
    for z0,x0,x1 in((.40,.30,.50),(.475,.36,.50)):
        zk=z0-.35*(x-x1)*-.35
        k=np.maximum(np.maximum(np.abs(z-(z0+.32*(x-.40)))-.004,np.maximum(x0-x,x-x1)),ay-(Ys(x,z)+.030*ss(x0,x1,x)+.004))
        k=np.maximum(k,.78-ay);s=np.minimum(s,np.maximum(k,-(car(x,y,z)+.03)))
    return np.minimum(np.minimum(s,b),j)
def f_skirt(x,y,z):
    ay=np.abs(y);yo=Ys(x,np.float32(.30))
    fl=ss(2.7,3.25,x)
    b=smax(smax(ay-(yo-.012),z-.245,.02),.150-z,.02)
    b=np.maximum(b,ay*0+.6-ay)
    s=smax(np.abs(z-(.146+.0*fl))-.0065,ay-(yo+.030+.022*fl),.006);s=np.maximum(s,.6-ay)
    w=smax(np.abs(ay-(yo+.044+.006*fl))-.005,np.maximum(z-(.15+.075*ss(2.95,3.28,x)),.142-z),.005)
    w=np.maximum(w,2.95-x)
    r=np.minimum(np.minimum(b,s),w)
    return np.maximum(r,np.maximum(1.215-x,x-3.300))
def f_spoil(x,y,z): # ducktail
    ay=np.abs(y);t=x-4.52+Pr(ay)*.75
    top=H(x)-Cr(x)*np.abs(ay/.85)**2.3
    zt=top+.004+.036*np.clip(t/.26,0,1.2)**1.8*(1-.35*ss(.45,.76,ay))
    a=smax(z-zt,(top-.012+.030*np.clip(t/.26,0,1.2)**2*(1-.35*ss(.45,.76,ay)))-z,.006)
    a=smax(a,.03-t+0*z,.02);a=smax(a,t-.262,.006)
    return smax(a,ay-.765,.03)
def f_mirror(x,y,z,arm=False):
    yy=y-.985;zz=z-1.03;xx=x-1.83
    # housing: rounded wedge
    sx=xx+.10*yy
    fr=-sx-.105+1.6*(yy/.8)**2*2+3.2*(zz)**2
    h=smax(smax(fr,sx-.075,.03),smax(np.abs(zz+.05*yy)-(.072-.10*np.maximum(-sx-.02,0)),np.abs(yy)-.118,.05),.045)
    return h
def f_mcap(x,y,z): return np.maximum(f_mirror(x,y,z),np.maximum((x-1.83)-.045,1.005-z-.0*x))
def f_mlow(x,y,z):
    h=np.maximum(f_mirror(x,y,z)+.003,-(np.maximum((x-1.83)-.043,1.003-z)))
    h=np.where(x>1.90,1,h)
    # twin arms
    t=np.clip((y-.76)/.16,0,1);c1=np.hypot((x-(1.80+.01*t))*.35,z-(.955+.045*t))-.009;c2=np.hypot((x-(1.83))*.45,z-(.985+.055*t))-.007
    a=np.maximum(np.minimum(c1,c2),np.maximum(.74-y,y-.93))
    return smin(h,a,.012)
def f_mglass(x,y,z): return np.maximum(f_mirror(x,y,z)+.012,np.abs(x-1.893-.0*y)-.004)
def f_handle(x,y,z):
    r=1e9
    for hx,hz in((2.47,.835),(3.36,.862)):
        yo=Ys(np.float32(hx),np.float32(hz))
        e=np.sqrt(((x-hx)/.115)**2+((z-hz-.02*(x-hx))/.0165)**4+((y-yo+.002)/.026)**2)-1
        r=np.minimum(r,e*.016)
    return r
def f_gill(x,y,z):
    ay=np.abs(y);g=poly([(1.265,.60),(1.30,.775),(1.335,.785),(1.325,.62)],x,z,.003);c=car(x,y,z)
    fr=np.maximum(np.maximum(g,-(g+.006)),np.abs(c+.006)-.009)
    ba=np.maximum(g,np.maximum(np.abs(((z+.3*x)/.036)%1-.5)*.036-.004,np.abs(c+.012)-.008))
    return np.maximum(np.minimum(fr,ba),.7-ay)
def f_plate(x,y,z): return smax(smax(np.abs(y)-.26,np.abs(z-.755)-.056,.008),np.abs(x-4.722)-.003,.002)
B=dict(all=(-.03,4.85,0,1.0,.1,1.47))
PARTS=dict(
 paint=(f_paint,(-.02,4.82,0,.98,.14,1.46),1),
 ins=(f_ins,(-.02,.66,.30,.93,.16,.58),.7),
 hood=(f_hood,(-.02,1.62,0,.80,.6,1.08),.8),
 ventfins=(f_ventfins,(.65,1.15,.10,.40,.80,1.03),.5),
 roof=(f_roof,(2.0,3.55,0,.6,1.28,1.46),1),
 glass=(f_glass,(1.38,4.25,0,.84,.92,1.42),1),
 trim=(f_trim,(1.38,4.25,0,.84,.92,1.42),.7),
 core=(f_core,(0,4.8,0,.95,.14,.96),2.4),
 liner=(f_liner,(.4,4.15,.4,.97,.18,.76),1.6),
 slats=(f_slats,(-.03,.14,0,.34,.27,.79),.45),
 kframe=(f_kframe,(-.03,.42,0,.83,.2,.80),.55),
 hlbase=(f_hlbase,(.02,.75,.37,.92,.60,.78),.5),
 drl=(f_drl,(.02,.6,.45,.84,.62,.75),.4),
 lens=(f_lens,(.02,.6,.45,.84,.62,.75),.4),
 tlbase=(f_tlbase,(4.0,4.8,.38,.98,.76,.975),.55),
 tl=(f_tl,(4.0,4.8,.43,.95,.79,.95),.45),
 diff=(f_diff,(4.12,4.82,0,.92,.09,.41),.75),
 pipes=(f_pipes,(4.40,4.80,.39,.65,.22,.35),.4),
 pipein=(f_pipein,(4.40,4.65,.39,.65,.22,.35),.6),
 split=(f_split,(-.07,.56,0,1.02,.10,.54),.55),
 skirt=(f_skirt,(1.18,3.34,.58,.99,.13,.26),.65),
 spoil=(f_spoil,(4.1,4.84,0,.80,1.0,1.22),.55),
 mcap=(f_mcap,(1.66,1.96,.82,1.14,.93,1.13),.45),
 mlow=(f_mlow,(1.66,1.96,.72,1.14,.92,1.13),.45),
 mglass=(f_mglass,(1.85,1.93,.85,1.13,.94,1.12),.45),
 handle=(f_handle,(2.3,3.52,.80,.97,.80,.90),.6),
 gill=(f_gill,(1.24,1.36,.80,.97,.58,.81),.4),
 plate=(f_plate,(4.71,4.735,0,.28,.68,.82),.4),
)
_m=sys.argv[0].endswith('model.py')
MC=float(sys.argv[1]) if _m and len(sys.argv)>1 else .010
ONLY=sys.argv[2].split(',') if _m and len(sys.argv)>2 else None
def run(n):
    f,b,k=PARTS[n];h=MC*k;t=time.time()
    pad=2
    x=np.arange(b[0],b[1]+h,h,dtype=F)
    y0=b[2] if b[2]>0 else -pad*h
    y=np.arange(y0,b[3]+h,h,dtype=F);z=np.arange(b[4],b[5]+h,h,dtype=F)
    V=np.empty((len(x),len(y),len(z)),F);step=48
    for i in range(0,len(x),step):
        V[i:i+step]=f(x[i:i+step,None,None],y[None,:,None],z[None,None,:])
    V=np.pad(V,1,constant_values=.02) if True else V
    if V.min()>=0: print(n,'EMPTY');return
    v,fa,_,_=marching_cubes(V,0,step_size=1);v=(v-1)*h+[x[0],y[0],z[0]]
    if b[2]<=0:
        # drop y<0 half, clamp seam
        keep=(v[fa][:,:,1].max(1)>1e-6);fa=fa[keep];v[:,1]=np.maximum(v[:,1],0)
    u,inv=np.unique(fa,return_inverse=True);v=v[u];fa=inv.reshape(-1,3)
    np.savez(f'm/{n}.npz',v=v.astype(F),f=fa[:,::-1].astype(np.int32));print(n,len(v),round(time.time()-t,1),flush=True)
if __name__=='__main__':
    ns=ONLY or sorted(PARTS,key=lambda n:-np.prod([PARTS[n][1][i+1]-PARTS[n][1][i] for i in(0,2,4)])/PARTS[n][2]**3)
    with Pool(4) as p:p.map(run,ns,chunksize=1)
