"""As-built tests of the replacement actuators, mounts and new source hardware."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from math import sin,cos,pi,sqrt
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from motion import bounds
S=bpy.context.scene
B=S.objects
G=bpy.context.evaluated_depsgraph_get()
def named(test):
    return [o for o in B if o.name.split('.')[0]==test]
def xyz(o):
    q=o.evaluated_get(G);mesh=q.to_mesh()
    v=[q.matrix_world@a.co for a in mesh.vertices]
    q.to_mesh_clear()
    return v
def centre(o):
    return o.matrix_world.translation
def pair(item,other):
    return min(other,key=lambda o:(centre(item)-centre(o)).xy.length)
def source():
    # Uncut enclosure at frame 1. Gather all geometry in the source volume.
    # Non-geometric parts (empties, lights) and collapsed overlay markers
    # have no finite triangles. No whitelist of allowed obstructions.
    S.frame_set(1)
    tin=centre(B['Plasma symbol'])
    stop=B['Intermediate focus stop'];focus=centre(stop)
    plane=stop.matrix_world.to_3x3().col[2].normalized()
    half=stop.dimensions.z/2
    verts=[];face=[];labels=[];extra=set()
    for o in B:
        if o.type not in ('MESH','FONT','CURVE') or o.matrix_world.to_3x3().determinant()==0:continue
        q=o.evaluated_get(G)
        mn,mx=bounds(q)
        if mx.x<5.5 or mn.x>7.5 or mx.z<.1 or mn.z>1.65 or mn.y>.38 or mx.y<-.84:continue
        m=q.to_mesh()
        m.calc_loop_triangles();start=len(verts)
        verts.extend(q.matrix_world@v.co for v in m.vertices)
        face.extend(tuple(i+start for i in f.vertices) for f in m.loop_triangles)
        labels.extend([q.name]*len(m.loop_triangles))
        if o.users_collection[0].name.startswith(('56 ','67 ')):extra.add(o.name)
        q.to_mesh_clear()
    bvh=BVHTree.FromPolygons(verts,face,all_triangles=True)
    axis=(focus-tin).normalized()
    c=(focus-tin).length*.5
    u=V((0,1,0)).cross(axis).normalized()
    v=axis.cross(u)
    out=[];blocked={}
    for radii,N in [([52.3,76.8,101.2,125.6,149.7,173.3,197.5,221.1,245.8,269.2,293.6,327.4],73),
                    ([46.1+i*(333.9-46.1)/31 for i in range(32)],149)]:
        for i,r in enumerate(radii):
            r*=.001
            z=c-.645*sqrt(1-r*r/(.645**2-c*c))
            for j in range(N):
                phase=(i*.37+.13)%1 if N==73 else (i*.61803398875+.41)%1
                a=2*pi*(j+phase)/N
                d=(axis*z+r*(u*cos(a)+v*sin(a))).normalized()
                p,n,k,dist=bvh.ray_cast(tin,d,.55)
                assert k is not None,(i,j,N)
                if labels[k]!='Face collector':
                    name=labels[k]
                else:
                    w=d.reflect(n.normalized())
                    length=plane.dot(focus-p)/plane.dot(w)
                    peak=1000*(p+length*w-focus).length
                    _,_,h,_=bvh.ray_cast(p+w*.00002,w,length+half/plane.dot(w)-.00002)
                    if h is None:
                        out.append(peak);continue
                    name=labels[h]
                blocked[name]=blocked.get(name,0)+1
    face=B['Face collector'].data
    rec=dict(bvh_objects=len(set(labels)),included_new_source_objects=len(extra),clear=len(out),
             mirror_vertices=len(face.vertices),polished_patches=sum(p.use_smooth for p in face.polygons),
             obstructions=blocked,worst_if_mm=max(out),rms_if_mm=sqrt(sum(t*t for t in out)/len(out)))
    print('Collector',rec,flush=True)
    assert len(out)==5644 and len(extra)>50
    return rec

def drives():
    bell=named('Pin bellows')
    piston=named('Valve piston')
    rods=named('Plunger')
    bushes=named('Stem bushing')
    collars=named('Travel collar')
    assert len(bell)==3 and len(piston)==len(rods)==4
    # Measure inside the actual polygonal bore, including its flat sides.
    def radial(o):
        return [(v-centre(o)).xy for v in xyz(o)]
    rmin=min(min(v.length for v in radial(o))*cos(pi/64) for o in piston)
    rmax=max(max(v.length for v in radial(o)) for o in rods)
    bmin=10;bmax=dev=offset=0;cap_gap=10
    heads=named('Stem socket')
    for i in list(range(1,3265,12))+[216.5,500.5,725.5,3119.5]:
        S.frame_set(int(i),subframe=i-int(i))
        for b in bell:
            lo,hi=bounds(b)
            lower=bounds(pair(b,bushes))[1].z
            upper=bounds(pair(b,collars))[0].z
            dev=max(dev,abs(lower-lo.z),abs(upper-hi.z))
            bmin=min(bmin,hi.z-lo.z);bmax=max(bmax,hi.z-lo.z)
        for r in rods:
            offset=max(offset,(centre(r)-centre(pair(r,piston))).xy.length)
            cap_gap=min(cap_gap,bounds(pair(r,heads))[0].z-bounds(r)[1].z)
    data=dict(actuators=len(piston),bellows=len(bell),bellows_limits_mm=[bmin*1000,bmax*1000],
              end_seating_um=dev*1e6,piston_radial_min_mm=(rmin-rmax-offset)*1e3,cap_min_mm=cap_gap*1e3)
    print('Actuators',data,flush=True)
    assert dev<.000002 and bmax-bmin>.015 and rmin-rmax-offset>.001 and cap_gap>.01
    return data
def chuck():
    S.frame_set(1030)
    rows={}
    for tag,wafer in [('A','Silicon W16'),('B','Silicon W17')]:
        mesh=B['Burls '+tag]
        v=xyz(mesh)
        bottom=bounds(B[wafer])[0].z
        top=v[8::16]
        err=max(abs(a.z-bottom) for a in top)
        edge=min(.15-(a-centre(B[wafer])).xy.length for a in v)
        h=min(a.z for a in v)
        plate=next(o for o in B['Table '+tag].children if o.name.startswith('Burl plate'))
        face=max(p.z for p in xyz(plate))
        rows[tag]=dict(burls=len(top),wafer_contact_error_um=err*1e6,height_um=1e6*(top[0].z-h),
                       recess_seating_um=abs(h-face)*1e6,edge_mm=edge*1e3)
        if tag=='B':
            # The closest point of a polygonal land can be on an edge.
            gap=1
            for pin in named('Pin tip'):
                q=centre(pin).xy
                r=max((p.xy-q).length for p in xyz(pin))
                for i in range(0,len(v),16):
                    for j in range(8):
                        p=v[i+j].xy-q;e=v[i+(j+1)%8].xy-q-p
                        gap=min(gap,(p+min(1,max(0,-e.dot(p)/e.length_squared))*e).length-r)
            rows[tag]['pin_land_min_mm']=gap*1e3
            assert gap>.0008
        assert len(top)>1100 and err<1.e-6 and edge>.002 and abs(face-h)<1.e-6,rows
    print('Lands',rows,flush=True)
    return rows
def lid():
    # Check every socket pair on the assembled machine, including the moving
    # stages. A remnant over a section opening has no matching head nearby.
    S.frame_set(1)
    heads,holes=named('Socket head'),named('Socket recess')
    far=max(min((centre(a)-centre(b)).length for b in heads) for a in holes)
    root=B['Pressure cover']
    cap=[o for o in heads if o.parent==root]
    inserts=[o for o in holes if o.parent==root]
    assert len(cap)==len(inserts)==10 and far<.005
    def low(o):return min(v.z for v in xyz(o))
    def high(o):return max(v.z for v in xyz(o))
    plate,port,pane=[B[k] for k in ('LL · pressure plate','Lock port','Optical viewport')]
    inv=plate.matrix_world.inverted()
    vertical=V((0,0,-1))
    for x in (-.11,-.07,0,.07,.11):
        # A real central through-hole. Probe the plate, independently of its window.
        p=centre(plate)+V((x,0,.1))
        assert plate.ray_cast(inv@p,vertical)[0]==(abs(x)>.08)
    mis=max((centre(o)-centre(pair(o,cap))).xy.length for o in inserts)
    err=[abs(low(a)-high(port)) for a in cap]
    err.extend((abs(low(port)-high(plate)),abs(low(pane)-high(B['LL · window seat'])),
                abs(low(plate)-high(B['LL · front header'])),abs(low(plate)-high(B['LL · rear cover step']))))
    bore=min((v-centre(port)).xy.length for v in xyz(port))*cos(pi/(len(port.data.polygons)//4))
    radius=max((v-centre(port)).xy.length for v in xyz(pane))
    assert max(err)<2.e-6 and mis<2.e-6 and bore>radius
    # A camera section must carry the entire removable subassembly as one.
    states={1:True,470:False,612:True,665:False,2420:True,2900:False,3017:True,3110:False}
    for f,on in states.items():
        S.frame_set(f)
        assert all((o.matrix_world.to_scale().length>0)==on for o in root.children)
    return dict(all_sockets=len(holes),all_heads=len(heads),pair_distance_peak_mm=far*1000,
                port_bolts=len(cap),socket_xy_peak_um=mis*1e6,seating_peak_um=max(err)*1.e6,
                glass_gap_lower_mm=(bore-radius)*1.e3,section_parts=len(root.children),section_states=states)
# Control run on the same hardware. Only the reflector mesh changes and
# the baseline comes directly from the unmodified assembly on disk.
current=source()
mirror=B['Face collector']
polished=mirror.data
with bpy.data.libraries.load(str(ROOT/'base.blend'),link=False) as (assets,loaded):
    loaded.meshes=['Face collector']
mirror.data=loaded.meshes[0]
baseline=source()
mirror.data=polished
assert current['bvh_objects']==baseline['bvh_objects']
assert current['rms_if_mm']<baseline['rms_if_mm'] and current['worst_if_mm']<baseline['worst_if_mm']
res=dict(collector=current,collector_control=baseline,pneumatics=drives(),stages=chuck(),lid=lid())
res['new_collections']={c.name:len(c.objects) for c in S.collection.children if '49'<=c.name[:2]<='59' or c.name[:2] in ('65','66','67','68')}
(ROOT/'hardware.json').write_text(json.dumps(res,indent=2,ensure_ascii=False)+'\n')
