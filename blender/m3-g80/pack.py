import json,os,sys,numpy as np
from PIL import Image,ImageFilter
from concurrent.futures import ThreadPoolExecutor
D='/home/user/reels/site/m3-g80/'
def fr(i):
    p=f'f/{i:02d}.png';o=D+f'f/{i:02d}.webp'
    if not os.path.exists(p) or not os.path.exists(f'k/{i:02d}.png') or (os.path.exists(o) and os.path.getmtime(o)>os.path.getmtime(p)):return 0
    c=np.asarray(Image.open(p).convert('RGB'),float)/255;m=np.asarray(Image.open(f'k/{i:02d}.png'))[...,3]/255.
    # podeaua devine lumina peste fundal: alfa din luminozitate
    y,x=np.mgrid[0:810,0:1440];fade=np.clip(np.minimum(x,1439-x)/170,0,1)*np.clip((809-y)/120,0,1);fade=fade*fade*(3-2*fade)
    k=np.clip((c.max(2)-.018)/(1-.018),0,1)*fade*(y>330)
    # umbra sub masina: usor opac langa sol
    a=m+(1-m)*k;f=np.maximum(k,1e-3)[...,None];fl=np.clip(c/np.maximum(c.max(2),1e-3)[...,None],0,1)
    rgb=np.where(a[...,None]>0,(c*m[...,None]+fl*(k*(1-m))[...,None])/np.maximum(a,1e-3)[...,None],0)
    im=Image.fromarray((np.dstack([np.clip(rgb,0,1),a])*255+.5).astype('u1'),'RGBA');im.save(o,quality=84,alpha_quality=88,method=5);return 1
with ThreadPoolExecutor(2) as ex:n=sum(ex.map(fr,range(60)))
for f in os.listdir('st'):
    if f.endswith('.png'):Image.open('st/'+f).convert('RGB').save(D+'s/'+f[:-4]+'.webp',quality=86,method=6)
h=np.asarray(Image.open('tw_m.png').convert('L'),float)/255;g=np.asarray(Image.open('tw_h.png').convert('L'),float)/255
Image.fromarray(((8+26*h+16*(g-.5)).clip(0,255)).astype('u1')).convert('RGB').save(D+'s/twill.webp',quality=80)
if os.path.exists('pts.json'):
    P=json.load(open('pts.json'));K=['grila','faruri','capota','splitter','jante','oglinzi','plafon','praguri','eleron','evacuare']
    a=[[[round(q,3) for q in P[str(i)][k]] for k in K] for i in range(60)];s=open(D+'index.html').read()
    s=__import__('re').sub(r'/\*PTS\*/.*?;',lambda m:'/*PTS*/'+json.dumps(a,separators=(',',':'))+';',s,count=1);open(D+'index.html','w').write(s)
print(n,'cadre noi',sum(os.path.getsize(D+'f/'+f) for f in os.listdir(D+'f'))//1024,'KB cadre',sum(os.path.getsize(D+'s/'+f) for f in os.listdir(D+'s'))//1024,'KB foto')
