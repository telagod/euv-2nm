"""Wafer close-up. One complete slow field, in mm. Old level stays unchanged."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from dynamics import *
from mathutils import Quaternion
s=setup('02   |   W17   •   field scan',.001,240)
studio(s,True)
group('01   /   W17 · chuck + 300 mm wafer')
for name,c,r in [('Fe','9AA6B4',.115),('Al','D4DFE5',.075),('Cu','E8974E',.11),
                 ('seal','162239',.14),('ceramic','333F56',.12),('Ti','646E76',.095),
                 ('dark','293646',.14),('Au','F9C570',.066),('glass','465479',.028)]:
    g.mat(name,c,1,r*.165)
def image(name,values):
    h,w=values.shape[:2]
    im=bpy.data.images.new(name,width=w,height=h,float_buffer=True)
    im.colorspace_settings.name='Non-Color'
    rgba=np.ones((h,w,4),'f')
    rgba[:,:,:3]=values
    im.pixels.foreach_set(rgba.ravel());im.pack()
    return im
def film_table():
    # Fresnel recursion for the two s,p polarisations of air/CAR/oxide/silicon.
    mu=np.linspace(.001,1,512)[None,:]
    th=np.linspace(60,260,384)[:,None]
    n=np.array([1.,1.68,1.46,3.88+.02j])[:,None,None]
    c=np.sqrt(1-(1-mu**2)/n**2)
    def channel(w):
        s=0.
        for y in [n*c,n/c]:
            r=(y[:-1]-y[1:])/(y[:-1]+y[1:])
            amp=r[2]
            for j,d in [(1,th),(0,30)]:
                e=amp*np.exp(4j*pi*d*n[j+1]*c[j+1]/w)
                amp=(r[j]+e)/(1+r[j]*e)
            s+=.5*np.abs(amp)**2
        return s
    return np.stack([channel(w) for w in (635,542,462)],axis=2)

def old_level():
    # Optical-stack variation left by the previous level. No exposed pattern on top.
    rng=np.random.default_rng(909)
    a=np.full((1024,1024),.646)
    for i in range(4):
        for j in range(3):
            u,v=10+i*254,10+j*338
            layer=a[v:v+327,u:u+242]
            layer[:]=rng.uniform(.44,.69)
            for row in range(4):
                for col in range(3):
                    x,y=6+col*78,6+row*79
                    q=layer[y:y+74,x:x+73]
                    q[:]=rng.uniform(.45,.68)
                    if rng.random()>.4:q[3::6,4:-4]=.57
                    else:q[5:-5,2::4]=.74
            layer[1:4,1:30]=.21
            layer[1:30,1:4]=.21
    a[:4,:]=a[:,:4]=.11
    a[507:517,:4]=.9
    return (.69*a-.184).clip(.04,.8)[:,:,None]
def coating():
    m=g.mat('W17 · undeveloped CAR','6074A4',1,.022)
    nt=m.node_tree;new=nt.nodes.new;link=nt.links.new
    def node(tp,x,y):
        n=new('ShaderNode'+tp);n.location=(x,y);return n
    coord=node('TexCoord',-1290,-80)
    mul=node('VectorMath',-1070,-60);mul.operation='MULTIPLY_ADD'
    mul.inputs[1].default_value=(1/26,1/33,1.)
    mul.inputs[2].default_value=(.5,.5,0.)
    link(coord.outputs['Object'],mul.inputs[0])
    pitch=node('TexImage',-860,-60)
    pitch.image=image('W17 · underlayer · 26 × 33 mm',old_level())
    link(mul.outputs[0],pitch.inputs[0])
    pitch.interpolation='Linear'
    ray=node('NewGeometry',-1090,295)
    dot=node('VectorMath',-820,265);dot.operation='DOT_PRODUCT'
    link(ray.outputs['Normal'],dot.inputs[0]);link(ray.outputs['Incoming'],dot.inputs[1])
    combine=node('CombineXYZ',-545,240)
    link(dot.outputs[1],combine.inputs[0])
    link(pitch.outputs[0],combine.inputs[1])
    lut=node('TexImage',-360,255);lut.image=image('s,p · visible film reflectance',film_table());lut.extension='EXTEND'
    link(combine.outputs[0],lut.inputs[0])
    glossy=node('BsdfAnisotropic',0,250)
    glossy.inputs['Roughness'].default_value=.017
    link(lut.outputs[0],glossy.inputs['Color'])
    link(glossy.outputs[0],nt.nodes['Material Output'].inputs[0])
    nt.nodes.remove(nt.nodes['Principled BSDF'])
coating()
chuck=g.place('Wafer stage',None,(0,0,0))
def spin(name,r,z,h,c,n=192,b=.12):
    return g.cyl(name,(0,0,z),r,h,c,b=b,n=n)
def roll(name,r,R,z,h,c,n=160):return g.ring(name,(0,0,z),r,R,h,c,n=n)
def screws(r,n,z,r0,phase=0):
    for i in range(n):
        a=phase+i*2*pi/n;x,y=r*cos(a),r*sin(a)
        g.ring('Shoulder',(x,y,z+.045),r0*.96,r0*1.24,.09,'seal',n=36)
        g.ring('Captive bolt',(x,y,z+.1),r0*.51,r0,.2,'Fe',n=32)
        g.cyl('Hex',(x,y,z+.116),r0*.53,.18,'seal',b=.015,n=6)
# Explicit rounded notch, bevel, top surface and undercut.
phi=np.linspace(0,2*pi,1024,endpoint=False)
phi=np.sort(np.r_[phi,np.linspace(1.5*pi-.015,1.5*pi+.015,72)])
v=[];faces=[]
for a in phi:
    r=150-max(0.,1-abs(a-1.5*pi)*120)**1.38
    for dr,z in [(-.32,-.775),(-.08,-.63),(0,-.39),(-.09,-.18),(-.33,0)]:
        v.append(((r+dr)*cos(a),(r+dr)*sin(a),z))
for i in range(len(phi)):
    for j in range(4):
        a=i*5+j;b=(i+1)%len(phi)*5+j
        faces.append((a,b,b+1,a+1))
faces.extend([tuple(reversed(range(0,len(v),5))),tuple(range(4,len(v),5))])
si=g.mesh('W17 / 300 mm Si',v,faces,'Fe',smooth=range(len(faces)-2))
si.data.materials.append(g.mats['W17 · undeveloped CAR']);si.data.polygons[-1].material_index=1
spin('Electrostatic chuck',148.9,-4.39,7.23,'ceramic')
spin('SiC mover',176,-15.7,15.4,'dark')
roll('Reference rim',150.6,153.2,-4.4,7.2,'Al')
roll('Ceramic land',153.2,169,-4.7,6.6,'ceramic')
roll('Outer bevel',169,175.4,-5.9,4.2,'Fe')
for r in [153.6,154.1,155.3,166.2,168.5,171.2,174.4]:
    roll('Cut groove',r,r+.21,-1.36 if r<169 else -3.76,.08,'Cu' if r==154.1 else 'seal')
screws(161,36,-1.4,2.12)
for i in range(12):
    a=i*pi/6+pi/36
    g.box('Alignment insert',(161*cos(a),161*sin(a),-1.23),(7,11,.34),'glass',.07,Quaternion(g.Z,a))
    for x in (-1,1):
        for y in range(4):
            d=Quaternion(g.Z,a)@Vector((161+1.4*x,-2+y*.8,-1.05))
            g.box('Read scales',d,(1.6,.24,.02),'Au',.002,Quaternion(g.Z,a))
for o in list(g.active.objects):
    if o!=chuck:o.parent=chuck
group('02   /   Final optic · lower shroud')
# An illustrative annular shroud, no transmissive final lens.
g.lathe('Objective barrel',(0,0,0),g.Z,[(46,17.5),(50,19),(50,22),(54,23),(55,27),
    (55,35),(62,38),(62,54),(68,66),(68,163),(44,163),(27,63),(18,21),(18,17.5)],'Fe',192)
for ri,ro,z,h,c in [(19,42,17,.98,'dark'),(19,20.3,16.3,.44,'Cu'),
                     (20.4,24.8,16.3,.42,'ceramic'),(25,26,16.27,.55,'Al'),
                     (43,46,17.3,.42,'Ti'),(50,51,21,.79,'Cu'),(55,57,30,4.4,'dark'),
                     (57,58,30,.64,'Cu'),(61,80,39.8,4,'Ti'),(62,78,43,2.4,'Al'),
                     (62,68,49,6.4,'dark'),(62,65,54,.95,'Fe'),(66,73,76,9,'seal'),
                     (67,75,84,6,'Fe'),(68,69,99,10,'Ti')]:
    roll('Aperture · baffle',ri,ro,z,h,c)
for r in [27,27.4,28,28.6,29.6,31.4,40,40.36,41.2]:roll('Knife edge',r,r+.14,16.38,.26,'Ti')
screws(71,32,44.2,2.85)
for i in range(20):
    a=i*pi/10
    g.ring('Countersink',(36*cos(a),36*sin(a),16.39),1.25,2.55,.24,'Al',n=40)
    g.cyl('Recess',(36*cos(a),36*sin(a),16.42),1.26,.22,'seal',b=.02,n=6)
group('03   /   Planar motor · stationary')
g.box('Motor bed',(0,0,-56),(610,475,58),'Ti',5)
for i in range(-8,9):
    g.box('Stator',(i*34,0,-25.8),(33.3,448,2.4),'ceramic',.34)
    for j in range(-1,2):g.box('Seam',(i*34+j*9,0,-24.57),(.24,448,.06),'Al',.02)
for side in (-1,1):
    g.box('Encoder rail',(side*225,0,-13),(23,420,23),'Fe',.72)
    g.box('Scale',(side*225,0,-1.3),(12,415,.4),'glass',.06)
    for j in range(-100,101):
        g.box('Fiducial',(side*225,j*2,-1.074),(10 if j%5==0 else 6,.23,.052),'Al',.01)
group('04   /   Reticle · conjugate motion')
rstage=g.place('Reticle stage',None,(0,0,0))
g.box('152 mm mask',(0,0,3.175),(152,152,6.35),'glass',.56)
g.box('Reticle platen',(0,0,12.35),(233,188,12),'Ti',2.4)
for sign in (-1,1):
    g.box('Y rail',(sign*93,0,3.3),(20,182,6.1),'Fe',.53)
    g.box('Mask X',(sign*52,0,-.006),(.08,132,.012),'Au',.004)
    g.box('Mask Y',(0,sign*66,-.006),(104,.08,.012),'Au',.004)
for o in list(g.active.objects):
    if o!=rstage:o.parent=rstage
group('05   /   Probe camera')
cam=g.camera('On-axis field · cutaway inspection',(0,-300,66),(0,0,0))
cam.data.clip_start=.1;cam.data.clip_end=6000
s.camera=cam
from bpy_extras.object_utils import world_to_camera_view
for f in range(1,241):
    t,y,speed=scan(f)
    chuck.location.y=y
    rstage.location=(0,-4*y,2800.)
    chuck['gate']=float(RAMP<=t<=RAMP+ON);chuck['t_ms']=t
    keys(chuck,f,'location','["gate"]','["t_ms"]')
    keys(rstage,f,'location')
    u=smooth(f,1,120)
    dolly=smooth(f,100,240)
    theta=radians(21-36*smooth(f,1,240))
    rad=469-318*u-33*dolly
    target=Vector((0,-37*(1-u),.5))
    z=rad*(.50-.27*smooth(f,1,70)-.015*dolly)
    cam.location=target+Vector((rad*sin(theta),-rad*cos(theta),z))
    cam.rotation_quaternion=(target-cam.location).to_track_quat('-Z','Y')
    cam.data.lens=48+19*u+10*dolly
    keys(cam,f,'location','rotation_quaternion')
    keys(cam.data,f,'lens')
for f,label in [(1,'Ramp'),(46,'Field in'),(120,'Centre line'),(196,'Ramp down')]:
    s.timeline_markers.new(label,frame=f)
s['note']='The auxiliary reticle stage is a kinematic reference. Painted structures are the previous level under the continuous 30 nm coating. The registration overlay is external.'
finish(s,'02-Wafer.blend',1)
