"""Independent evaluated pose and timing checks. Reopen the baked take in factory-startup."""
import bpy,sys,math,json,statistics
from pathlib import Path
from mathutils import Vector as V
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from cycle import *
from layout import RX,RZ
s=bpy.context.scene
B=s.objects
def at(n):return B[n].matrix_world.translation.copy()
def jump(f):s.frame_set(int(f),subframe=f-int(f))
def upper(n):
    m=B[n].matrix_world
    return (m@V(B[n].bound_box[1])).z
def floor(n):
    m=B[n].matrix_world
    return (m@V(B[n].bound_box[0])).z
def names(prefix):return [o.name for o in s.objects if o.name.split('.')[0]==prefix]
assert s.frame_start==1 and s.frame_end==3264 and s.render.fps==24 and len(s.timeline_markers)==34
assert (s.render.resolution_x,s.render.resolution_y)==(3840,2160)
assert not [x for x in bpy.utils.blend_paths(absolute=True,packed=False) if x and x!='<builtin>']
assert len(names('Silicon W17'))==1
hardware={key:names(label) for key,label in [('AIR','AIR contact'),('VAC','VAC contact'),('LOCK','Lock tip'),('TRACK','Rotary nest'),('PIN','Pin tip')]}
hardware['ESC']=[p.name for p in B['Table B'].children if p.name=='Burls B']
def residual(key):
    p=at('W17')
    bottom=floor('Silicon W17')
    pads=hardware[key]
    center=sum((at(n) for n in pads),V((0,0,0)))/len(pads)
    if key in ('AIR','VAC'): center+=B[key+' wrist'].matrix_world.to_3x3().col[0]*.0025
    return 1000*(center-p).xy.length,max(abs(upper(n)-bottom) for n in pads)*1000
def center(n):return at(n).xy
report={'blender':bpy.app.version_string,'objects':len(s.objects),'markers':len(s.timeline_markers)}
swapgap=1000; edge=1000; yaw=0; lengtherror=0
bounds={};live=Counter()
seq=set(range(1,FRAMES+1))
for t in EVENT:
    if 0<t<clock(DURATION)-.03:
        seq.update(frame(t)+j/8 for j in range(-4,5))
for t in (FIRST,SECOND):
    for k in OFF:
        seq.update(frame(t+k+b) for b in (.006,RAMP*.8,RAMP+.004,SPAN-.004,RAMP+ON-.004,RAMP+ON+.002,SPAN+.08))
for a,b in [(9.5,14.45),(19.2,26.1),(END+2.8,END+9.7),(END+13.3,END+18.2)]:
    seq.update(i*.5 for i in range(round(frame(a)*2),round(frame(b)*2),2))
nominal=0;both=0;sync=0;scanmax=0;wtZ=0
outerDP=innerDP=0
door_gap=1.e9
speed=0;last=None;valve_overlap=0;flux=[];close_press=[]
for f in sorted(seq):
    jump(f)
    t=clock((f-1)/FPS)
    p=at('W17')
    owner=handling(t)[2]
    live[owner]+=1
    rx,rz=residual(owner)
    old=bounds.get(owner,[0,0])
    bounds[owner]=[max(rx,old[0]),max(rz,old[1])]
    # Pose continuity: length, relative yaw, actual wafers and moving slit plates.
    if last and .0001<t-last[0]<.1:
        speed=max(speed,(p-last[1]).length/(t-last[0]))
    if last is None or t-last[0]>.0001:last=t,p
    for tag,pad in [('AIR','AIR'),('VAC','VAC')]:
        shoulder,elbow,wrist=[at(tag+' '+n) for n in ('joint 1','joint 2','wrist')]
        lengtherror=max(lengtherror,abs((shoulder-elbow).xy.length-.364),abs((wrist-elbow).xy.length-.376))
        if owner==pad:
            phi=B['W17'].matrix_world.to_3x3().col[0]
            axis=B[tag+' wrist'].matrix_world.to_3x3().col[0]
            yaw=max(yaw,abs(phi.cross(axis).z))
    outer,inner=[floor(q)-LIFT+.054 for q in ['Blade Outer','Blade Inner']]
    angle=B['Pressure'].rotation_euler.y
    pressure=5*exp((angle/(pi*1.6)+.5)*math.log(101325/5))
    disc=B['Valve disc'].matrix_world.to_3x3().col[2].normalized()
    opening=math.acos(min(1.,max(0.,abs(disc.z))))/(pi/2)
    if opening>.0005 and (outer>.0001 or inner>.0001):valve_overlap+=1
    if 14.7<t<18.82:flux.append((t,opening))
    if 18.60<t<18.75:close_press.append(pressure)
    if outer>.0001 and inner>.0001:both+=1
    if outer>.0001:outerDP=max(outerDP,abs(pressure-101325))
    if inner>.0001:innerDP=max(innerDP,abs(pressure-5))
    for n in ('Blade Outer','Blade Inner'):
        if abs(p.x-at(n).x)<.157 and abs(p.y-SY)<.35:
            door_gap=min(door_gap,floor(n)-p.z)
    a,b=at('Mover A'),at('Mover B')
    da,db=B['Mover A'].dimensions,B['Mover B'].dimensions
    swapgap=min(swapgap,hypot(max(0,abs(a.x-b.x)-(da.x+db.x)/2),max(0,abs(a.y-b.y)-.478)))
    for u in [a,b]:
        platen=at('Motor platen')
        dep=B['Motor platen'].dimensions
        edge=min(edge,.5*(dep.x-da.x)-abs(u.x-platen.x),.5*(dep.y-.478)-abs(u.y-platen.y))
    start=FIRST if t<31 else SECOND
    q=scan(t,start)
    k=q[4];tau=t-start-OFF[k]
    active=B['Slit WT'].scale.x>.5
    if min(abs(tau-RAMP),abs(tau-RAMP-ON))>.000015:
        assert active==q[3],(f,t,q,tau)
    assert active==(B['Slit RS'].scale.x>.5)
    if active:
        nominal+=1
        wafer=at('W16') if start==FIRST else p
        mask=at('Face mask')
        cx,cy=GRID[k]
        sync=max(sync,abs((mask.y-SY)/4+(wafer.y+cy-SY)))
        scanmax=max(scanmax,abs(wafer.x+cx-EX),abs(wafer.y+cy-SY-(-1)**k*VSCAN*(tau-RAMP-ON/2)))
        wtZ=max(wtZ,abs(wafer.z-WZ))
report.update(samples=len(seq),support_samples=dict(live),max_support_xy_z_mm=bounds,blade_heading_rad=yaw,link_error_mm=lengtherror*1e3,
        max_sampled_speed_m_s=speed,doors_both=both,outer_inner_dp_pa=[outerDP,innerDP],gate_to_wafer_mm=door_gap*1e3,
        mover_gap_mm=swapgap*1e3,bed_edge_mm=edge*1e3,exposing_samples=nominal,
        mask_to_wafer_um=sync*1e6,scan_target_max_um=scanmax*1e6,exposure_height_um=wtZ*1e6)
duration=sum((b-a)*.5*(i+j) for (a,i),(b,j) in zip(flux,flux[1:]))
model_end=5+(101325-5)*exp(-duration*PUMP_L_S/LOCK_VOLUME_L)
report['vacuum']={'interlock_failures':valve_overlap,'integral_s':duration,'residual_pa':model_end-5,'before_close_pa':min(close_press)}
assert not valve_overlap and model_end-5<.5 and abs(duration-3.7175)<.006
print('Motion',report,flush=True)
handoffs=[];lifting=[]
for t,first,nxt in [(9.75,'TRACK','AIR'),(13.35,'AIR','LOCK'),(20.45,'LOCK','VAC'),(24.30,'VAC','PIN'),
                     (25.94,'PIN','ESC'),(END+2.94,'ESC','PIN'),(END+4.65,'PIN','VAC'),(END+8.45,'VAC','LOCK'),
                     (END+14.4,'LOCK','AIR'),(END+17.85,'AIR','TRACK')]:
    jump(frame(t))
    handoffs.append([t,first,nxt,*residual(first),*residual(nxt)])
    if first!='ESC' and nxt!='ESC':
        # The change of support must occur at negligible vertical speed.
        carrier={'TRACK':'Track XZ','PIN':'Lift B','LOCK':'Lift lock'}[first if first not in ('VAC','AIR') else nxt]
        jump(frame(t-.005));h0=at(carrier).z
        jump(frame(t+.005));h1=at(carrier).z
        lifting.append(abs(h1-h0)*1e5)
report['handoff_time_s_supports_xy_z_mm']=handoffs
report['transfer_window_peak_mm_s']=max(lifting)
assert max(lifting)<.7,lifting
print('Handoffs',handoffs,flush=True)
# A field is complete when its trailing slit edge has traversed it. Verify the
# exposure duration and integrated top-hat fraction at 33 independent longitudinal positions.
fcurve=B['Slit WT'].animation_data.action.fcurves.find('scale',index=0)
edges=[]
last=0
for key in fcurve.keyframe_points:
    x,y=key.co
    if y!=last:
        edges.append(clock((x-1)/FPS))
    last=y
assert len(edges)==244
pairs=list(zip(edges[::2],edges[1::2]))
on_error=max(abs((b-a)-.035/.30) for a,b in pairs)
# Integrate the overlap against the *baked* stage Y track rather than reusing
# an ideal speed for the residence time. Include samples at both outer edges.
slit=B['Slit WT'].data
width=max(v.co.y for v in slit.vertices)-min(v.co.y for v in slit.vertices)
doses=[]
for j,(start,end) in enumerate(pairs):
    k=j%61
    track=B['Table A' if j<61 else 'Table B'].animation_data.action.fcurves.find('location',index=1)
    dt=(end-start)/32
    pos=[(-1)**k*(track.evaluate(frame(start+i*dt))+GRID[k][1]-SY) for i in range(33)]
    assert all(q>p for p,q in zip(pos,pos[1:]))
    for i in range(33):
        centre=.033*(i/32-.5)
        exposure=sum(dt*max(0,min(v,centre+width/2)-max(u,centre-width/2))/(v-u) for u,v in zip(pos,pos[1:]))
        doses.append(exposure/(width/.30))
# Verify the 61 distinct sites from the evaluated pattern geometry.
jump(frame(END+.52))
centers=[]
for k in range(61):
    n='W17 field %02d'%(k+1)
    field=B[n]
    patch=next(c for c in field.children if c.name.startswith('Print'))
    c=at(patch.name)-at('W17')
    assert abs(field.scale.y-1)<1.e-5
    centers.append((round(c.x,5),round(c.y,5)))
full={(i*.026,j*.033) for i in range(-6,7) for j in range(-5,6) if hypot((abs(i)+.5)*.026,(abs(j)+.5)*.033)<=.149}
assert set(centers)=={(round(x,5),round(y,5)) for x,y in full}
# Check that the prealigned reticle actually reaches its references on the stage.
jump(frame(3.14))
mask0=(at('Face mask').xy-V((RX,SY))).length*1000
jump(frame(5.95))
mask1=(at('Face mask').xy-V((RX,SY))).length*1000
assert 7<mask0<8 and mask1<.002
report['mask_alignment_mm']=[mask0,mask1]
report['scan']={'on_windows':len(pairs),'fields':len(centers),'on_duration_error_us':on_error*1e6,
    'normalized_dose_range':[min(doses),max(doses)],'dose_samples':len(doses),
    'max_step_mm':max(math.dist(a,b) for a,b in zip(centers,centers[1:]))*1000,
    'rectangular_area_mm2':len(centers)*26*33}
# Evaluate the pulse train and the trajectory against the actual rotated nozzle.
jump(frame(SHOT))
tip=at('Nozzle.001')
launch_v=-B['Nozzle.001'].matrix_world.to_3x3().col[2]*70
source=at('Plasma symbol')
drop=at('Sn / 025 um')
rel=at('Sn • magnified')-at('1000x microscope')
axis=(at('Intermediate focus stop')-source).normalized()
time=(tip-source+axis*kick(PRE)).xy.length/launch_v.xy.length
ball_error=[]
for i in range(27):
    dt=time*i/26
    jump(frame(SHOT-time+dt))
    expected=tip+launch_v*dt-V((0,0,9.80665))*(dt*dt/2)+axis*kick(dt-time+PRE)
    ball_error.append((at('Sn / 025 um')-expected).length)
jump(frame(SHOT-PRE))
prepos=at('Sn • magnified')
pre_error=(at('Prepulse')-prepos).length/1000
jump(frame(SHOT))
main_error=(at('Drive pulse')-at('Sn • magnified')).length/1000
cloud=names('Plasma front')+['Plasma core']
for delta in (-1,-.25,0,1):
    jump(frame(SHOT)+delta)
    assert all((B[n].scale.length>0)==(delta>0) for n in cloud)
report['drop']={'plasma_onset_frame':frame(SHOT),'emitter_count':len(cloud),'nominal_flight_ms':time*1e3,'trajectory_max_um':max(ball_error)*1e6,
                'plasma_miss_um':(drop-source).length*1e6,'pre_um':pre_error*1e6,'main_um':main_error*1e6}
# Modeled, finite optical faces. Cast against each intended evaluated optic instead
# of hitting the false-colour ray meshes. V3 base.json separately records obstruction.
jump(frame(SHOT+36e-9))
dg=bpy.context.evaluated_depsgraph_get()
def endpoints(name):
    ob=B[name]
    z=[p.co.z for p in ob.data.vertices]
    return [ob.matrix_world@V((0,0,d)) for d in [min(z),max(z)]]
def follow(prefix,faces):
    p,q=endpoints(prefix+' 00')
    d=(q-p).normalized()
    dist=0;miss=[];gaps=[]
    for i,part in enumerate(faces):
        name=prefix+' %02d'%i
        start,end=endpoints(name)
        ob=B[part].evaluated_get(dg)
        m=ob.matrix_world
        inv=m.inverted()
        ok,v,n,idx=ob.ray_cast(inv@p,inv.to_3x3()@d)
        assert ok,part
        q=m@v
        normal=(m.to_3x3()@n).normalized()
        miss.append((q-end).length)
        if i:gaps.append((start-endpoints(prefix+' %02d'%(i-1))[1]).length)
        dist+=(q-p).length
        d=(d-2*d.dot(normal)*normal).normalized()
        p=q
    return p,d,dist,max(miss),max(gaps)
p,d,dist,err,gap=follow('EUV',['Face '+k for k in 'collector I1 I2 I3 I4 mask P1 P2 P3 P4 P5 P6'.split()]+['Silicon W17'])
jump(1+58*FPS)
u,v,_,red_err,red_gap=follow('CO2',['Face Lower turn','Face FFA'])
report['trace']={'length_m':dist,'tof_ns':dist/C*1e9,'chief_max_um':err*1e6,
    'CO2_axis_um':(source-u).cross(v).length*1e6,'fold_error_um':red_err*1e6,
    'max_joint_um':max(red_gap,gap)*1e6,'target_xy_mm':(p.xy-V((EX,SY))).length*1000}
print('EUV',report['trace'],'Sn',report['drop'],'scan',report['scan'],flush=True)
assert all(v[0]<.05 and v[1]<.002 for v in bounds.values()),bounds
assert max(max(row[3:]) for row in handoffs)<.002,handoffs
assert lengtherror*1000<.002 and yaw<.00001 and 1<speed<2.5
assert both==0 and outerDP<5 and innerDP<.5 and door_gap>.05
assert swapgap>.15 and edge>.10
assert nominal>800 and sync<.0000005 and scanmax<.00001 and wtZ<.000001
assert on_error<.00003 and min(doses)>.995 and max(doses)<1.005
assert err<.00002 and max(red_gap,gap)<.000002 and (p.xy-V((EX,SY))).length<.0001
assert max(ball_error)<.000002 and pre_error<1.e-6 and main_error<1.e-6 and (drop-source).length<1.e-6
(ROOT/'checks.json').write_text(json.dumps(report,indent=2))
print('PASS',flush=True)
