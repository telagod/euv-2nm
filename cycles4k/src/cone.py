"""Local clearance test for the illustrative exit shroud. Does not ray-trace an objective prescription."""
from pathlib import Path
import bpy,sys,json,math,collections
from mathutils import Vector
def iris(scene,origin,mm):
    dg=bpy.context.evaluated_depsgraph_get()
    count=0
    hits=collections.Counter()
    worst=0.
    # 27 points including the four corners of the 26 x 2 mm illuminated slit.
    for j in range(9):
        for y in (-1.,0.,1.):
            start=origin+mm*Vector((-13+3.25*j,y,.002))
            for na in (.02,.11,.22,.29,.33):
                k=na/math.sqrt(1.-na*na)
                for i in range(48):
                    t=math.tau*(i+.113*j)/48
                    d=Vector((k*math.cos(t),k*math.sin(t),1.)).normalized()
                    ok,p,n,idx,obj,m=scene.ray_cast(dg,start,d,distance=mm*164/d.z)
                    count+=1
                    if ok:
                        hits[obj.name]+=1
                        worst=max(worst,(p-origin).z/mm)
    return dict(count=count,obstructed=sum(hits.values()),hits=hits,max_z_mm=worst)

if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    file=Path(sys.argv[-1])
    reports={}
    for label,source in [('before','models/02-Wafer.blend'),('after','reels/Field.blend')]:
        bpy.ops.wm.open_mainfile(filepath=str(root/source),load_ui=False)
        s=bpy.context.scene
        s.frame_set(120)
        reports[label]=iris(s,Vector((0,0,0)),1.)
        print(label,reports[label],flush=True)
    file.write_text(json.dumps(reports,indent=2,ensure_ascii=False)+'\n')
    assert reports['after']['obstructed']==0
