"""Bound the near-plane slab by a sphere. Check it against evaluated Blender surfaces."""
import bpy,sys,json
from math import sqrt,hypot
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit import ROOT,shutter
from fixed import combine

def bvh(ob,dg):
    if ob.type=='MESH':return BVHTree.FromObject(ob,dg)
    obj=ob.evaluated_get(dg)
    mesh=obj.to_mesh()
    result=BVHTree.FromPolygons([v.co for v in mesh.vertices],[p.vertices[:] for p in mesh.polygons])
    obj.to_mesh_clear()
    return result

def inspect(reel):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'reels'/(reel+'.blend')),load_ui=False)
    s=bpy.context.scene
    combine(s)
    dg=bpy.context.evaluated_depsgraph_get()
    assets=[]
    for obj in s.objects:
        if obj.type not in {'MESH','CURVE','FONT'} or obj.hide_render or not obj.visible_camera:continue
        deform=obj.data.shape_keys or obj.data.animation_data
        assets.append((obj,None if deform else bvh(obj,dg)))
    cam=s.camera
    data=cam.data
    guard=.0002
    assert data.type=='PERSP' and data['render_near_m']<=data.clip_start
    tests=0
    maximum=0
    alerts=[]
    for f in range(1,s.frame_end+1):
        half=shutter(cam.name,f)/2
        for t in ([f-half,f,f+half] if half else [f]):
            s.frame_set(int(t),subframe=t-int(t))
            tests+=1
            slope=max(hypot(v.x,v.y)/-v.z for v in data.view_frame(scene=s))
            iris=0
            if data.dof.use_dof:
                assert data.dof.aperture_ratio==1 and data.dof.focus_distance>data.clip_start
                iris=.0005*data.lens/data.dof.aperture_fstop
            radius=hypot(data.clip_start,iris+data.clip_start*slope)
            maximum=max(maximum,radius)
            origin=cam.matrix_world.translation
            for ob,tree in assets:
                m=ob.matrix_world
                if not m.determinant():
                    # At turn-on a guide can have finite radius and zero length.
                    # Bound its entire transformed box without inverting a singular matrix.
                    lin=m.to_3x3()
                    if any(v.length_squared for v in lin.col):
                        corners=[m@Vector(p) for p in ob.bound_box]
                        lower=hypot(*(max(min(x)-q,0,q-max(x)) for q,x in zip(origin,zip(*corners))))
                        if lower<radius+guard:alerts.append([t,ob.name,lower,radius])
                    continue
                inv=m.inverted()
                a=inv.to_3x3()
                # Frobenius for the broad phase. For candidates, the maximum
                # absolute row sum of A^T A bounds the squared spectral norm.
                scale=sqrt(sum(x*x for row in a for x in row))
                obj=tree if tree is not None else bvh(ob,dg)
                hit,_,_,d=obj.find_nearest(inv@origin,(radius+guard)*scale)
                if hit is None:continue
                scale=sqrt(max(sum(abs(x) for x in row) for row in a.transposed()@a))
                if d/scale<radius+guard:
                    alerts.append([t,ob.name,d/scale,radius])
        if f%400==0:print('NEAR',reel,f,len(alerts),flush=True)
    print(reel,tests,'alerts',len(alerts),alerts[:4],flush=True)
    return dict(camera=cam.name,frames=s.frame_end,samples=tests,surfaces=len(assets),
                viewport_mm=data.clip_start*1000,cycles_mm=data['render_near_m']*1000,
                guard_mm=guard*1000,max_sphere_mm=maximum*1000,candidates=alerts)
report={key:inspect(key) for key in ('Machine','Interior')}
(ROOT/'near.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
assert not any(item['candidates'] for item in report.values())
