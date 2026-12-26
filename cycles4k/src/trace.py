"""Render native camera frames. Blender embeds cycles.* timings and sample limits in each PNG."""
from pathlib import Path
import argparse,bpy,sys,time
from itertools import groupby
sys.path.insert(0,str(Path(__file__).resolve().parent))
parser=argparse.ArgumentParser()
parser.add_argument('directory',type=Path)
parser.add_argument('frames',help='Frame set: 1-72,88 or 10-192:3')
parser.add_argument('--width',type=int,default=3840)
parser.add_argument('--samples',type=int)
parser.add_argument('--camera')
parser.add_argument('--closed',action='store_true',help='Closed exterior plate for the section wipe')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
directory=args.directory.resolve()
directory.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene
assert s.render.engine=='CYCLES'
if args.camera:
    s.camera=s.objects[args.camera]
    assert s.camera.type=='CAMERA'
if args.closed:
    assert s.camera.name=='Program'
    s.frame_set(1)
    root=s.objects['Enclosure']
    root.animation_data_clear()
    root.scale=(1,1,1)
    for o in s.objects:
        if o.type=='LIGHT' and o.data.animation_data:
            value=o.data.energy
            o.data.animation_data_clear()
            o.data.energy=value
if s.name.startswith('01 · Machine'):
    if s.camera.name in {'Program','Inspection'}:
        s.camera.data.clip_start=s.camera.data['render_near_m']
    from fixed import combine
    combine(s)
from edit import shutter
from photography import select_device
select_device(s)
s.render.resolution_x=args.width
s.render.resolution_y=args.width*9//16
s.render.resolution_percentage=100
s.render.fps=24
s.render.fps_base=1
s.render.use_persistent_data=True
s.render.use_sequencer=False
s.render.use_compositing=False
s.render.use_file_extension=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='8'
s.render.image_settings.compression=0
s.render.use_stamp_filename=False
s.render.filepath=str(directory/'####.png')
s.cycles.use_auto_tile=False
if args.samples:
    s.cycles.samples=args.samples
    if args.samples<=8:s.cycles.use_adaptive_sampling=False
s.render.use_overwrite=True
s.render.use_placeholder=False
def stamp(scene,*args):
    print('REC',scene.frame_current,scene.camera.name,scene.cycles.samples,round(time.time(),2),flush=True)
bpy.app.handlers.render_write.append(stamp)
print('CYCLES',bpy.app.version_string,Path(bpy.data.filepath).name,s.render.resolution_x,
      s.render.resolution_y,s.cycles.denoiser,s.cycles.samples,flush=True)
start,end=s.frame_start,s.frame_end
for seq in args.frames.split(','):
    ran,sep,step=seq.partition(':')
    a,sep,b=ran.partition('-')
    a,b=int(a),int(b or a)
    assert start<=a<=b<=end,(a,b,start,end)
    stride=int(step or 1)
    for exposure,frames in groupby(range(a,b+1,stride),lambda f:shutter(s.camera.name,f)):
        group=list(frames)
        a,b=group[0],group[-1]
        s.render.use_motion_blur=bool(exposure)
        s.render.use_stamp_note=bool(exposure)
        if exposure:
            s.render.motion_blur_shutter=exposure
            s.render.stamp_note_text=f'Cycles shutter {exposure} frame'
        s.frame_start=a
        s.frame_end=b
        s.frame_step=stride
        s.frame_set(a)
        if a==b:
            s.render.filepath=str(directory/('%04d.png'%a))
            assert bpy.ops.render.render(write_still=True)=={'FINISHED'}
            s.render.filepath=str(directory/'####.png')
        else:
            assert bpy.ops.render.render(animation=True)=={'FINISHED'}
print('CYCLES DONE',args.frames,flush=True)
