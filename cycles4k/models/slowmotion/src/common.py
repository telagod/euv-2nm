"""Shared photographic stage. All HDR radiance is generated locally and packed."""
from pathlib import Path
from math import pi, sin,cos, radians
import bpy, numpy as np
from mathutils import Vector
import mesh as g
ROOT=Path(__file__).resolve().parents[1]
FPS=24

def setup(title,units,total):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name=title
    s.unit_settings.system='METRIC'
    s.unit_settings.scale_length=units
    s.render.engine='CYCLES'
    s.render.resolution_x=3840
    s.render.resolution_y=2160
    s.render.resolution_percentage=100
    s.render.fps=FPS
    s.render.film_transparent=False
    s.render.use_persistent_data=True
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=12
    s.cycles.samples=32
    s.cycles.use_denoising=False
    s.cycles.use_adaptive_sampling=False
    s.cycles.use_auto_tile=False
    s.cycles.max_bounces=4
    s.cycles.glossy_bounces=4
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.frame_end=total
    s.world=bpy.data.worlds.new('Dark field • virtual studio')
    s.world.use_nodes=True
    s.world.cycles.sampling_method='NONE'
    return s

def studio(s,wafer=False):
    # Linear radiance from continuous, slanted reflector banks on the virtual dome.
    h,w=768,1536
    lat,lon=np.mgrid[-pi/2:pi/2:complex(h),-pi:pi:complex(w)].astype('f')
    x=np.cos(lat)*np.cos(lon)
    y=-np.cos(lat)*np.sin(lon)
    z=np.sin(lat)
    sky=np.zeros((h,w,4),'f')
    sky[:,:,3]=1
    def add(l,c):
        sky[:,:,:3]+=l[...,None]*np.float32(c)
    add(.012+.22*np.maximum(z+.22,0)**2,[.6,.8,1])
    def bank(d,u,width,height,feather,rgb):
        d=np.array(d)/np.linalg.norm(d)
        v=np.cross(d,u);v/=np.linalg.norm(v)
        u=np.cross(v,d)
        def project(a):return a[0]*x+a[1]*y+a[2]*z
        def window(p,b):
            t=np.clip((b-np.abs(project(p)/np.maximum(.0001,project(d))))/feather+.5,0,1)
            return t*t*(3-2*t)
        add(window(u,width)*window(v,height)*(project(d)>0),rgb)
    bank((-.8,-.22,.82),(.2,1,0),.96,.27,.078,[3.5,4.2,4.9])
    bank((-.5,-.5,.98),(.32,1,0),1.15,.053,.026,[12,14,18])
    bank((.83,-.8,.56),(.2,.4,1),.92,.092,.045,[5,8,13])
    bank((-.12,.89,-.04),(.12,.4,1),1.52,.086,.043,[6,2.9,1.05])
    bank((.88,.45,-.3),(.2,.4,1),1.15,.27,.17,[2.1,3.55,5.63])
    bank((-.91,-.78,-.29),(-.8,1,0),.89,.019,.023,[.65,.43,.22])
    bank((-.28,-.45,-1),(.1,1,0),.83,.25,.34,[1.7,2.68,3.6])
    for i in range(0 if wafer else 7):
        p=i*.059-.24
        bank((.34+p,1,.26),(.05,0,1),.29,.011,.013,[1.78,2,2.42])
    if not wafer:
        # Forward reflection of the nearly flat lamella at the tracking camera.
        add(.31*np.maximum(.0,-x*.718+y*.695)**5,[.63,.8,1.])
        bank((-.84,.62,.19),(.88,1,.37),.96,.12,.25,[.86,1.36,1.96])
        bank((-.65,.6,-.14),(.65,.93,.38),.59,.06,.13,[.32,.52,.73])
        bank((-.6,.93,-.19),(1.,.44,.34),.54,.016,.025,[.42,.69,.91])
    if wafer:
        bank((-.44,.78,.72),(1,.12,0),1.2,.34,.28,[1.3,1.74,2.26])
        bank((.21,.85,.38),(1,.55,0),1.3,.18,.21,[2,2.29,2.48])
        bank((.28,.8,.86),(.27,1,0),1.46,.056,.043,[2.5,1.8,1.04])
        bank((.08,.71,.13),(.01,.12,1),.46,.83,.21,[1.6,1.9,2.6])
        bank((.5,1,.13),(-.16,.12,1),.46,.044,.06,[1.28,2.3,3.2])
        # Flags along the horizontal line of sight mute the instrument reflections.
        sky[:,:,:3]*=np.where(y[:,:,None]>.58,.26,.8)
    if s.name.startswith('03'):
        # Low-angle bounce cards below and around the cut coupon.
        add(.035+1.14*np.maximum(-z,0)**.7,[.57,.78,1.03])
        bank((.34,-.88,-.4),(1,.5,-.03),.64,.24,.21,[3.01,2.16,1.37])
        bank((-.62,.7,.75),(.7,.8,.21),.93,.16,.33,[1.8,2.26,2.62])
        bank((.22,-.16,1),(.4,.9,.18),1.12,.24,.15,[.48,.68,.96])
        bank((-.02,.23,1),(.4,.9,.18),1.12,.052,.09,[1.3,1.1,.66])
    hdr=bpy.data.images.new('Studio · linear HDR',width=w,height=h,float_buffer=True)
    hdr.colorspace_settings.name='Linear Rec.709'
    hdr.pixels.foreach_set(sky.ravel());hdr.pack()
    nt=s.world.node_tree;n=nt.nodes; link=nt.links.new
    env=n.new('ShaderNodeTexEnvironment');env.image=hdr;env.location=(-530,150)
    light=n.new('ShaderNodeLightPath');light.location=(-540,-90)
    m=n.new('ShaderNodeMixRGB');m.location=(-240,150)
    m.inputs[2].default_value=(.008,.014,.024,1)
    link(light.outputs['Is Camera Ray'],m.inputs[0])
    link(env.outputs['Color'],m.inputs[1])
    link(m.outputs[0],n['Background'].inputs[0])

def group(name):
    bpy.context.scene.collection.children.link(g.group(name))
def keys(o,f,*props):
    for p in props:o.keyframe_insert(data_path=p,frame=f)
def finish(s,path,start):
    for action in bpy.data.actions:
        for fc in action.fcurves:
            for key in fc.keyframe_points:key.interpolation='LINEAR'
    s.frame_set(start)
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active
            sp.region_3d.view_perspective='CAMERA'
            sp.overlay.show_overlays=False
            sp.region_3d.view_camera_zoom=14.
            sp.shading.color_type='MATERIAL'
            sp.shading.studio_light='paint.sl'
            sp.clip_start=.001;sp.clip_end=4000
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/path),compress=True)
