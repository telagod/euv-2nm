"""Additional physical assemblies, in metres. Interfaces are illustrative and measured on reopening."""
from geometry import *
from hardware import bolts,add
from layout import *
from cycle import TH
from photography import ROOT
import shroud
O=bpy.data.objects

def exit_bridge():
    shroud.assembly(None,(EX,SY,WZ),.001)
    # Rear saddle over the upper flange. The rectangular way stops before
    # the clear aperture. The three pads seat on the 88–105 mm annulus.
    z=WZ+.161
    for i in (-1,0,1):
        a=pi/2+i*.72
        p=V((EX+.094*cos(a),SY+.094*sin(a),z))
        cyl('Objective · sapphire pad',p+Z*.002,.0058,.004,'SiC',Z,.00038)
        cyl('Objective · saddle post',p+Z*.007,.0068,.006,'steel',Z,.00052)
        cyl('Objective · seat nut',p+Z*.036,.009,.006,'bright',Z,.0003,6)
        cyl('Objective · hex drive',p+Z*.0392,.004,.0004,'oxide',Z,0,6)
    box('Objective · crosshead',(EX,SY+.089,z+.0215),(.161,.056,.023),'alu',.004)
    for side in (-1,1):
        x=EX+side*.056
        box('Objective · longitudinal spar',(x,.091,z+.0215),(.030,.428,.023),'titan',.004)
        box('Objective · web',(x,.091,z+.009),(.013,.428,.002),'bright',.0007)
        p=V((x,.305,z+.0215))
        q=V((x,-.067,z+.033))
        bar('Objective · triangulated stay',q,p+Z*.137,.0083,'steel')
        bar('Objective · locking ferrule',q.lerp(p+Z*.137,.17),q.lerp(p+Z*.137,.31),.0116,'bright',.0006,8)
        box('Objective · heel plate',p+Y*.0155+Z*.069,(.056,.031,.194),'steel',.006)
        for dz in (-.021,.152):
            for dx in (-.017,.017):
                cyl('Objective · anchor',p+X*dx+Z*dz-Y*.003,.0055,.006,'bright',Y,0,6)
        for j in (-1,1):
            u=x+side*.018
            a=V((u,.305,z+.053+.011*j))
            b=V((u,-.086,z+.053+.011*j))
            pipe('Objective · readout return',[a,b,(u,SY+.089-j*.009,z+.053+.011*j),(u,SY+.089-j*.009,z+.033)],
                 .0035,'Graphite cable' if j>0 else 'cobalt',.016)
            cyl('Objective · readout gland',a-Y*.009,.006,.018,'alu',Y,.0004,8)

def optical_frames():
    for tag in ['I1','I2','I3','I4','P1','P2','P3','P4','P5','P6']:
        foot=O[tag+' mount'].location.copy()
        rod=O[tag+' tie']
        axis=rod.rotation_quaternion@Z
        p=rod.location.copy()
        u=axis.cross(X).normalized()
        # A split collar holds two adjustable tension rods. Locate the two
        # rear terminals away from the piezo read head and its locking screw.
        root=p+axis*((.067-p.y)/axis.y)
        ring(tag+' · kinematic collar',root,.023,.032,.032,'steel',axis,72)
        for dy in (-.014,.014):
            ring('Split · keyed band',root+axis*dy,.032,.034,.002,'brass',axis)
        box(tag+' · backing shim',foot+Y*.0155,(.118,.001,.113),'SiC',.00018)
        # Put the strut anchors on the inboard side of the top and bottom rails.
        inward=-1 if foot.z>2.09 else 1
        if tag=='P6':inward=-1
        if tag=='P1':inward=1
        if tag=='P3':inward=1
        for side in (-1,1):
            anchor=V((foot.x+side*.082,.315,foot.z+inward*.095))
            box('Flexure · anchor',anchor+Y*.0105,(.041,.021,.049),'titan',.004)
            for h in (-.017,.017):
                cyl('Flexure · lock',anchor-Y*.002+Z*h,.0045,.004,'bright',Y,.00036,6)
            a=root+X*side*.0337
            b=anchor-Y*.006
            bar(tag+' · tension member',a,b,.007,'bright',.0006,24)
            cyl('Flexure · pivot',a,.0105,.019,'titan',u,.001)
            cyl('Flexure · clevis',b,.0108,.024,'alu',X,.001)
            for d,e,r,m,n in ((.15,.22,.011,'steel',12),(.22,.46,.010,'titan',24),
                              (.46,.494,.011,'brass',6),(.494,.76,.009,'steel',12)):
                bar('Flexure · fine trim',a.lerp(b,d),a.lerp(b,e),r,m,.00045,n)
            for t in (.28,.33,.38,.43):
                ring('Flexure · pitch witness',a.lerp(b,t),.0099,.0102,.0017,'oxide',b-a,20)
        # Temperature feed and return have their own bulkhead unions. The
        # service bend lies behind the reflective faces, in a separate plane.
        for side in (-1,1):
            sgn=1 if tag in ('I3','P2','I1','P4') else -1
            # Pipe pair on right of each trunnion inside its local footprint.
            x=foot.x+.087+side*.009
            start=root+axis*.012+u*sgn*.031+X*side*.006
            drop=V((x,.129,root.z-sgn*(.052-.009*side)))
            end=V((x,.336,foot.z-sgn*.028))
            pipe('Trim · temperature loop',[start,start+u*sgn*(.024-.009*side),
                 (x,start.y,drop.z),drop,(x,.245,end.z),end-Y*.025],
                 .00325,'cu' if side>0 else 'bright',.019)
            cyl('Trim · bulkhead union',end-Y*.012,.0076,.024,'steel',Y,.00045,8)
            cyl('Trim · ferrule',end-Y*.025,.0057,.005,'brass',Y,.00035,8)
        # The reflective aperture stays clear. Add a grooved edge clamp on
        # the outside of the original cell, interrupted at the trunnions.
        cell=O[tag+' edge cell']
        normal=cell.rotation_quaternion@Z
        r=max(q.co.x for q in cell.data.vertices)
        for j in range(16):
            a=A*j/16
            if abs(cos(a))<.34:continue
            v=cell.rotation_quaternion@V((cos(a),sin(a),0))
            q=cell.location+v*(r-.0057)+normal*.01150
            ring('Mirror · head rim',q+normal*.00092,.0016,.0031,.00184,'titan',normal,20)
            cyl('Mirror · head socket',q+normal*.00058,.0016,.00116,'oxide',normal,0,6)
        cover=O[tag+' end cap']
        rr=cover.location-Y*.008
        ring('Resolver · seal',rr-Y*.0008,.032,.0344,.0016,'oxide',Y,64)
        for j in range(32):
            a=A*j/32
            w=rr+V((.0332*cos(a),-.00174,.0332*sin(a)))
            box('Resolver · index',w,(.002 if j%4==0 else .001,.00028,.00065),
                'brass' if j%8==0 else 'alu',0,Quaternion(Y,-a))

def probe():
    # Three focusing heads. The crosshairs sit on the instrument housing,
    # never on the measured wafer. Correct tube radius is read off the model.
    a=V((ME,SY,WZ))
    for j in (-1,0,1):
        c=a+X*j*.098
        for i in range(4):
            r=.036+.001*(i%2)
            ring('Probe · focus track',c+Z*(.084+.0053*i),.036,r+.0012,.0024,'bright' if i!=2 else 'titan')
        ring('Probe · heater',c+Z*.105,.036,.041,.0056,'oxide')
        pos=c-Y*.043+Z*.096
        box('Probe · z terminal',pos,(.023,.014,.020),'steel',.002)
        cyl('Probe · window',pos-Y*.00732,.006,.00064,'obsidian',-Y,.00014)
        ring('Probe · window seal',pos-Y*.00768,.006,.0072,.00136,'brass',-Y)
        for u in (-1,1):
            p=c+X*u*.006-Y*.050+Z*.102
            pipe('Probe · fiber feed',[pos+X*u*.006-Y*.007+Z*.009,p-Y*.022,p-Y*.022+Z*.007],
                 .00155,'cu' if u>0 else 'Graphite cable',.007)
    # Curved scale band and clamping ears around lower and upper barrel lips.
    for dz,rad in ((.149,.196),(.310,.199),(.397,.222)):
        arcs=[(0,A)] if dz!=.310 else [(.025,pi-.05),(-pi/2-.724,1.448)]
        for phase,span in arcs:
            ring('Level · machined ferrule',a+Z*dz,rad,rad+.002,.008,'bright',Z,128,start=phase,sweep=span)
            for k in (-1,1):
                ring('Level · elastomer seal',a+Z*(dz+k*.0055),rad,rad+.0008,.0026,'oxide',Z,128,start=phase,sweep=span)
    for i in range(94):
        t=(i-47)*pi/103
        p=a+V((.19825*sin(t),-.19825*cos(t),.149))
        box('Level · vernier',p,(.00091,.0005,.006 if i%5==0 else .0032),'oxide',0,Quaternion(Z,t))
    for i in (-1,1):
        head=a+X*i*.169-Y*.1525+Z*.298
        box('Level · quadrant terminal',head-Y*.004,(.045,.008,.100),'titan',.003)
        for k in range(6):
            box('Level · preamp fin',head-Y*.011+Z*(.01+k*.007),(.033,.006,.0029),'alu',.0005)
        p=head-Y*.008-Z*.026
        cyl('Level · readout barrel',p-Y*.009,.0125,.018,'bright',Y,.0009,8)
        pipe('Level · phase return',[p-Y*.018,p-Y*.065,p-Y*.065+Z*.249,p-Y*.031+Z*.249],.0053,'cobalt',.025)
        cyl('Level · top gland',p-Y*.039+Z*.249,.0125,.016,'bright',Y,.0008,8)
        box('Level · damping rib',a+X*i*.213-Y*.19+Z*.573,(.016,.012,.182),'steel',.002)
        for h in (-.069,.069):
            cyl('Level · thumb lock',a+X*i*.213-Y*.199+Z*(.573+h),.005,.006,'bright',Y,.00035,8)

def transfer():
    # Three-sided section around the slot, with a real clear opening over
    # the lifter and a sight line to the valve travel.
    for sign in (-1,1):
        x=AIR+sign*.2035
        box('LL · upper seat',(AIR+sign*.2005,SY-.035,LIFT+.153),(.041,.4,.056),'steel',.0015)
        box('LL · bridge cleat',(x,SY,LIFT+.189),(.035,.385,.016),'titan',.0025)
        box('LL · lid seal',(AIR+sign*.183,SY-.062,LIFT+.186),(.006,.283,.010),'oxide',.0008)
        for i in range(7):
            cyl('LL · cap nut',(x,SY+(i-3)*.052,LIFT+.2),.006,.006,'bright',Z,.0003,8)
        # Relief switches on the ends of the copper equalization bar.
        p=V((AIR+sign*.107,SY+.125,LIFT+.206))
        cyl('LL · pilot neck',p+Z*.004,.015,.012,'titan',Z,.0006,8)
        cyl('LL · pilot coil',p+Z*.029,.020,.038,'oxide',Z,.002)
        for j in range(6):
            ring('LL · pilot winding',p+Z*(.015+.0052*j),.020,.021,.0022,'cu')
        cyl('LL · coil cap',p+Z*.050,.022,.004,'bright')
        cyl('LL · thumb fastener',p+Z*.054,.008,.004,'steel',Z,.0003,6)
        pipe('LL · pilot cable',[p+Z*.032+Y*.020,p+Z*.032+Y*.085,p+Y*.085-Z*.032],.0037,'Graphite cable',.017)
        cyl('LL · cable relief',p+Y*.085-Z*.026,.008,.012,'titan',Z,.0004,8)
        # The isolation valves are viewed from inside the through-bore.
        # Small external ring on the atmospheric side of the pumping line.
        p=V((AIR+sign*.066,SY-.2675,1.019))
        ring('LL · service shoulder',p-Y*.006,.017,.026,.012,'oxide',-Y)
        cyl('LL · pressure bridge',p-Y*.012,.017,.024,'bright',Y,.001,8)
        cyl('LL · diaphragm cover',p-Y*.035,.021,.022,'titan',Y,.003)
        ring('LL · pressure pickup',p-Y*.047,.009,.018,.002,'alu',Y)
        cyl('LL · sensor center',p-Y*.047,.009,.002,'obsidian',Y,.0002)
        pipe('LL · sense line',[p-Y*.031-Z*.021,p-Y*.031-Z*.081,
            (p.x,SY-.204,.937),(p.x,SY-.204,.888),(AIR+sign*.094,SY-.151,.888)],.004,'cu',.035)
        for t in (.030,.052):
            cyl('LL · compression nut',p-Y*.031-Z*t,.0076,.010,'steel',Z,.0005,8)
    # The open section is aft of the needles and within the inner edges.
    box('LL · removable cover back',(AIR,SY+.194,LIFT+.181),(.175,.036,.014),'alu',.0025)
    for k in range(-3,4):
        x=AIR+.024*k
        cyl('LL · lid captive',(x,SY+.19,LIFT+.191),.0058,.006,'titan',Z,0,6)
    # Dark annuli, radial keys and a machined pivot inside the butterfly port.
    for z in (.945,.978,1.012,1.052):
        ring('LL · seat witness',(AIR,SY-.089,z),.0284,.029,.002,'steel',Z,96)
    d=O['Pump butterfly']
    add(d,ring('LL · disc seal',(0,0,0),.02865,.02876,.00182,'oxide',Z,104))
    for x in (-.0175,.0175):
        add(d,cyl('LL · valve rivet',(x,0,.00237),.0021,.00146,'titan',Z,.00018,12),
               cyl('LL · rivet recess',(x,0,.00316),.001,.00012,'black',Z,0,6))
    for j in range(-4,5):
        y=j*.00488
        x=sqrt(.0256**2-y*y)
        box('LL · backing screen',(AIR,SY-.089+y,.89991),(2*x,.00049,.00044),'steel',.00009)

def loadport(key):
    # Wheel roll follows measured track translation. All wheels stay tangent
    # to the top face of their guide strips through the full shuttle stroke.
    truck=O['Track X']
    f=next(c for c in truck.animation_data.action.fcurves if c.data_path=='location' and c.array_index==0)
    for i,wheel in enumerate([o for o in truck.children if o.name.startswith('Shuttle wheel')]):
        wheel.location.z=-.0225
        s=1 if wheel.location.y>0 else -1
        q=place('Track · encoder '+str(i),None,wheel.location)
        q.parent=truck
        q.empty_display_size=.012
        key(q,'rotation_euler',[(k.co.x,(0,(k.co.y+.4)/.008,0)) for k in f.keyframe_points])
        wheel.parent=q
        wheel.location=(0,0,0)
        add(q,cyl('Track · stub shaft',(0,0,0),.0036,.024,'bright',Y,.0004,24),
              ring('Track · wheel rim',(0,s*.0076,0),.0042,.0072,.0012,'brass',Y,36),
              box('Track · wheel index',(0,s*.00827,.0058),(.00081,.00014,.0023),'oxide',0))
    p=O['Align head'].location.copy()
    for k in (-1,1):
        q=p+X*k*.024+Z*.016
        cyl('Notch · fastener',q-Y*.0238,.004,.0026,'bright',-Y,.0002,10)
        cyl('Notch · hex',q-Y*.0252,.0019,.0002,'black',-Y,0,6)
    box('Notch · signal window',p-Y*.0235,(.054,.002,.019),'obsidian',.0004)
    for j in range(7):
        box('Notch · indicator',p-Y*.0246+X*(j-3)*.006,(.0037,.0002,.0064),'mint' if j==0 else 'steel',0)
    for j in (-1,1):
        a=p+X*.030*j+Y*.0225
        pipe('Notch · coax',[a+Y*.01,a+Y*.071,(.225+j*.018,SY+.256,LIFT+.021),
             (.225+j*.018,SY+.228,LIFT-.0015)],.0027,'Graphite cable' if j<0 else 'cu',.015)
        cyl('Notch · plug',a+Y*.005,.0045,.010,'steel',Y,.0005,8)
    for k in (-1,1):
        y=SY+k*.086
        for j in range(16):
            x=-.463+j*.049
            cyl('Track · rail key',(x,y+k*.0095,LIFT-.046),.0034,.002,'titan',Y,0,6)
        # Return rollers and guarded transport frame at the track boundary.
        for end in (-.427,-.205,-.034):
            p=V((end,SY+k*.195,LIFT-.047))
            box('Track · guard spring',p-Y*(-k*.016),(.063,.005,.067),'steel',.002)
            for dx in (-.022,.022):
                cyl('Track · spring bolt',p+Y*(k*.020)+X*dx,.005,.005,'bright',Y,.00036,6)
        box('Track · cable chase',(-.18,SY+k*.14,LIFT-.079),(.457,.023,.027),'frame',.005)
        for j in range(10):
            box('Track · flex joint',(-.385+j*.042,SY+k*.14,LIFT-.065),(.038,.023,.002),'steel',.0004)

def coating():
    # Reuse the packed, angle-sensitive underlayer from the mm close-up.
    name='W17 · undeveloped CAR'
    with bpy.data.libraries.load(str(ROOT/'models'/'02-Wafer.blend'),link=False) as (_,lib):
        lib.materials=[name]
    # A local copy retains the packed image bytes, and discards the
    # append history, so the standalone scanner can move to another host.
    original=lib.materials[0]
    m=original.copy()
    bpy.data.materials.remove(original)
    m.name=name
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE':
            image=n.image
            label=image.name
            n.image=image.copy()
            assert n.image.packed_file
            bpy.data.images.remove(image)
            n.image.name=label
    mapping=next(n for n in m.node_tree.nodes if n.type=='VECT_MATH' and n.operation=='MULTIPLY_ADD')
    mapping.inputs[1].default_value=(1/FIELD[0],1/FIELD[1],1)
    gloss=next(n for n in m.node_tree.nodes if n.type=='BSDF_GLOSSY')
    gloss.inputs['Roughness'].default_value=.072
    si=O['Silicon W17'].data
    si.materials.append(m)
    for poly in si.polygons:
        if poly.normal.z>.999:poly.material_index=2

def build(layer,key):
    exit_bridge()
    layer('58 · 光机 / Adjustable trusses')
    optical_frames()
    ports()
    layer('59 · 传感 / Level head')
    probe()
    layer('65 · 隔离 / Load lock and pump')
    transfer()
    glass=mat('LL · sight glass','B1DCE4',0,.085,0,.245)
    glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.65
    inspection_ports()
    drive_decks()
    layer('66 · 接驳 / Track metrology')
    loadport(key)
    layer('67 · 光源 / Source liners')
    source_services()
    coating()
    cover(layer('68 · 气闸盖 / Pressure lid'))

def source_services():
    # Locate the coolant jackets and the lamellar liner from actual saved
    # mechanical interfaces. Keep the opposed droplet ports unobstructed.
    c=O['Face collector'].location.copy()
    d=O['Face collector'].rotation_quaternion@Z
    u=frame(d)@X
    for tag in ('Sn feed','Catch tube'):
        n=(O[tag].location-c).normalized()
        for h in (.447,.467,.489,.511,.533,.555):
            ring('Feed · cartridge insulator',c+h*n,.059,.063,.0048,'SiC',n,84)
        for h in (.454,.476,.498,.52,.542):
            ring('Feed · cooling edge',c+h*n,.073,.0738,.0008,'bright',n,88)
        ring('Feed · cap seal',c+.5727*n,.014,.032,.0014,'oxide',n,64)
        ring('Feed · pipe union',c+.579*n,.0131,.027,.012,'bright',n,8)
        ring('Feed · compression nut',c+.589*n,.013,.020,.008,'brass',n,8)
        for j in range(3):
            ring('Feed · line collar',c+(.603+.008*j)*n,.013,.0142,.004,'titan',n,40)
        for j in range(4):
            q=c+(.358+.006*j)*n
            ring('Feed · barrel witness',q,.021,.022,.0011,'titan',n,64)
        if tag=='Sn feed':
            for j in range(6):
                ring('Feed · nozzle heater',c+(.3114+.0027*j)*n,.008,.0086,.00145,'cu',n,48)
        else:
            ring('Catch · splash lip',c+.3015*n,.018,.0194,.0028,'oxide',n)
    # The backing ring is split so the front half of the chamber can come
    # off. Each lamella lies outside the extreme meridional collection ray.
    for j in range(12):
        a=pi*j/12+.006
        lathe('Source · liner petal',c,d,
              [(.362,.111),(.3385,.179),(.157,.509),(.156,.509),
               (.335,.177),(.358,.111)],'SiC' if j%2 else 'titan',24,sweep=pi/12-.012,start=a)
    for t,r in ((.117,.355),(.178,.334),(.234,.303),(.313,.26),(.409,.208),(.488,.165)):
        ring('Source · droplet shield',c+t*d,r-.006,r+.002,.003,'oxide',d,96,sweep=pi)
        ring('Source · return edge',c+(t+.002)*d,r-.006,r-.004,.001,'bright',d,96,sweep=pi)
    for j in range(13):
        n=u*cos(j*pi/12)+Y*sin(j*pi/12)
        for h,r in ((.125,.357),(.179,.337),(.485,.170)):
            p=c+d*h+n*r
            cyl('Source · liner button',p-n*.0015,.0042,.003,'bright',n,.0005,8)
            cyl('Source · button recess',p-n*.0033,.0019,.0006,'oxide',n,0,6)
    # Fasteners on the service land are outside the 334 mm clear mirror.
    # This area is above the shoulder of the existing collector gasket.
    for j in range(48):
        n=u*cos((j+.5)*A/48)+Y*sin((j+.5)*A/48)
        p=c-d*.170+n*.353
        ring('Collector · spring cup',p+d*.0014,.004,.007,.0028,'titan',d,32)
        cyl('Collector · clamp head',p+d*.002,.004,.004,'bright',d,0,12)
        cyl('Collector · drive socket',p+d*.0042,.0019,.0004,'oxide',d,0,6)
    for ob in [o for o in bpy.context.scene.objects if o.name.startswith('Source flange')]:
        p=ob.location.copy()
        ring('Source · pivot bearing',p,.086,.090,.067,'titan',Y,80)
        for t in (-.026,-.021,.021,.026):
            ring('Source · pivot journal',p+t*Y,.090,.09055,.0024,'bright',Y,80)
        if p.y<0:
            for r,R,h in ((.024,.029,.003),(.035,.037,.0013),(.050,.053,.0024)):
                ring('Source · preload witness',p-Y*(.0575+h*.5),r,R,h,'oxide',Y,64)
            for j in range(12):
                a=A*j/12
                v=p+V((.043*cos(a),-.0589,.043*sin(a)))
                cyl('Source · trunnion screw',v,.0035,.0028,'bright',Y,.0002,8)
            cyl('Source · trunnion bearing',p-Y*.070,.019,.003,'titan',Y,.0003,48)
            cyl('Source · thrust screw',p-Y*.073,.012,.003,'bright',Y,.0002,6)

def ports():
    # The backs of the optical bays are structural plates. Place removable
    # service blanks and the temperature sampling manifold on their front faces.
    for x,z,r in ((4.067,1.927,.121),(5.925,1.945,.129),(5.115,1.604,.089)):
        p=V((x,.336,z))
        cyl('Bench · doubler',p-Y*.008,r,.016,'titan',Y,.003,96)
        ring('Bench · gas seal',p-Y*.017,r*.709,r*.968,.002,'oxide',-Y,96)
        ring('Bench · blank flange',p-Y*.024,r*.664,r*.97,.012,'alu',-Y,96)
        cyl('Bench · blind plate',p-Y*.023,r*.664,.014,'steel',-Y,.002,96)
        ring('Bench · spigot',p-Y*.034,r*.471,r*.60,.008,'titan',-Y,96)
        cyl('Bench · recessed cap',p-Y*.033,r*.471,.006,'oxide',Y,.001,80)
        for a in (.36,.43,.89):
            ring('Bench · lathe finish',p-Y*(.0365 if a<.5 else .0305),
                r*a,r*(a+.006),.001,'bright',-Y,72)
        bolts(p-Y*.030,-Y,r*.811,12,.0052)
        for sign in (-1,1):
            box('Bench · grip',p+X*sign*r*.28-Y*.044,(.011,.016,.032),'steel',.002)
        box('Bench · lift handle',p-Y*.059,(.56*r+.012,.014,.014),'titan',.003)
    # A valve block, two calibrated capillary pairs and clipped bends.
    for x,z,sign in ((4.429,2.026,-1),(5.397,1.695,1)):
        p=V((x,.336,z))
        box('Thermal · plate',p-Y*.006,(.246,.012,.112),'steel',.005)
        box('Thermal · manifold',p-Y*.023,(.207,.022,.081),'titan',.003)
        for side in (-1,1):
            for h in (-.039,.039):
                cyl('Thermal · clamp',p+X*side*.113-Y*.016+Z*h,.0056,.008,'bright',Y,.00036,6)
        for j in range(4):
            a=p+X*(j-1.5)*.049-Y*.034
            q=a-Y*(.064+.022*(j if sign<0 else 3-j))
            b=V((x+sign*(.234+.025*j),.336,z-.013+j*.025))
            cyl('Thermal · capillary adapter',a-Y*.009,.015,.018,'bright',Y,.001,8)
            ring('Thermal · channel',a-Y*.021,.0059,.011,.006,'brass' if j%2 else 'oxide',Y,28)
            pipe('Thermal · tempering line',[a-Y*.018,q,(q.x,q.y,b.z),
                (b.x,q.y,b.z),b-Y*.030],.0058,'bright' if j%2 else 'cu',.022)
            cyl('Thermal · return fitting',b-Y*.013,.012,.026,'steel',Y,.00055,8)
            ring('Thermal · crimp',b-Y*.028,.0058,.0097,.004,'brass',Y,24)

def drive_decks():
    for x in (.858,2.58):
        z=.3815
        # Split maintenance hatches over the service volume. No new geometry
        # extends into the wafer swept volume above the servo shoulders.
        for y,h in ((-.469,.345),(-.783,.219)):
            p=V((x,y,z))
            box('Deck · hatch seat',p+Z*.0015,(.687,h,.003),'oxide',.001)
            box('Deck · service hatch',p+Z*.005,(.677,h-.011,.004),'titan',.0016)
            for i in (-1,1):
                for j in (-1,1):
                    q=p+X*i*.313+Y*j*(h*.5-.027)+Z*.007
                    ring('Deck · countersink',q+Z*.0007,.005,.008,.0014,'bright',Z,28)
                    cyl('Deck · key seat',q+Z*.00027,.005,.00054,'oxide',Z,0,6)
                # Fold-flat handles lie below any wafer carrying motion.
                q=p+X*i*.241+Z*.007
                box('Deck · handle well',q+Z*.001,(.035,.118,.002),'oxide',.0009)
                box('Deck · handle',q+Z*.005,(.010,.09,.006),'alu',.0019)
        for sign in (-1,1):
            x0=x+sign*.374
            box('Deck · pipe saddle',(x0,-.534,z+.007),(.034,.672,.014),'frame',.003)
            bar('Deck · coolant branch',(x0,-.779,z+.024),(x0,-.261,z+.024),.010,'bright')
            for y in (-.774,-.711,-.375,-.268):
                ring('Deck · clamp',(x0,y,z+.024),.010,.0138,.011,'titan',Y,28)
            for y in (-.797,-.243):
                cyl('Deck · compression block',(x0,y,z+.019),.019,.038,'steel',Z,.0011,8)
                cyl('Deck · end plug',(x0,y,z+.040),.011,.004,'brass',Z,.0004,6)
        # Sealed drawer fronts and keyed latch on the fore edge.
        p=V((x,-1.022,.329))
        box('Deck · seal ribbon',p-Y*.002,(.759,.004,.081),'oxide',.0014)
        box('Deck · front fascia',p-Y*.006,(.752,.004,.073),'steel',.0017)
        for h in (-.311,.311):
            q=p+X*h-Y*.008
            cyl('Deck · captive lock',q-Y*.004,.02,.008,'titan',Y,.00066)
            cyl('Deck · lock plug',q-Y*.009,.012,.002,'bright',Y,.0004)
            box('Deck · lock slot',q-Y*.0103,(.0029,.0006,.0145),'oxide',0)
        for i in range(-6,7):
            box('Deck · access slot',p-Y*.0088+X*i*.032,(.019,.0016,.035),'frame',.00065)

def inspection_ports():
    # Witness ports on the outboard slide covers only. The inboard guide
    # and vacuum seat remain continuous. The plungers move behind the glass.
    from detail import throat
    for sign,plate_id in ((-1,'01   /   ATM'),(1,'02   /   VAC')):
        n=X*sign
        guide,runner=[max((o for o in O if o.name.startswith(part)),
                          key=lambda o:o.location.x*sign) for part in ('Guide block','Seal runner')]
        for obj in (guide,runner):obj.data=obj.data.copy()
        face=V((guide.location.x+sign*.016,SY,LIFT+.122))
        for j in (-1,1):
            p=face+Y*j*.167
            throat(guide,p,.024,.091,n)
            throat(runner,p,.022,.091,n)
            ring('LL · rod seat',p+n*.002,.0239,.036,.004,'titan',n,72)
            cyl('LL · rod glass',p+n*.002,.0239,.004,'LL · sight glass',n,0,72)
            ring('LL · rod bezel',p+n*.005,.021,.036,.002,'bright',n,72)
            bolts(p+n*.006,n,.030,6,.003)
        box('LL · gate plate',face+n*.0015,(.003,.166,.046),'oxide',.0008)
        label(plate_id,face+n*.00325,.021,'ivory',n,th=.00012)
        for j in (-1,1):
            cyl('LL · plate screw',face+n*.0036+Y*j*.073,.00325,.0012,'bright',n,0,8)

def cover(col):
    """Annular viewport, pressure lid and front service window. All are one digital section."""
    from detail import throat
    glass=mats['LL · sight glass']
    # Keep the survey port and its entire bolt circle. Offset toward the
    # operator for clearance to the two pilot valves on the rear manifold.
    p=V((AIR,SY-.074,LIFT+.181))
    plate=box('LL · pressure plate',p-Z*.008,(.36,.334,.016),'alu',.0018)
    throat(plate,p-Z*.008,.078,.06)
    # Flat chamber ceiling under the service gallery. Both bores have the
    # same 72-sided edge and meet a continuous cylindrical throat.
    roof=box('LL · inner ceiling',(AIR,SY-.03325,LIFT+.122),(.442,.4045,.006),'steel',0)
    throat(roof,p-Z*.059,.078,.024)
    ring('LL · window neck',p-Z*.036,.078,.084,.040,'steel',Z,72)
    fitting=O['Lock port']
    window=O['Optical viewport']
    fitting.location=p+Z*.019
    window.location=p+Z*.021
    window.scale.x=window.scale.y=.99625
    window.data=window.data.copy()
    window.data.materials[0]=glass
    ring('LL · window seat',p+Z*.002,.078,.07996,.004,'oxide',Z,64)
    ring('LL · lens retainer',p+Z*.039,.074,.094,.002,'bright',Z,96)
    ring('LL · joint trace',p+Z*.004,.136,.137,.008,'seal',Z,64)
    # Recesses are the floors of physical hex sockets in the new head mesh.
    nut=ring('LL · M10 socket',(0,0,0),.00432,.009,.00585,'bright',Z,6,smooth=False)
    items=bpy.data.collections[LOCK]
    for o in list(items.objects):
        if o.name.startswith('Socket head'):
            if o.location.z<LIFT:
                # The foreline flange is bolted from the free, pipe-facing side.
                o.location.y=1.107-.014-.0026
                o.rotation_quaternion=Z.rotation_difference(-Y)
                continue
            o.location.y-=.074
            o.location.z=p.z+.038+.00585/2
            o.data=nut.data
        elif o.name.startswith('Socket recess'):
            o.location.y-=.074
            o.location.z=p.z+.038+.00080
            o.scale.z=.0016/.00603
        elif o not in (fitting,window):continue
        items.objects.unlink(o)
        col.objects.link(o)
    bpy.data.objects.remove(nut,do_unlink=True)
    # Ledge under the rear gas distribution bar and a step up to the top plate.
    box('LL · rear cover step',(AIR,SY+.08,LIFT+.152),(.360,.014,.026),'titan',.0015)
    box('LL · gallery floor',(AIR,SY+.121,LIFT+.132),(.360,.096,.014),'steel',.001)
    # A separate framed front pane leaves the top window and the valve
    # ports accessible. The sill and header seat on the bed and top plate.
    y=SY-.2515
    for name,lo,hi in [('sill',-.0625,-.027),('header',.119,.165)]:
        box('LL · front '+name,(AIR,y,LIFT+(lo+hi)/2),(.441,.032,hi-lo),'titan',.002)
    for side in (-1,1):
        box('LL · front stanchion',(AIR+side*.19975,y,LIFT+.046),(.0415,.032,.146),'steel',.002)
        for z in (.012,.049,.086):
            cyl('LL · pane dog',(AIR+side*.199,y-.0179,LIFT+z),.006,.0038,'bright',Y,.0003,6)
    box('LL · front viewport',(AIR,y,LIFT+.046),(.358,.014,.146),'LL · sight glass',.0014)
    for side in (-1,1):
        box('LL · glass edge',(AIR+side*.177,y-.009,LIFT+.046),(.004,.004,.146),'seal',.0007)
        box('LL · glass edge',(AIR,y-.009,LIFT+.046+side*.071),(.350,.004,.004),'seal',.0007)
    label('L O A D    L O C K    /    0 1',(AIR,y-.0162,LIFT+.142),.016,'ivory',th=.00015)
    # Chamfer the two exposed faces of each seat. A bevel running through
    # its thickness would leave four open corner channels at the joints.
    def finish_faces(o,axis):
        if o.data.users>1:
            o.data=o.data.copy()
        m=o.data
        weights=m.attributes.new('bevel_weight_edge','FLOAT','EDGE')
        for e in m.edges:
            a,b=e.vertices
            weights.data[e.index].value=float(m.vertices[a].co[axis]==m.vertices[b].co[axis])
        o.modifiers['Edge finish'].limit_method='WEIGHT'
    for side in ('Outer','Inner'):
        for sign in (-1,1):
            finish_faces(O[side+' jamb '+str(sign)],0)
    finish_faces(O['Pump wall'],1)
    for o in col.objects:
        if o.name.startswith('LL · front '):
            finish_faces(o,1)
