"""Independent rays in the saved, assembled scene. No input from layout or optics."""
import bpy, csv
from collections import Counter
from mathutils import Vector as V
from math import cos, sin, atan2, sqrt, pi, degrees

def sample(scene,dg,wide=False):
    objs=bpy.data.objects
    tin=objs['Plasma marker · enlarged'].location.copy()
    stop=objs['Intermediate focus stop']
    focus=stop.matrix_world.translation
    plane=stop.matrix_world.to_3x3().col[2].normalized()
    half=max(p.co.z for p in stop.data.vertices)
    bore_mm=1000*min(p.co.xy.length for p in stop.data.vertices)
    axis=(focus-tin).normalized()
    u=V((0,1,0)).cross(axis).normalized()
    v=axis.cross(u)
    rows=[]
    def shoot(label,r,phi,aim,endpoint=None):
        ray=(aim-tin).normalized()
        row={'sample':label,'r_mm':round(r*1000,4),'phi_deg':round(degrees(phi)%360,5)}
        rows.append(row)
        def cast(p,d,limit,stage):
            ok,q,n,idx,obj,_=scene.ray_cast(dg,p+d*.00002,d,distance=limit-.00002)
            if ok:
                row[stage]=obj.name
                for key,val in zip('xyz',q): row[stage+'_'+key+'_m']=round(val,8)
            return ok,q,n
        ok,q,n=cast(tin,ray,.55,'first')
        if not ok or row['first']!='Face collector':
            row['status']='inbound'
            return
        n.normalize()
        for key,val in zip('xyz',n): row['n'+key]=round(val,8)
        assert ray.dot(n)<0
        reflected=ray-2*ray.dot(n)*n
        reflected.normalize()
        delta=focus-q
        expected=delta.normalized()
        row['direction_mrad']=round(1000*atan2(expected.cross(reflected).length,expected.dot(reflected)),5)
        row['length_error_um']=round(1e6*((q-tin).length+delta.length-1.290),4)
        row['IF_line_mm']=round(1000*reflected.cross(delta).length,5)
        assert reflected.dot(plane)>0 and reflected.dot(delta)>0
        travel=plane.dot(delta)/plane.dot(reflected)
        target=q+travel*reflected
        row['IF_plane_mm']=round(1000*(target-focus).length,5)
        if endpoint is not None:
            row['draw_hit_mm']=round(1000*(q-aim).length,5)
            row['draw_end_mm']=round(1000*(target-endpoint).length,5)
        # Cross the full thickness of the physical stop, even at grazing incidence.
        extra=half/plane.dot(reflected)
        blocked,_,_=cast(q,reflected,travel+extra,'blocker')
        row['status']='outbound' if blocked else 'clear'
    # Twelve fixed, nonuniform radii and 73 azimuths per ring. No mesh vertex indices.
    c=(focus-tin).length/2
    a=.645
    radii=(52.3,76.8,101.2,125.6,149.7,173.3,197.5,221.1,245.8,269.2,293.6,327.4)
    count=73
    if wide:
        # Independent edge and off-axis checks, including radii beyond the initial grid.
        radii=[46.1+i*(333.9-46.1)/31 for i in range(32)]
        count=149
    for i,mm in enumerate(radii):
        r=mm*.001
        z=c-a*sqrt(1-r*r/(a*a-c*c))
        for j in range(count):
            phase=(i*.61803398875+.41)%1 if wide else (i*.37+.13)%1
            phi=(2*pi/count)*(j+phase)
            shoot('grid',r,phi,tin+axis*z+r*(u*cos(phi)+v*sin(phi)))
    grid=rows.copy()
    for obj in sorted((q for q in objs if q.name.startswith('Collected EUV')),key=lambda x:x.name):
        path=[obj.matrix_basis@p.co.xyz for p in obj.data.splines[0].points]
        start,via,end=path[0],path[1],path[-1]
        assert (start-tin).length<1e-6
        arm=via-tin
        shoot(obj.name,arm.cross(axis).length,atan2(arm.dot(v),arm.dot(u)),via,end)
    return grid,rows[len(grid):],bore_mm

def collect(scene,dg,root,wide=False):
    grid,drawn,bore_mm=sample(scene,dg,wide)
    keys='sample r_mm phi_deg status first first_x_m first_y_m first_z_m nx ny nz length_error_um direction_mrad IF_line_mm IF_plane_mm blocker blocker_x_m blocker_y_m blocker_z_m draw_hit_mm draw_end_mm'.split()
    with (root/('edge.csv' if wide else 'collector.csv')).open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=keys)
        writer.writeheader()
        writer.writerows(grid+drawn)
    def summarize(group):
        clear=[s for s in group if s['status']=='clear']
        blocked=Counter(s['status']+' '+s.get('blocker',s.get('first','miss')) for s in group if s['status']!='clear')
        result={'total':len(group),'clear':len(clear),'blocked':dict(sorted(blocked.items()))}
        for key in ('IF_plane_mm','IF_line_mm','direction_mrad','length_error_um','draw_hit_mm','draw_end_mm'):
            values=[abs(s[key]) for s in clear if key in s]
            if values:
                result[key]={'rms':round(sqrt(sum(x*x for x in values)/len(values)),5),'max_abs':max(values)}
        return result
    return {'grid':summarize(grid),'drawn':summarize(drawn),
            'stop_radius_mm':bore_mm,
            'grid_all_reflected_max_IF_plane_mm':max(s['IF_plane_mm'] for s in grid if 'IF_plane_mm' in s)}
