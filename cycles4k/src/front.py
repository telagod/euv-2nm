"""Read the advancing display edge directly from the printed and silicon meshes."""
from pathlib import Path
from mathutils import Vector
import bpy,sys,json,statistics
s=bpy.context.scene
B=s.objects
slit=B['Slit WT']
switch=slit.animation_data.action.fcurves.find('scale',index=0)
edges=[]
old=0
for key in switch.keyframe_points:
    x,y=key.co
    if y!=old:
        edges.append(x)
    old=y
assert len(edges)==244
def pose(time):
    s.frame_set(int(time),subframe=time-int(time))
def crossing(code,k,start,end):
    die,=B['%s field %02d'%(code,k)].children
    wafer=B['Silicon '+code]
    top=max(p.co.z for p in wafer.data.vertices)
    def relative_z():
        height=(wafer.matrix_world@Vector((0,0,top))).z
        return [((die.matrix_world@Vector(p)).z-height)*1e6 for p in die.bound_box]
    pose(start)
    before=max(relative_z())
    y0=die.matrix_world.translation.y
    pose(end)
    after=min(relative_z())
    travel=die.matrix_world.translation.y-y0
    sign=1 if travel>0 else -1
    assert .03495<abs(travel)<.03505 and before<=1 and after>=15,(code,k,travel,before,after)
    first=[];horizontal=[]
    for j in range(1,10):
        time=start+(end-start)*j/10
        pose(time)
        assert slit.scale.x>0
        # The wafer is level. Intersect the tilted pattern with the actual top at its centreline.
        mx=wafer.matrix_world
        assert mx[2][0]==mx[2][1]==0
        height=(mx@Vector((0,0,top))).z
        m=die.matrix_world
        v=die.data.vertices[0].co
        y=(height-m[2][3]-m[2][2]*v.z)/m[2][1]
        p=m@Vector((0,y,v.z))
        edge=min(sign*(slit.matrix_world@v.co).y for v in slit.data.vertices)
        first.append((sign*p.y-edge)*1e6)
        horizontal.append(abs(p.x-slit.matrix_world.translation.x)*1e6)
    return dict(field=k,scan=sign,signed_edge_um=first,max_axis_um=max(horizontal),
                before_high_um=before,after_low_um=after)

def audit(code,gate):
    fields=[crossing(code,i+1,*interval) for i,interval in enumerate(gate)]
    err=[n for f in fields for n in f['signed_edge_um']]
    return dict(count=len(err),peak_um=max(map(abs,err)),rms_um=statistics.mean(v*v for v in err)**.5,
            max_axis_um=max(f['max_axis_um'] for f in fields),before_high_um=max(f['before_high_um'] for f in fields),
            after_low_um=min(f['after_low_um'] for f in fields),fields=fields)
pairs=list(zip(edges[::2],edges[1::2]))
result={'W16':audit('W16',pairs[:61]),'W17':audit('W17',pairs[61:])}
for name,q in result.items():print(name,{k:v for k,v in q.items() if k!='fields'},flush=True)
Path(sys.argv[-1]).write_text(json.dumps(result,indent=2)+'\n')
assert all(q['peak_um']<30 and q['max_axis_um']<5 for q in result.values())
