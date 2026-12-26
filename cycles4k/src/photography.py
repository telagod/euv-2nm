"""Production settings and small node helpers used by the native Cycles takes."""
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1]
REELS=ROOT/'reels'

def configure(s,samples,threshold=.022):
    s.render.engine='CYCLES'
    s.render.use_persistent_data=True
    s.render.resolution_x=3840
    s.render.resolution_y=2160
    s.render.resolution_percentage=100
    s.render.fps=24
    s.render.fps_base=1
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='8'
    s.render.image_settings.compression=12
    s.render.use_stamp_filename=False
    s.cycles.use_auto_tile=False
    s.cycles.samples=samples
    s.cycles.use_adaptive_sampling=bool(threshold)
    s.cycles.adaptive_min_samples=8
    if threshold:s.cycles.adaptive_threshold=threshold
    s.cycles.max_bounces=5
    s.cycles.diffuse_bounces=2
    s.cycles.glossy_bounces=3
    s.cycles.sample_clamp_indirect=2.5
    s.cycles.volume_bounces=0
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_use_gpu=True
    s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    s.cycles.denoising_prefilter='ACCURATE'
    s.render.filepath='//frames/'
    s.render.use_sequencer=False
    s.sync_mode='FRAME_DROP'

def inspection_range(s,near):
    # A larger near plane gives the solid viewport more depth precision.
    # Keep the original tracing plane with the camera, in metres.
    lens=s.camera.data
    lens['render_near_m']=lens.clip_start
    lens.clip_start=near
    lens.passepartout_alpha=1
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_camera_zoom=18

def save(s,name):
    # Match the production patterns explicitly across Blender file generations.
    s.cycles.sampling_pattern='AUTOMATIC' if name=='Focus' else 'TABULATED_SOBOL'
    REELS.mkdir(exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    s.frame_set(1)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(REELS/(name+'.blend')),compress=True)

def put(sock,v):
    if isinstance(v,bpy.types.NodeSocket):sock.id_data.links.new(v,sock)
    else:sock.default_value=v

class Nodes:
    def __init__(self,mat):
        self.nt=mat.node_tree
    def node(self,typ,x,y,*inputs):
        n=self.nt.nodes.new('ShaderNode'+typ)
        n.location=(x*189,y*195)
        for a,b in zip(n.inputs,inputs):put(a,b)
        return n
    def op(self,fun,x,y,*inputs):
        n=self.node('Math',x,y)
        n.operation=fun
        for a,b in zip(n.inputs,inputs):put(a,b)
        return n.outputs[0]

def key(sock,v,f):
    sock.default_value=v
    sock.keyframe_insert('default_value',frame=f)

def select_device(s):
    import os
    dev=os.getenv('DEVICE','OPTIX')
    if dev!='CPU':
        pref=bpy.context.preferences.addons['cycles'].preferences
        pref.compute_device_type=dev
        pref.refresh_devices()
        devices=[d.name for d in pref.devices if d.type==dev]
        assert devices,(dev,'device unavailable')
        for d in pref.devices:d.use=d.type==dev
        s.cycles.device='GPU'
        print('CYCLES device',dev,*devices,flush=True)
        if dev!='OPTIX':s.cycles.denoiser='OPENIMAGEDENOISE'
    else:
        s.cycles.device='CPU'
        s.cycles.denoiser='OPENIMAGEDENOISE'
        s.cycles.denoising_use_gpu=False
