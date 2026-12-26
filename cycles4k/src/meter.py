"""Check actual level-measurement intersections on the two notched wafers."""
import sys,bpy,json,math
from pathlib import Path
from mathutils import Vector as V
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from cycle import frame,SECOND,END,LENGTH
s=bpy.context.scene
B=s.objects
beams=sorted([o for o in B if o.name.startswith('Probe beam')],key=lambda o:o.parent.location.x)
returns=sorted([o for o in B if o.name.startswith('Sensor return')],key=lambda o:o.location.x)
edges=[o for o in B if o.name.startswith('Probe footprint')]
assert len(beams)==len(edges)==len(returns)==3
# Use the measured outer polygon of the footprint. Evaluate the centre and
# 32 equally spaced perimeter points, including intermediate directions.
radius=max(v.co.xy.length for v in edges[0].data.vertices)
pts=[V((0,0,0))]+[V((radius*math.cos(k*math.pi/16),radius*math.sin(k*math.pi/16),0)) for k in range(32)]
result={}
for name,t0,t1 in [('W17',26.05,30.98),('W16',SECOND,END)]:
    wafer=B['Silicon '+name]
    down=V((0,0,-1))
    total=centre_bad=partial=active=errors=missed=0
    reference=centre=edge_loss=live=fail=0
    residual=upper=0.
    edge=1.
    seq=set(range(math.ceil(frame(t0)),math.ceil(frame(t1))))
    for b in beams:
        if b.parent.animation_data:
            for k in b.parent.animation_data.action.fcurves[0].keyframe_points:
                if frame(t0)<k.co.x<frame(t1):seq.update(k.co.x+q for q in (-.025,.025))
    for f in sorted(seq):
        s.frame_set(int(f),subframe=f-int(f))
        if B['Z probes'].scale.x<.5:continue
        inv=wafer.matrix_world.inverted()
        for b,pickup in zip(beams,returns):
            point=inv@b.matrix_world.translation
            p=V((point.x,point.y,.075))
            total+=1
            hit,where,_,_=wafer.ray_cast(p,down,distance=.08)
            inside=hit and all(wafer.ray_cast(p+d,down,distance=.08)[0] for d in pts[1:])
            if not hit:centre_bad+=1
            elif not inside:partial+=1
            enabled=b.matrix_world.to_scale().x>.5
            if float(f).is_integer():
                reference+=1
                centre+=not hit
                edge_loss+=hit and not inside
                live+=enabled
                fail+=enabled and not inside
            if enabled:
                tip=b.matrix_world@V((0,0,max(c[2] for c in b.bound_box)))
                face=pickup.matrix_world@V((0,0,min(c[2] for c in pickup.bound_box)))
                upper=max(upper,(tip-face).length)
                active+=1
                if not inside:errors+=1
                else:
                    reach=min((b.matrix_world@V(c)).z for c in b.bound_box)
                    residual=max(residual,abs((wafer.matrix_world@where).z-reach))
                    edge=min(edge,.15-p.xy.length-radius)
            elif inside:missed+=1
    # The centre optical axis should pass the actual two registration crosses.
    offsets=[]
    for k in (4.14,4.65):
        f=frame(26+k if name=='W17' else SECOND+k/4.96*LENGTH)
        s.frame_set(int(f),subframe=f-int(f))
        axis=B['Z probes'].matrix_world.translation.xy
        marks=[o for o in wafer.parent.children if o.name.startswith('Fiducial '+name)]
        offsets.append(min((o.matrix_world.translation.xy-axis).length for o in marks)*1e6)
    integer=dict(total=reference,missing_centre=centre,partial_spot=edge_loss,enabled=live,bad_enabled=fail)
    result[name]=dict(integer_frames=integer,poses=len(seq),mark_xy_um=offsets,all_channels=total,centre_missing_without_gate=centre_bad,
        edge_clipped_without_gate=partial,valid_but_in_guard=missed,enabled=active,bad_enabled=errors,
        head_gap_um=upper*1e6,endpoint_peak_um=residual*1e6,radial_margin_mm=edge*1000)
    print(name,result[name],flush=True)
    assert not errors and max(upper,residual)<.000002 and 0<active<total and max(offsets)<50.
(ROOT/'meter.json').write_text(json.dumps(result,indent=2)+'\n')
