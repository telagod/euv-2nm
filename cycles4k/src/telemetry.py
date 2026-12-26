"""Record poses from the actual evaluated, retimed camera for the Chinese callouts."""
import bpy,sys,json,gzip
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit import ROOT,SEGMENTS,camera_frame
from shots import shot
from mathutils import Vector
s=bpy.context.scene
assert s.name.startswith('01 · Machine') and s.frame_end==3456
# Use the production Cycles near plane for all four rows of the projection matrix.
s.camera.data.clip_start=s.camera.data['render_near_m']
dg=bpy.context.evaluated_depsgraph_get()
objects=s.objects
heads=sorted((o for o in objects if o.name.startswith('Level channel')),key=lambda o:o.location.x)
assert len(heads)==3
frames={}
for low,high in SEGMENTS.values():
    for n in range(low,high+1):
        label=shot((camera_frame(n)-1)/24)[1]
        if label not in ('flight','air','vac','vacout','send','swap','back','parallel','track','exit',
                         'level','mask','pump','step','dose','cut'):continue
        s.frame_set(n)
        cam=s.camera.evaluated_get(dg)
        vp=cam.calc_matrix_camera(dg,x=3840,y=2160)@cam.matrix_world.normalized().inverted()
        def pos(name):
            return tuple(objects[name].evaluated_get(dg).matrix_world.translation)
        sample={'vp':[list(r) for r in vp]}
        if label=='flight':
            q=objects['Sn / 025 um'].evaluated_get(dg)
            sample['tin']=pos(q.name) if q.scale.x>.2 else None
        elif label=='level':
            sample['table']=pos('Table B')
            sample['channels']=[o.evaluated_get(dg).matrix_world.to_scale().x>.5 for o in heads]
        elif label=='mask':sample['mask']=pos('Face mask')
        elif label=='pump':sample['angle']=objects['Pump butterfly'].evaluated_get(dg).rotation_euler.x
        elif label in ('step','dose'):
            for i in (2,3):sample['f'+str(i)]=pos('W17 field %02d'%i)
        elif label!='cut':
            for w in ('W17','W16'):sample[w]=pos(w)
        frames[n]=sample
dest=ROOT/'telemetry.json.gz'
with gzip.open(dest,'wt',encoding='utf8') as f:
    json.dump(frames,f,separators=(',',':'))
print('Evaluated camera callouts',len(frames),dest.name,flush=True)
