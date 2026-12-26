"""Machined components, matched reticle and wafer artwork, liquid-sheet deformation."""
from geometry import *
from cycle import *
from layout import RX,RZ,F,P,SPLIT
import numpy as np

def notched(code):
    # A 1 mm deep registration notch. It stops exactly below the optical pickup.
    theta=atan2(.14915,-.010)
    g=[A*i/384 for i in range(-192,192)]
    g=sorted(g+[i*.001 for i in range(-9,10) if i])
    v=[]; f=[]
    for a in g:
        r=.15-.001*max(0,1-abs(a)/.008)
        for dr,z in [(-.00016,-TH),(-.00004,-TH+.00007),(0,-TH+.00020),
                     (0,-.00020),(-.00004,-.00007),(-.00016,0)]:
            v.append(((r+dr)*cos(a+theta),(r+dr)*sin(a+theta),z))
    n=len(g)
    for i in range(n):
        j=(i+1)%n
        f.extend((6*i+k,6*j+k,6*j+k+1,6*i+k+1) for k in range(5))
    # Triangulated radial caps preserve the inward notch even at grazing incidence.
    base=len(v);v.extend([(0,0,-TH),(0,0,0)])
    for i in range(n):
        j=(i+1)%n
        f.extend([(base,j*6,i*6),(base+1,i*6+5,j*6+5)])
    obj=mesh('Silicon '+code,v,f,'Resist',smooth=range(5*n),key='notched')
    if len(obj.data.materials)==1:
        obj.data.materials.append(mats['bright'])
        for poly in list(obj.data.polygons)[:5*n]:poly.material_index=1
    return obj

# A single layout in the wafer plane. Non-overlapping pads and lines let a
# tilted, moving colour layer emerge through the resist without scaling the image.
def layout():
    def tile(x,y,w,h,tone):
        return (x*.001,y*.001,w*.0005,h*.0005,tone)
    for col in range(4):
        for row in range(6):
            x,y=(col-1.5)*6.4,(row-2.5)*5.4
            for s in (-1,1):
                yield tile(x+s*3.028,y,.072,5.04,3)
                yield tile(x,y+s*2.48,5.98,.075,3)
                for j in range(9):
                    yield tile(x+(j-4)*.62,y+s*2.215,.4,.22,2)
            # Logic area, two memory banks, guard tracks and alignment features.
            for j in range(11):
                yield tile(x-2.12,y+.18*(j-4),1.27,.105,1 if j%3 else 2)
            yield tile(x-2.12,y-1.437,1.27,.89,0)
            yield tile(x-2.12,y+1.557,1.27,.56,0)
            for h in (-1,1):
                for j in range(5):
                    yield tile(x+1.99,y+h*(.24+.366*j),1.56-.12*(j%2),.254,j%2)
                yield tile(x+1.99,y+h*1.846,1.58,.121,2)
            for j in (-1,0,1):
                for k in (-1,0,1):
                    yield tile(x-.109+j*.688,y+k*.845,.575,.749,0 if (j+k)%2 else 1)
            for k in (-1,1):
                for j in range(3):
                    yield tile(x-.109,y+k*(1.385+j*.218),1.94,.132,2 if j==0 else 1)
                yield tile(x-.109+k*1.18,y,.08,3.857,3)
    # Open reference structure at the middle of the slit.
    yield tile(0,0,.168,.17,2)
    for s in (-1,1):
        yield tile(s*.435,0,.47,.06,3)
        yield tile(0,s*.391,.069,.439,3)

def field_pattern(mask=False,band=0):
    key='mask' if mask else 'resist%d'%band
    if key in shared:return place('Print',shared[key],(0,0,0))
    v=[];f=[];tones=[]
    for x,y,dx,dy,k in layout():
        i=len(v)
        v.extend([(a*(-4 if mask else 1),b*(-4 if mask else 1),0)
                  for a,b in [(x-dx,y-dy),(x+dx,y-dy),(x+dx,y+dy),(x-dx,y+dy)]])
        f.append(tuple(range(i+3,i-1,-1)) if mask else tuple(range(i,i+4)))
        tones.append(k)
    ms=['titan','brass','alu','seal'] if mask else ['Film band '+str(band),'Film band '+str(band),'Film04','Linework']
    pattern=mesh('Reticle master' if mask else 'Print',v,f,ms[0],key=key)
    for m in ms[1:]:pattern.data.materials.append(mats[m])
    for poly,i in zip(pattern.data.polygons,tones):poly.material_index=i
    return pattern

def slit(name,p,magnification,m):
    # Thin outlines show both edges without painting over the dose at the centre.
    v=[];f=[]
    for x,y,dx,dy in [(0,j*.000966,.013,.000034) for j in (-1,1)]+[(j*.01295,0,.00005,.000932) for j in (-1,1)]:
        n=len(v)
        v.extend([(magnification*(x+dx*a),magnification*(y+dy*b),0) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        f.append((n,n+1,n+2,n+3))
    return mesh(name,v,f,m,p)

def volume(points,tris):
    a,b,c=points[tris].transpose(1,0,2)
    return abs((a*np.cross(b,c)).sum())/6

def sheet(inset,axis):
    # Closed surface. A rim gathers tin as the sheet stretches. Normalise
    # its actual signed mesh volume after accounting for the emitted satellites.
    n=112
    theta=np.arange(n)*A/n
    r=np.sin(np.linspace(0,pi/2,41)[1:])
    a=theta[:,None];x=r[None,:]
    nr=len(r)
    faces=[]
    for i in range(n):
        j=(i+1)%n
        for k in range(2*nr-2):
            p=i*(2*nr-1)+k;q=j*(2*nr-1)+k
            faces.extend([(p,q,q+1),(p,q+1,p+1)])
        p=i*(2*nr-1);q=j*(2*nr-1)
        faces.extend([(n*(2*nr-1),q,p),(n*(2*nr-1)+1,p+2*nr-2,q+2*nr-2)])
    tris=np.array(faces)
    def surface(u):
        R=.0125*(1+5*(1.5*u-.5*u**3))
        growth=ease(u,.07,.83)
        # A central lamella surrounded by an azimuthally perturbed toroidal rim.
        wave=.65*np.sin(17*a+.45)+.35*np.sin(11*a-.83)
        radius=R*x*(1+.027*growth*x**8*wave)
        thick=np.sqrt(np.maximum(0,1-x*x))*(1-.38*growth*x*x+
              9.6*growth*np.exp(-((x-.968)/.028)**2)*(1+.24*wave))
        thick*=.0125
        rr=np.concatenate((radius,radius[:,-2::-1]),1)
        zz=np.concatenate((-thick,thick[:,-2::-1]),1)
        verts=np.stack((rr*np.cos(a),rr*np.sin(a),zz),axis=-1).reshape(-1,3)
        verts=np.vstack((verts,[(0,0,-.0125),(0,0,.0125)]))
        verts[:,2]*=(4*pi*.0125**3/3)*(1-.060*ease(u,.52,1))/volume(verts,tris)
        return verts
    obj=mesh('Sn • magnified',surface(0),faces,'Liquid alloy',q=Z.rotation_difference(axis),smooth=range(len(faces)))
    obj.parent=inset
    obj.shape_key_add(name='25 um')
    # Geometric spacing bounds the fractional change of radius near impact.
    knots=(np.geomspace(1.,8.5,65)-1)/7.5
    for i,u in enumerate(knots[1:],1):
        shape=obj.shape_key_add(name='Expansion %02d'%i,from_mix=False)
        shape.data.foreach_set('co',surface(u).astype('f4').ravel())
        for j,val in ((-1,0),(0,1),(1,0)):
            if i+j==len(knots):continue
            shape.value=val
            shape.keyframe_insert('value',frame=frame(SHOT-PRE+PRE*knots[i+j]))
    for fc in obj.data.shape_keys.animation_data.action.fcurves:
        for point in fc.keyframe_points:point.interpolation='LINEAR'
    return obj

def bearing(parent,r):
    # Indexed output ring and accessible recessed fastener heads.
    def fit(o):o.parent=parent
    fit(ring('Drive seal',(0,0,.0478),r-.051,r-.038,.0026,'seal',Z,80))
    fit(cyl('Resolver cover',(0,0,.0483),r-.052,.0036,'titan',Z,.0005,72))
    fit(ring('Encoder index',(0,0,.0492),r-.047,r-.042,.0007,'cu',Z,96))
    for i in range(24):
        a=i*A/24
        fit(box('Index slot',((r-.045)*cos(a),(r-.045)*sin(a),.04965),(.005 if i%3 else .011,.00125,.0003),'bright',0,Quaternion(Z,a)))
        if i%4==0:
            fit(cyl('Drive recess',((r-.023)*cos(a),(r-.023)*sin(a),.04953),.0018,.00012,'black',Z,0,6))
    for j in (-1,1):
        # A line clamp ties the conduit to the upper face.
        fit(box('Spine stay',(.182+j*.042,0,.030),(.008,.041,.002),'titan',.0005))
        for k in (-1,1):fit(cyl('Stay bolt',(.182+j*.042,k*.017,.0317),.0022,.0014,'steel',Z,0,6))

def table_readout(parent):
    def fit(o):o.parent=parent
    for side in (-1,1):
        for s in (-1,1):
            px=.205*side;py=.165*s
            fit(ring('Optical datum',(px,py,-.01779),.010,.015,.00044,'bright',Z,48))
            for j in range(8):
                a=A*j/8
                fit(box('Vernier graduation',(px+.0128*cos(a),py+.0128*sin(a),-.01754),(.0035,.0012,.00012),'seal',0,Quaternion(Z,a)))
        fit(ring('Burl boundary',(0,0,-.00127),.1512,.15285,.00052,'cu',Z,128,sweep=pi-.06,start=.03+(side==1)*pi))
        for i in range(17):
            theta=(side==1)*pi+.06+(pi-.12)*i/16
            fit(cyl('Edge pick-up',(.1622*cos(theta),.1622*sin(theta),-.00226),.00213,.00064,'brass',Z,0,16))
        for i in range(9):
            # Front-face purge and return manifold, flush with the ceramic plate.
            x=side*(.046+i*.018)
            fit(box('Side thermal bridge',(x,-.2035,-.047),(.014,.003,.020),'titan',.001))
            fit(cyl('Ferrule',(x,-.206,-.047),.0049,.003,'cu',-Y,.00035,20))
            fit(cyl('Ferrule cap',(x,-.208,-.047),.0026,.0012,'seal',-Y,0,8))
    fit(box('Access spine',(0,-.207,-.047),(.392,.006,.007),'titan',.001))

def instrument(hmi):
    # Exposed panel hardware follows the moving section, with the labels on glass.
    x=hmi.x
    for j,name in enumerate(('TRACK','GATE','VAC','LEVEL','RET','LPP','WT')):
        z=hmi.z+.186-j*.033
        label(name,(x-.223,F-.082,z),.015,'ivory',align='LEFT',th=.00012)
    label('LOT  017    /    RET  04',(x-.221,F-.082,hmi.z-.039),.0145,'cyan',align='LEFT',th=.00012)
    label('300 mm',(x+.202,F-.082,hmi.z-.039),.0145,'cyan',align='RIGHT',th=.00012)
    for i in range(16):
        if i in (1,2,5,12):continue
        u=P[i]+.038 if i%2 else P[i+1]-.038
        for z in (.259,1.43,1.88,3.19):
            cyl('Flush security fixing',(u,F-.0011,z),.0068,.0022,'trim',-Y,.00035,20)
            cyl('Service hex',(u,F-.0023,z),.0036,.0004,'steel',-Y,0,6)
        # A stamped door ID and a small inset grip at the working height.
        box('Panel tab',(u,F-.001,1.103),(.039,.004,.108),'trim',.001)
        box('Latch inset',(u,F-.00345,1.103),(.017,.001,.069),'steel',.0004)
        label('%02d'%(i+1),(u,F-.0012,1.014),.019,'titan',th=.00014)

def throat(obj,centre,r,h,axis=Z):
    tool=cyl('Bore',centre,r,h,'steel',axis,0,72)
    mod=obj.modifiers.new('Through port','BOOLEAN')
    obj.modifiers.move(len(obj.modifiers)-1,0)
    mod.object=tool
    mod.operation='DIFFERENCE'
    with bpy.context.temp_override(active_object=obj,object=obj):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool,do_unlink=True)

def pump_port(rig):
    # Real offset bore through the lock floor and down into the inlet housing.
    yc=SY-.089
    for name in ('Airlock bed','Isolation valve'):
        o=bpy.data.objects[name]
        if name=='Isolation valve':
            # Seat exactly between the dry pump and the machined floor.
            o.dimensions.z=.049
            o.location.z=.924
            bpy.context.view_layer.update()
        throat(o,(AIR,yc,.995),.029,.236)
    ring('Pump lip',(AIR,yc,1.077),.029,.037,.003,'brass')
    ring('Pump guard',(AIR,yc,1.0789),.026,.036,.001,'titan')
    for i in range(-4,5):
        x=i*.0055
        box('Guard louver',(AIR+x,yc,1.0798),(.0018,2*sqrt(.0295**2-x*x),.0014),'titan',.0004)
    drive=rig('Pump butterfly',(AIR,yc,.957))
    for ob in (cyl('Valve disc',(0,0,0),.02865,.002,'brass',Z,.00032,80),
               cyl('Valve pivot',(0,0,0),.0026,.058,'steel',X),
               cyl('Stem coupling',(0,0,0),.0048,.029,'titan',X)):
        ob.parent=drive
    # The actuator pivot remains below the pump lid.
    for k in (-1,1):
        ring('Piston gland',(AIR+.263*k,SY+.167,LIFT+.31),.032,.035,.012,'cu')
        for sign in (-1,1):
            x=AIR+.263*k
            for z in (.221,.262,.295):
                ring('Piston seal',(x,SY+sign*.167,LIFT+z),.032,.035,.005,'bright')
            studs((x,SY+sign*.167,LIFT+.3375),Z,.029,5,.0042)
    return drive
