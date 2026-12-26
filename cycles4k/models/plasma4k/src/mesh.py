"""Small metric mesh vocabulary, without operators or external assets."""
import bpy
from math import pi, sin, cos, sqrt, radians
from mathutils import Vector as V, Quaternion, Matrix

X, Y, Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
A = 2*pi
groups, mats, shared = {}, {}, {}
active = None

def group(name):
    global active
    if name not in groups:
        groups[name] = bpy.data.collections.new(name)
    active = groups[name]
    return active

def color(code):
    return tuple(((int(code[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)

def mat(name, code, metallic=0, rough=.34, emit=0, alpha=1):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    rgba = color(code)
    m.diffuse_color = (*rgba[:3],alpha)
    p = m.node_tree.nodes.get('Principled BSDF').inputs
    p['Base Color'].default_value = rgba
    p['Metallic'].default_value = metallic
    p['Roughness'].default_value = rough
    p['Alpha'].default_value = alpha
    if emit:
        p['Emission Color'].default_value = rgba
        p['Emission Strength'].default_value = emit
    mats[name] = m
    return m

def place(name,data,loc,q=None):
    o = bpy.data.objects.new(name,data)
    active.objects.link(o)
    o.location = loc
    if q is not None:
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = q
    return o

def mesh(name,v,f,m,loc=(0,0,0),q=None,b=0,key=None,smooth=()):
    if key is not None and key in shared:
        d=shared[key]
    else:
        d=bpy.data.meshes.new(name)
        d.from_pydata(v,[],f)
        d.materials.append(mats[m])
        for i in smooth:
            d.polygons[i].use_smooth=True
        d.update()
        if key is not None:
            shared[key]=d
    o=place(name,d,loc,q)
    if b:
        mod=o.modifiers.new('Edge finish','BEVEL')
        mod.width=b
        mod.segments=3 if b>=.004 else 2
        mod.harden_normals=True
        if hasattr(d,'use_auto_smooth'):
            d.use_auto_smooth=True
    return o

def box(name,loc,size,m='shell',b=.004,q=None):
    x,y,z=[a*.5 for a in size]
    assert min(size)>0,(name,size)
    v=[(u,v,w) for w in (-z,z) for u,v in ((-x,-y),(x,-y),(x,y),(-x,y))]
    f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return mesh(name,v,f,m,loc,q,min(b,min(size)*.42),('box',tuple(size),m))

def camera(name,p,target,lens=54,width=None):
    d=bpy.data.cameras.new(name)
    d.lens=lens
    d.clip_start=.002
    d.clip_end=120
    if width:
        d.type='ORTHO'
        d.ortho_scale=width
    return place(name,d,p,(V(target)-V(p)).to_track_quat('-Z','Y'))
