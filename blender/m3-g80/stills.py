from scene import *
bpy.ops.wm.open_mainfile(filepath=W+'car.blend');sc=bpy.context.scene;piv=bpy.data.objects['pivot'];fix()
V=dict(nose=((-4.3,-2.1,.98),(-1.72,-.52,.52),50,1600,1000),wheel=((-3.1,-3.0,.62),(-1.42,-.95,.36),62,1400,880),cowl=((-3.0,-2.0,2.05),(-1.25,-.05,.92),56,1100,880),
 rear=((5.2,-3.0,1.05),(1.85,-.05,.60),50,1100,880),side=((-1.2,-9.2,1.1),(-.1,0,.60),62,1400,880),tail=((4.6,.9,.62),(2.2,-.02,.50),44,1600,1000),top=((-3.6,-3.4,5.6),(-.1,0,.4),44,1600,1000))
for k in sys.argv[1].split(','):
    l,t,f,w,h=V[k];opts(sc,w,h,int(sys.argv[2]),noise=.03);camera(sc,l,t,f);sc.render.filepath=W+f'st/{k}.png';bpy.ops.render.render(write_still=True);print('OK',k,flush=True)
