import sys,time
from scene import *
rng=eval(sys.argv[1])
bpy.ops.wm.open_mainfile(filepath=W+'car.blend');sc=bpy.context.scene;fix();piv=bpy.data.objects['pivot'];opts(sc,1440,810,8,noise=.5)
camera(sc,(0,-9.6,1.35),(0,0,.66),58)
c=sc.cycles;c.use_denoising=False;c.use_adaptive_sampling=False;c.max_bounces=0;sc.render.film_transparent=True;sc.render.threads_mode='FIXED';sc.render.threads=4
m=bpy.data.materials.new('E');n=m.node_tree;n.nodes.clear();e=n.nodes.new('ShaderNodeBsdfDiffuse');o=n.nodes.new('ShaderNodeOutputMaterial');n.links.new(e.outputs[0],o.inputs[0])
for ob in bpy.data.objects:
    if ob.type=='LIGHT' or ob.name.startswith('Plane'):ob.hide_render=True
    elif ob.type in('MESH','FONT'):
        for i in range(len(ob.data.materials)):ob.data.materials[i]=m
print('READY',flush=True)
for i in rng:
    t=time.time();piv.rotation_euler=(0,0,math.radians(i*6));sc.render.filepath=W+f'k/{i:02d}.png';bpy.ops.render.render(write_still=True);print('OK',i,round(time.time()-t,1),flush=True)
