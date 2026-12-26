"""Build the liquid free surface, ejecta and editable emission envelope."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from dynamics import *

s=setup('01   |   Sn   •   single pulse pair',1e-6,576)
studio(s)
group('01   /   Molten Sn · 1 BU = 1 µm')
g.mat('Sn · liquid','ECE9E4',1,.014)
g.mat('Sn · spray','DFDAD2',1,.025)
root=g.place('Target · centre of mass',None,(0,0,0))
N=208
nr=52
theta=np.arange(N)[:,None]*2*pi/N
x=np.sin(np.linspace(0,pi/2,nr+1))[None,1:]
wave=.7*np.sin(17*theta+.45)+.3*np.sin(11*theta-.83)
faces=[]
k=nr*2-1
for i in range(N):
    a=i*k;b=(i+1)%N*k
    for j in range(k-1):
        faces.extend([(a+j,b+j,b+j+1),(a+j,b+j+1,a+j+1)])
    faces.extend([(N*k,b,a),(N*k+1,a+k-1,b+k-1)])
idx=np.array(faces)
def shape(t):
    u=smooth(t,10,1450)
    R=radius(t)
    r=R*x*(1+u*x**9*(.052*wave+.012*np.cos(28*theta+2)))
    rim=1+u*(13+6*wave)*np.exp(-((x-.974)/.025)**2)
    h=np.sqrt(np.maximum(0,1-x*x))*rim*(1-.36*u*x**2)
    rr=np.concatenate((r,r[:,-2::-1]),1)
    depth=np.concatenate((-h,h[:,-2::-1]),1)
    pts=np.stack((depth,rr*np.cos(theta),rr*np.sin(theta)),axis=-1).reshape(-1,3)
    pts=np.vstack((pts,[(-1,0,0),(1,0,0)]))
    a,b,c=pts[idx].transpose(1,0,2)
    volume=(a*np.cross(b,c)).sum()/6
    pts[:,0]*=4*pi*(12.5**3-np.sum(fragments(t)[1]**3))*liquid(t)/(3*abs(volume))
    ripples=u*(.26*x**2*np.sin(6*theta+12*x-2*t/1000)+.54*x**4*np.cos(9*theta-4*x)+
                .065*x*np.sin(23*x+4*theta+t/290)+.96*x**2+1.1*x**9*wave)
    if t<145:
        e=.011*cos(t/448)*(1-smooth(t,0,145))
        pts*=np.array([1+e,1/(1+e)**.45,1/(1+e)**.55])
    pts[:-2,0]+=np.concatenate((ripples,ripples[:,-2::-1]),1).ravel()
    return pts

o=g.mesh('Tin · closed lamella',shape(-410),faces,'Sn · liquid',smooth=range(len(faces)))
o.parent=root
o.shape_key_add(name='Sphere · 25 µm')
ts=np.unique(np.r_[1,np.arange(73,145,6),np.arange(145,205,2),np.arange(205,313,4),np.arange(313,482,4),500,576])
for j,f in enumerate(ts[1:],1):
    key=o.shape_key_add(name='Sn  %04d'%f,from_mix=False)
    key.data.foreach_set('co',shape(time_sn(f)).astype('f').ravel())
    for i,w in [(-1,0),(0,1),(1,0)]:
        if j+i<len(ts):
            key.value=w;key.keyframe_insert('value',frame=int(ts[j+i]))
group('02   /   Rim drops')
def ball(name,m,segments):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=segments//2,radius=1.)
    o=bpy.context.object;o.name=name
    o.users_collection[0].objects.unlink(o);g.active.objects.link(o)
    o.data.materials.append(g.mats[m])
    for p in o.data.polygons:p.use_smooth=True
    return o
first=ball('Jet 01','Sn · spray',24)
frags=[first]+[g.place('Jet %02d'%(i+1),first.data,(0,0,0)) for i in range(1,len(T0))]
for j,b in enumerate(frags):
    b.parent=root
    b['release_ns']=float(T0[j])
    b['radius_um']=float(R0[j])
group('03   /   Pulse envelopes · viewport proxy')
# A low-order surface in the editable scene. Master film uses a ray-integrated volume.
proxy=[]
for j,m in enumerate(['Pre · sheath','Main · corona']):
    g.mat(m,'FFF2D9' if j==0 else 'CDE6FF',0,.25,5)
    proxy.append(ball(m,m,64))
    proxy[-1].parent=root
group('04   /   Tracking objective')
cam=g.camera('Sn · telecentric',(-50,-100,12),(0,0,0),width=100)
cam.rotation_mode='XYZ'
cam.data.clip_end=3000
cam.data.clip_start=.01
s.camera=cam
for f in range(1,s.frame_end+1):
    t=time_sn(f)
    root.location=centre(t)
    root['t_ns']=t
    keys(root,f,'location','["t_ns"]')
    if f==1 or 207<=f<=313 or f in (420,576):
        p,rr=fragments(t)
        for j,b in enumerate(frags):
            b.location=p[j]
            b.scale=[max(.00001,rr[j])]*3
            keys(b,f,'location','scale')
    for j,pr in enumerate(proxy):
        dt=t-j*2000
        v=source_clock(t-3)[j]**.48
        rx,ry=((5,9),(60,83))[j]
        pr.scale=(max(.0001,rx*v),max(.0001,ry*v),max(.0001,ry*v))
        pr.location=(-((11 if j==0 else 0)+rx*.82*v),0,0)
        keys(pr,f,'scale','location')
    d,a,w=view(t,f)
    cam.location=a+800*d
    cam.rotation_euler=Vector(-d).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=w
    keys(cam,f,'location','rotation_euler')
    keys(cam.data,f,'ortho_scale')
for f,n in [(1,'01 | In flight'),(73,'02 | Pre-pulse'),(145,'03 | Expansion'),(313,'04 | CO2'),(401,'Peak'),(470,'05 | Afterglow')]:
    s.timeline_markers.new(n,frame=f)
s['note']='Intermediate liquid geometry. 1 BU = 1 micrometre. See reels/Tin.blend for the Cycles pre-pulse and reels/Plasma.blend for the main pulse.'
finish(s,'01-Tin.blend',1)
