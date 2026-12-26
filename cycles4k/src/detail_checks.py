"""Read back the 4K insert, open bores and stationary wafer pattern from the saved bake."""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils import Vector as V
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from cycle import *
from layout import RX,RZ
s=bpy.context.scene
B=s.objects
dg=bpy.context.evaluated_depsgraph_get()
def pose(t):
    f=frame(t)
    s.frame_set(int(f),subframe=f-int(f))
def cast(name,o,d):
    ob=B[name].evaluated_get(dg)
    m=ob.matrix_world;mi=m.inverted()
    ok,p,n,k=ob.ray_cast(mi@o,mi.to_3x3()@d)
    return (m@p,(m.to_3x3()@n).normalized()) if ok else None
def vertices(obj):
    a=np.empty(3*len(obj.data.vertices),'f4')
    obj.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3).astype('f8')
def mesh_volume(obj):
    m=obj.data
    m.calc_loop_triangles()
    f=np.empty(len(m.loop_triangles)*3,'i4')
    m.loop_triangles.foreach_get('vertices',f)
    v=vertices(obj)
    a,b,c=v[f.reshape(-1,3)].transpose(1,0,2)
    return abs(np.einsum('ij,ij->',a,np.cross(b,c)))/6.
def xyz(o):
    m=np.asarray(o.matrix_world,'f8')
    return vertices(o)@m[:3,:3].T+m[:3,3]
def at(n):return B[n].matrix_world.translation
out={}
# As the notch sweeps over the optical head there is no solid silicon below it.
flags=[]
for t in (7.15,8.30):
    pose(t)
    flags.append(bool(cast('Silicon W17',at('Notch probe'),V((0,0,-1)))))
assert flags==[True,False],flags
out['notch_solid_before_after']=flags
rays=[]
for t in (14.94,16.2,18.83):
    pose(t)
    q=at('LL • butterfly')+V((0,.014,0))
    for name in ('Isolation valve','Airlock bed'):
        assert not cast(name,q,V((0,0,-1))),name
    rays.append(bool(cast('Valve disc',q,V((0,0,-1)))))
assert rays==[True,False,True],rays
out['valve_closed_open_closed_intercepts']=rays
# Solid volume, including all detached droplets, in magnified coordinates.
spray=[o for o in s.objects if o.name.startswith('Rim shedding')]
particle_vol=sum(mesh_volume(o) for o in spray)
rows=[];arrival=[]
V0=4*pi*.0125**3/3
for i in range(241):
    t=SHOT-PRE*(1-i/240)
    pose(t)
    m=B['Sn • magnified'].evaluated_get(dg)
    v=vertices(m)
    frac=mesh_volume(m)/V0
    shed=particle_vol*spray[0].scale.x**3/V0
    rows.append([i/120,2*max(np.hypot(v[:,0],v[:,1]))*1000,np.ptp(v[:,2])*1000,frac,shed,frac+shed])
    arrival.append((at('Sn / 025 um')-at('Plasma symbol')-(at('Sn • magnified')-at('1000x microscope'))/1000).length*1e6)
out['sheet']={'worst_at_us':max(rows,key=lambda r: abs(r[-1]-1))[0],'sample_count':len(rows),'satellites':len(spray),'peak_fractional_volume_error':max(abs(r[-1]-1) for r in rows),
             'max_zoom_error_um':max(arrival),'us_width_um_peak_thickness_um_bulk_spray_total':rows[::30]}
print('VOLUME',out['sheet'],flush=True)
# Reflect and extend each displayed ray from its own actual incident vector.
pose(SHOT+6e-9)
def ends(n):
    o=B[n]
    z=vertices(o)[:,2]
    return [o.matrix_world@V((0,0,j)) for j in (min(z),max(z))]
sn=at('Plasma symbol')
focus=at('Intermediate focus stop')
axis=(focus-sn).normalized()
err=[];diff=[];rr=[]
for j in range(36):
    p,b=ends('Fan %d 00'%j)
    a,q=ends('Fan %d 01'%j)
    d=(b-p).normalized()
    hit,n=cast('Face collector',p,d)
    outgoing=d-2*d.dot(n)*n
    actual=hit+outgoing*((focus-hit).dot(axis)/outgoing.dot(axis))
    err.append((actual-focus).length*1e3)
    diff.append(max((hit-b).length,(q-actual).length,(b-a).length)*1e6)
    rr.append((hit-sn).cross(axis).length*1e3)
out['fan']={'samples':len(err),'radii_mm':[round(rr[i],2) for i in (0,12,24)],'peak_draw_vs_retrace_um':max(diff),
            'focus_peak_mm':max(err),'focus_RMS_mm':float(np.sqrt(np.mean(np.square(err))))}
# Stationary mask features on a moving 4x plate. Compare every vertex on
# both reticle and wafer at centre, and stop any artwork scale creep.
centers=[]
for dt in (-.033,-.003,0,.003,.033):
    pose(CENTRE+dt)
    field=B['W17 field 03']
    image=xyz(field.children[0])[:,:2]
    master=xyz(B['Reticle master'])[:,:2]
    error=(image-[EX,SY])+(master-[RX,SY])/4
    im=image-np.array(field.matrix_world.translation.xy)
    if not centers:reference=im
    centers.append((max(np.linalg.norm(error,axis=1))*1e6,max(np.linalg.norm(im-reference,axis=1))*1e6))
controls=[]
for dt in (-.004,-.002,0,.002,.004):
    pose(CENTRE+dt)
    x=at('W17 field 03')
    normalized=sat(.5+(x.y-at('Slit WT').y)/.002)
    a=sat((x.z-at('W17').z)/.000016)
    controls.append((dt*1000,normalized*30,a))
h,c,wl=6.62607015e-34,299792458.,13.5e-9
photons=(DOSE*10)*wl/(h*c)*1e-18
out['image']={'sites':len(image)//4,'vertices':len(image),'mapping_peak_um':max(k[0] for k in centers),
    'pattern_drift_um':max(k[1] for k in centers),'ms_dose_mJ_cm2_layer_fraction':controls,
    'point_dwell_ms':1000*SLIT/VSCAN,'photons_nm2':photons,'absorbed_mean_nm2':photons*(1-exp(-THICK*ABSORB))}
print('FAN',out['fan'],'IMAGE',out['image'],flush=True)
assert max(arrival)<1.5 and out['sheet']['peak_fractional_volume_error']<.012
assert max(diff)<.1e3 and max(err)<15 and min(rr)>46
assert out['image']['mapping_peak_um']<5 and out['image']['pattern_drift_um']<.1
assert max(abs(v/30-a) for t,v,a in controls)<.012
# Static-friction feasibility for a thin rigid disc. Equal acceleration and
# a moment couple are allocated to four actual contact points. The vertical
# reaction shifts by h*a/g, so the required supporting polygon is also checked.
def traction(lo,hi,arm,half_window):
    pads=np.array([[o.location.x-BLADE,o.location.y] for o in B[arm+' wrist'].children if o.name.startswith(arm+' contact')])
    assert len(pads)==4
    fx=B['W17'].animation_data.action.fcurves
    paths=[fx.find('location',index=i) for i in (0,1)]+[fx.find('rotation_euler',index=2)]
    t=np.arange(lo+half_window,hi-half_window,.005)
    def read(offset):
        return np.array([[fc.evaluate(frame(u+offset)) for fc in paths] for u in t])
    pose0=read(0)
    ax,ay,alpha=((read(half_window)-2*pose0+read(-half_window))/half_window**2).T
    yaw=pose0[:,2]-(pi if arm=='AIR' else 2*pi)
    a=np.stack([ax*np.cos(yaw)+ay*np.sin(yaw),-ax*np.sin(yaw)+ay*np.cos(yaw)],axis=1)
    cop=-.5*TH*a/G
    left=(pads.max(0)-cop)/np.ptp(pads,axis=0)
    normal=np.where(pads[None,:,:]<0,left[:,None,:],1-left[:,None,:]).prod(2)
    dr=pads[None,:,:]-cop[:,None,:]
    yaw_gain=.5*.15**2*alpha/(normal*np.square(dr).sum(2)).sum(1)
    # sum r cross a = 0 for the translational load since cop is parallel to a.
    shear=a[:,None,:]+yaw_gain[:,None,None]*dr[:,:,::-1]*[-1,1]
    peak=np.linalg.norm(shear,axis=2).max()/G
    assert normal.min()>0 and np.allclose(normal.sum(1),1)
    return {'peak_accel_m_s2':float(np.linalg.norm(a,axis=1).max()),'peak_abs_yaw_accel_rad_s2':float(abs(alpha).max()),
            'max_required_mu':float(peak),'min_normal_share':float(normal.min())}
out['traction']={label:{str(ms):traction(lo,hi,arm,.001*ms) for ms in (20,40)}
     for label,lo,hi,arm in [('air_in',9.75,13.35,'AIR'),('vac_in',20.45,24.30,'VAC'),
     ('vac_out',END+4.65,END+8.45,'VAC'),('air_out',END+14.4,END+17.85,'AIR')]}
print('LOAD',out['traction'],flush=True)
(ROOT/'detail.json').write_text(json.dumps(out,indent=2))
print('DETAIL PASS')
