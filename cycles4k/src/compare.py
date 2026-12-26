"""Compare delivered camera scenes and numerical products with a clean build on the same host."""
from pathlib import Path
import sys,bpy,hashlib,numpy as np,json,gzip
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit import ROOT,REELS
def summary(file):
    bpy.ops.wm.open_mainfile(filepath=str(Path(file).resolve()),load_ui=False)
    s=bpy.context.scene
    s.frame_set(1)
    assert s.render.engine=='CYCLES' and not bpy.data.libraries
    assert not bpy.utils.blend_paths(absolute=False,packed=False)
    images=[i for i in bpy.data.images if i.source=='FILE']
    assert all(i.packed_file for i in images)
    def digest(items):
        result=hashlib.sha256()
        for b in items: result.update(b)
        return result.hexdigest()
    def array(collection,prop,dim=3,typ='f'):
        a=np.empty(len(collection)*dim,typ)
        collection.foreach_get(prop,a)
        return memoryview(a)
    def poses():
        for o in sorted(s.objects,key=lambda o:o.name):
            yield str((o.name,o.type,o.parent and o.parent.name,o.data and o.data.name,o.hide_render,
                           o.visible_camera,o.visible_glossy,o.visible_diffuse,o.visible_transmission,o.visible_shadow,
                           [m.name for m in o.material_slots])).encode()
            yield np.array(o.matrix_world,dtype='f').tobytes()
    faces={}
    def geo():
        for m in sorted(bpy.data.meshes,key=lambda m:m.name):
            yield m.name.encode()
            yield array(m.vertices,'co')
            if (a:=m.attributes.get('Tool path')) is not None:yield array(a.data,'vector')
            faces[m.name]=digest([array(m.loops,'vertex_index',1,'i'),array(m.polygons,'loop_start',1,'i'),
                                  array(m.polygons,'material_index',1,'i'),array(m.polygons,'use_smooth',1,'?')])
    def shapes():
        for m in sorted(bpy.data.shape_keys,key=lambda m:m.name):
            yield m.name.encode()
            for block in m.key_blocks:
                yield block.name.encode()
                yield array(block.data,'co')
    def keys():
        for a in sorted(bpy.data.actions,key=lambda a:a.name):
            yield a.name.encode()
            for c in a.fcurves:
                yield c.data_path.encode()+str(c.array_index).encode()
                yield array(c.keyframe_points,'co',2)
                yield array(c.keyframe_points,'handle_left',2)
                yield array(c.keyframe_points,'handle_right',2)
                yield array(c.keyframe_points,'interpolation',1,'i')
    lens=s.camera.data
    return dict(objects=len(s.objects),markers=sorted((m.frame,m.name) for m in s.timeline_markers),packed=len(images),pattern=s.cycles.sampling_pattern,
                camera=[s.camera.name,lens.lens,lens.clip_start,lens.get('render_near_m'),lens.clip_end],
                transforms=digest(poses()),vertices_and_grain=digest(geo()),
                shapes=digest(shapes()),keyframes=digest(keys())),faces

def canonical(file,mesh):
    # Face ordering can differ between Blender versions. Preserve polygon
    # winding, vertex indices, material and shading in the comparison.
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False)
    faces=[]
    for p in bpy.data.meshes[mesh].polygons:
        v=tuple(p.vertices)
        j=v.index(min(v))
        faces.append((v[j:]+v[:j],p.material_index,p.use_smooth))
    return sorted(faces)

cold=Path(sys.argv[-1]).resolve()
assert cold!=ROOT
report={}
reels=report['scenes']={}
for key in [*dict.fromkeys(name for name,_,_ in REELS),'Interior']:
    paths=[p/'reels'/(key+'.blend') for p in (ROOT,cold)]
    (a,f),(b,g)=map(summary,paths)
    assert a==b and f.keys()==g.keys(),(key,a,b)
    row=reels[key]=dict(**a,meshes=len(f),reordered={})
    for m in f:
        if f[m]!=g[m]:
            before,after=[canonical(path,m) for path in paths]
            assert before==after,(key,m)
            row['reordered'][m]=len(before)
    print(key,a['objects'],row['reordered'],flush=True)

# Only generation outputs. The reference Sn spectrum is a source input.
tables=report['matching_csv']=[]
for name in ('assembly/collector','assembly/edge','plasma4k/energy','plasma4k/bend','plasma4k/moments'):
    file='models/'+name+'.csv'
    assert (ROOT/file).read_bytes()==(cold/file).read_bytes(),file
    tables.append(file)
arrays=report['array_max_abs_difference']={}
for file in ('plasma4k/sheet','plasma4k/fields','plasma4k/spectrum','slowmotion/absorption'):
    a,b=[np.load(root/'models'/(file+'.npz')) for root in (ROOT,cold)]
    assert a.files==b.files
    for field in a.files:
        x,y=a[field],b[field]
        assert x.shape==y.shape and x.dtype==y.dtype
        error=0. if np.array_equal(x,y) else float(np.max(abs(x-y)))
        assert error<1.e-12,(file,field,error)
        arrays[file+'.'+field]=error
    a.close();b.close()

deltas=report['numerical_differences']={}
def compare(a,b,path):
    if a==b:return
    if type(a) is dict:
        assert a.keys()==b.keys()
        for k in a:compare(a[k],b[k],path+'.'+k)
    elif type(a) is list:
        assert len(a)==len(b)
        for k,(x,y) in enumerate(zip(a,b)):compare(x,y,path+'.'+str(k))
    else:
        assert abs(a-b)<1.e-9,(path,a,b)
        deltas[path]=[a,b]
report['checked_reports']=[]
for name in ('base','checks','detail','clearance','hardware','landing','front','interfaces','vessel','meter','interior','near','cone','fixed','volume',
             'microscope','models/assembly/source','models/plasma4k/checks'):
    a,b=[json.loads((root/(name+'.json')).read_text()) for root in (ROOT,cold)]
    if name=='base':report['base_versions']=[x['inventory'].pop('blender') for x in (a,b)]
    compare(a,b,name)
    report['checked_reports'].append(name)
a,b=[gzip.decompress((root/'telemetry.json.gz').read_bytes()) for root in (ROOT,cold)]
assert a==b
report['identical_callouts']=len(json.loads(a))
(ROOT/'reproduction.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('Cold build comparison complete',report['identical_callouts'],flush=True)
