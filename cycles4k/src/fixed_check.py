"""Compare Cycles render batches with individually evaluated parts on the original scanner."""
import bpy,json,numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fixed import groups,combine
from edit import ROOT
s=bpy.context.scene
s.frame_set(1)
def data(objects):
    dg=bpy.context.evaluated_depsgraph_get()
    verts=[];facets=[];grain=[]
    for o in objects:
        e=o.evaluated_get(dg)
        d=e.to_mesh()
        pos=np.empty(3*len(d.vertices),'f')
        d.vertices.foreach_get('co',pos)
        mat=np.array(e.matrix_world)
        verts.append(pos.reshape(-1,3)@mat[:3,:3].T+mat[:3,3])
        idx=np.empty(len(d.polygons),'i')
        d.polygons.foreach_get('material_index',idx)
        facets.append(np.array([m.as_pointer() for m in d.materials],dtype='int64')[idx])
        path=np.zeros(len(pos),'f')
        if (a:=d.attributes.get('Tool path')) is not None:a.data.foreach_get('vector',path)
        grain.append(path)
        e.to_mesh_clear()
    return np.concatenate(verts),np.concatenate(facets),np.concatenate(grain)
work=groups(s)
original={obs[0].name:(len(obs),*data(obs)) for obs in work}
leaves=set(o for group in work for o in group)
rest=[o for o in s.objects if o.type in {'MESH','CURVE','FONT'} and o not in leaves]
original['untouched']=(len(rest),*data(rest))
combine(s)
results=[]
for name,(n,before,surfaces,grain) in original.items():
    after,materials,paths=data(rest if name=='untouched' else [s.objects[name]])
    assert after.shape==before.shape,(name,after.shape,before.shape)
    err=float(np.linalg.norm(after-before,axis=-1).max())*1e6
    mismatch=int(np.count_nonzero(surfaces!=materials))
    assert np.array_equal(paths,grain),name
    results.append(dict(grain_vertices=int(np.count_nonzero(np.any(paths.reshape(-1,3)!=0,axis=1))),anchor=name,parts=n,verts=len(before),faces=len(surfaces),vertex_error_um=err,material_errors=mismatch))
    print(name,n,len(before),err,mismatch,flush=True)
assert max(x['vertex_error_um'] for x in results)<5 and not any(x['material_errors'] for x in results)
(ROOT/'fixed.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
