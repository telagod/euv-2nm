"""Blender Cycles liquid target and illuminated material. Length in micrometres."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from camera import *
from bow import mode
s=setup('Sn   •   moving ablation surface',1.e-6,COUNT)
studio(s)
sample=np.load(ROOT/'sheet.npz')
history=np.genfromtxt(ROOT/'energy.csv',delimiter=',',names=True)
group('01   /   Liquid target')
m=g.mat('Molten Sn','EEECE7',1.,.029)
g.mat('Detached droplets','DAD9D5',1.,.038)
root=g.place('Recoil · wall momentum',None,(0,0,0))
foil=g.mesh('Sheet',sample['xyz'],sample['tri'].tolist(),'Molten Sn',smooth=range(len(sample['tri'])))
foil.parent=root
bend=np.genfromtxt(ROOT/'bend.csv',delimiter=',',names=True)
phi,centrePhi,_=mode()
foil.shape_key_add(name='Base')
key=foil.shape_key_add(name='Pressure curvature',from_mix=False)
coords=sample['xyz'].copy()
coords[:,0]+=25.*phi
key.data.foreach_set('co',coords.ravel())
group('02   /   Ballistic spray')
bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=1.)
ball=bpy.context.object
ball.name='Jet 00';ball.users_collection[0].objects.unlink(ball);g.active.objects.link(ball)
ball.data.materials.append(g.mats['Detached droplets'])
for face in ball.data.polygons:face.use_smooth=True
for j,(x,y,z,r,birth) in enumerate(sample['jets']):
    o=g.place('Jet %02d'%j,ball.data,(x,y,z)) if j else ball
    o.scale=(r,r,r)
    rr=sqrt(y*y+z*z)
    u=birth/2000
    radial=(rr-12.5-62.5*(1.5*u-.5*u**3))/(1970-birth)
    for f in [1,COUNT]:
        tau=START+(f-1)*.125
        o.location=(x*(2000+tau-birth)/(1970-birth)+tau*.018,
                    y*(1.+(30+tau)*radial/rr),z*(1.+(30+tau)*radial/rr)-tau*.07)
        keys(o,f,'location')
group('03   /   Observation')
cam=g.camera('Tracking microscope',(-400,-610,60),(0,0,0),width=380)
cam.data.clip_start=.01
cam.data.clip_end=6000
s.camera=cam
# The solved continuum modulates a broad, camera-invisible reflection card.
nt=s.world.node_tree
env=next(n for n in nt.nodes if n.type=='TEX_ENVIRONMENT')
mix=next(n for n in nt.nodes if n.type=='MIX_RGB')
def node(kind,x,y):
    n=nt.nodes.new("ShaderNode"+kind);n.location=(x,y);return n
link=nt.links.new
coord=node('TexCoord',-1160,740)
dot=node('VectorMath',-944,750);dot.operation='DOT_PRODUCT'
link(coord.outputs['Generated'],dot.inputs[0])
dot.inputs[1].default_value=(-1.,0.,0.)
gate=node('Math',-733,750);gate.operation='MAXIMUM';gate.inputs[1].default_value=0.
link(dot.outputs[1],gate.inputs[0])
square=node('Math',-535,750);square.operation='MULTIPLY'
for i in (0,1):link(gate.outputs[0],square.inputs[i])
add=node('MixRGB',-285,650);add.blend_type='ADD'
link(square.outputs[0],add.inputs[0]);link(env.outputs[0],add.inputs[1])
link(add.outputs[0],mix.inputs[1])
baseMass=4*pi/3*12.5**3*1.e-18*6970*(1-.03337419)
mass=1.6605390666e-27*118.71
power=np.gradient(history['FF_J'],history['ns'])
for f in range(1,COUNT+1):
    i=f-1+16
    h=history[i]
    eye,stage,focus,width=shot(f,h['shift_um'])
    root.location=stage
    root['physical_ns']=float(h['ns'])
    keys(root,f,'location','["physical_ns"]')
    foil.scale.x=1.-(h['nuclei']+h['advected_nuclei'])*mass/baseMass
    keys(foil,f,'scale')
    key.value=bend['bow_um'][i]/(25.*foil.scale.x)
    key.keyframe_insert('value',frame=f)
    cam.location=focus+eye*1200
    cam.rotation_quaternion=Vector(-eye).to_track_quat('-Z','Y')
    cam.data.ortho_scale=width
    keys(cam,f,'location','rotation_quaternion');keys(cam.data,f,'ortho_scale')
    a=power[i]/power.max()
    inp=add.inputs[2]
    inp.default_value=(.8*a,1.19*a,1.63*a,1.)
    inp.keyframe_insert('default_value',frame=f)
for i,name in [(1,'-20 ns'),(81,'-10 ns'),(161,'CO2 · peak'),(241,'+10 ns'),(321,'+20 ns'),(401,'+30 ns')]:
    s.timeline_markers.new(name,frame=i)
s['note']='Scene units µm. Film and EUV diagnostic are integrated through the solved fields after the opaque render.'
finish(s,Path(sys.argv[-1]).resolve(),1)
