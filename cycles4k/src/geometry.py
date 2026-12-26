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

def materials():
    for values in [
        ('shell','E6ECF1',.18,.31),('trim','BBCBD6',.42),('ivory','F7F9FB',.14),
        ('slate','3D4E67',.52),('seal','142339',.25,.42),('black','101821',.1,.51),
        ('frame','1C3451',.58,.31),('steel','8396A9',.71),('alu','C5D2D9',.79,.29),
        ('titan','627387',.82,.31),('bright','E1EAF2',.88,.20),('mirror','C9F4FF',.91,.12),
        ('brass','E6AE53',.71,.27),('cu','C67542',.74,.26),
        ('blue','143794',.27),('ink','122662',.13),('tube','0074BB',.2),
        ('teal','00A599',.28),('orange','F1762D',.19),('gold','FFC12F',.3),('stop','CC2427',.1),
        ('glass','173254',.32,.16),('screen','142D48',.2,.23,.18),
        ('whiteLED','F4FDFF',0,.27,3.5),('mint','42FFCC',.14,.26,2.1),
        ('cyan','5DCAFF',.2,.28,1.2),('amber','FF9839',0,.23,2.6),('ruby','FF3933',.12,.24,1.4),
        ('floor','8C9DAF',.26,.27),('wall','AABECE',.23,.44),('window','375F74',.44,.16),
        ('frost','80B7CD',.28,.21,.36),('resin','CD741E',.15,.19,0,.69),
        ('indigo','36437B',.65,.19),('Si','252E55',.55,.18),
        ('EUV','AB68FF',0,.28,3.8),('EUV_fan','8241FF',0,.30,1.65,.125),
        ('pump','FF5039',0,.23,4.1),('Sn','FFF7DC',0,.26,8),
        ('route','18FAD9',.05,.24,2.4),('scan','FF524C',.12,.24,2.3)]:
        mat(*values)

def frame(axis):
    return Z.rotation_difference(V(axis).normalized())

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

def cyl(name,loc,r,h,m='alu',axis=Z,b=.002,n=40):
    v=[(r*cos(A*i/n),r*sin(A*i/n),z) for z in (-h/2,h/2) for i in range(n)]
    f=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    f += [tuple(reversed(range(n))),tuple(range(n,n*2))]
    return mesh(name,v,f,m,loc,frame(axis),min(b,r*.32,h*.32),('round',r,h,m,n),range(n))

def bar(name,p,t,r,m='alu',b=.001,n=32):
    p,t=V(p),V(t)
    return cyl(name,(p+t)/2,r,(t-p).length,m,t-p,b,n)

def strut(name,p,t,w,h,m='steel',b=.005):
    p,t=V(p),V(t)
    return box(name,(p+t)/2,(w,h,(t-p).length),m,b,frame(t-p))

def lathe(name,p,axis,profile,m,n=64,sweep=A,start=0,closed=True,smooth=True):
    # Profile traverses an outside wall from bottom to top. Radii are positive.
    v,f,sm=[],[],[]
    k=len(profile)
    whole=abs(sweep-A)<1e-5
    for i in range(n+int(not whole)):
        a=start+i*sweep/n
        for r,z in profile:
            v.append((r*cos(a),r*sin(a),z))
    for i in range(n):
        j=(i+1)%n if whole else i+1
        for t in range(k if closed else k-1):
            u=(t+1)%k
            if smooth and abs(profile[t][1]-profile[u][1])>1e-6:
                sm.append(len(f))
            f.append((i*k+t,j*k+t,j*k+u,i*k+u))
    if not whole and closed:
        f.extend([tuple(range(k)),tuple(reversed(range(n*k,(n+1)*k)))])
    return mesh(name,v,f,m,p,frame(axis),smooth=sm)

def ring(name,p,ri,ro,h,m='alu',axis=Z,n=64,**kw):
    return lathe(name,p,axis,[(ro,-h/2),(ro,h/2),(ri,h/2),(ri,-h/2)],m,n,**kw)

def studs(p,axis,r,count=.0,size=.008,m='bright',phase=0):
    q=frame(axis)
    for i in range(count):
        a=A*i/count+phase
        v=V(p)+q@V((r*cos(a),r*sin(a),.32*size))
        cyl('Socket head',v,size,.65*size,m,axis,0,6)
        if size>.008:
            cyl('Socket recess',v+V(axis).normalized()*.34*size,size*.48,.67*size,'seal',axis,0,6)

def flange(p,axis,r,ri=None,h=.035,m='alu',count=10):
    ri=ri if ri is not None else .69*r
    ring('Machined flange',p,ri,r,h,m,axis)
    if count:
        studs(V(p)+V(axis).normalized()*h/2,axis,(r+ri)/2,count,min(.012,(r-ri)*.2))

def pipe(name,path,r,m='tube',bend=.055):
    pts=[V(p) for p in path]
    a=[pts[0]]
    for prev,p,nxt in zip(pts,pts[1:],pts[2:]):
        if not bend:
            a.append(p)
            continue
        d=min((prev-p).length*.48,(nxt-p).length*.48,bend)
        u=p+(prev-p).normalized()*d
        w=p+(nxt-p).normalized()*d
        for k in range(7):
            t=k/6
            a.append(u*(1-t)**2+p*2*t*(1-t)+w*t*t)
    a.append(pts[-1])
    d=bpy.data.curves.new(name,'CURVE')
    d.dimensions='3D'
    d.bevel_depth=r
    d.bevel_resolution=2
    d.use_fill_caps=True
    d.materials.append(mats[m])
    s=d.splines.new('POLY')
    s.points.add(len(a)-1)
    for b,c in zip(s.points,a):
        b.co=(*c,1)
    return place(name,d,(0,0,0))

def label(body,p,h,m='ink',axis=-Y,align='CENTER',q=None,th=.0006):
    d=bpy.data.curves.new('Type '+body,'FONT')
    d.body=body
    d.align_x=align
    d.align_y='CENTER'
    d.size=h
    d.extrude=th
    d.materials.append(mats[m])
    return place(body,d,p,q or V(axis).to_track_quat('Z','Y'))

def light(name,p,target,power,size,rgb=(1,1,1),height=None):
    d=bpy.data.lights.new(name,'AREA')
    d.energy=power
    d.shape='RECTANGLE' if height else 'DISK'
    d.size=size
    if height:
        d.size_y=height
    d.color=rgb
    return place(name,d,p,(V(target)-V(p)).to_track_quat('-Z','Y'))

def camera(name,p,target,lens=54,width=None):
    d=bpy.data.cameras.new(name)
    d.lens=lens
    d.clip_start=.002
    d.clip_end=120
    if width:
        d.type='ORTHO'
        d.ortho_scale=width
    return place(name,d,p,(V(target)-V(p)).to_track_quat('-Z','Y'))
