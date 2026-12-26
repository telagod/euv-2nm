"""Run with a fresh Blender process. Check evaluated geometry, not just inputs."""
import bpy,sys,json,math
from pathlib import Path
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dynamics import *
from imaging import *
root=Path(__file__).resolve().parents[1]
results={}
def reopen(name,unit,frames):
    bpy.ops.wm.open_mainfile(filepath=str(root.parents[1]/'reels'/name))
    s=bpy.context.scene
    assert abs(s.unit_settings.scale_length/unit-1)<1e-6 and s.frame_end==frames
    assert s.render.engine=='CYCLES'
    assert s.render.resolution_x==3840 and s.render.resolution_y==2160 and s.render.fps==24
    missing=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if p and not Path(p).exists()]
    assert not missing,missing
    print('OPEN',name,len(bpy.data.objects),'objects',len(bpy.data.actions),'actions',flush=True)
    return s
def vertices(o):
    p=np.empty(len(o.data.vertices)*3,'f')
    o.data.vertices.foreach_get('co',p)
    return p.reshape(-1,3).astype('d')
def volume(o,tris):
    a,b,c=vertices(o)[tris].transpose(1,0,2)
    return abs((a*np.cross(b,c)).sum())/6
def triangles(o):
    o.data.calc_loop_triangles()
    t=np.empty(3*len(o.data.loop_triangles),'i')
    o.data.loop_triangles.foreach_get('vertices',t)
    return t.reshape(-1,3)
s=reopen('Tin.blend',1e-6,312)
B=bpy.data.objects
body=B['Tin · closed lamella']
jets=[b for b in B if b.name.startswith('Jet ')]
tri=triangles(body)
vball=volume(jets[0],triangles(jets[0]))
err=[];timing=[];scales=[];centre_err=[];extent=[]
for f in range(1,313):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    obj=body.evaluated_get(dg)
    p=obj.matrix_world.translation
    t=B['Target · centre of mass']['t_ns']
    timing.append(abs(t-time_sn(f)))
    centre_err.append(np.linalg.norm(np.array(p)-centre(t)))
    eye,aim,w=view(t,f)
    mat=s.camera.matrix_world
    scales.append(max(abs(s.camera.data.ortho_scale-w),
        np.linalg.norm(np.array(mat.translation)-800*eye-aim),
        np.linalg.norm(np.array(mat.to_3x3().col[2])-eye)*800))
    if f==1:p0=np.array(p)
    if f==73:vfall=(p0[2]-p.z)/385*1000
    if t<=1970:
        v=volume(obj,tri)
        spr=sum(b.evaluated_get(dg).scale.x**3*vball for b in jets)
        err.append((v+spr)/(4*pi*12.5**3/3)-1)
        if f==312:
            pts=vertices(obj)
            extent=np.ptp(pts,axis=0).tolist()
            fraction=spr/(v+spr)
assert max(timing)<.001 and max(centre_err)<.001 and max(scales)<.002
results['source']=dict(pre_main_worst_volume_pct=max(map(abs,err))*100,
    volume_worst_frame=int(np.argmax(np.abs(err))+1),pre_main_final_spray_pct=fraction*100,
    sheet_extent_um=extent,max_position_error_um=max(centre_err),max_camera_match_um=max(scales),
    v_m_s=vfall,frames=len(err),end_time_ns=t)
print('SN',results['source'],flush=True)
s=reopen('Field.blend',.001,240)
B=bpy.data.objects
w=B['Wafer stage'];r=B['Reticle stage']
ws=[];rs=[];on=[];blk=0
light=next(n for n in bpy.data.materials['W17 · undeveloped CAR'].node_tree.nodes if n.type=='VALUE')
subframes=np.linspace(1,240,4*239+1)
for f in subframes:
    s.frame_set(int(f),subframe=f%1.)
    y=w.matrix_world.translation.y
    ws.append(y);rs.append(r.matrix_world.translation.y)
    if f==int(f):
        assert bool(light.outputs[0].default_value>.5)==bool(w['gate']>.5)
    if f==int(f) and w['gate']>.5:
        on.append(f)
        for x in (-13,0,13):
            for a in (-1,1):
                d=Vector((x,a,0))-s.camera.location
                hit,p,n,k,o,m=s.ray_cast(bpy.context.evaluated_depsgraph_get(),s.camera.location,d.normalized(),distance=d.length+.015)
                if not hit or o.name!='W17 / 300 mm Si':blk+=1
ws,rs=np.array(ws),np.array(rs)
err=np.max(abs(rs+4*ws))
diameter=B['W17 / 300 mm Si'].dimensions.x
speed=np.diff(ws)/(SPAN/(len(ws)-1))
assert err<.0001 and blk==0 and abs(diameter-300)<.002 and abs(max(speed)-.30)<.0001
results['scan']=dict(stroke_mm=float(np.ptp(ws)),peak_m_s=max(speed),diameter_mm=diameter,
    gate_frames=[int(min(on)),int(max(on))],slit_visibility_rays=len(on)*6,blocked=blk,
    mask_sync_error_um=err*1000)
s=reopen('Mask.blend',1e-6,144)
dg=bpy.context.evaluated_depsgraph_get()
B=bpy.data.objects
mismatch=0
# Independent, coarser 2 nm raster. Probe the actual topmost material with parallel rays.
for i in range(128):
    for j in range(128):
        x=2*i+1;y=2*j+1
        ray=Vector(((128-x)*.004,(128-y)*.004,.2))
        hit,p,n,k,b,m=s.ray_cast(dg,ray,Vector((0,0,-1)))
        assert hit
        mismatch+=int(clear(x,y)!=b.name.startswith('Ru ·'))
layer=B['Ta-based · 63 nm'].dimensions.z*1000
assert mismatch==0 and abs(layer-63)<.01
results['mask']=dict(probes=128**2,mismatch=mismatch,Ta_nm=layer,
    Mo=sum(o.name.startswith('Mo ') for o in B),Si=sum(o.name.startswith('Si ') for o in B))
# Compare the evaluated height mesh to a fresh FFT at the exact current
# focus, not to the corresponding interpolation from the builder.
s=reopen('Focus.blend',1.e-6,120)
samples=[]
def aerial(f,n):
    a=abbe(mask(),-100*(1.-(f-1)/119)**1.55,n=n)
    return a.reshape(256,2,256,2).mean(axis=(1,3))
def zmesh(label,n):
    o=s.objects[label].evaluated_get(bpy.context.evaluated_depsgraph_get())
    return vertices(o)[:n*n,2].reshape(n,n)
for f in (1,14,29,44,62,76,89,105,120):
    s.frame_set(f)
    z=zmesh('Aerial intensity',256)/.062
    ref=aerial(f,24)
    samples.append(dict(frame=f,rmse24=float(np.mean((z-ref)**2)**.5),
              rmse96=float(np.mean((z-aerial(f,96))**2)**.5),peak=float(z.max())))
print('Sampling',samples,flush=True)
assert max(a['rmse24'] for a in samples)<.001 and samples[-1]['rmse24']<1.e-6
results['focus']=samples
s=reopen('Resist.blend',1e-6,360)
data=np.load(root/'absorption.npz')
xyz=data['position_nm'];J=data['pulse'];T=data['time_ms']
pulses=sorted([o for o in bpy.data.objects if o.name.startswith('Absorption ·') and 'N' in o],key=lambda o:o.name)
p=np.concatenate([vertices(o).reshape(-1,6,3).mean(axis=1) for o in pulses])*[1000,1000,-1000]+[128,128,0]
xyzerr=np.max(abs(p-xyz))
visible=[];pose_err=dose_err=rolloff=0.
I=data['intensity'].reshape(256,2,256,2).mean((1,3))
for f in range(1,361):
    s.frame_set(f)
    actual=sum(o['N'] for o in pulses if not o.hide_render)
    expected=np.searchsorted(J,np.searchsorted(T,local_ms(f),side='right'))
    if actual!=expected:visible.append([f,actual,int(expected)])
    if f%5==1 or f in (288,289,360):
        dose=I*np.searchsorted(T,local_ms(f),side='right')/len(T)
        dose_err=max(dose_err,float(np.max(abs(zmesh('Accumulated dose',256)/.062-dose))))
        if f<=288:
            e,b=tilt(f)
            u=np.array([sin(b)*cos(e),cos(b)*cos(e),sin(e)])
            axis=np.array(s.objects['Detector'].matrix_world.to_3x3()[1])
            pose_err=max(pose_err,float(np.linalg.norm(axis-u)))
        else:
            a=zmesh('Absorption · cell totals',128)/.00375
            rolloff=max(rolloff,float(abs(a.sum()/len(xyz)-1)))
            if f==289:assert abs(a-data['count'].reshape(128,4,128,4).sum((1,3))).max()<1.e-5
    assert (s.objects['Coating · optical section'].scale.x>0)==(f<=288)
    assert (s.objects['Absorption · cell totals'].scale.x>0)==(f>288)
assert max(dose_err,pose_err,rolloff)<1.e-5,(dose_err,pose_err,rolloff)
print('Activation mismatches',len(visible),visible[:4],flush=True)
assert xyzerr<.0001 and not visible
assert len(jets)==68 and results['source']['pre_main_worst_volume_pct']<1
u=abbe(np.ones_like(mask()));b=abbe(np.zeros_like(mask()))
assert np.max(abs(u-1))<1e-9 and b.max()==0
i=data['intensity']
exp_events=float(i.sum()*DX**2*PHI*PABS)
n48=abbe(mask(),n=48)
results['resist']=dict(dose_err=dose_err,tilt_axis_err=pose_err,count_integral_err=rolloff,event_count=len(xyz),pulses=len(T),expected=exp_events,poisson_z=(len(xyz)-exp_events)/np.sqrt(exp_events),
  depth_nm=float(xyz[:,2].mean()),depth_exact_nm=1/ATT-THICK/np.expm1(ATT*THICK),
  front_half=int((xyz[:,2]<15).sum()),max_position_error_nm=xyzerr,wrong_counts=len(visible),
  open_field_photons_nm2=PHI,absorption_prob=PABS,unit_open_error=float(abs(u-1).max()),
  closed_leakage=float(b.max()),max_aerial_intensity=float(i.max()),peak_dose_mJ_cm2=float(D*i.max()),
  ring24_48_rmse=float(np.mean((i-n48)**2)**.5),clear_area=float(mask().mean()),mean_aerial=float(i.mean()))
dest=Path(sys.argv[-1])
dest.write_text(json.dumps(results,indent=2)+'\n')
print('Verified',dest)
