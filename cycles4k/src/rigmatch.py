"""Optional prior-version audit. Supply the former scanner conformed for the same cameras."""
from pathlib import Path
import bpy,runpy,sys,numpy as np,json
root=Path(__file__).resolve().parents[1]
old=Path(sys.argv[-1]).resolve()
assert root!=old
def rig(base):
    bpy.ops.wm.open_mainfile(filepath=str(base/'reels/Machine.blend'),load_ui=False)
    s=bpy.context.scene
    count=len(s.objects)
    m=runpy.run_path(str(root/'src/inspection.py'))
    shots={}
    for tag,caption,f,xyz,d,w in m['CLOSEUPS']:
        s.frame_set(f)
        m['pose'](tag,xyz,d,w)
        bpy.context.view_layer.update()
        cam=m['cam']
        lamps=m['lights']
        poses=np.stack([np.array(o.matrix_world) for o in (cam,*lamps)])
        p=np.array([cam.data.lens,cam.data.dof.focus_distance,cam.data.dof.aperture_fstop,s.view_settings.exposure,
                    *[x for l in lamps for x in (l.data.energy,l.data.size,l.data.size_y,*l.data.color)]])
        states=np.stack([np.array(s.objects[k].matrix_world) for k in ('W17','W16','Table A','Table B','Outer slit','Inner slit','AIR wrist','VAC wrist','Lift B','Lift lock','RS Y drive')])
        shots[tag]=(f,poses,p,states)
    return count,shots
a,b=rig(old),rig(root)
report=dict(earlier=a[0],current=b[0],matched={})
for tag,(f,p,e,states) in b[1].items():
    f0,p0,e0,x=a[1][tag]
    assert f0==f
    row=report['matched'][tag]=dict(frame=f,rig_max=float(np.max(abs(p-p0))),
          settings_max=float(np.max(abs(e-e0))),motion_max=float(np.max(abs(states-x))))
    assert row['rig_max']==row['settings_max']==row['motion_max']==0,(tag,row)
print('Camera and pose matches',len(report['matched']),'objects',a[0],b[0],flush=True)
(root/'rigmatch.json').write_text(json.dumps(report,indent=2)+'\n')
