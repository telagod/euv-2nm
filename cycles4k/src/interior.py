"""Bake the inspection cuts directly from production actions, including fractional source times."""
import bpy,sys,json,numpy as np
from mathutils import Vector as V,Quaternion
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shots import CLOSEUPS,INTERIOR_N as N,INTERIOR_WINDOWS
from inspection import s,cam,lights,pose,mount,point
from layout import EX,SY,WZ
from photography import inspection_range
s.name='01 · Machine  /  Interior'
s.timeline_markers.clear()
s.frame_end=len(CLOSEUPS)*N
s['render_notes']='Nine inspection angles. 24 fps. Source intervals in Machine.blend.'
s['frames_from_machine']=json.dumps(INTERIOR_WINDOWS)
source=np.concatenate([np.linspace(a,b,N) for a,b in INTERIOR_WINDOWS])
assert len(source)==s.frame_end
cuts=set(range(N,len(source),N))

# The valve is observed from outside. The last shot looks at the real
# exit aperture from below, with the upper optics installed throughout.
for action in bpy.data.actions:
    for curve in action.fcurves:
        assert not curve.modifiers
        values=np.array([curve.evaluate(t) for t in source],dtype='f')
        # Only the camera section changes. Do not move the gate or lens.
        if curve.data_path=='scale':
            for name,k in [('Pressure cover',2),('Folded mirrors',8)]:
                if s.objects[name].animation_data.action==action:
                    values[N*k:N*(k+1)]=1.
        use=np.flatnonzero(np.r_[True, (values[:-2]!=values[1:-1])|(values[1:-1]!=values[2:]),True])
        keys=curve.keyframe_points
        keys.clear()
        keys.add(len(use))
        keys.foreach_set('co',np.column_stack((use+1,values[use])).astype('f').ravel())
        for j,key in zip(use,keys):
            key.interpolation='CONSTANT' if j+1 in cuts else 'LINEAR'
        curve.update()

def key(o,f,*properties):
    for p in properties:o.keyframe_insert(data_path=p,frame=f)
for i,(name,title,_,p,d,width) in enumerate(CLOSEUPS):
    start=i*N+1
    s.timeline_markers.new(name[0]+'  /  '+title,frame=start)
    if name=='C-Valve':
        p=(1.46,-.24,1.209)
        d=(-1,-.081,.131)
        width=.713
    if name=='D-Chuck':
        p=(p[0],p[1],p[2]+.009)
        d=(.24,-1,.024)
        width=.213
    if name=='I-Projection':
        p=(EX,SY,WZ+.016)
        d=(-.41,-1,.129)
        width=.193
    for n in range(N):
        u=n/(N-1)-.5
        direction=Quaternion((0,0,1),u*.19)@V(d)
        pose(name,p,direction,width*(1.-u*.06))
        f=start+n
        key(cam,f,'location','rotation_quaternion')
        key(cam.data.dof,f,'focus_distance','aperture_fstop')
        for lamp in lights:
            key(lamp,f,'location','rotation_quaternion')
            key(lamp.data,f,'size','size_y','energy')
for obj in [cam,*lights]:
    for data in [obj,obj.data]:
        for curve in data.animation_data.action.fcurves:
            for k in curve.keyframe_points:k.interpolation='CONSTANT' if int(k.co.x) in cuts else 'LINEAR'
# The inspection strip grazes the gap under the shroud in the last shot only.
rim=bpy.data.lights.new('Slit inspection','AREA')
rim.shape='RECTANGLE'
rim.size=.17
rim.size_y=.013
rim.color=(.85,.92,1.)
point(mount(rim),V((EX,SY,WZ)),V((.128,-.126,.029)))
rim.energy=0
key(rim,8*N,'energy')
rim.energy=.65
key(rim,8*N+1,'energy')
# These false colours show the latent field and slit, independent of EUV power.
for name,strength in [('Film band 0',.85),('Linework',1.36),('Flux',4.4),('Glow',4.4)]:
    value=bpy.data.materials[name].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    key(value,8*N,'default_value')
    value.default_value=strength
    key(value,8*N+1,'default_value')
inspection_range(s,.032)
s.frame_set(1)
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
out=Path(sys.argv[-1]).resolve()
print('Interior',s.frame_end,'objects',len(s.objects),'actions',len(bpy.data.actions),flush=True)
assert bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)=={'FINISHED'}
