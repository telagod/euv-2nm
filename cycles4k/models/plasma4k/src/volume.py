"""Pack the time-resolved, axisymmetric visible emissivity and opacity into Blender.
The shader evaluates rho = hypot(y,z) at the 3D volume sample, never a camera sprite.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from camera import COUNT
work=Path(sys.argv[-1])
s=bpy.context.scene
root=bpy.data.objects['Recoil · wall momentum']
light=np.memmap(work/'light.bin',dtype='<f4',mode='r',shape=(COUNT,84,120,12))
rgb=np.array(light[...,:4])
rgb[...,:3]/=3.7e7
h,w=20*86,24*122
atlas=np.pad(rgb,((0,0),(1,1),(1,1),(0,0)),mode='edge')
atlas=atlas.reshape(20,24,86,122,4).transpose(0,2,1,3,4).copy()
im=bpy.data.images.new('Sn · RGB emissivity + extinction',width=w,height=h,float_buffer=True,alpha=True)
im.colorspace_settings.name='Non-Color'
im.alpha_mode='CHANNEL_PACKED'
im.pixels.foreach_set(atlas.ravel());im.pack()
group('04   /   Radiative transfer · solved gas')
m=g.mat('Solved volume','9CDEF9')
gas=g.box('Cylinder domain',(-300,0,0),(622,840,840),'Solved volume',0)
gas.parent=root;gas.display_type='WIRE'
nt=m.node_tree
nt.nodes.clear()
def node(kind,x,y):
    b=nt.nodes.new('ShaderNode'+kind);b.location=(x*195,y*220);return b
def put(sock,v):
    if isinstance(v,(int,float)):sock.default_value=v
    else:nt.links.new(v,sock)
def op(fun,x,y,a,b,c=None):
    bnode=node('Math',x,y);bnode.operation=fun
    put(bnode.inputs[0],a);put(bnode.inputs[1],b)
    if c is not None:put(bnode.inputs[2],c)
    return bnode.outputs[0]
coord=node('TexCoord',-13,1)
coord.object=root
sep=node('SeparateXYZ',-12,1)
put(sep.inputs[0],coord.outputs['Object'])
x,y,z=sep.outputs
r2=op('ADD',-10,0,op('MULTIPLY',-11,0,y,y),op('MULTIPLY',-11,-1,z,z))
r2n=op('MINIMUM',-9,1,r2,5625.)
ph=op('MULTIPLY_ADD',-8,1,r2n,-1./5625.,.5018867)
rad=op('SQRT',-9,-1,r2,0.)
amplitude=node('Value',-8,2);amplitude.label='Bow · µm'
depth=op('SUBTRACT',-6,1,op('MULTIPLY',-7,1,ph,amplitude.outputs[0]),x)
mask=op('MULTIPLY',-4,2,op('GREATER_THAN',-5,2,depth,0),
    op('MULTIPLY',-5,3,op('LESS_THAN',-6,3,depth,600.),op('LESS_THAN',-6,4,rad,420.)))
tx=node('Value',-6,-1);tx.label='Frame · column'
ty=node('Value',-6,-2);ty.label='Frame · row'
u=op('MULTIPLY_ADD',-5,1,depth,1./(5*w),tx.outputs[0])
v=op('MULTIPLY_ADD',-5,0,rad,1./(5*h),ty.outputs[0])
vec=node('CombineXYZ',-4,1);put(vec.inputs[0],u);put(vec.inputs[1],v)
lookup=node('TexImage',-3,1);lookup.image=im;lookup.interpolation='Linear'
put(lookup.inputs['Vector'],vec.outputs[0])
em=node('VolumePrincipled',-1,2);em.inputs['Density'].default_value=0.
put(em.inputs['Emission Color'],lookup.outputs['Color'])
put(em.inputs['Emission Strength'],mask)
ab=node('VolumeAbsorption',-1,-1)
ab.inputs['Color'].default_value=(0,0,0,1)
put(ab.inputs['Density'],op('MULTIPLY',-2,-1,lookup.outputs['Alpha'],mask))
mix=node('AddShader',1,1);put(mix.inputs[0],em.outputs[0]);put(mix.inputs[1],ab.outputs[0])
out=node('OutputMaterial',2,1);put(out.inputs['Volume'],mix.outputs[0])
bends=np.genfromtxt(ROOT/'bend.csv',delimiter=',',names=True)
for i in range(COUNT):
    for n,val in [(tx,((i%24)*122+1)/w),(ty,((i//24)*86+1)/h),(amplitude,bends['bow_um'][16+i])]:
        sock=n.outputs[0];sock.default_value=float(val);sock.keyframe_insert('default_value',frame=i+1)
for fc in nt.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='CONSTANT'
s.cycles.volume_step_rate=.3
s.cycles.volume_max_steps=768
s.cycles.samples=12
s['note']='Intermediate volume with 480 emission and extinction grids. The film uses reels/Plasma.blend with this Cycles volume, moving droplets, hydrodynamic displays and spectrometer.'
s.render.image_settings.file_format='PNG'
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Plasma.blend'),compress=True)
