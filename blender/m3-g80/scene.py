import warnings;warnings.simplefilter('ignore')
import bpy, numpy as np, math, sys, os
from mathutils import Vector
W=os.path.dirname(os.path.abspath(__file__))+'/'
AF,AR=.83,3.687;CX=2.36
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';return sc
def mat(name,col=(0,0,0),rough=.4,metal=0,coat=0,coatr=.03,emit=None,es=0,spec=.5,**k):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=coatr;b.inputs['Specular IOR Level'].default_value=spec
    if emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=es
    return m
def img(p,cs='Non-Color'):
    i=bpy.data.images.load(W+p);i.colorspace_settings.name=cs;return i
def carbon(name='carbon',scale=.038,rough=.30,coat=1,coatr=.05,lo=.004,hi=.085):
    m=mat(name,rough=rough,coat=coat,coatr=coatr,metal=.35);n=m.node_tree;L=n.links;b=n.nodes['Principled BSDF']
    tc=n.nodes.new('ShaderNodeTexCoord');mp=n.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/scale,)*3
    L.new(tc.outputs['Object'],mp.inputs['Vector'])
    def T(p):
        t=n.nodes.new('ShaderNodeTexImage');t.image=img(p);t.projection='BOX';t.projection_blend=.15;L.new(mp.outputs[0],t.inputs[0]);return t
    a=T('tw_m.png');h=T('tw_h.png')
    mx=n.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(lo,lo,lo*1.05,1);mx.inputs[7].default_value=(hi,hi,hi*1.05,1)
    L.new(a.outputs[0],mx.inputs[0]);L.new(mx.outputs[2],b.inputs['Base Color'])
    bp=n.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.002
    L.new(h.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);return m
def paintmat(col=(.0075,.0077,.0084),rough=.43,metal=.0,coat=.0,coatr=.2,spec=.36):
    m=mat('paint',col,rough,metal,coat,coatr,spec=spec);n=m.node_tree;L=n.links;b=n.nodes['Principled BSDF']
    tc=n.nodes.new('ShaderNodeTexCoord');s=n.nodes.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Object'],s.inputs[0])
    no=n.nodes.new('ShaderNodeNewGeometry');ob=n.nodes.new('ShaderNodeVectorTransform');ob.vector_type='NORMAL';ob.convert_from='WORLD';ob.convert_to='OBJECT';L.new(no.outputs['True Normal'],ob.inputs[0])
    sn=n.nodes.new('ShaderNodeSeparateXYZ');L.new(ob.outputs[0],sn.inputs[0])
    def M(op,a,b_=0,c=0):
        q=n.nodes.new('ShaderNodeMath');q.operation=op
        for i,v in enumerate((a,b_,c)):
            if isinstance(v,(int,float)):q.inputs[i].default_value=v
            else:L.new(v,q.inputs[i])
        return q.outputs[0]
    def T(p,u,v):
        c=n.nodes.new('ShaderNodeCombineXYZ');L.new(u,c.inputs[0]);L.new(v,c.inputs[1])
        t=n.nodes.new('ShaderNodeTexImage');t.image=img(p);t.extension='EXTEND';L.new(c.outputs[0],t.inputs[0]);return t.outputs[0]
    z=M('DIVIDE',s.outputs[2],1.45);side=T('side.png',M('DIVIDE',s.outputs[0],4.8),z);rear=T('rear.png',M('ABSOLUTE',s.outputs[1]),z)
    isS=M('MULTIPLY',M('GREATER_THAN',M('ABSOLUTE',sn.outputs[1]),.38),M('GREATER_THAN',M('ABSOLUTE',s.outputs[1]),.62));isR=M('GREATER_THAN',s.outputs[0],4.45)
    ms=M('MULTIPLY',M('SUBTRACT',1,side),isS);mr=M('MULTIPLY',M('SUBTRACT',1,rear),isR);g=M('SUBTRACT',1,M('MAXIMUM',ms,mr))
    mx=n.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(0.0005,)*3+(1,);mx.inputs[7].default_value=(*col,1);L.new(g,mx.inputs[0]);L.new(mx.outputs[2],b.inputs['Base Color'])
    L.new(M('MULTIPLY',g,spec),b.inputs['Specular IOR Level'])
    bp=n.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.004;L.new(g,bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    return m
def mesh(name,v,f,m,par,flip=1):
    me=bpy.data.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',np.asarray(v,'f').ravel())
    me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel().astype('i'));me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'));me.update(calc_edges=True);me.validate()
    me.shade_smooth();me.materials.append(m);o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);o.parent=par;return o
def load(n):
    d=np.load(W+f'm/{n}.npz');return d['v'],d['f']
def smooth(v,f,it=2):
    from scipy.sparse import coo_matrix
    N=len(v);e=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(N,N)).tocsr();A.data[:]=1
    d=np.asarray(A.sum(1));v=v.astype('d')
    for _ in range(it):
        v=v+.5*(A@v/d-v)
        v=v-.53*(A@v/d-v)
    return v.astype('f')
def text(s,size,loc,rot,m,par,ext=.001,align='CENTER',shear=0):
    c=bpy.data.curves.new(s,'FONT');c.body=s;c.size=size;c.extrude=ext;c.align_x=align;c.align_y='CENTER';c.shear=shear
    fp='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
    if os.path.exists(fp):c.font=bpy.data.fonts.load(fp)
    c.materials.append(m);o=bpy.data.objects.new(s,c);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;o.parent=par;return o
def build():
    root=bpy.data.objects.new('car',None);bpy.context.collection.objects.link(root)
    cb=carbon();cbr=carbon('carbonroof',.038,.35,1,.06)
    gl=mat('gloss',(.006,.006,.007),.12,spec=.6);blk=mat('black',(.004,)*3,.6);tr=mat('trim',(.006,)*3,.18)
    glass=mat('glass',(.0025,.0028,.0032),.02,spec=.55,coat=.3)
    M=dict(paint=paintmat(),ins=cb,hood=cb,ventfins=gl,roof=cbr,glass=glass,trim=tr,core=blk,liner=blk,slats=gl,kframe=cb,
      hlbase=mat('hlb',(.012,.012,.014),.25,.5),drl=mat('drl',(1,.75,.2),.3,emit=(1,.62,.09),es=16),lens=mat('lens',(.06,.07,.09),.05,.6,coat=1),
      tlbase=mat('tlb',(.030,.001,.002),.12,coat=1),tl=mat('tl',(.6,.01,.01),.3,emit=(1,.004,.004),es=2.6),diff=cb,
      pipes=mat('pipes',(.10,.095,.09),.22,1),pipein=mat('pin',(.01,)*3,.5,.6),split=cb,skirt=cb,spoil=cb,mcap=cb,mlow=gl,mglass=mat('mg',(.3,.32,.35),.02,1),handle=None,gill=gl,plate=mat('pl',(.012,)*3,.35))
    M['handle']=mat('handle',(.0075,.0077,.0084),.36,spec=.45)
    for n,m in M.items():
        if not os.path.exists(W+f'm/{n}.npz'):continue
        v,f=load(n)
        if n in('paint','hood','roof','glass','trim','core','ins','split','diff','spoil','skirt','mcap'):v0=v.copy();v=smooth(v,f,3);v[np.abs(v0[:,1])<1e-5,1]=0
        k=len(v);v2=v*[1,-1,1];V=np.vstack([v,v2]);Fc=np.vstack([f,f[:,::-1]+k])
        mesh(n,V,Fc,m,root)
    # wheels
    bz=(.30,.205,.115);wm=dict(rim=mat('rim',bz,.33,1),tyre=mat('tyre',(.010,)*3,.62,spec=.35),disc=mat('disc',(.30,.30,.31),.32,1),bell=mat('bell',(.02,)*3,.4,.5),cal=mat('cal',(.75,.47,.10),.28,.55,coat=1),lugs=mat('lug',(.02,)*3,.3,1))
    rnd=mat('rnd',rough=.2,coat=1);t=rnd.node_tree.nodes.new('ShaderNodeTexImage');t.image=img('rnd.png','sRGB');rnd.node_tree.links.new(t.outputs[0],rnd.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    def badge(par,loc,rot,r):
        me=bpy.data.meshes.new('b');n=48;vs=[(0,0,.003)]+[(r*math.cos(i/n*2*math.pi),r*math.sin(i/n*2*math.pi),0) for i in range(n)]
        me.from_pydata(vs,[],[(0,1+i,1+(i+1)%n) for i in range(n)]);u=me.uv_layers.new()
        for l in me.loops:
            c=vs[l.vertex_index];u.data[l.index].uv=(.5+c[0]/r/2,.5+c[1]/r/2)
        me.materials.append(rnd);me.shade_smooth();o=bpy.data.objects.new('badge',me);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;o.parent=par
    wmesh={}
    for ax,wd,nm in((AF,.803,'F'),(AR,.808,'R')):
        for sd in(1,-1):
            h=bpy.data.objects.new('hub',None);bpy.context.collection.objects.link(h);h.parent=root;h.location=(ax,sd*wd,.338)
            for n,m in wm.items():
                v,f=load('w_'+n)
                if sd<0:v=v*[1,-1,1];f=f[:,::-1]
                if nm=='R' and n=='cal':v=v*[-1,1,1];f=f[:,::-1]
                o=mesh(n+nm,v,f,m,h)
                if n in('rim','lugs'):o.rotation_euler=(0,{('F',1):.1,('F',-1):.5,('R',1):.31,('R',-1):.2}[nm,sd],0)
            badge(h,(0,sd*.0885,0),(-sd*math.pi/2,0,0 if sd<0 else math.pi),.029)
    from model import Xf,Zt,H,Xr
    f32=np.float32
    badge(root,(.115,0,float(Zt(f32(.115),f32(0)))+.0035),(0,-.42,-math.pi/2),.041)
    badge(root,(4.752,0,1.0),(math.pi/2,0,math.pi/2),.036)
    ti=mat('tit',(.62,.62,.64),.35,.2);dk=mat('dk',(.03,)*3,.2,.8)
    text('M3',.058,(float(Xr(f32(.42),f32(.99)))+.004,.44,.985),(math.pi/2,0,math.pi/2),ti,root,.002,shear=.2)
    text('G80',.088,(4.7265,0,.755),(math.pi/2,0,math.pi/2),mat('pt',(.5,.5,.5),.4),root,.0006)
    # M stripes on grille
    for i,c in enumerate(((.02,.22,.62),(.01,.03,.16),(.62,.01,.015))):
        bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.scale=(.004,.007,.024);o.location=(float(Xf(f32(.2),f32(.70)))+.012,-.20+i*.0085,.705);o.data.materials.append(mat('ms%d'%i,c,.3,emit=c,es=.4));o.parent=root
    root.location=(0,0,0)
    piv=bpy.data.objects.new('pivot',None);bpy.context.collection.objects.link(piv);root.parent=piv;root.location=(-CX,0,0);return piv
def area(name,loc,tgt,sx,sy,p,col=(1,1,1),spread=180):
    l=bpy.data.lights.new(name,'AREA');l.shape='RECTANGLE';l.size=sx;l.size_y=sy;l.energy=p;l.color=col;l.spread=math.radians(spread)
    o=bpy.data.objects.new(name,l);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
def studio(sc,floor=True):
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.022,.026,1);bg=w.node_tree.nodes['Background'];bg.inputs[1].default_value=.35
    N=w.node_tree.nodes;K=w.node_tree.links;lp=N.new('ShaderNodeLightPath');b2=N.new('ShaderNodeBackground');tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');rp=N.new('ShaderNodeValToRGB');mx=N.new('ShaderNodeMixShader')
    K.new(tc.outputs['Generated'],sp.inputs[0]);K.new(sp.outputs[2],rp.inputs[0]);e=rp.color_ramp.elements;e[0].position=.22;e[0].color=(.001,)*3+(1,);e[1].position=.55;e[1].color=(.10,.115,.14,1)
    K.new(rp.outputs[0],b2.inputs[0]);K.new(lp.outputs['Is Glossy Ray'],mx.inputs[0]);K.new(bg.outputs[0],mx.inputs[1]);K.new(b2.outputs[0],mx.inputs[2]);K.new(mx.outputs[0],N['World Output'].inputs[0])
    bg.inputs[0].default_value=(0,0,0,1)
    area('top',(0,0,4.4),(0,0,0),6.5,3.6,250,(.97,.98,1))
    area('L',(-.6,4.6,2.1),(0,0,.5),6.5,1.15,290,(.90,.94,1))
    area('R',(.6,-4.6,2.1),(0,0,.5),6.5,1.0,280,(1,.975,.95))
    area('F',(-6,-.6,1.9),(0,0,.5),3.4,.5,190,(1,.97,.95))
    area('B',(6,.6,2.2),(0,0,.5),3.4,.6,190,(.9,.95,1))
    if floor:
        m=mat('floor',(.006,.006,.0065),.22,spec=.45);n=m.node_tree;b=n.nodes['Principled BSDF']
        nz=n.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1.6;nz.inputs['Detail'].default_value=6
        r=n.nodes.new('ShaderNodeMapRange');r.inputs[3].default_value=.14;r.inputs[4].default_value=.34;n.links.new(nz.outputs[0],r.inputs[0]);n.links.new(r.outputs[0],b.inputs['Roughness'])
        bpy.ops.mesh.primitive_plane_add(size=60);fl=bpy.context.object;fl.data.materials.append(m)
        col=bpy.data.collections.new('recv');
        for o in bpy.data.objects:
            if o.type in('MESH','FONT') and o!=fl:col.objects.link(o)
        c2=bpy.data.collections.new('recv2')
        for o in col.objects:
            if o.name.split('.')[0] not in('hood','roof','glass','trim','spoil'):c2.objects.link(o)
        for l in('F','B'):bpy.data.objects[l].light_linking.receiver_collection=col
        for l in('L','R'):bpy.data.objects[l].light_linking.receiver_collection=c2
def camera(sc,loc,tgt,lens,dof=None):
    c=bpy.data.cameras.new('c');c.lens=lens;o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();sc.camera=o
    if dof:c.dof.use_dof=True;c.dof.focus_distance=dof[0];c.dof.aperture_fstop=dof[1]
    return o
def opts(sc,w,h,spp,thr=0,noise=.03):
    r=sc.render;r.resolution_x=w;r.resolution_y=h;r.resolution_percentage=100;c=sc.cycles;c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=noise;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE'
    c.max_bounces=6;c.glossy_bounces=4;c.diffuse_bounces=2;c.transmission_bounces=2;c.sample_clamp_indirect=4;c.use_fast_gi=False;r.use_persistent_data=True
    if thr:r.threads_mode='FIXED';r.threads=thr
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';r.image_settings.file_format='PNG'
VIEWS=dict(
 wheel=((-3.1,-3.0,.62),(-1.42,-.95,.36),70),
 back=((5.2,-3.0,1.05),(1.75,-.05,.68),62),
 cowl=((-2.6,-2.6,2.0),(-.8,-.3,.98),60),
 nose=((-4.2,-2.0,1.0),(-1.75,-.25,.60),60),
 tail=((4.4,-2.3,.95),(1.9,-.3,.66),60),

 hero=((-6.4,-4.1,1.15),(-.05,0,.62),52),
 side=((0,-9.5,1.0),(0,0,.66),58),
 rear=((6.3,-4.2,1.35),(.1,0,.62),52),
 front=((-8.5,0,.85),(0,0,.62),62),
 top=((-3.6,-3.4,5.6),(-.1,0,.4),46),
)
def fix():
    for o in bpy.data.objects:
        if o.name.startswith('badge') and abs(o.location.x-.115)<.01 and o.parent and o.parent.name=='car':
            o.rotation_euler=(.40,0,-math.pi/2);o.location.z+=.003
    c=bpy.data.collections.new('noglass')
    for o in bpy.data.collections['recv'].objects:
        if o.name.split('.')[0] not in('glass','trim'):c.objects.link(o)
    for l in('F','B'):bpy.data.objects[l].light_linking.receiver_collection=c

if __name__=='__main__':
    from PIL import Image
    a=sys.argv[1:];
    if a[0]=='save':
        sc=reset();piv=build();studio(sc);bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=W+'car.blend',compress=False);sys.exit()
    bpy.ops.wm.open_mainfile(filepath=W+'car.blend');sc=bpy.context.scene;piv=bpy.data.objects['pivot']
    w=int(a[1]);opts(sc,w,int(w*9/16),int(a[2]))
    for v in a[0].split(','):
        if v[0]=='t' and v[1:].isdigit():l,t,f=(0,-9.6,1.35),(0,0,.60),57;piv.rotation_euler=(0,0,math.radians(int(v[1:])))
        else:l,t,f=VIEWS[v]
        camera(sc,l,t,f);sc.render.filepath=W+f'r_{v}.png';bpy.ops.render.render(write_still=True)
