"""Light the moving tin and expose a physical wafer with an annotated invisible slit."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from photography import *
sys.path.insert(0,str(ROOT/'models/slowmotion/src'))
from dynamics import time_sn,scan,RAMP,ON
from math import sqrt,exp,erfc,log
import geometry as g

def load(name,duration,samples):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models'/name),load_ui=False)
    s=bpy.context.scene
    s.frame_end=duration
    configure(s,samples)
    return s

def preheat(s):
    # Temporal Gaussian convolved with two relaxation times (ns).
    sigma=10/sqrt(8*log(2))
    def response(t,tau):
        return .5*exp(.5*(sigma/tau)**2-t/tau)*erfc((sigma**2/tau-t)/(sqrt(2)*sigma))
    group=bpy.data.collections['03   /   Pulse envelopes · viewport proxy']
    for o in list(group.objects):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(group)
    s.collection.children.link(g.group('03  /  Pre-pulse ablation · volume'))
    m=g.mat('Sn · early plasma','FFD8B1')
    box=g.box('Preheat · emissive gas',(0,0,0),(1,1,1),'Sn · early plasma',0)
    box.display_type='WIRE'
    box.parent=s.objects['Target · centre of mass']
    m.node_tree.nodes.clear()
    nn=Nodes(m)
    op=nn.op
    # Normalized axial depth and radial distance in a moving volume.
    xyz=nn.node('TexCoord',-14,0)
    gx,gy,gz=nn.node('SeparateXYZ',-13,0,xyz.outputs['Generated']).outputs
    x=op('MULTIPLY_ADD',-12,2,gx,-4.,3.)
    y=op('MULTIPLY_ADD',-12,0,gy,4.,-2.)
    z=op('MULTIPLY_ADD',-12,-1,gz,4.,-2.)
    r2=op('MULTIPLY_ADD',-10,-1,y,y,op('MULTIPLY',-11,-1,z,z))
    shift=nn.node('Value',-11,2).outputs[0]
    noise=nn.node('TexNoise',-9,3,nn.node('CombineXYZ',-10,3,op('SUBTRACT',-11,3,x,shift),y,z).outputs[0])
    noise.inputs['Scale'].default_value=2.2
    noise.inputs['Detail'].default_value=3
    wobble=op('MULTIPLY_ADD',-8,3,noise.outputs['Fac'],.51,-.935)
    h=op('ADD',-6,1,op('MULTIPLY_ADD',-7,0,r2,.31,x),wobble)
    k=op('MULTIPLY',-4,0,op('MULTIPLY',-5,1,h,h),-4.6)
    k=op('ADD',-3,0,k,op('MULTIPLY',-5,-1,op('MULTIPLY',-6,-1,r2,r2),-1.23))
    glow=op('EXPONENT',-2,0,k)
    detail=op('MULTIPLY_ADD',-4,4,noise.outputs['Fac'],1.68,.16)
    cloud=op('MULTIPLY',-1,3,glow,detail)
    weight=nn.node('Value',-1,2).outputs[0]
    ext=nn.node('Value',-1,-1).outputs[0]
    opacity=nn.node('VolumeAbsorption',1,-1)
    put(opacity.inputs['Color'],(0,0,0,1))
    put(opacity.inputs['Density'],op('MULTIPLY',0,-1,cloud,ext))
    emit=nn.node('VolumePrincipled',1,2)
    put(emit.inputs['Density'],0.)
    put(emit.inputs['Emission Color'],(1,.58,.26,1))
    put(emit.inputs['Emission Strength'],op('MULTIPLY',0,1,cloud,weight))
    out=nn.node('OutputMaterial',3,1)
    put(out.inputs['Volume'],nn.node('AddShader',2,0,emit.outputs[0],opacity.outputs[0]).outputs[0])
    for f in range(73,150):
        t=time_sn(f)
        power=response(t,7)/response(3,7)
        rho=response(t,8)/response(4,8)
        age=max(0,t+7.8)
        d,r=2+.91*age,8.7+.47*age
        box.location=(-11.8-d,0,0)
        box.scale=(4*d,4*r,4*r)
        box.keyframe_insert('location',frame=f)
        box.keyframe_insert('scale',frame=f)
        T=max(.05,13*power**.8)
        key(weight,.077*rho*rho*exp(-2.33/T)*sqrt(30./T),f)
        key(ext,.23*rho/13,f)
        key(shift,.027*age,f)
    for f,value in [(1,True),(73,False),(150,True)]:
        box.hide_render=value
        box.keyframe_insert('hide_render',frame=f)
    s.cycles.volume_step_rate=.35
    s.cycles.volume_max_steps=512
    s['note']='Tracking camera, µm. Cycles volume emission and extinction. Gaussian drive and one-way approximate gas envelope during the pre-pulse only.'

def slit(s):
    # Surface tag, attached to the stationary exposure window in machine coordinates.
    # The thin-film reflectance stays live under the emissive false-colour mark.
    mat=bpy.data.materials['W17 · undeveloped CAR']
    n=Nodes(mat)
    out=n.nt.nodes['Material Output']
    base=out.inputs[0].links[0].from_socket
    geo=n.node('NewGeometry',-8,-4)
    x,y,_=n.node('SeparateXYZ',-7,-4,geo.outputs['Position']).outputs
    dx=n.op('SUBTRACT',-5,-3,n.op('ABSOLUTE',-6,-3,x),13)
    dy=n.op('SUBTRACT',-5,-5,n.op('ABSOLUTE',-6,-5,y),1)
    d=n.op('MAXIMUM',-4,-4,dx,dy)
    band=n.op('LESS_THAN',-3,-3,d,0)
    edge=n.op('LESS_THAN',-2,-5,n.op('ABSOLUTE',-3,-5,d),.079)
    gate=n.node('Value',-1,-6).outputs[0]
    for f in range(1,241):
        t,_,_=scan(f)
        key(gate,float(RAMP<=t<=RAMP+ON),f)
    for fc in n.nt.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='CONSTANT'
    mark=n.op('MULTIPLY_ADD',-1,-3,edge,4.5,n.op('MULTIPLY',-2,-3,band,.57))
    em=n.node('Emission',1,-3,(1,.33,.036,1),n.op('MULTIPLY',0,-4,mark,gate))
    add=n.node('AddShader',2,0,base,em.outputs[0])
    out.location=(600,0)
    put(out.inputs[0],add.outputs[0])
    s['note']='mm, 26 mm × 2 mm slit position is false-colour emission on the wafer. Thin-film appearance remains unchanged when the gate closes.'

def detail_exit(s):
    from shroud import assembly
    old=bpy.data.collections['02   /   Final optic · lower shroud']
    for o in list(old.objects):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(old)
    assembly(None,(0,0,0),1)
    for pos,col,x,y,watts in [((-138,-54,22),(.95,.98,1),100,32,63000),
        ((163,37,74),(.48,.75,1),43,98,48000),((0,150,110),(1,.80,.53),114,55,37000)]:
        lamp=bpy.data.lights.new('Edge highlight','AREA')
        lamp.shape='RECTANGLE'
        lamp.size=x;lamp.size_y=y;lamp.color=col;lamp.energy=watts
        o=bpy.data.objects.new('Metrology light',lamp)
        s.collection.objects.link(o)
        o.location=pos
        o.rotation_euler=(g.V((0,0,31))-o.location).to_track_quat('-Z','Y').to_euler()
        lamp.cycles.use_multiple_importance_sampling=True
        lamp.specular_factor=1.

def reframe(s):
    # Keep the front edge of the multilayer and the illuminated absorber clear of the two title bands.
    from itertools import product
    import numpy as np
    heights=[]
    for f in range(1,145):
        s.frame_set(f)
        up=s.camera.rotation_quaternion@g.Y
        corners=[up.dot(g.V(p)) for p in product((-.512,.512),(-.512,.512),(-.5565,.063))]
        heights.append(max(corners)-min(corners))
    height=np.convolve(np.pad(heights,(5,5),mode='edge'),np.ones(11)/11,mode='valid')
    for f,h in enumerate(height,1):
        h=float(h)
        s.frame_set(f)
        d=s.camera.rotation_quaternion@g.Z
        y=s.camera.rotation_quaternion@g.Y
        s.camera.data.ortho_scale=h*16/(9*.657)
        s.camera.data.keyframe_insert(data_path='ortho_scale',frame=f)
        s.camera.location=g.V((0,0,-.24675))+3*d-.018*h*y
        s.camera.keyframe_insert(data_path='location',frame=f)

names=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Tin','Field','Mask']
if 'Tin' in names:
    s=load('01-Tin.blend',312,24)
    preheat(s)
    save(s,'Tin')
if 'Field' in names:
    s=load('02-Wafer.blend',240,36)
    detail_exit(s)
    slit(s)
    save(s,'Field')
if 'Mask' in names:
    s=load('03-Reticle.blend',144,36)
    reframe(s)
    save(s,'Mask')
