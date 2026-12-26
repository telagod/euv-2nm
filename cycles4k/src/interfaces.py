"""Independent tests on the final native scanner take. No object exclusions from the ray queries."""
from pathlib import Path
import bpy,json,sys
from mathutils import Vector as V,Quaternion
from math import sin,cos,pi
sys.path.insert(0,str(Path(__file__).resolve().parent))
from layout import EX,WZ,SY
from cycle import frame,END
from motion import bounds
from cone import iris
from edit import ROOT
s=bpy.context.scene
assert s.name.startswith('01 · Machine')
B=s.objects
dg=bpy.context.evaluated_depsgraph_get()
s.frame_set(1441)
# Mask seated, W17 already over the exposure platen and the gate still closed.
# Temporarily put back all the camera sections in this unsaved test process.
sections=[q for q in B if q.users_collection[0].name.startswith('47 ')]
for q in sections:q.scale=(1,1,1)
bpy.context.view_layer.update()
assert all(q.matrix_world.to_scale().length>1.73 for q in sections)
def center(q):return B[q].matrix_world.translation.copy()
report={'frame':s.frame_current,'sections_replaced':[q.name for q in sections]}
def geo(o):
    v=o.evaluated_get(dg)
    m=v.to_mesh()
    p=[v.matrix_world@p.co for p in m.vertices]
    v.to_mesh_clear()
    return p
# X is a separating axis for the full barrel and P5, independently of mesh density.
barrel=[o for o in B if o.name.startswith('Exit ·')]
p5=[o for o in B if o.name.startswith('P5 ') and o.type=='MESH']
left=min((min(a.x for a in geo(o)),o.name) for o in barrel)
right=max((max(a.x for a in geo(o)),o.name) for o in p5)
report['P5']={'max_x':right,'min_x':left,'gap_floor_mm':1e3*(left[0]-right[0])}
print('P5',report['P5'],flush=True)
assert left[0]-right[0]>.0025
# Use the fitted launch and mirror-hit points only as end points. A scene
# query over every open segment can detect an intervening bracket or service line.
opt=json.loads((ROOT/'base.json').read_text())['optical']
p=center('Plasma symbol')
blocked=[]
segments={}
for tag,ray in (('BTS',[V((9.48,SY,-1))]+[V(h['hit_m']) for h in opt['BTS']]+[p]),
                ('EUV',[p]+[V(h['hit_m']) for h in opt['EUV']])):
    segments[tag]=len(ray)-1
    for i,(a,b) in enumerate(zip(ray,ray[1:])):
        u=(b-a).normalized()
        ok,hit,_,_,ob,_=s.ray_cast(dg,a+u*.000020,u,distance=(b-a).length-.000040)
        if ok:blocked.append((tag,i,ob.name,tuple(hit)))
report['paths']={'segments':segments,'exclude_endpoint_um':20,'unexpected':blocked}
print('Paths',report['paths'],flush=True)
assert not blocked
# An independent whole-scene trace allows the ray to leave its nominal path.
# A patterned reticle intercept is recorded and stops the trace at the artwork.
tags=[v['object'] for v in opt['EUV'][:-1]]+['Silicon W17']
launch=(V(opt['EUV'][0]['hit_m'])-p).normalized()
def first_hits(d):
    t=p
    for tag in tags:
        ok,q,n,_,obj,_=s.ray_cast(dg,t+.000020*d,d,distance=5)
        assert ok,tag
        if tag=='Face mask' and obj.name=='Reticle master':
            return obj.name,q
        assert obj.name==tag,(tag,obj.name,tuple(q))
        t=q
        d=(d-2*d.dot(n)*n).normalized()
    return obj.name,t
label,end=first_hits(launch)
residual=1.e3*(end.xy-V((EX,SY))).length
assert label=='Silicon W17' and residual<.1
u=V((launch.z,0,-launch.x)).normalized()
v=launch.cross(u).normalized()
spots=[]
for j in range(8):
    a=pi*j/4
    direction=cos(.0003)*launch+sin(.0003)*(u*cos(a)+v*sin(a))
    obj,q=first_hits(direction.normalized())
    row={'azimuth_deg':45*j,'first_terminal':obj}
    if obj=='Reticle master':
        row['offset_below_mask_um']=1.e6*(min(h.z for h in geo(B['Face mask']))-q.z)
        row['point_m']=tuple(q)
        assert 20<row['offset_below_mask_um']<22
    else:
        row['shift_xy_mm']=1.e3*(q-end).xy.length
        assert row['shift_xy_mm']<13
    spots.append(row)
mirror=B['Face P6']
original=mirror.rotation_quaternion.copy()
try:
    mirror.rotation_quaternion=Quaternion((0,1,0),pi/1800)@original
    bpy.context.view_layer.update()
    obj,q=first_hits(launch)
    shifted=1.e3*(q-end).xy.length
    assert obj=='Silicon W17' and 1.6<shifted<2.0 and (q.xy-V((EX,SY))).length>.0001
finally:
    mirror.rotation_quaternion=original
    bpy.context.view_layer.update()
report['perturbation']={'on_axis_mm':residual,'launch_mrad':.3,'samples':spots,'P6_tip_0.1deg_shift_mm':shifted}
print('First hits',report['perturbation'],flush=True)
report['exit']=iris(s,V((EX,SY,WZ)),.001)
print('Cone',report['exit'],flush=True)
assert report['exit']['obstructed']==0
# Roll without slip along the raised insert, including the return stroke.
wheels=[v for v in B if v.name.startswith('Shuttle wheel')]
tracks=[v for v in B if v.name.startswith('Shuttle insert')]
assert len(wheels)==4 and len(tracks)==2
contact=slip=0.
centres=[]
lateral=1.
for w in wheels:
    m=w.data
    r=max(p.co.xy.length for p in m.vertices)
    origin=w.matrix_world.translation.copy()
    q=min(tracks,key=lambda t:abs(origin.y-t.location.y))
    l,h=bounds(q)
    lateral=min(lateral,min(origin.y-l.y,h.y-origin.y))
    contact=max(contact,abs(origin.z-r-h.z))
    centres.append((w,r,origin.x,w.parent.rotation_euler.y,l.x,h.x))
end_clear=1.
times=[6+j*.01 for j in range(117)]+[END+18.60+j*.01 for j in range(109)]
for t in times:
    k=frame(t)+192
    s.frame_set(int(k),subframe=k-int(k))
    for w,r,x0,theta,l,h in centres:
        x=w.matrix_world.translation.x
        end_clear=min(end_clear,x-l,h-x)
        slip=max(slip,abs(x-x0-r*(w.parent.rotation_euler.y-theta)))
report['track']={'wheels':len(wheels),'poses':len(times),'rolling_error_um':1.e6*slip,
                 'nominal_tangency_um':1.e6*contact,'end_clear_mm':1.e3*end_clear,
                 'minimum_lateral_contact_mm':1.e3*lateral}
print('Track',report['track'],flush=True)
assert slip<1.e-6 and contact<1.e-6 and lateral>.0029 and end_clear>.012
(ROOT/'interfaces.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
