"""Verify the camera hand-off from the centre ray to the slit against the real shutter and silicon."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
B=s.objects
slit=B['Slit WT']
stem=B['EUV 12']
guides=[o for o in B if o.name.startswith('Slit fan')]
assert len(guides)==10
gate=slit.animation_data.action.fcurves.find('scale',index=0)
off=next(k.co.x for k in gate.keyframe_points if k.co.x>2065 and k.co.y==0)
times=sorted({i/4 for i in range(2064*4,2113*4+1)}|{off-.025,off,off+.025})
def tip(o):
    z=[v.co.z for v in o.data.vertices]
    return min((o.matrix_world@V((0,0,h)) for h in (min(z),max(z))),key=lambda p:p.z)
def projected_boxes():
    die,=B['W17 field 01'].children
    if min((die.matrix_world@V(p)).z for p in die.bound_box)<=B['W17'].matrix_world.translation.z:
        return
    u,v=(max(p[i] for p in die.bound_box) for i in (0,1))
    def corners(a,b):
        points=[]
        for x,y in ((a,-.73),(b,-.73),(b,.73),(a,.73)):
            p=die.matrix_world@V((x*u,y*v,0))
            q=world_to_camera_view(s,s.camera,p)
            points.append((q.x,1.-q.y))
        return points
    return dict(field=corners(-.80,.80),left=corners(-1.75,-1.23),right=corners(1.23,1.75))
mismatch=[];miss={};over=[];axis=[];gaps=[];rois={}
dg=bpy.context.evaluated_depsgraph_get()
for t in times:
    s.frame_set(int(t),subframe=t-int(t))
    if int(t)==t and 2065<=t<2113 and (area:=projected_boxes()):
        rois[int(t)]=area
    on=slit.scale.x>0
    active=[o for o in guides if o.scale.x>0]
    if (stem.scale.x>0)!=on or len(active)!=(10 if on and t>=2065 else 0):mismatch.append(t)
    if not on:continue
    pos=tip(stem)
    wafer=B['Silicon W17'].evaluated_get(dg)
    m=wafer.matrix_world;inv=m.inverted()
    ok,hit,_,_=wafer.ray_cast(inv@(pos+V((0,0,.005))),inv.to_3x3()@V((0,0,-1)))
    assert ok
    miss[t]=abs(pos.z-(m@hit).z)*1000
    axis.append((pos.xy-slit.matrix_world.translation.xy).length*1000)
    half=[max(p[i] for p in slit.bound_box) for i in (0,1)]
    for o in active:
        v=slit.matrix_world.inverted()@tip(o)
        over.append(1000*min(half[0]-abs(v.x),half[1]-abs(v.y)))
        gaps.append(abs(v.z)*1000)
report=dict(samples=len(times),close_frame=off,gate_errors=mismatch,
            chief_z_2076_mm=miss[2076],chief_z_max_mm=max(miss.values()),axis_xy_max_mm=max(axis),
            endpoints=len(gaps),slit_margin_min_mm=min(over) if over else None,
            slit_z_max_mm=max(gaps) if gaps else None,guide_glossy=stem.visible_glossy)
print('Landing',report,flush=True)
out=Path(sys.argv[-1])
out.write_text(json.dumps(dict(**report,field_view=rois),indent=2)+'\n')
assert not mismatch and not stem.visible_glossy
assert max(miss.values())<.020 and max(axis)<.1 and min(over)>.2 and max(gaps)<.002
