"""Reopen Run.blend, sample the swept volumes against stationary hardware in the uncut view."""
import sys,bpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from cycle import *
from motion import V,B,Z,rect,puck,bounds,BVHTree
from collections import defaultdict
s=bpy.context.scene
s.frame_set(1)
dg=bpy.context.evaluated_depsgraph_get()
static=[];faces=[];names=[];hits=defaultdict(set)
for ob in s.objects:
    if ob.type not in ('MESH','CURVE'):continue
    branch=ob
    while branch.parent and not branch.animation_data:branch=branch.parent
    if branch.animation_data and not branch.users_collection[0].name.startswith('47'):continue
    ob=ob.evaluated_get(dg)
    lo,hi=bounds(ob)
    if lo.x>5.32 or hi.x<-.65 or hi.z<.917 or lo.z>1.19 or lo.y>.59 or hi.y<-1.3:continue
    m=ob.to_mesh()
    ofs=len(static)
    static.extend(ob.matrix_world@v.co for v in m.vertices)
    for p in m.polygons:
        faces.append(tuple(ofs+i for i in p.vertices));names.append(ob.name)
    ob.to_mesh_clear()
fixed=BVHTree.FromPolygons(static,faces)
def test(k,h):
    for _,b in h.overlap(fixed):hits[k+' / '+names[b]].add(round(f,1))
def at(k):return B[k].matrix_world.translation
def hull(o):
    m=o.matrix_world
    bb=[m@V(v) for v in o.bound_box]
    c=sum(bb,V((0,0,0)))/8
    return rect(c,*(o.dimensions*.5),m.to_3x3().col[0].normalized())
arms={tag:[q for q in s.objects if q.name.startswith(tuple(tag+' '+key for key in ('arm','neck','yoke','tine')))] for tag in ('AIR','VAC')}
movers=[o for o in s.objects if o.name.startswith(('Track slider','Linear slide','Moving carriage','Mover ','Ceramic carrier ','Fine positioner '))]
cached={};count=0
# Moving interfaces are tested separately from the fixed BVH. The carrier pin
# can pass through the yoke gap but cannot cross a tine or a closed valve.
tips=[o.name for o in s.objects if o.name.startswith(('Pin tip','Lock tip'))]
near=1.; blade=1.;nchecks=0
def moving(o):
    m=o.matrix_world.copy()
    if o.name in cached and cached[o.name]==m:return False
    cached[o.name]=m;return True
seq=[i/2 for i in range(2,2*FRAMES+1) if i<2*51*FPS or i>=2*110*FPS]+list(range(51*FPS,110*FPS))
for f in seq:
    s.frame_set(int(f),subframe=f-int(f))
    for tag,parts in arms.items():
        if not moving(B[tag+' wrist']):continue
        count+=1
        for ob in parts:
            test(ob.name,hull(ob))
            if not ob.name.startswith((tag+' tine',tag+' neck',tag+' yoke')):continue
            m=ob.matrix_world.inverted()
            ext=ob.dimensions/2
            for n in tips:
                tip=m@at(n)
                if -.007<tip.z<.055:
                    nchecks+=1
                    near=min(near,hypot(max(0,abs(tip.x)-ext.x),max(0,abs(tip.y)-ext.y))-.0049)
            for n in ('Blade Outer','Blade Inner'):
                v=m@at(n)
                # The blade cylinder surrogate is over-conservative in plan, so
                # use actual projected corners for the two axis-aligned doorways.
                w=ob.matrix_world
                if abs(w.translation.x-at(n).x)<.007+abs(w[0][0])*ext.x+abs(w[0][1])*ext.y:
                    blade=min(blade,v.z-.054-ext.z)
        test(tag+' hub',puck(at(tag+' wrist')-Z*.036,.046,.0305))
        test(tag+' elbow',puck(at(tag+' joint 2'),.07,.039))
    for ob in movers:
        if moving(ob):test(ob.name,hull(ob))
    if moving(B['W17']):test('W17',puck(at('W17')-.5*TH*Z,.15,TH*.5,64))
    if moving(B['W16']):test('W16',puck(at('W16')-.5*TH*Z,.15,TH*.5,64))
    if moving(B['Prealign theta']):test('Rotary nest',puck(at('Prealign theta')-.010775*Z,.047,.009))
report={'frames':len(seq),'fixed':len(set(names)),'moving_arm_samples':count,
        'tip_pairs':nchecks,'pin_to_fork_xy_mm':1000*near,'valve_to_fork_z_mm':1000*blade,
        'hits':{k:[len(v),min(v),max(v)] for k,v in hits.items()}}
print('BVH',report,flush=True)
(ROOT/'clearance.json').write_text(json.dumps(report,indent=2))
assert not hits and nchecks>100 and near>.001 and blade>.06,report
