"""Dedicated inspection camera and studio. Use the same optical rig for stills and motion."""
import bpy,sys
from pathlib import Path
from mathutils import Vector as V
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shots import CLOSEUPS
from photography import select_device
s=bpy.context.scene
assert s.render.engine=='CYCLES' and s.frame_end==3456
s.render.use_stamp_filename=False
s.cycles.max_bounces=5
s.cycles.sample_clamp_indirect=3
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.32
for lamp in s.objects:
    if lamp.type=='LIGHT':lamp.hide_render=True
def mount(data):
    obj=bpy.data.objects.new(data.name,data)
    s.collection.objects.link(obj)
    obj.rotation_mode='QUATERNION'
    return obj
cam=mount(bpy.data.cameras.new('Inspection'))
s.camera=cam
cam.data.lens=63
cam.data.clip_start=.0001
cam.data.dof.use_dof=True
def point(obj,p,d):
    obj.location=p+d
    obj.rotation_quaternion=(-d).to_track_quat('-Z','Y')
lights=[]
for col in [(1,.91,.78),(.51,.74,1),(.72,.87,1)]:
    light=bpy.data.lights.new('Strip','AREA')
    light.color=col;light.shape='RECTANGLE'
    lights.append(mount(light))
def pose(name,xyz,d,w):
    p=V(xyz)
    point(cam,p,V(d).normalized()*w*cam.data.lens/36)
    cam.data.dof.focus_distance=(p-cam.location).length
    cam.data.dof.aperture_fstop=max(2.8,4.9/w)
    for lamp,(v,x,y,e) in zip(lights,[
             ((-.75,-.72,1.31),1.32,.87,36),
             ((.67,.43,1.05),1.16,.23,39),
             ((.69,-.76,.27),.28,1.15,7.5)]):
        if name=='H-Relay':
            # The illuminator's optical faces point down. Light the underside.
            v=(v[0],v[1],-.55*v[2])
            e*=.68
        point(lamp,p,w*V(v))
        lamp.data.energy=e*w*w
        lamp.data.size=x*w;lamp.data.size_y=y*w

if __name__=='__main__':
    out=Path(sys.argv[-2]).resolve()
    out.mkdir(exist_ok=True,parents=True)
    width=int(sys.argv[-1])
    select_device(s)
    s.render.resolution_percentage=100
    s.render.resolution_x=width;s.render.resolution_y=width*9//16
    s.render.image_settings.file_format='JPEG'
    s.render.image_settings.quality=98
    s.render.use_persistent_data=True
    s.cycles.use_auto_tile=False
    s.cycles.use_denoising=True
    s.cycles.samples=96 if width>1500 else 4
    s.cycles.use_adaptive_sampling=width>1500
    s.cycles.adaptive_threshold=.012
    s.cycles.adaptive_min_samples=12
    for name,title,f,xyz,d,w in CLOSEUPS:
        s.frame_set(f)
        pose(name,xyz,d,w)
        s.render.filepath=str(out/(name+'.jpg'))
        assert bpy.ops.render.render(write_still=True)=={'FINISHED'}
