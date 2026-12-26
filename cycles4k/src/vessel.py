"""Closed load-lock geometry, orthographic leak screens and pump sensitivity in the saved camera scene."""
from pathlib import Path
import sys,bpy,json
from mathutils.bvhtree import BVHTree
from collections import Counter
from math import pi,exp,log
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from cycle import LOCK_VOLUME_L,PUMP_L_S
from motion import bounds
s=bpy.context.scene
s.frame_set(804)
B=s.objects
g=bpy.context.evaluated_depsgraph_get()
def bb(name):return bounds(B[name].evaluated_get(g))
L=bb('Outer jamb -1')[1].x;R=bb('Inner jamb -1')[0].x
F=bb('LL · front header')[1].y;D=bb('Pump wall')[0].y
Z=bb('Airlock bed')[1].z
U=bb('LL · lens retainer')[1].z
q=bb('Silicon W17')
T=q[1].z+.012
assert B['Pressure cover'].matrix_world.to_scale().length>0
# Include all evaluated surfaces near the chamber, independent of material or shading.
vertices=[];face=[];labels=[]
for o in B:
    if o.type not in ('MESH','FONT','CURVE') or o.matrix_world.to_3x3().determinant()==0:continue
    v=o.evaluated_get(g)
    a,b=bounds(v)
    if b.x<L-.1 or a.x>R+.1 or a.y>D+.06 or b.y<F-.06 or b.z<Z-.1 or a.z>U+.05:continue
    m=v.to_mesh()
    m.calc_loop_triangles()
    start=len(vertices)
    vertices.extend(v.matrix_world@u.co for u in m.vertices)
    face.extend(tuple(i+start for i in f.vertices) for f in m.loop_triangles)
    labels.extend([v.name]*len(m.loop_triangles))
    v.to_mesh_clear()
tree=BVHTree.FromPolygons(vertices,face,all_triangles=True)
def ceiling(nx,ny):
    total=0
    hits=Counter()
    for i in range(nx):
        x=L+(R-L)*(i+.5)/nx
        for j in range(ny):
            y=F+(D-F)*(j+.5)/ny
            p,_,k,_=tree.ray_cast((x,y,T),(0,0,1),U-T+.0001)
            if k is not None:
                hits[labels[k].split('.')[0]]+=1
                total+=p.z-Z
    return dict(grid=[nx,ny],through=nx*ny-sum(hits.values()),first_hits=hits,
                core_l=total*1.e3*(D-F)*(R-L)/(nx*ny))

# A gate slot and the entire side wall are separate tests. The latter includes
# the junctions between the jambs, roof, bed and the two short vertical walls.
def panel(axis,sign,u,v,z1,z2,n,m):
    a,b=(L,R) if axis==0 else (F,D)
    x=(a if sign<0 else b)-.001*sign
    extent=.090 if axis==0 else .036
    d=(sign,0,0) if axis==0 else (0,sign,0)
    hits=Counter()
    for i in range(n):
        y=u+(v-u)*(i+.5)/n
        for j in range(m):
            z=z1+(z2-z1)*(j+.5)/m
            origin=(x,y,z) if axis==0 else (y,x,z)
            _,_,k,_=tree.ray_cast(origin,d,extent)
            if k is not None:hits[labels[k].split('.')[0]]+=1
    return dict(grid=[n,m],through=n*m-sum(hits.values()),first_hits=hits)

top=[ceiling(n,n+21) for n in (220,440,880)]
panels={}
slots_l=0.
end=bb('LL · front header')[0].z
for sign,side in ((-1,'Outer'),(1,'Inner')):
    lo,hi=bb('Blade '+side)
    u=bb(side+' jamb -1')[1].y
    v=bb(side+' jamb 1')[0].y
    depth=L-hi.x if sign<0 else lo.x-R
    slots_l+=(v-u)*(hi.z-lo.z)*depth*1.e3
    panels[side+'_slit']=panel(0,sign,u,v,lo.z,hi.z,402,108)
    panels[side+'_wall']=panel(0,sign,F,D,Z,end,round((D-F)*2000),round((end-Z)*2000))
    panels['front' if sign<0 else 'rear']=panel(1,sign,L,R,Z,end,round((R-L)*2000),round((end-Z)*2000))

# Positive controls through the reopened doors at the same point above the blade path.
controls={}
ports={}
for frame,side in ((690,-1),(804,0),(875,1)):
    s.frame_set(frame)
    paths=[]
    for sign in (-1,1):
        origin=((L if sign<0 else R)-sign*.001,(F+D)*.5,T+.016)
        did_hit,_,_,_,obj,_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),origin,(sign,0,0),distance=.09)
        paths.append(obj.name if did_hit else 'open')
        assert did_hit==(sign!=side),(frame,sign,paths)
    controls[str(frame)]=paths
    live=[]
    # Start just behind the glass. Check the actual cut through both
    # outboard guides and which moving surface is visible in each port.
    for pane in (o for o in B if o.name.startswith('LL · rod glass')):
        a,b=bb(pane.name)
        start=(a+b)*.5
        sign=-1 if start.x<L else 1
        start.x=a.x-.0001 if sign>0 else b.x+.0001
        hit,_,_,_,obj,_=s.ray_cast(bpy.context.evaluated_depsgraph_get(),start,(-sign,0,0),distance=.062)
        assert hit and obj.name.startswith('Valve insert' if sign==side else 'Plunger'),(frame,pane.name,obj)
        live.append(obj.name)
    assert len(live)==4
    ports[str(frame)]=live
s.frame_set(804)

# First upper boundary minus bed, two slot recesses, front window recess and
# displaced silicon. Exclude the pump duct. Fine fittings are in the uncertainty.
lo,hi=bb('LL · front viewport')
pane_l=(hi.x-lo.x)*(hi.z-lo.z)*(F-hi.y)*1.e3
silicon_l=pi*(q[1].x-q[0].x)*(q[1].y-q[0].y)*(q[1].z-q[0].z)*250
net_l=top[-1]['core_l']+slots_l+pane_l-silicon_l
t=json.loads((ROOT/'checks.json').read_text())['vacuum']['integral_s']
def excess(v,speed):return (101325-5)*exp(-speed*t/v)
pump=dict(time_s=t,model_l=LOCK_VOLUME_L,speed_l_s=PUMP_L_S,min_speed_l_s=net_l*log((101325-5)/.5)/t,
          old_speed_72_l_s_excess_pa=excess(net_l,72.),
          excess_pa_by_volume_percent={str(i):excess(net_l*i/100,PUMP_L_S) for i in (90,100,110)})
r=dict(frame=804,top=top,panels=panels,outer_inner_controls=controls,actuator_views=ports,slot_l=slots_l,
       pane_l=pane_l,silicon_l=silicon_l,estimate_l=net_l,pump=pump)
print('Load lock',net_l,pump,flush=True)
assert not any(row['through'] for row in top+list(panels.values())),r
assert abs(top[-1]['core_l']-top[-2]['core_l'])<.1
assert round(net_l)==LOCK_VOLUME_L and pump['excess_pa_by_volume_percent']['110']<.5
(ROOT/'vessel.json').write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n')
