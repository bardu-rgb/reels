import sys
from scene import *
from bpy_extras.object_utils import world_to_camera_view as wcv
import json
N=60;mode=sys.argv[1];rng=eval(sys.argv[2]);w=int(sys.argv[3]);spp=int(sys.argv[4])
bpy.ops.wm.open_mainfile(filepath=W+'car.blend');sc=bpy.context.scene;piv=bpy.data.objects['pivot'];opts(sc,w,w*9//16,spp,noise=.04)
fix();cam=camera(sc,(0,-9.6,1.35),(0,0,.66),58)
sc.cycles.seed=3
if mode=='mask':
    m=bpy.data.materials.new('E');m.use_nodes=True;n=m.node_tree;n.nodes.clear();e=n.nodes.new('ShaderNodeEmission');o=n.nodes.new('ShaderNodeOutputMaterial');n.links.new(e.outputs[0],o.inputs[0])
    sc.view_layers[0].material_override=m;sc.render.film_transparent=True;sc.cycles.use_denoising=False;sc.cycles.samples=12;sc.cycles.use_adaptive_sampling=False;sc.cycles.max_bounces=0
    for q in list(bpy.data.objects):
        if q.type=='LIGHT' or q.name.startswith('Plane'):bpy.data.objects.remove(q)
P=dict(grila=(-.02,.2,.55),faruri=(.33,.70,.68),capota=(.92,.26,1.0),splitter=(-.02,.60,.13),jante=(.83,.95,.34),oglinzi=(1.83,1.09,1.03),plafon=(2.8,.2,1.44),praguri=(2.3,.92,.18),eleron=(4.72,.4,1.16),evacuare=(4.78,.52,.285))
Nn=dict(grila=(-1,0,0),faruri=(-.8,.6,0),capota=(-.6,.0,.5),splitter=(-1,.1,0),jante=(0,1,0),oglinzi=(-.2,1,0),plafon=(0,.3,.6),praguri=(0,1,0),eleron=(.8,.2,.3),evacuare=(1,0,0))
out={}
for i in rng:
    piv.rotation_euler=(0,0,math.radians(i*360/N));bpy.context.view_layer.update()
    if mode=='pts':
        from mathutils import Matrix
        M=piv.matrix_world;res={}
        for k,(x,y,z) in P.items():
            best=None
            for sd in(1,-1):
                p=M@Vector((x-CX,y*sd,z));nn=(M.to_3x3()@Vector((Nn[k][0],Nn[k][1]*sd,Nn[k][2]))).normalized();v=(cam.location-p).normalized();d=nn.dot(v)
                c=wcv(sc,cam,p)
                if best is None or d>best[2]:best=(round(c.x,4),round(1-c.y,4),round(d,2))
            res[k]=best
        out[i]=res;continue
    sc.render.filepath=W+('k' if mode=='mask' else 'f')+f'/{i:02d}.png';bpy.ops.render.render(write_still=True);print('OK',i,flush=True)
if mode=='pts':json.dump(out,open(W+'pts.json','w'))
