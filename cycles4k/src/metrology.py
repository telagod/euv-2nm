"""Measured scalar intensity, dose and counted events as real geometry in a diagnostic microscope.
A height represents a number. No development, etching or unmodelled chemistry.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from photography import ROOT,Nodes,configure,save,put
import numpy as np, geometry as g,bpy
from mathutils import Matrix,Quaternion,Vector
from math import sin,cos,radians,pi
src=ROOT/'models'/'slowmotion'
sys.path.insert(0,str(src/'src'))
from imaging import SLOTS,abbe,mask,tilt,local_ms,events
name=sys.argv[-1]
assert name in ('Focus','Resist')
focus=name=='Focus'
q=np.load(src/'absorption.npz')
if focus:
    bpy.ops.wm.read_factory_settings(use_empty=True)
else:
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'models'/'04-Resist.blend'),load_ui=False)
    bpy.data.objects.remove(bpy.context.scene.camera,do_unlink=True)
s=bpy.context.scene
s.name=('06 · Aerial image  /  0.33 NA' if focus else '07 · W17  /  Dose and absorption')
s.frame_start=1
s.frame_end=120 if focus else 360
configure(s,24,.030)
s.cycles.max_bounces=3
s.cycles.glossy_bounces=2
s.cycles.diffuse_bounces=1
s.unit_settings.system='METRIC'
s.unit_settings.scale_length=1.e-6
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=-.18
s.world=bpy.data.worlds.new('Clean dark field')
s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[0].default_value=(.025,.045,.084,1.)
s.world.cycles.sampling_method='NONE'
stage=g.group('04  /  Comparison · calibrated display')
s.collection.children.link(stage)
cam=g.camera('Readout',(0,0,1.55),(0,0,0),width=.84)
cam.data.clip_start=.001
cam.data.clip_end=6
s.camera=cam
for pos,w,h,energy,col in [
         ((-.31,-.48,.74),.72,.33,9.4,(.99,.89,.73)),
         ((.18,.18,.46),.57,.16,7.8,(.52,.74,1)),
         ((-.63,.22,.27),.16,.56,5.4,(.48,.82,1.)),
         ((.51,.02,.17),.07,.36,1.2,(1,.86,.55))]:
    g.light('Readout · strip',pos,(0,0,0),energy,w,col,h)
for t in [('Backing','0D1624',.50,.35),('Alloy','98ACBE',.83,.26),('Clamp','435672',.74,.24),
          ('Blue ceramic','243247',.22,.31),('CAL','A3D9EE',.7,.25,.43),('Ring','AE7247',.78,.28),
          ('Reflector','F9CA79',.74,.24,.27),('Reference','192B46',.73,.31),('Substrate','1B2638',.67,.72)]:
    g.mat(*t)
if not focus:
    for n,power in [('0–15 nm',1.42),('15–30 nm',1.24)]:
        m=bpy.data.materials[n]
        m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=power
        m.cycles.emission_sampling='NONE'
def child(root,*parts):
    for obj in parts:obj.parent=root
def dial(tag,x):
    ob=g.place(tag,None,(x,0,0))
    ob.empty_display_size=.011
    # The recessed back of the instrument leaves the complete 30 nm
    # depth of the coating visible at oblique camera angles.
    child(ob,g.box('Meter · dark return',(0,0,-.040),(.273,.273,.011),'Backing',.006))
    for k in range(4):
        a=k*pi/2
        r=Quaternion(g.Z,a)
        def slot(tag,x,y,z,dim,m,b=.00032):
            child(ob,g.box(tag,r@Vector((x,y,z)),dim,m,b,r))
        slot('Meter · edge rail',0,-.135,-.035,(.266,.011,.017),'Clamp',.002)
        slot('Meter · datum',0,-.1325,-.0258,(.269,.0037,.0014),'Alloy')
        slot('Meter · shadow gasket',0,-.137,-.0261,(.266,.0013,.0008),'Ring')
        for i in range(-16,17):
            slot('Meter · 8 nm division',i*.008,-.1325,-.0250,
                 (.0005,.0034 if i%4==0 else .00174,.00025),'Backing',0)
        pos=r@Vector((.135,-.135,-.027))
        child(ob,g.cyl('Meter · alignment boss',pos-g.Z*.006,.0073,.019,'Alloy',g.Z,.00095,36),
            g.ring('Meter · dial',pos-g.Z*.001,.0029,.0048,.023,'Clamp',g.Z,36),
            g.cyl('Meter · reference',pos+g.Z*.0049,.0029,.0116,'Ring',g.Z,.0002,8))
    return ob
left=dial('Optical reference',-.193)
right=dial('Detector',.193)
def orient(obj,f,theta,psi):
    obj.rotation_mode='QUATERNION'
    obj.rotation_quaternion=Quaternion(g.X,-theta)@Quaternion(g.Z,psi)
    obj.keyframe_insert('rotation_quaternion',frame=f)
def ramp(name,palette,peak):
    m=g.mat(name,'336AA8',.29,.295)
    m.cycles.emission_sampling='NONE'
    nn=Nodes(m)
    coord=nn.node('TexCoord',-6,1).outputs['Object']
    h=nn.node('SeparateXYZ',-5,0,coord).outputs[2]
    a=nn.op('DIVIDE',-4,0,h,peak)
    r=nn.node('ValToRGB',-3,0,a)
    ramp=r.color_ramp
    ramp.elements[0].color=g.color(palette[0])
    ramp.elements[1].color=g.color(palette[-1])
    for i,c in enumerate(palette[1:-1],1):ramp.elements.new(i/(len(palette)-1)).color=g.color(c)
    b=nn.nt.nodes['Principled BSDF'].inputs
    put(b['Base Color'],r.outputs['Color'])
    put(b['Emission Color'],r.outputs['Color'])
    b['Emission Strength'].default_value=.46
def surface(tag,parent,n,palette,peak):
    ramp(tag,palette,peak)
    y,x=np.mgrid[:n,:n].astype('f')
    xy=np.stack(((x+.5)*(.256/n)-.128,.128-(y+.5)*(.256/n),np.zeros_like(x)),axis=-1).reshape(-1,3)
    # One extra vertical skirt closes the perimeter down to the mounting substrate.
    grid=np.arange(n*n).reshape(n,n)
    rim=np.r_[grid[0],grid[1:,-1],grid[-1,-2::-1],grid[-2:0:-1,0]]
    extra=xy[rim].copy()
    extra[:,2]=-.0345
    vertices=np.vstack((xy,extra))
    i=grid[:-1,:-1].ravel()
    faces=np.stack([i,i+n,i+n+1,i+1],axis=-1)
    wall_i=np.arange(len(rim))+n*n
    walls=np.stack([rim,np.roll(rim,-1),np.roll(wall_i,-1),wall_i],axis=-1)
    o=g.mesh(tag,vertices,np.vstack([faces,walls]),tag,smooth=range(len(faces)))
    o.parent=parent
    o.data.materials.append(g.mats['Reference'])
    flags=np.r_[np.zeros(len(faces),'i'),np.ones(len(walls),'i')]
    o.data.polygons.foreach_set('material_index',flags)
    o.shape_key_add(name='Zero')
    def sample(label,z,keys):
        assert z.shape==(n,n)
        vertices[:n*n,2]=z.ravel()
        a=o.shape_key_add(name=label,from_mix=False)
        a.data.foreach_set('co',vertices.ravel())
        for f,w in keys:
            a.value=float(w)
            a.keyframe_insert('value',frame=f)
    return o,sample
def keys_linear(o):
    for fc in o.data.shape_keys.animation_data.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
def reduce(im):
    return im.reshape(256,2,256,2).mean((1,3))
blue=['0B1930','153B74','116AA0','12ABBB','7AE1C3','FCE89B']
orange=['0B1930','502966','933660','E96D4B','FFBB50','FEEDB5']
if focus:
    child(left,g.box('Reference substrate',(0,0,-.01725),(.256,.256,.0345),'Reference',.00032))
    for x,y,r,t in SLOTS:
        child(left,g.box('Test opening',((x+r-256)*.0005,(y+t-256)*.0005,.0029),
              ((r-x)*.001,(t-y)*.001,.0058),'Reflector',.00058))
    o,sample=surface('Aerial intensity',right,256,blue,.0415)
    m=mask()
    assert np.array_equal(m,q['opening'])
    z=-100*(1-np.arange(120)/119)**1.55
    for j,v in enumerate(range(-100,1,5)):
        im=abbe(m,v)
        if v==0:assert np.max(abs(im-q['intensity']))<2.e-12
        weights=(1-np.abs(z-v)/5).clip(0,1)
        idx=np.flatnonzero(weights>0)
        times=range(max(0,idx[0]-1),min(119,idx[-1]+1)+1)
        sample('Defocus %d nm'%v,.062*reduce(im),[(int(t+1),weights[t]) for t in times])
    keys_linear(o)
    for f in range(1,121):
        t=(f-1)/119
        e=.5+.5*cos(pi*t)
        for carrier in (left,right):orient(carrier,f,radians(43*e+4),radians(-9*e))
    s['note']='The two windows are 256 nm wide in wafer coordinates. Left geometric motif, right false relief of relative intensity. 5 nm axial keys, linearly interpolated in intensity.'
else:
    # Re-execute the original seeded optical exposure to check event identity.
    for data,label in zip(events(q['intensity']),('time_ms','pulse','position_nm','count')):
        assert np.array_equal(data,q[label])
    obj,sample=surface('Accumulated dose',left,256,blue,.0415)
    ratio=np.searchsorted(q['time_ms'],[local_ms(f) for f in range(1,289)],side='right')/len(q['time_ms'])
    sample('Dose at clear site',.062*reduce(q['intensity']),list(enumerate(ratio,1)))
    keys_linear(obj)
    # A single gimbal tilts all the photon groups together about the layer
    # centre. No new seed, deletion or replacement of individual events.
    dots=g.place('Coating · optical section',None,(0,0,.015))
    dots.parent=right
    for c in s.collection.children:
        if c.name.startswith(('01 ','02 ')):
            for o in c.objects:o.parent=dots
    count=q['count'].reshape(128,4,128,4).sum((1,3))
    ob,sample=surface('Absorption · cell totals',right,128,orange,.044)
    # Numeric readout only. A 2D, mass-conserving circular Gaussian shows
    # the effect of the chosen observation scale on 2 nm count bins.
    for j in range(13):
        sigma=j*.25
        g1=np.minimum(np.arange(128),128-np.arange(128))
        if j:
            kernel=np.exp(-.5*(2*g1/sigma)**2)
            kernel/=kernel.sum()
            a=np.fft.ifft2(np.fft.fft2(count)*np.fft.fft2(np.outer(kernel,kernel))).real
        else:a=count
        assert abs(a.sum()-len(q['pulse']))<1.e-6
        f=289+j*71/12
        sample('Readout sigma %.2f nm'%sigma,.00375*a,[(f-71/12,0.),(f,1.),(f+71/12,0.)])
    keys_linear(ob)
    for obj,shown in [(ob,False),(dots,True)]:
        for f,b in [(1,shown),(289,not shown)]:
            obj.scale=(float(b),)*3
            obj.keyframe_insert('scale',frame=f)
        for fc in obj.animation_data.action.fcurves:
            for p in fc.keyframe_points:p.interpolation='CONSTANT'
    for f in range(1,361):
        t=max(0,(f-289)/71)
        orient(left,f,radians(26-16*(f-1)/359+21*sin(pi*.8*t)),radians(3*cos(pi*f/360)))
        if f<289:e,b=tilt(f)
        else:e,b=radians(42*sin(pi*.84*t)),radians(-7*sin(pi*t))
        orient(right,f,e,b)
    s.timeline_markers.new('Binned count • 2 nm',frame=289)
    s['note']='333 pulses acting on one material point. 33,358 sampled absorption events, sized for inspection. Last 72 frames vary the readout width only. No chemical yield or development.'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.camera=cam
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=13
            sp.clip_start=.00005
            sp.overlay.show_overlays=False
save(s,name)
