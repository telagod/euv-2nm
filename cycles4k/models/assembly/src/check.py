"""Reopen and test the delivered geometry. Does not import any generator module."""
import bpy, sys, json
from pathlib import Path
from mathutils import Vector as V, Quaternion
from math import pi,sqrt,sin,cos,degrees
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import sweep,bounds,interfaces,beam_valve,joints
from survey import collect

root=Path(bpy.data.filepath).parent
o=bpy.data.objects
scene=bpy.context.scene
scene.view_layers[0].update()
dg=bpy.context.evaluated_depsgraph_get()

def inventory():
    ids=set()
    for s in bpy.data.scenes:
        assert s.unit_settings.system=='METRIC' and s.unit_settings.scale_length==1
        assert s.camera and s.camera.name in s.objects
        ids.add(s.name[:2])
    assert {'01','02','03','04','05','06','07','08','09'}<=ids and scene.name.startswith('01')
    assert all(len(c.objects)>0 for c in bpy.data.collections)
    assert {'01','02','10','11','12','13','14','15','16','17','18','20','21','22','23','24','25','30','31','60','62','80','81'}<={c.name[:2] for c in bpy.data.collections}
    assert 'Door 00.1' in scene.objects and 'Door 00.1' not in bpy.data.scenes[1].objects
    assert 'EUV 00' not in scene.objects and 'EUV 00' in bpy.data.scenes[2].objects
    assert all(len(m.polygons)>0 and len(m.materials)>0 for m in bpy.data.meshes)
    paths=[p for p in bpy.utils.blend_paths(absolute=True,packed=False) if p and p!='<builtin>']
    assert not paths and not bpy.data.libraries,paths
    return {'blender':bpy.app.version_string,'scenes':len(ids),'collections':len(bpy.data.collections),
        'objects':len(o),'unique_meshes':len(bpy.data.meshes),'unique_faces':sum(len(m.polygons) for m in bpy.data.meshes),
        'external':paths,'scene_sizes':{s.name:len(s.objects) for s in bpy.data.scenes}}

def trace(p,d,tags):
    hits=[]
    for tag in tags:
        ok,q,n,idx,obj,matrix=scene.ray_cast(dg,p+.00002*d,d,distance=5)
        if not ok or obj.name!=tag:
            raise AssertionError((tag,obj.name if ok else 'miss',list(q),list(p),list(d)))
        n.normalize()
        r=(d-2*d.dot(n)*n).normalized()
        hits.append({'object':tag,'hit_m':list(q),'normal':list(n),'segment_m':(q-p).length,
                     'incidence_deg':degrees(d.angle(-n))})
        p,d=q,r
    return hits,p,d

def optical():
    tags=['Face '+t for t in 'collector I1 I2 I3 I4 mask P1 P2 P3 P4 P5 P6'.split()]
    tags.append('Exposed fields A')
    tin=o['Plasma marker · enlarged'].location.copy()
    d=(o['EUV 00'].location-tin).normalized()
    targets,end,dout=trace(tin,d,tags)
    e=end-o['Wafer A'].location
    residual=e.xy.length*1000
    assert residual<.5 and abs(e.z)<.0005 and dout.z>.9999
    assert abs(targets[5]['incidence_deg']-6)<.05
    # Perturb the actual launch in eight directions and repeat the full scene casts.
    spots=[]
    for i in range(8):
        a=pi*i/4
        offset=V((d.z*cos(a),sin(a),-d.x*cos(a)))
        _,q,_=trace(tin,(d+.0003*offset).normalized(),tags)
        spots.append((q-end).xy.length*1000)
    assert max(spots)<13
    # Negative control, in memory only. The 0.5 mm criterion must reject a tipped P6.
    mirror=o['Face P6']
    old=mirror.rotation_quaternion.copy()
    try:
        mirror.rotation_quaternion=Quaternion((0,1,0),pi/1800)@old
        scene.view_layers[0].update()
        _,shifted,_=trace(tin,d,tags)
        tipped=(shifted-end).xy.length*1000
        assert 1.6<tipped<2.0 and (shifted-o['Wafer A'].location).xy.length>.0005
    finally:
        mirror.rotation_quaternion=old
        scene.view_layers[0].update()
    focus=o['Intermediate focus stop'].location
    v=V(targets[1]['hit_m'])-V(targets[0]['hit_m'])
    distance_if=1000*v.normalized().cross(focus-V(targets[0]['hit_m'])).length
    assert distance_if<.5
    co=o['CO2']
    laser_start=co.location+co.rotation_quaternion@V((0,0,co.data.vertices[0].co.z))
    ld=(co.location-laser_start).normalized()
    laser,p,ld=trace(laser_start,ld,['Face Lower turn','Face FFA'])
    miss=1000*(p+ld*(tin-p).dot(ld)-tin).length
    assert miss<.1 and (tin-p).dot(ld)>0
    assert not scene.ray_cast(dg,p+.00002*ld,ld,distance=(tin-p).length)[0]
    return {'BTS':laser,'BTS_included_m':sum(t['segment_m'] for t in laser)+(tin-p).length,
        'laser_axis_miss_mm':miss,'EUV':targets,'EUV_length_m':sum(t['segment_m'] for t in targets),
        'IF_miss_mm':distance_if,'wafer_xy_miss_mm':residual,'launch_perturbation_mrad':.3,
        'P6_tip_0.1deg_shift_mm':tipped,'perturbed_radii_mm':spots,'mask_wafer_z_m':targets[5]['hit_m'][2]-end.z}

def photos():
    # Independent frontal check against P62 p16 at 1550 px width. Only endpoints registered.
    scale_x=(982-84)/10.30
    scale_z=(595-297)/3.40
    hmi=o['HMI SOURCE'].location
    data=[]
    for i,px in ((1,130),(2,177),(3,225),(4,266),(12,740),(13,800),(14,861),(15,922)):
        a,b=bounds(o['Door %02d.0'%(i-1)])[1],bounds(o['Door %02d.0'%i])[0]
        data.append(('X'+str(i),px,84+(a.x+b.x)*.5*scale_x))
    for i,py in ((0,452),(12,388)):
        a=bounds(o['Door %02d.0'%i])[1]
        b=bounds(o['Door %02d.1'%i])[0]
        data.append(('Z'+str(i),py,595-(a.z+b.z)*.5*scale_z))
    data.extend([('HMI X',770,84+scale_x*hmi.x),('HMI Z',480,595-scale_z*hmi.z)])
    error=[v-u for label,u,v in data]
    rms=sqrt(sum(t*t for t in error)/len(data))
    assert max(map(abs,error))<6
    shell=[obj for obj in scene.objects if obj.users_collection[0].name[:2] in ('01','02','03') and obj.name.startswith(('End hatch','Rear hatch','Door ','Roof hatch','Floor socket'))]
    lo,hi=zip(*(bounds(q) for q in shell))
    dims=[max(x)-min(y) for x,y in zip(zip(*hi),zip(*lo))]
    assert max(abs(a-b) for a,b in zip(dims,(10.30,3.2,3.4)))<.001,dims
    return {'cabinet_m':dims,'front_landmarks_observed_predicted_px':data,
            'rms_px':rms,'rms_pct_width':rms*100/898,'max_abs_px':max(map(abs,error))}

def process():
    diameters={i:1000*o['Wafer '+i].dimensions.x for i in ('A','B','Vacuum')}
    assert max(abs(d-300) for d in diameters.values())<.01
    mask=[q for q in scene.objects if q.name.startswith('Mask field')]
    field=[1000*max(q.dimensions[i] for q in mask) for i in (0,1)]
    die=o['Exposed fields A'].data
    pitch=[]
    for k in (0,1):
        v=sorted(set(round(p.center[k]*1000,4) for p in die.polygons))
        pitch.append(min(b-a for a,b in zip(v,v[1:])))
    mag=[d/p for d,p in zip(field,pitch)]
    assert max(abs(a-4) for a in mag)<.001 and max(abs(a-b) for a,b in zip(pitch,(26,33)))<.001
    slots={}
    for name in ('Outer','Inner'):
        h=(bounds(o[name+' gate 1'])[0].z-bounds(o[name+' gate -1'])[1].z)
        w=(bounds(o[name+' jamb 1'])[0].y-bounds(o[name+' jamb -1'])[1].y)
        assert w>.32 and h>.03
        slots[name]={'width_mm':w*1000,'height_mm':h*1000,'radial_margin_mm':(w*1000-diameters['Vacuum'])/2}
    area=pitch[0]*pitch[1]/100
    seconds=3600/220
    energy=96*area*.030
    return {'wafer_mm':diameters,'mask_field_mm':field,'wafer_pitch_mm':pitch,
        'magnification_ratio':mag,'complete_fields_in_drawing':len(die.polygons),
        'gate':slots,'test_seconds_at_220':seconds,'ms_per_shot_budget':seconds/96*1000,
        'nominal_96_field_J':energy,'mean_W_at_wafer':energy/seconds,'k1':13*.33/13.5}

contacts,pin_hits=interfaces(dg)
report={'inventory':inventory(),'projection_check':photos(),'optical':optical(),'process':process(),'kinematics':sweep(dg),'static_interface_families':list(contacts),
        'static_pairs_object_object_aabbXYZmm_facepairs':contacts,'pin_hardware_pairs':pin_hits,
        'beam_valve':beam_valve(),'joints':joints(),
        'collector':collect(scene,dg,root)}
(root/'checks.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
# Write observations first so replay on the original v1 also records the failed tests.
fits=report['joints']
survey=report['collector']
shown=survey['drawn']
errors=[]
if min(fits['signed_axial_mm'].values())<-.01: errors.append('seating or pipe clearance')
if pin_hits or min(fits['pin_min_radius_mm'])<373: errors.append('cradle')
if fits['bolt_to_tie_min_mm']<=0: errors.append('tie/bolt')
if max(map(abs,fits['neck_signed_gap_mm']))>.01: errors.append('IF neck')
if any(v!=[0,0,16] for v in fits['port_wall_hits_center_16x22mm_16x25mm'].values()): errors.append('vessel ports')
if shown['total']!=8 or shown['clear']!=8 or max(shown[k]['max_abs'] for k in ('draw_end_mm','draw_hit_mm','IF_plane_mm'))>.1:
    errors.append('drawn collector rays')
grid=survey['grid']
if (grid['clear']!=grid['total']
        or survey['grid_all_reflected_max_IF_plane_mm']>=survey['stop_radius_mm']/2):
    errors.append('collector grid')
assert not errors,errors
print('PASS',report['inventory'])
print('XY miss [mm]',report['optical']['wafer_xy_miss_mm'],'RMS [px]',report['projection_check']['rms_px'])
