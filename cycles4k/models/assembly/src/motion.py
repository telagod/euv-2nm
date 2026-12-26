"""Conservative static collision sampling on the evaluated, reopened geometry."""
from math import sqrt,cos,sin,pi
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import bpy

B=bpy.data.objects
Z=V((0,0,1))
def bounds(obj):
    points=[obj.matrix_world@V(v) for v in obj.bound_box]
    return V(map(min,zip(*points))),V(map(max,zip(*points)))

def obstacles(test,dg):
    verts,faces,names=[],[],[]
    for obj in bpy.context.scene.objects:
        if obj.type not in ('MESH','CURVE') or not test(obj): continue
        ob=obj.evaluated_get(dg)
        a,b=bounds(ob)
        if b.x<0 or a.x>5.42 or b.z<.898 or a.z>1.15 or a.y>.716 or b.y<-1.34:
            continue
        m=ob.to_mesh()
        k=len(verts)
        verts.extend(ob.matrix_world@v.co for v in m.vertices)
        for face in m.polygons:
            faces.append(tuple(k+i for i in face.vertices))
            names.append(obj.name)
        ob.to_mesh_clear()
    return BVHTree.FromPolygons(verts,faces),names

def solid(points):
    n=len(points)//2
    return BVHTree.FromPolygons(points,[tuple(range(n)),tuple(range(n,n*2))]+
        [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])

def rect(c,x,y,z,w=V((1,0,0))):
    return solid([c+w*(i*x)+Z.cross(w)*(j*y)+Z*(t*z)
                  for t in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])

def puck(p,r,h,n=32):
    return solid([p+V((r*cos(i*2*pi/n)/cos(pi/n),r*sin(i*2*pi/n)/cos(pi/n),s*h))
                  for s in (-1,1) for i in range(n)])

def sweep(dg):
    result={}
    fixed,names=obstacles(lambda x:not x.get('moving_arm'),dg)
    fail={}
    def test(shape,part):
        for _,j in shape.overlap(fixed):
            key=(part,names[j])
            fail[key]=fail.get(key,0)+1
    air=B['Airlock bed'].location.x
    me=B['Wafer B'].location.x
    ex=B['Wafer A'].location.x
    y=B['Wafer B'].location.y
    z=B['Wafer Vacuum'].location.z
    r=B['Wafer Vacuum'].dimensions.x/2
    pivot=B['Vacuum wrist'].location
    reach=(B['Wafer Vacuum'].location-pivot).xy.length
    # Transfer through open slit valves at the lifted height. Use measured link lengths.
    for tag,begin,finish in (('Atmosphere',.249,air),('Vacuum',air,me)):
        a,b,c=[B[tag+' '+key].location.copy() for key in ('shoulder','elbow','wrist')]
        l=(a-b).xy.length
        m=(b-c).xy.length
        reach_min=10
        reach_max=0
        turn=pivot.x if tag=='Vacuum' else a.x
        path=[]
        for i in range(81):
            path.append((begin+reach+(turn-begin-reach)*i/80,-pi))
        for i in range(1,181):
            path.append((turn,-pi+i*pi/180))
        for i in range(1,81):
            path.append((turn+(finish-reach-turn)*i/80,0))
        for x,angle in path:
            wrist=V((x,y,c.z))
            axis=V((cos(angle),sin(angle),0))
            unit=V((x-a.x,y-a.y,0))
            d=unit.length
            assert abs(l-m)<d<l+m
            reach_min=min(d,reach_min)
            reach_max=max(d,reach_max)
            unit.normalize()
            h=(l*l-m*m+d*d)/(2*d)
            elbow=a+h*unit+sqrt(l*l-h*h)*Z.cross(unit)
            # Thin wafer circumscribed by a 48-gon. Envelope pads are in millimetres.
            test(puck(V((x,y,z))+axis*reach,r+.001,.0015,48),tag+' wafer')
            p=V((x,y,z-.007))
            test(rect(p+axis*.113,.126,.029,.006,axis),tag+' neck')
            test(rect(p+axis*.234,.025,.082,.006,axis),tag+' yoke')
            for s in (-1,1):
                test(rect(p+axis*.372+Z.cross(axis)*(.067*s),.146,.013,.006,axis),tag+' tine')
            test(puck(wrist,.049,.05,16),tag+' wrist')
            test(puck(elbow+Z*(b.z-a.z),.071,.05,16),tag+' elbow')
            test(rect((a+elbow)/2,l/2,.055,.027,(elbow-a).normalized()),tag+' link 1')
            low=V((x,y,a.z))
            test(rect((elbow+low)/2+Z*(b.z-a.z),m/2,.047,.027,(low-elbow).normalized()),tag+' link 2')
        result[tag]={'steps':len(path),'links_m':[l,m],'fork_m':reach,
            'wrist_min_max_m':[reach_min,reach_max],'extension_margin_mm':(l+m-reach_max)*1000,
            'fold_margin_mm':(reach_min-abs(l-m))*1000}
    # Actual moving envelope (including the connectors) against the rest of the tool.
    # Cables articulate. Their stationary end shoes remain in the test.
    fixed,names=obstacles(lambda x:not x.get('moving_table') and not x.name.startswith('Flex return'),dg)
    lo,hi=zip(*(bounds(obj) for obj in bpy.context.scene.objects if obj.get('moving_table')=='A'))
    lo=V(map(min,zip(*lo)))
    hi=V(map(max,zip(*hi)))
    hx,hy,hz=(hi-lo)*.5
    offset=(hi+lo)/2-V((ex,y,0))
    pl,ph=bounds(B['Motor platen'])
    path=B['Exchange sweep'].data.splines[0].points
    sway=max(abs(v.co.y-y) for v in path)
    spacing,edge=10,10
    for step in range(361):
        theta=step*pi/360
        dx=(ex-me)/2*cos(theta)
        dy=sway*sin(theta)
        spacing=min(spacing,sqrt(max(0,2*abs(dx)-2*hx)**2+max(0,2*abs(dy)-2*hy)**2))
        for s in (-1,1):
            p=V(((ex+me)/2+s*dx,y+s*dy,0))+offset
            edge=min(edge,p.x-hx-pl.x,ph.x-p.x-hx,p.y-hy-pl.y,ph.y-p.y-hy)
            test(rect(p,hx+.001,hy+.001,hz+.001),'exchange')
    for x in (me,ex):
        for i in (-1,1):
            for j in (-1,1):
                p=V((x+i*.15,y+j*.15,0))+offset
                test(rect(p,hx+.001,hy+.001,hz+.001),'scan corner')
                edge=min(edge,p.x-hx-pl.x,ph.x-p.x-hx,p.y-hy-pl.y,ph.y-p.y-hy)
    result['exchange']={'steps':361,'body_mm':[2*h*1000 for h in (hx,hy,hz)],
        'sway_mm':sway*1000,'min_body_gap_mm':spacing*1000,'min_bed_margin_mm':edge*1000,
        'base_gap_mm':(lo.z-ph.z)*1000}
    assert spacing>.01 and edge>.01 and lo.z>ph.z
    if fail:
        print(result)
        raise AssertionError(fail)
    return result

def interfaces(dg):
    """List cross-collection triangle contacts. Contacts include mechanical joints."""
    ids={q:q.users_collection[0].name[:2] for q in bpy.context.scene.objects}
    items=sorted(((q,*bounds(q)) for q,id_ in ids.items() if q.type in ('MESH','CURVE')
                  and (id_<'60' or id_=='81')),key=lambda row:row[1].x)
    cache={}
    def tree(q):
        if q not in cache:
            ob=q.evaluated_get(dg)
            m=ob.to_mesh()
            cache[q]=BVHTree.FromPolygons([ob.matrix_world@v.co for v in m.vertices],
                    [tuple(f.vertices) for f in m.polygons])
            ob.to_mesh_clear()
        return cache[q]
    pairs={}
    for i,(a,lo,hi) in enumerate(items):
        for b,p,q in items[i+1:]:
            if p.x>hi.x-.001: break
            if ids[a]==ids[b] or any(q[j]-lo[j]<.001 or hi[j]-p[j]<.001 for j in range(3)):
                continue
            hits=tree(a).overlap(tree(b))
            if hits:
                parts=sorted(ids[u]+' '+u.name for u in (a,b))
                family=' / '.join(s.split('.')[0] for s in parts)
                depth=[round(1000*(min(hi[j],q[j])-max(lo[j],p[j])),3) for j in range(3)]
                pairs.setdefault(family,[]).append([*parts,*depth,len(hits)])
    problems=[s for s in pairs if s.startswith(('12 ','13 ','14 ','20 ','21 ','30 Coolant loop','10 Source jack',
               '10 Source plinth','15 Handler rail foot','18 Suspension column')) or ' / 20 ' in s]
    assert not problems,problems
    # Additional, independent pairs within a collection. Do not mix into the original tally.
    local=[]
    for a,_,_ in items:
        if a.name.split('.')[0]!='Cradle pin': continue
        for b,_,_ in items:
            if b.name.split('.')[0] in ('Injector flange','Reservoir','Thermal fin','Socket head') and ids[b]=='10':
                if tree(a).overlap(tree(b)):
                    local.append([a.name,b.name])
    return {name:sorted(records) for name,records in sorted(pairs.items())},sorted(local)

def beam_valve():
    # All named chassis beams against valves in both the airlock and pump bay, even below 1 mm.
    boxes={q:bounds(q) for q in bpy.context.scene.objects
           if q.name.startswith(('Upper beam','Lower beam','Cross member','Foreline valve',
                                 'Valve actuator','Valve stem','Valve piston','Valve return',
                                 'Isolation valve','Shutoff','Inner gate','Outer gate'))}
    beams=[q for q in boxes if q.users_collection[0].name.startswith('03 ')]
    def gap(a,b):
        lo,hi=boxes[a]
        p,q=boxes[b]
        return 1000*sqrt(sum(max(0,lo[j]-q[j],p[j]-hi[j])**2 for j in range(3)))
    cases=[(gap(a,b),a.name,b.name) for b in boxes if b not in beams for a in beams]
    assert min(cases)[0]>0,min(cases)
    return {'n':len(cases),'closest_mm':min(cases),
            'foreline_mm':min(c for c in cases if c[2]=='Foreline valve')}

def joints():
    """Signed clearances in the stored assembly, measured independently of the builder."""
    scene=bpy.context.scene
    def parts(prefix):
        return [o for o in scene.objects if o.name.split('.')[0]==prefix]
    def gap(a,b,k):
        return round(1000*(bounds(B[b])[0][k]-bounds(B[a])[1][k]),4)
    fits={a+' / '+b:gap(a,b,k) for a,b,k in [
        ('Track sill.001','Track runner',0),('Track surround','Track runner',0),
        ('Lower beam.001','Rear lath',2),('Rear lath','Upper beam.001',2),
        ('Lower beam.001','Rear service skin',2),('Rear service skin','Upper beam.001',2),
        ('Upright.004','Rear service skin',1),('Mount.017','Service rail',2),
        ('Sensor beam','Metrology socket',2),('Metrology socket','Handling wall',1),
        ('Port shoulder','Projection bench',1),('Port shoulder.001','Illuminator bench',1),
        ('BTS platform.001','Turn frame',2),('Turn frame','BTS adapter.001',1),
        ('BTS vacuum pipe.002','BTS vacuum pipe',0),('Machined flange.003','Machined flange.002',0)]}
    def radius(q):
        return max(v.co.xy.length for v in q.data.vertices)
    bolt_gaps=[1000*((a.location-b.location).xz.length-radius(a)-radius(b))
               for a in parts('Vacuum tie') for b in parts('Seal bolt')]
    tin=B['Plasma marker · enlarged'].location
    stop=B['Intermediate focus stop']
    normal=stop.matrix_world.to_3x3().col[2]
    axis=(stop.location-tin).normalized()
    def points(obj):
        return [obj.matrix_world@v.co for v in obj.data.vertices]
    # The neck is beyond the taper. Compare both halves to the actual tilted stop face.
    shell=parts('Plasma vessel')
    rims=[p for q in shell for p in points(q) if (p-tin).dot(axis)>.68]
    half=max(v.co.z for v in stop.data.vertices)
    lip=[1000*((stop.location-p).dot(normal)-half) for p in rims]
    # Measure the closest tip of each Y pin to the source axis using its full circular radius.
    depths=[]
    for pin in parts('Cradle pin'):
        rho=abs((pin.location-tin).dot(V((0,1,0)).cross(axis)))-radius(pin)
        length=abs(pin.location.y-tin.y)-max(v.co.z for v in pin.data.vertices)
        depths.append(round(1000*sqrt(rho*rho+length*length),4))
    # Local bore gauge only. Full-scene ray tests and cross-group BVHs still include the tubes.
    gauges={}
    for tag in ('Sn feed','Catch tube'):
        d=(B[tag].location-tin).normalized()
        u=d.cross(axis).normalized()
        count=[]
        for mm in (0,22,25):
            hits=0
            for j in range(16 if mm else 1):
                a=2*pi*j/16
                p=tin+.001*mm*(u*cos(a)+axis*sin(a))
                for q in shell:
                    inv=q.matrix_world.inverted()
                    hits+=q.ray_cast(inv@p,inv.to_3x3()@d,distance=.45)[0]
            count.append(hits)
        gauges[tag]=count
    return {'signed_axial_mm':fits,'bolt_to_tie_min_mm':min(bolt_gaps),
            'bolt_to_tie_interferences':sum(v<0 for v in bolt_gaps),'bolt_tie_pairs':len(bolt_gaps),
            'pin_min_radius_mm':depths,'neck_signed_gap_mm':[min(lip),max(lip)],
            'port_wall_hits_center_16x22mm_16x25mm':gauges}
