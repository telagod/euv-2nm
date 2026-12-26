"""Native, time-varying Cycles plasma volume and a pair of co-moving diagnostic displays.
Usage: blender -b -P src/plasma_reel.py -- /path/to/solver-output
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from photography import ROOT,Nodes,configure,key,put,save
import numpy as np
import bpy,geometry as g
from math import atan2,hypot
from mathutils import Vector
SYS=ROOT/'models'/'plasma4k'
sys.path.insert(0,str(SYS/'src'))
from radiation import read,project,DW
from camera import s as ease,COUNT
work=Path(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models'/'Plasma.blend'),load_ui=False)
scene=bpy.context.scene
scene.name='03 · Sn  /  Radiation hydrodynamics'
configure(scene,24,.020)
scene.cycles.volume_step_rate=.25
scene.cycles.volume_max_steps=768
cam=scene.camera
assert cam.data.type=='ORTHO'
# The visible field is the existing 3D emissivity + extinction volume.
# Auxiliary instruments show a section through the solved gas and a
# separate half-chord integral in the 2% EUV band, both in target coordinates.
frames=range(145,361)
fields=read(work/'hydro')[16:16+COUNT]
light=np.memmap(work/'light.bin',dtype='<f4',mode='r',shape=(COUNT,84,120,12))
spec=dict(np.load(SYS/'spectrum.npz'))
cols,rows=72,60
scale=4.25
width,height=cols*scale,rows*scale
half=rows//2
sl=slice(frames.start-1,frames.stop-1)
data=fields[sl,:half,:cols]
def mirror(a):
    return np.concatenate((a[:,::-1],a),axis=1)[:,:,::-1]
def palette(a,swatches):
    q=np.array([g.color(h) for h in swatches])
    return np.stack([np.interp(a,np.linspace(0,1,len(q)),u) for u in q.T],axis=-1)
Te=mirror(data[:,:,:,2])
ne=mirror(data[:,:,:,1])
heat=palette(Te/40.,['080D19','183A65','088FAC','35CDB6','C7D761','FE8137','FFF3CF'])
heat[...,:3]*=np.minimum(ne/.010,1)[...,None]
L=[]
for f in frames:
    q=light[f-1]
    L.append(project(q[:,:,4:8],q[:,:,8:],5.)[:half,:cols]@DW)
L=mirror(np.asarray(L))
assert np.isfinite(L).all() and L.min()>=0 and L.max()>0
fire=palette(np.log1p(1.e4*L/L.max())/np.log1p(1.e4),['070C17','2F1C54','832D8C','DF4B78','FC9749','FFF2AD'])
col=g.group('05   /   Sn · electronic diagnostics')
scene.collection.children.link(col)
root=g.place('Diagnostic rail',None,(0,0,-66))
root.parent=cam
for f in range(1,COUNT+1):
    scene.frame_set(f)
    slide=ease(f,121,145)-ease(f,360,384)
    if 121<=f<=384 or f==1 or f==COUNT:
        cam.data.shift_x=.203*slide
        cam.data.keyframe_insert('shift_x',frame=f)
        unit=cam.data.ortho_scale/1920
        root.location.x=unit*(1920*cam.data.shift_x+820*(1-slide))
        root.scale=(unit,)*3
        root.keyframe_insert('location',frame=f)
        root.keyframe_insert('scale',frame=f)
def at(x,y,z):return (x-960,540-y,z)
def emitter(name,tint,power=1.):
    m=g.mat(name,tint)
    m.cycles.emission_sampling='NONE'
    nn=Nodes(m)
    out=nn.nt.nodes['Material Output']
    nn.nt.nodes.remove(nn.nt.nodes['Principled BSDF'])
    shader=nn.node('Emission',-1,0,g.color(tint),power)
    put(out.inputs[0],shader.outputs[0])
    return m,shader
for name,code,w in [('Panel · velvet','0B1423',1.),('Panel · border','415D78',.88),
        ('Cyan field','51D6FF',1.35),('Ion · Au','FFB657',1.6),('Reference · thin','849CB6',1.4),
        ('Band · Sn','264769',1.),('Vector field','F6F8DA',2.)]:
    emitter(name,code,w)
def plate(name,x,y,w,h,z,mat,b=0):
    return g.box(name,at(x,y,z),(w,h,1.),mat,b)
plate('Frame',1493,515,718,750,0,'Panel · border',.4)
plate('Black instrument glass',1493,515,714,746,1.,'Panel · velvet')
plate('Registration',1493,499,648,1.2,2.,'Panel · border')
def display(name,x,values):
    # Border-replicated pixels keep bilinear sampling inside each time cell.
    C=18
    R=len(frames)//C
    a=np.pad(values,((0,0),(1,1),(1,1),(0,0)),mode='edge')
    a=a.reshape(R,C,rows+2,cols+2,4).transpose(0,2,1,3,4).copy().astype('f')
    w=C*(cols+2)
    h=R*(rows+2)
    im=bpy.data.images.new(name+' · samples',width=w,height=h,float_buffer=True,alpha=True)
    im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(a.ravel())
    im.pack()
    m,em=emitter(name,'ffffff',1.43)
    n=Nodes(m)
    xyz=n.node('TexCoord',-6,1).outputs['Generated']
    mapping=n.node('VectorMath',-5,1)
    mapping.operation='MULTIPLY_ADD'
    put(mapping.inputs[0],xyz)
    put(mapping.inputs[1],(cols/w,rows/h,0))
    for i,f in enumerate(frames):
        key(mapping.inputs[2],(((i%C)*(cols+2)+1)/w,((i//C)*(rows+2)+1)/h,0),f)
    for fc in n.nt.animation_data.action.fcurves:
        for p in fc.keyframe_points:p.interpolation='CONSTANT'
    tex=n.node('TexImage',-3,1,mapping.outputs[0])
    tex.image=im
    tex.interpolation='Linear'
    put(em.inputs[0],tex.outputs['Color'])
    plate(name+' · bezel',x,335,width+4,height+4,2.,'Panel · border')
    plate(name+' · detector',x,335,width,height,3.,name)
    for i in range(7):
        plate('Calibration mark',x-width/2+i*51,466,1.4,4,2.,'Reference · thin')
display('Electron temperature',1322,heat)
display('In-band radiance',1664,fire)
# Finite-volume velocity samples, mirrored only in the radial direction.
glyph=[(0,-.038,0),(.69,-.038,0),(.62,-.127,0),(1,0,0),(.62,.127,0),(.69,.038,0),(0,.038,0)]
for j in (3,10,17,24):
    for k in (5,16,27,38,49,60):
        for sign in (-1,1):
            p=at(1322+width/2-(k+.5)*scale,335-sign*(j+.5)*scale,4.)
            o=g.mesh('Velocity arrow',glyph,[tuple(range(7))],'Vector field',p,key='arrow')
            for i,f in enumerate(frames):
                _,density,_,vx,vr=data[i,j,k,:5]
                d=hypot(vx,vr)*.77 if density>.005 else 0.
                o.scale=(d,d,1)
                o.rotation_euler.z=atan2(sign*vr,-vx)
                o.keyframe_insert('scale',frame=f)
                o.keyframe_insert('rotation_euler',index=2,frame=f)
# Seventeen charge states and line radiation with and without self-absorption.
for y in (632,834):plate('Baseline',1493,y,648,1.4,2.,'Panel · border')
for i in range(17):
    x=1187+38.25*i
    o=plate('Sn %02d+'%i,x,631,20,1,3.,'Ion · Au' if 8<=i<=14 else 'Cyan field')
    if o.data.users==1:
        for v in o.data.vertices:v.co.y+=.5
    for f in frames:
        o.scale.y=float(spec['emissivity_weighted_ions'][f-1,i])*140.
        o.keyframe_insert('scale',index=1,frame=f)
def wx(w):return 1169+648*(w-12.6)/3.6
plate('2% band',wx(13.5),775,wx(13.635)-wx(13.365),116,2.,'Band · Sn')
wave=spec['wavelength_nm']
for k,name,mat,z,r in [('thin','Optically thin','Reference · thin',3.,.82),('observed','Line transfer','Ion · Au',4.,1.42)]:
    # A ribbon with linearly interpolated keys at actual spectrometer samples.
    h=116*np.sqrt(spec[k]/spec['thin'].max())
    x=np.repeat(wx(wave)-960,2)
    y0=np.tile([-r,r],len(wave))+540-833.
    pos=np.column_stack((x,y0,np.full_like(x,z))).astype('f')
    o=g.mesh(name,pos,[(j,j+2,j+3,j+1) for j in range(0,len(pos)-2,2)],mat)
    o.shape_key_add(name='Zero')
    for i,f in enumerate(spec['frame']):
        if f<141 or f>365:continue
        a=o.shape_key_add(name='Pulse %03d'%f,from_mix=False)
        pos[:,1]=y0+np.repeat(h[i],2)
        a.data.foreach_set('co',pos.ravel())
        for v,ff in ((0,f-4),(1,f),(0,f+4)):
            a.value=v
            a.keyframe_insert('value',frame=int(ff))
    for fc in o.data.shape_keys.animation_data.action.fcurves:
        for pt in fc.keyframe_points:pt.interpolation='LINEAR'
for o in col.objects:
    if o!=root:
        o.parent=root
        o.visible_shadow=o.visible_diffuse=o.visible_glossy=o.visible_transmission=o.visible_volume_scatter=False
scene['note']='True Cycles volume. Moving target coordinate x and radius hypot(y,z). Insets are computed diagnostics, not a direct image of EUV. 5 µm cells, 125 ps time samples.'
scene['diagnostic_peak_W_m-2_sr-1']=float(L.max())
scene['unit_velocity_display_px_per_km_s']=.77
save(scene,'Plasma')
