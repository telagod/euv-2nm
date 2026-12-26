"""Reopen both files. Check visible instrument motion against evaluated source poses."""
import bpy,sys,json,numpy as np
from pathlib import Path
from math import acos,degrees
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from shots import INTERIOR_N as N,INTERIOR_WINDOWS as windows,CLOSEUPS
def scene(name):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'reels'/(name+'.blend')),load_ui=False)
    assert not bpy.data.libraries and not bpy.utils.blend_paths(absolute=False,packed=False)
    s=bpy.context.scene
    assert s.render.engine=='CYCLES'
    for j in range(13):
        line=s.objects['EUV %02d'%j]
        assert line.visible_camera and not line.visible_glossy
    return s
original=scene('Machine')
# Observable rigid and driven parts. Digital camera section controls are
# checked separately, since the new lens looks through different windows.
rigs=[o.name for o in original.objects if o.animation_data and o.type!='CAMERA'
      and not o.users_collection[0].name.startswith('47 ')]
assert all(name in rigs for name in ('W17','Outer slit','Lift B','AIR joint 1','Table B','EUV wave front'))
turn=[]
pixels={}
def sample(s,times,inspection=False):
    rows=np.empty((len(times),len(rigs),4,4),'f')
    items=[s.objects[n] for n in rigs]
    for k,t in enumerate(times):
        s.frame_set(int(t),subframe=t-int(t))
        rows[k]=[np.asarray(o.matrix_world) for o in items]
        if k%N==0:print(s.name,k+1,flush=True)
        if inspection:
            cam=s.camera
            if t in (559,567,575,600,610,620,630):
                # Actual screen positions of I1/I3 ray origins and the first printed field.
                pixels[t]={}
                for name in (['EUV 02','EUV 04'] if t<577 else ['W17 field 01']):
                    p=world_to_camera_view(s,cam,s.objects[name].matrix_world.translation)
                    pixels[t][name]=[p.x,1.-p.y]
            rot=cam.rotation_quaternion.copy()
            if k%N==0:turn.append(0.)
            else:turn[-1]=max(turn[-1],degrees(2*acos(min(1,abs(rot.dot(previous))))))
            previous=rot
            assert cam.data.dof.use_dof and cam.data.clip_start<cam.data.dof.focus_distance
            if k//N==2:assert s.objects['Pressure cover'].scale.x>.99
            if k//N==8:assert s.objects['Folded mirrors'].scale.x>.99
    return rows
# Blender evaluates timeline positions in single precision. Recompute every
# mapped source time directly from the two endpoints, not the saved camera keys.
clock=[a+(b-a)*i/(N-1) for a,b in windows for i in range(N)]
src=sample(original,clock)
x=scene('Interior')
assert x.frame_end==len(clock) and x.camera.name=='Inspection'
assert sorted(m.frame for m in x.timeline_markers)==list(range(1,len(clock)+1,N))
dst=sample(x,range(1,len(clock)+1),True)
gap=abs(src-dst)
frame,index,*_=np.unravel_index(gap.argmax(),gap.shape)
report=dict(objects=len(rigs),frames=len(clock),checked_matrices=len(clock)*len(rigs),
    maximum_component=float(gap.max()),translation_peak_um=float(np.linalg.norm(gap[:,:,:3,3],axis=-1).max()*1.e6),
    peak_frame=int(frame)+1,peak_object=rigs[index],shots=[],projected_optics=pixels)
for k,(a,b) in enumerate(windows):
    first=k*N+1
    report['shots'].append(dict(shot=CLOSEUPS[k][1],machine=[a,b],interior=[first,first+N-1],maximum_rotation_step_deg=turn[k]))
print('Interior pose check',report,flush=True)
assert report['translation_peak_um']<2 and report['maximum_component']<.00001
assert max(shot['maximum_rotation_step_deg'] for shot in report['shots'])<.5
(ROOT/'interior.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
