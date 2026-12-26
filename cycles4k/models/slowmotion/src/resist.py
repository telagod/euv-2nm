"""Editable 3D record of the marked absorption process, grouped by pulse."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from imaging import *

s=setup('04   |   CAR   •   sampled absorption',1e-6,360)
s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.005,.012,.024,1)
group('01   /   Dose · pulse-resolved events')
m=mask()
I=abbe(m)
pulses,which,xyz,count=events(I)
np.savez_compressed(ROOT/'absorption.npz',position_nm=xyz,pulse=which,time_ms=pulses,
                    count=count,intensity=I,opening=m)
g.mat('0–15 nm','FFB347',.16,.26,2.4)
g.mat('15–30 nm','4BDEF1',.16,.26,2.4)
offsets=.00053*np.array([(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,1),(0,0,-1)])
base=np.array([(i,(i+1)%4,4) for i in range(4)]+[((i+1)%4,i,5) for i in range(4)])
for i,time in enumerate(pulses):
    a=xyz[which==i]
    coords=(a-[128.,128.,0.])*[.001,.001,-.001]
    points=(coords[:,None,:]+offsets).reshape(-1,3)
    faces=(base[None,:,:]+np.arange(len(a))[:,None,None]*6).reshape(-1,3)
    event=g.mesh('Absorption · %03d'%(i+1),points,faces.tolist(),'0–15 nm')
    event.data.materials.append(g.mats['15–30 nm'])
    event.data.polygons.foreach_set('material_index',np.repeat(a[:,2]>=15,8).astype('i'))
    event['time_ms']=float(time);event['N']=len(a)
    ff=1+287*time/DWELL
    for f,b in [(1,True),(ff,False)]:
        event.hide_viewport=b;event.hide_render=b
        keys(event,f,'hide_viewport','hide_render')
group('02   /   256 nm window · CAR interfaces')
g.mat('Edges','90B0C6',.11,.4,.7)
for z in [0,-.03]:
    for sign in [-1,1]:
        for j in [0,1]:
            p=[0.,0.,z];p[j]=sign*.128
            size=[.256,.256,.00031];size[j]=.00031
            g.box('Coating · boundary',p,size,'Edges',0)
for u in (-.128,.128):
    for v in (-.128,.128):g.box('Depth · 30 nm',(u,v,-.015),(.00031,.00031,.03),'Edges',0)
group('03   /   Section view')
cam=g.camera('Depth section',(0,0,1),(0,0,0),width=.61)
cam.data.clip_start=.0001;cam.data.clip_end=10
s.camera=cam
from mathutils import Matrix
for f in range(1,361):
    e,b=tilt(f)
    co,si=cos(b),sin(b)
    r=Vector((co,-si,0))
    u=Vector((si*cos(e),co*cos(e),sin(e)))
    d=r.cross(u)
    cam.location=d+Vector((0,0,-.015))
    cam.rotation_quaternion=Matrix([r,u,d]).transposed().to_quaternion()
    keys(cam,f,'location','rotation_quaternion')
    cam.data.ortho_scale=.59+.12*sin(e)
    keys(cam.data,f,'ortho_scale')
for f,n in [(1,'Entrance'),(145,'Half dwell'),(288,'Exit')]:
    s.timeline_markers.new(n,frame=f)
s['note']='Position of sampled absorption events, not the final chemistry. Transparent diagnostic view. Each octahedron marks one event, size arbitrary.'
finish(s,'04-Resist.blend',1)
