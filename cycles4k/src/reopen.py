"""Check both editing channels, decode nine finished frames and compare the retimed rigs."""
import bpy, json, sys
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit import ROOT, TOTAL, RATE, chapters, frames as frame_map
folder=Path(sys.argv[-1]).resolve()
folder.mkdir(exist_ok=True,parents=True)
s,m,*micro=sorted(bpy.data.scenes,key=lambda sc:sc.name)
assert s==bpy.context.scene and len(micro)==6 and not bpy.data.libraries
assert (s.frame_start,s.frame_end,s.render.fps,s.render.resolution_x,s.render.resolution_y)==(1,TOTAL,RATE,3840,2160)
files=sorted(set(bpy.utils.blend_paths(absolute=False,packed=False)))
assert all(sc.render.engine=='CYCLES' for sc in (s,m,*micro))
for path in files:
    assert path.startswith('//') and Path(bpy.path.abspath(path)).is_file(),path
for img in bpy.data.images:
    if img.source=='FILE':assert img.packed_file,img.name
shots=sorted((q for q in s.sequence_editor.sequences if q.channel==1),key=lambda q:q.frame_final_start)
channels=s.sequence_editor.channels
assert channels[1].mute and not channels[2].mute
preview=s.sequence_editor.active_strip
assert (preview.channel,preview.mute,preview.frame_duration,preview.filepath)==(2,False,TOTAL,'//NXE-Cycles-4K.mp4')
assert len(shots)==len(s.timeline_markers)==len(list(chapters()))
assert sum(q.type=='SCENE' for q in shots)==23
source_frames=list(frame_map())
scenes=dict(zip(['Machine','Tin','Plasma','Field','Mask','Focus','Resist'],(m,*micro)))
for q,(at,end,group,offset,name) in zip(shots,chapters()):
    assert not q.mute and (q.frame_final_start,q.frame_final_end)==(at+1,end+1)
    assert s.timeline_markers[name].frame==at+1
    reel,start=source_frames[at]
    assert q.scene==scenes[reel] and q.frame_offset_start==start-1
    assert q.frame_offset_start+end-at<=q.scene.frame_end
frames=[37,1071,1829,2108,3243,3371,3542,3728,4730]
report=dict(scenes={sc.name:len(sc.objects) for sc in (s,m,*micro)},paths=files,chapters=len(shots),
            native=23,frames=TOTAL,blender_decoded=frames,
            channels={c.name:dict(mute=c.mute) for c in (channels[1],channels[2])})
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
for f in frames:
    s.frame_set(f)
    s.render.filepath=str(folder/(str(f)+'.png'))
    assert bpy.ops.render.render(write_still=True)=={'FINISHED'}

# Switch the two track checkboxes exactly once. Re-render a camera example
# from each native reel in this process, without saving test settings.
channels[2].mute=True
channels[1].mute=False
for sc in bpy.data.scenes:
    sc.render.resolution_percentage=10
    sc.render.use_persistent_data=False
    sc.cycles.samples=4
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.device='CPU'
    sc.cycles.denoising_use_gpu=False
examples=report['native_tests']={}
for reel,entry in json.loads((ROOT/'provenance.json').read_text())['reels'].items():
    if reel not in scenes:continue
    name=Path(entry['example']).name
    frame=int(Path(name).stem.rsplit('-',1)[1])
    f=source_frames.index((reel,frame))+1
    s.frame_set(f)
    q,=[strip for strip in shots if strip.frame_final_start<=f<strip.frame_final_end]
    assert q.scene==scenes[reel] and f-q.frame_start+1==frame
    s.render.filepath=str(folder/name)
    assert bpy.ops.render.render(write_still=True)=={'FINISHED'}
    examples[name]=f
assert len(examples)==len(scenes)
keys=[121,298,447,723,900,1079,1150,1612,1781,1980,2207,2639,2977,3264]
names=['W17','W16','RS Y drive','AIR wrist','VAC wrist','Table A','Table B','Lift lock','Lift B','Outer slit','Inner slit']
def poses(sc,delta):
    data=[]
    for f in keys:
        sc.frame_set(f+delta)
        dg=bpy.context.evaluated_depsgraph_get()
        data.extend(np.array(sc.objects[k].evaluated_get(dg).matrix_world) for k in names)
    return np.stack(data)
bpy.context.window.scene=m
actual=poses(m,192)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Scanner.blend'),load_ui=False)
o=bpy.context.scene
assert o.unit_settings.system=='METRIC' and o.unit_settings.scale_length==1 and o.frame_end==3264
err=np.abs(actual-poses(o,0))
report.update(matrices=len(err),max_pos_mm=1000*float(err[:,:3,3].max()),max_linear=float(err[:,:3,:3].max()))
print(report,flush=True)
assert report['max_pos_mm']<.01 and report['max_linear']<1e-5
(folder/'reopen.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
