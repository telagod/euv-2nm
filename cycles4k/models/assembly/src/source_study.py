"""Run in Blender background mode. Sweep a cylindrical gauge in memory, then recheck the saved assembly."""
import bpy, csv, json, sys
from pathlib import Path
from tempfile import TemporaryDirectory
from math import atan2
from mathutils import Vector as V

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from survey import collect,sample
import geometry

assert bpy.app.background, 'Open the saved models in a separate background Blender process.'
model=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else root/'NXE3800E.blend'

def open_scene():
    bpy.ops.wm.open_mainfile(filepath=str(model.resolve()),load_ui=False)
    scene=bpy.context.scene
    assert scene.name.startswith('01')
    scene.view_layers[0].update()
    return scene,bpy.context.evaluated_depsgraph_get()

def sweep(reference):
    scene,dg=open_scene()
    data=bpy.data.objects
    source=data['Plasma marker · enlarged'].location.copy()
    feed=(data['Sn feed'].location-source).normalized()
    def blocked(g):
        assert all(row['first']=='Face collector' for row in g)
        return {i:r['blocker'] for i,r in enumerate(g) if r['status']!='clear'}
    # Exchange just the four working ends for dimensioned gauges in this unsaved scene.
    # Keep the vessel, locks, flanges and all optical surfaces stationary.
    ends=[(1,'Sn feed','Nozzle.001'),(-1,'Catch tube','Nozzle')]
    geometry.active=data['Sn feed'].users_collection[0]
    geometry.mats['alu']=data['Sn feed'].active_material
    for sign,rod,tip in ends:
        d=feed*sign
        for name,inner,outer,radius in ((rod,.069,.416,.021),(tip,.027,.069,.008)):
            data.remove(data[name],do_unlink=True)
            geometry.bar(name,source+d*outer,source+d*inner,radius)
    scene.view_layers[0].update()
    grid=collect(scene,dg,reference)['grid']
    edge=collect(scene,dg,reference,wide=True)['grid']
    with (reference/'collector.csv').open() as f:
        cases={27:blocked([row for row in csv.DictReader(f) if row['sample']=='grid'])}
    assert len(cases[27])==88
    # Leave flanges and chamber fixed. Slide the original 42 mm tips and trim only their shanks.
    for gap in (100,160,220,260,275,280,290,300,310):
        for sign,rod,tip in ends:
            d=feed*sign
            length=gap*.001
            data[tip].location=source+d*(length+.021)
            data[rod].scale.z=(.416-length-.042)/(.416-.069)
            data[rod].location=source+d*((.416+length+.042)*.5)
        scene.view_layers[0].update()
        cases[gap]=blocked(sample(scene,dg)[0])
        print('nose mm',gap,'blocked',len(cases[gap]),flush=True)
        if gap==280:
            edge280=blocked(sample(scene,dg,wide=True)[0])
            print('edge at 280 mm',edge280,flush=True)
    return {'gauge_grid':grid,'gauge_edge':edge,'blocked_by_gap_mm':cases,'edge_blocked_280mm':edge280}

def flight_check():
    # Independent forward integration. Read the exit centre and direction from the actual insert.
    tip=data['Nozzle.001']
    cup=data['Nozzle']
    start=tip.location
    n=-tip.matrix_world.to_3x3().col[2].normalized()
    g=V((0,0,-9.80665))
    def flight(speed,target,direction=n):
        v=speed*direction
        t=(target-start).xy.dot(v.xy)/v.xy.length_squared
        p=start+v*t+.5*g*t*t
        return t,1000*(p-target).length
    time,miss=flight(70,source)
    direct=(source-start).normalized()
    # Bore probes use the rendered ring profiles, not nominal radii from optics.py.
    mouth=min(v.co.xy.length for v in cup.data.vertices if abs(v.co.z)<1e-6)
    t2,cup_miss=flight(70,cup.location)
    # A missed shot must enter the open cone and reach the return tube without hitting its lip.
    tail=data['Catch tube']
    end=tail.location-feed*max(v.co.z for v in tail.data.vertices)
    t3,last=flight(70,end)
    tube=min(v.co.xy.length for v in tail.data.vertices)
    assert miss<.0125 and cup_miss+.0125<mouth*1000 and last+.0125<tube*1000
    def at(t):
        return start+n*(70*t)+.5*g*t*t
    # Verify the free flight up to the four enlarged near-focus markers in scene 01.
    approach=time-.025/70
    for i in range(24):
        p,q=at(approach*i/24),at(approach*(i+1)/24)
        hit=scene.ray_cast(dg,p,(q-p).normalized(),distance=(q-p).length)
        assert not hit[0],hit[4].name
    mark=scene.ray_cast(dg,q,(source-q).normalized(),distance=.025)
    assert mark[0] and mark[4].name.startswith('Tin marker')
    # Downstream, the first impact should be the wall of the return reservoir.
    for i in range(32):
        p=at(time+(t3-time)*i/32)
        q=at(time+(t3-time)*(i+1)/32)
        hit=scene.ray_cast(dg,p,(q-p).normalized(),distance=(q-p).length+(.001 if i==31 else 0))
        if i==31:
            assert hit[0] and hit[4].name=='Reservoir' and (hit[1]-q).length<.0001,hit
        else:
            assert not hit[0],hit[4].name
    return {'release_mm':1000*(source-start).length,'feed_to_focus_ms':1000*time,
            'pitch_correction_mrad':1000*atan2(direct.cross(n).length,direct.dot(n)),
            'straight_drop_at_focus_um':1000*flight(70,source,direct)[1],
            'miss_um_by_speed_m_s':{v:1000*flight(v,source)[1] for v in (66.5,69.3,70,70.7,73.5)},
            'one_radius_pointing_budget_urad':12.5/(source-start).length,
            'terminal':hit[4].name,'catch_ms':1000*t2,'catch_offset_mm':cup_miss,'catch_radius_mm':1000*mouth,
            'return_end_offset_mm':last,'return_bore_mm':1000*tube}

def observations(reference):
    # Maximum radius of each reflected line in the actual tube/lock slab.
    hardware=[q for q in scene.objects if q.name.split('.')[0] in ('Sn feed','Catch tube','Nozzle','Cartridge lock')]
    assert len(hardware)==6
    points=[q.matrix_world@v.co-source for q in hardware for v in q.data.vertices]
    offset=min(abs(p.dot(feed)) for p in points)
    half=max(abs(p.dot(axis)) for p in points)
    worst=0
    sectors={}
    changed={}
    for fn in ('collector.csv','edge.csv'):
        with (reference/fn).open() as a,(root/fn).open() as b:
            differences=0
            for prev,new in zip(csv.DictReader(a),csv.DictReader(b),strict=True):
                # Compare all bounce observables in the two independently measured files.
                assert all(prev[k]==new[k] for k in new if k!='status' and not k.startswith('blocker')),new
                if new['sample']!='grid': continue
                if prev['status']!=new['status']: differences+=1
                if prev['blocker'] and fn=='collector.csv':
                    d=V(float(prev['blocker_'+k+'_m']) for k in 'xyz')-source
                    sectors.setdefault(prev['blocker'],[]).append([float(prev['r_mm']),float(prev['phi_deg']),1000*abs(d.dot(feed))])
                p=V(float(new['first_'+k+'_m']) for k in 'xyz')-source
                n=V(float(new['n'+k]) for k in 'xyz').normalized()
                w=p.normalized().reflect(n)
                for side in (-half,half):
                    q=p+w*((side-p.dot(axis))/w.dot(axis))
                    worst=max(worst,q.cross(axis).length)
        changed[fn]=differences
    assert worst<offset
    return {'recovered':changed,'gauge_r_phi_axial_mm':{name:[len(vals),*[[min(x),max(x)] for x in zip(*vals)]]
            for name,vals in sorted(sectors.items())},'hardware_min_mm':1000*offset,
            'slab_half_mm':1000*half,'largest_in_slab_mm':1000*worst,'radial_margin_mm':1000*(offset-worst)}

with TemporaryDirectory(dir=root) as scratch:
    reference=Path(scratch)
    study=sweep(reference)
    scene,dg=open_scene()
    data=bpy.data.objects
    source=data['Plasma marker · enlarged'].location.copy()
    stop=data['Intermediate focus stop']
    axis=(stop.location-source).normalized()
    feed=(data['Sn feed'].location-source).normalized()
    study['current_grid']=collect(scene,dg,root)['grid']
    study['current_edge']=collect(scene,dg,root,wide=True)['grid']
    for grid in (study['current_grid'],study['current_edge']):
        assert grid['clear']==grid['total'],grid['blocked']

    assert not study['blocked_by_gap_mm'][280] and study['edge_blocked_280mm']
    study['flight']=flight_check()
    study['observations']=observations(reference)
(root/'source.json').write_text(json.dumps(study,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('SOURCE PASS',study['flight'],study['observations'])

with (root/'collector.csv').open() as f:
    positions=[[float(x['r_mm']),float(x['phi_deg'])] for x in csv.DictReader(f) if x['sample']=='grid']
payload={'rays':positions,'cases':study['blocked_by_gap_mm'],'edge':study['edge_blocked_280mm'],
         'clear':study['current_edge']['clear'],'margin':study['observations']['radial_margin_mm']}
template=(root/'src/source_view.html').read_text(encoding='utf-8')
(root/'source.html').write_text(template.replace('__DATA__',json.dumps(payload,separators=(',',':'))),encoding='utf-8')
