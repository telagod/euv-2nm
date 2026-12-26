"""Additional assemblies modelled in metres. Clearances refer to the W17 study."""
from geometry import *
from layout import *
from cycle import TH, BLADE
O=bpy.data.objects

def add(root,*parts):
    for part in parts: part.parent=root

def bolts(p,n,r,k,s=.004,phase=0,root=None):
    # Washer, counterbore and socket. No coincidence with the carrier plane.
    t=frame_axis(n)
    for i in range(k):
        a=A*i/k+phase
        v=V(p)+t@V((r*cos(a),r*sin(a),0))
        add(root,cyl('Cap washer',v+n*(s*.105),s*1.22,.21*s,'oxide',n,0,16),
            cyl('Cap head',v+n*(s*.47),s,.52*s,'bright',n,0,16),
            cyl('Hex socket',v+n*(s*.75),s*.51,.04*s,'black',n,0,6))

def frame_axis(n):
    return Z.rotation_difference(V(n).normalized())

def socket(p,n,r,m='steel',root=None):
    # Instrument connector with hollow swage nut, dielectric and central contact.
    add(root,cyl('Feedthrough foot',p+n*r*.23,r*1.26,r*.46,m,n,0,6),
        ring('Feedthrough sleeve',p+n*r*.84,r*.76,r,r*.76,'bright',n,24),
        cyl('Dielectric',p+n*r*.74,r*.75,r*.56,'black',n,0,24),
        cyl('Centre pin',p+n*r*1.09,r*.21,r*.32,'brass',n,0,12))

def duct(p,q,r,col,root=None):
    # Along a link. Both ends turn into the structural member.
    x,y,z=p
    u,v,w=q
    s=1 if y>0 else -1
    add(root,pipe('Sensor capillary',[(x,y-s*.012,z),p,q,(u,v-s*.012,w)],r,col,.012))
    for i in (x,u):
        add(root,cyl('Crimp union',(i,y-s*.008,z),r*1.71,.008,'bright',Y,0,8))

def controls():
    # Keep the white access doors of the published envelope. The inside of the
    # two workstations, loading recess and end grilles are model assumptions.
    for name,x,z in [('WAFER',xfront(842),1.40),('SOURCE',xfront(1335),1.32)]:
        box('Keypad well',(x,F-.071,z-.211),(.477,.005,.174),'seal',.004)
        for i in range(4):
            for j in range(10):
                u=x-.204+j*.033;v=z-.160-i*.033
                box('Tactile key',(u,F-.076,v),(.028,.009,.026),'slate' if j<8 else 'blue',.003)
                label('1234567890QWERTYUIOPASDFGHJKL+ZXCVBNM-./'[i*10+j],(u,F-.08065,v),.012,'ivory',th=.0001)
        box('Jog pad',(x+.158,F-.075,z-.210),(.128,.006,.124),'titan')
        ring('Jog bezel',(x+.158,F-.080,z-.21),.032,.048,.006,'seal',-Y)
        cyl('Jog',(x+.158,F-.087,z-.21),.031,.022,'alu',-Y,.004)
        box('Jog index',(x+.158,F-.0985,z-.192),(.002,.001,.02),'ink')
        for k in range(12):
            a=k*A/12
            box('Jog scale',(x+.158+.04*sin(a),F-.0832,z-.21+.04*cos(a)),(.002,.0004,.006),'cyan' if k==0 else 'trim',0,Quaternion(Y,a))
        label('CTRL   ·   '+name,(x-.222,F-.072,z-.316),.014,'trim',align='LEFT',th=.00025)
        for i in range(4):
            cyl('Mode switch',(x+.095+i*.039,F-.073,z-.316),.011,.009,('teal','slate','gold','mint')[i],-Y,.001,24)
    # Twin guided doors, separate from the wafer port in the end wall.
    for i in (1,2):
        x=.5*(P[i]+P[i+1])
        for side in (-1,1):
            u=x+side*.224
            box('Dock upright',(u,F+.216,2.395),(.034,.035,1.40),'alu')
            box('Door linear rail',(u,F+.197,2.395),(.013,.005,1.358),'slate')
            for z in (1.848,2.174,2.85):
                box('Door carriage',(u,F+.19,z),(.032,.014,.075),'titan')
                for t in (-1,1):cyl('Rail seat',(u,F+.181,z+t*.022),.005,.004,'bright',-Y,0,6)
        box('Carrier frame',(x,F+.23,2.139),(.397,.007,.61),'trim',.003)
        box('Carrier gasket',(x,F+.224,2.139),(.36,.006,.559),'steel')
        box('Dock shield',(x,F+.218,2.139),(.342,.006,.542),'ivory')
        box('Reader slit',(x,F+.213,2.263),(.192,.006,.028),'seal')
        box('Reader window',(x,F+.2095,2.263),(.136,.001,.009),'mint' if i==1 else 'teal',0)
        label('RET    /    0'+str(i),(x,F+.213,2.351),.026,'ink')
    for j in (3,7,10,14):
        x=(P[j]+P[j+1])*.5
        box('Filter seat',(x,F-.001,.242),(.346,.003,.185),'trim',.001)
        for k in range(9):
            z=.167+k*.0185
            box('Louver recess',(x,F-.0032,z),(.315,.0015,.009),'seal',.0005)
            box('Return lip',(x,F-.005,z+.004),(.313,.007,.003),'shell',.001,Quaternion(X,-.43))
        label('SERVICE    /    '+str(j+1).zfill(2),(x,F-.001,.372),.018,'titan',th=.00025)
    for y in (-1.258,.756):
        for z in (.54,1.18,2.58):
            box('End card frame',(-.002,y,z),(.004,.354,.304),'trim')
            box('End card well',(-.005,y,z),(.003,.327,.274),'slate')
            for i in range(12):
                box('End grille',(-.012,y,z-.12+i*.0214),(.021,.322,.011),'shell',.001,Quaternion(Y,-.47))
            for u in (-1,1):
                for v in (-1,1):
                    cyl('Grille fixing',(-.005,y+u*.168,z+v*.14),.005,.003,'bright',-X,0,6)
    # Distinct locks and 3D spring detents on the incoming carrier.
    x=(P[1]+P[2])*.5
    for sign in (-1,1):
        box('Pod latch',(x+sign*.085,F-.019,SPLIT+.183),(.025,.011,.085),'steel',.004)
        cyl('Pod stop',(x+sign*.085,F-.026,SPLIT+.187),.008,.006,'black',-Y,0,6)
        box('Pod rail grip',(x+sign*.061,F+.108,SPLIT+.257),(.022,.17,.008),'slate',.003)
    label('SMIF    /    04',(x,F-.021,SPLIT+.223),.010,'shell',th=.00015)

def arms():
    for tag,x in [('AIR',.858),('VAC',2.58)]:
        # Motor service band below the rotating plane.
        for z in (.493,.763):
            ring('Motor split line',(x,.1,z),.1466,.149,.006,'seal',Z,80)
            ring('Housing lip',(x,.1,z+.008),.1466,.15,.006,'alu',Z,80)
        for z in (.719,.741,.782):
            ring('Encoder housing',(x,.1,z),.1468,.154,.010,'titan',Z,80)
        for j in range(20):
            a=A*j/20
            box('Motor cooling web',(x+.15*cos(a),.1+.15*sin(a),.581),(.009,.009,.129),'alu',.001,Quaternion(Z,a))
        box('Servo terminal',(x,-.052,.59),(.153,.043,.139),'frame',.009)
        box('Terminal plate',(x,-.075,.59),(.138,.005,.123),'titan',.002)
        for j in (-1,0,1):
            socket(V((x+j*.041,-.0775,.575)),-Y,.013)
        label(tag+'   /   AXIS 1',(x,-.078,.623),.016,'ivory',th=.0001)
        # A stationary return line joins each actuator to its deck feedthrough.
        for j in (-1,1):
            p=V((x+j*.093,-.009,.69))
            a=V((x+j*.216,-.136,.3815))
            pipe('Motor return',[p,(a.x,a.y,p.z),a],.0075,'cobalt' if j<0 else 'Graphite cable',.048)
            cyl('Return gland',a+Z*.014,.016,.028,'steel',Z,.001,8)
        for i,L,r in [(1,.364,.094),(2,.376,.070)]:
            hub=O[tag+' joint '+str(i)]
            w=(.107 if i==1 else .091)*.5
            add(hub,lathe('Index race',(0,0,0),Z,[(r,.007),(r+.002,.009),(r+.002,.015),(r,.017),(r-.0005,.017),(r-.0005,.007)],'titan',64),
                ring('Resolver split',(0,0,.023),r-.00025,r+.0009,.003,'seal',Z,72))
            for side in (-1,1):
                # Two independently routed tubes turn into flush side fittings.
                for s,col in [(-1,'cobalt'),(1,'Graphite cable')]:
                    d=side*(w+.006)
                    duct((r+.015,d,s*.005),(L-.070,d,s*.005),.0023,col,hub)
                for pos in (r+.047,L-.102):
                    add(hub,box('Hose saddle',(pos,side*(w+.004),0),(.009,.010,.021),'titan',.001),
                        cyl('Saddle stud',(pos,side*(w+.010),0),.0028,.002,'bright',Y,0,8))
            add(hub,ring('Resolver trim',(0,0,.0502),r-.060,r-.055,.0006,'bright',Z,64))
            bolts(V((0,0,.0501)),Z,r-.064,5,.0024,0,hub)
        blade=O[tag+' wrist']
        add(blade,ring('Wrist collar',(0,0,-.014),.0458,.047,.004,'brass',Z,64),
            ring('Wrist seal',(0,0,-.022),.0458,.0468,.003,'seal',Z,64))
        for sign in [-1,1]:
            add(blade,box('Yoke sensor strip',(.231,sign*.049,.00516),(.006,.052,.00032),'cobalt',.0001))
            for j in range(4):
                add(blade,cyl('Wrist captive',(.219,sign*(.016+.018*j),.00529),.003,.00058,'black',Z,0,8))
            for d in [-.079,.074]:
                add(blade,ring('Contact recess',(BLADE+d,sign*.067,.00542),.01008,.01086,.00016,'oxide',Z,32))
        for y in (-.18,.29):
            for sign in (-1,1):
                p=V((x+sign*.32,y,.3815))
                ring('Deck service flange',p+.004*Z,.031,.051,.008,'alu',Z,48)
                cyl('Deck plug',p+.0035*Z,.031,.007,'frame',Z,0,40)
                bolts(p+.008*Z,Z,.041,6,.0035)

def isolation(key):
    # A plunger must move inside the barrel, not through a solid cylinder.
    for piston in [v for v in bpy.context.scene.objects if v.name.split('.')[0]=='Valve piston']:
        sleeve=ring('Bored actuator',piston.location,.0094,.032,.149,'titan',Z,64)
        piston.data=sleeve.data
        piston.modifiers.clear()
        bpy.data.objects.remove(sleeve,do_unlink=True)
    for side in (-1,1):
        x=AIR+side*.263
        for sign in (-1,1):
            y=SY+sign*.167
            for k in range(4):
                a=A*k/4+.25*pi
                cyl('Cylinder tie rod',(x+.039*cos(a),y+.039*sin(a),LIFT+.2635),.0027,.107,'bright',Z,0,16)
                cyl('Tie rod nut',(x+.039*cos(a),y+.039*sin(a),LIFT+.340),.004,.005,'steel',Z,0,6)
            ring('Cylinder shoe',(x,y,LIFT+.205),.0095,.043,.010,'steel')
            ring('Pneumatic band',(x,y,LIFT+.243),.032,.0335,.021,'oxide')
            socket(V((x,y,LIFT+.3375)),Z,.011,'titan')
        # U-shaped pneumatic equalizer with both ends seated on the cylinders.
        pipe('Return air',[(x+side*.032,SY-.167,LIFT+.243),(x+side*.058,SY-.167,LIFT+.243),
            (x+side*.058,SY+.167,LIFT+.243),(x+side*.032,SY+.167,LIFT+.243)],.004,'cobalt',.015)
        for sign in (-1,1):
            cyl('Air nut',(x+side*.037,SY+sign*.167,LIFT+.243),.007,.010,'steel',X,0,8)
        for sign in (-1,1):
            for j in (0,1,2):
                v=V((x+.026*sign,SY-.269,LIFT+.069+j*.053))
                cyl('Guide stud',v-Y*.002,.006,.004,'bright',-Y,0,8)
        box('Gate name plate',(x,SY-.276,LIFT-.020),(.058,.006,.026),'frame',.002)
        label('OUT' if side==-1 else 'IN',(x,SY-.2793,LIFT-.020),.017,'ivory',th=.0003)
    # Convolutions between drive bushings and pin retainers.
    # Fold amplitudes represent the swept envelope of the welded bellows.
    for i in range(3):
        a=i*A/3
        x=.039*cos(a); y=.039*sin(a)
        p=V((AIR+x,SY+y,LIFT-.0475))
        profile=[(.0066 if j%2==0 else .009,j/20) for j in range(21)]
        profile.extend([(.00555,1),(.00555,0)])
        bell=lathe('Pin bellows',p,Z,profile,'steel',28)
        key(bell,'scale',[(k.co.x,(1,1,k.co.y-p.z-TH-.016)) for k in O['Lift lock'].animation_data.action.fcurves.find('location',index=2).keyframe_points])
        add(O['Lift lock'],ring('Travel collar',(x,y,-TH-.0145),.004,.0092,.003,'brass',Z,40))
    # End-to-end seal trace, chamber flange and a pressure pickup on the rear wall.
    for a in (-1,1):
        x=AIR+.192*a
        box('Vacuum land',(x,SY,LIFT-.0613),(.026,.42,.0024),'alu',.001)
        for j in range(7):
            cyl('Vacuum button',(x,SY-.174+.058*j,LIFT-.0588),.006,.0027,'titan',Z,0,8)
        box('Lower sill gasket',(AIR,SY+.208*a,LIFT-.0619),(.355,.004,.0012),'seal',.0004)
    for s in (-1,1):
        p=V((AIR+.116*s,SY+.2345,LIFT-.007))
        cyl('Pressure seat',p-Y*.004,.045,.008,'steel',-Y,.001)
        ring('View rim',p-Y*.011,.027,.036,.006,'bright',-Y)
        cyl('View glass',p-Y*.010,.027,.004,'obsidian',-Y)
        bolts(p-Y*.008,-Y,.0405,8,.00245)
    for j in range(3):
        p=V((AIR+.128*(j-1),SY-.2675,LIFT-.113))
        cyl('Bed cap',p-Y*.004,.031,.008,'alu',Y)
        bolts(p-Y*.008,-Y,.024,5,.0033)
        socket(p-Y*.008,-Y,.013,'steel')
    for i in (-1,1):
        p=V((AIR+i*.151,SY-.135,.728))
        bar('Pump vane cage',p-Z*.286,p+Z*.117,.009,'steel',.001)
        for z in (.45,.818):
            cyl('Pump nut',(p.x,p.y,z),.016,.023,'titan',Z,.001,6)
    ring('Manometer lip',(AIR,SY-.275,.773),.078,.084,.006,'bright',-Y,80)
    for k in range(7):
        a=(-.8+1.6*k/6)*pi
        label(('5','26','136','712','3717','19k','101k')[k],
              (AIR+.048*sin(a),SY-.273,.773+.048*cos(a)),.0084,'ivory',th=.0001)
    label('Pa',(AIR,SY-.273,.745),.012,'ivory',th=.0001)

def contact_chuck(tag):
    t=O['Table '+tag]
    plate=next(o for o in t.children if o.name.startswith('Burl plate'))
    # Lower the recessed face by 65 µm. Individual lands restore the nominal
    # plane only on the pad tops. The lift stem clearance is real on table B.
    gap=.000065
    plate.location.z-=gap/2
    plate.scale.z=1-gap/.00173
    holes=[(.039*cos(A*i/3),.039*sin(A*i/3)) for i in range(3)] if tag=='B' else []
    v=[];f=[];count=0
    for i in range(-18,19):
        for j in range(-21,22):
            x=(i+.5*(j%2))*.008;y=j*.008*sqrt(.75)
            if x*x+y*y>.145**2 or any((x-u)**2+(y-w)**2<.0064**2 for u,w in holes):continue
            count+=1
            k=len(v)
            for z,r in [(-gap,.00092),(0,.00072)]:
                for a in range(8):v.append((x+r*cos(a*A/8),y+r*sin(a*A/8),z))
            f.append(tuple(range(k+8,k+16)));f.append(tuple(range(k+7,k-1,-1)))
            for a in range(8):
                u=k+a;w=k+(a+1)%8
                f.append((u,w,w+8,u+8))
    lands=mesh('Burls '+tag,v,f,'SiC',(0,0,-TH));add(t,lands)
    lands['contact_count']=count
    for x,y in holes:
        add(t,ring('Pin well trim',(x,y,-TH-.000035),.0048,.00545,.00006,'titan',Z,48))
    for sign in (-1,1):
        for j in (-1,1):
            x=sign*.181;y=.104*j
            add(t,box('Encoder base',(x,y,-.0188),(.053,.028,.0014),'oxide',.00025),
                box('Optical grid',(x,y,-.018),(.047,.024,.0002),'obsidian',0))
            for k in range(-10,11):
                add(t,box('Grating line',(x+.0021*k,y,-.01786),(.00043,.020 if k%5==0 else .015,.00008),'alu',0))
        p=V((.209*sign,-.2275,-.143))
        socket(p,-Y,.009,'titan',t)
        for j in range(6):
            # Segmented perimeter couplers on short-stroke motor
            u=(j-2.5)*.053
            add(t,box('Linear stator shoe',(.261*sign,u,-.101),(.016,.041,.016),'oxide',.001),
                box('Coil stack',(.266*sign,u,-.101),(.01,.033,.011),'cu',.001))
    for side in (-1,1):
        for j in range(5):
            p=V((side*(.071+j*.036),-.206,-.083))
            add(t,cyl('Positioner head',p-Y*.001,.007,.002,'steel',-Y,.0004,24),
                cyl('Positioner tool seat',p-Y*.00225,.0038,.0005,'seal',-Y,0,6))
    # Fiducial reference, off the wafer. The reference is not another exposure area.
    for sign in (-1,1):
        p=V((sign*.123,-.155,-.0195))
        add(t,box('Fiducial base',p+Z*.001,(.046,.051,.002),'obsidian',.0008))
        for h in (0,pi/2):
            for j in (-1,0,1):
                add(t,box('Fine fiducial',p+Z*.00206+Quaternion(Z,h)@V((.006*j,0,0)),
                          (.00077,.028,.00012),'bright',0,Quaternion(Z,h)))

def metrology():
    head=V((ME,SY,WZ))
    for dx in (-.098,0,.098):
        p=head+X*dx+Z*.065
        ring('Probe aperture',p,.013,.026,.002,'obsidian',Z,56)
        ring('Probe thread',p+.013*Z,.0359,.0367,.008,'brass',Z,48)
        ring('Probe lip',p+.003*Z,.026,.036,.002,'steel',Z,48)
        bolts(p+.002*Z,-Z,.031,6,.0025)
    for dz,r in [(.183,.183),(.252,.183),(.297,.183),(.386,.222)]:
        ring('Sensor shadow seam',head+Z*dz,r-.0005,r+.001,.003,'seal',Z,104)
    for j in range(14):
        a=A*(j+.5)/14
        pos=head+V((.194*sin(a),-.194*cos(a),.228))
        box('Focus vane',pos,(.025,.024,.067),'titan',.004,Quaternion(Z,a))
        cyl('Vane retainer',pos+V((.013*sin(a),-.013*cos(a),0)),.006,.004,'bright',V((sin(a),-cos(a),0)),.0002,8)
    for j in (-1,1):
        u=ME+.117*j
        pipe('Sensor umbilical',[(u,SY-.170,WZ+.28),(u,SY-.236,WZ+.28),
             (u,SY-.236,WZ+.469),(u,SY-.181,WZ+.469)],.007,'cobalt' if j>0 else 'Graphite cable',.029)
        for z,y in [(.28,-.178),(.469,-.187)]:
            cyl('Sensor bulkhead',(u,SY+y,WZ+z),.014,.027,'bright',Y,.001,8)

def rear():
    # Aft side of the atmospheric interface. The vacuum side has its own
    # separate casing and the ported wall of the existing base assembly.
    box('Track enclosure rear',(.815,.912,.944),(1.531,.044,1.187),'slate',.016)
    for x in (.36,.862,1.354):
        box('Track return cassette',(x,.883,.907),(.347,.015,.97),'titan',.005)
        box('Pressure recess',(x,.874,.919),(.31,.004,.887),'oxide',.003)
        for h in range(24):
            box('Return duct fin',(x,.862,.527+h*.034),(.289,.026,.009),'alu',.002,Quaternion(X,.48))
    # Datum edge and fasteners on the rear vacuum structural plate.
    for h in (.492,.905,1.136):
        box('Chamber datum',(4.42,.874,h),(1.91,.024,.036),'alu')
        for j in range(16):
            u=3.542+j*.116
            cyl('Wall clamp',(u,.857,h),.009,.010,'titan',-Y,.0005,8)
    for x in (3.893,4.49,5.08):
        p=V((x,.886,1.022))
        cyl('Pump blank',p-Y*.009,.087,.018,'steel',-Y)
        ring('Pump seal',p-Y*.020,.053,.058,.004,'seal',-Y)
        cyl('Port barrel',p-Y*.022,.050,.011,'titan',-Y)
        bolts(p-Y*.018,-Y,.071,10,.0056)
    # Stainless conductance manifold, pressure switches and VCR adapters.
    for i in range(2):
        z=.775+i*.054
        bar('Pressure trunk',(3.68,.823,z),(5.15,.823,z),.014,'bright')
        for x in (3.68,4.147,4.648,5.15):
            ring('Trunk union',(x,.823,z),.014,.021,.029,'titan',X,8)
            bar('Pressure tap',(x,.823,z),(x,.891,z),.01,'steel')
        for x in (3.88,4.90):
            ring('Line clamp',(x,.823,z),.014,.018,.016,'brass',X)
    # Reference grid in the plane-motor stator, no material in the air gap.
    v=[];faces=[]
    for i in range(-13,14):
        for j in range(-10,11):
            x=4.105+i*.078;y=SY+j*.078
            for dx,dy,u,w in [(.03895,0,.00043,.0779),(0,.03895,.0779,.00043)]:
                n=len(v)
                v.extend((x+dx+a*u/2,y+dy+b*w/2,WZ-.179968) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)))
                faces.append((n,n+1,n+2,n+3))
    mesh('Stator tile joints',v,faces,'titan')
    for i,x in enumerate((3.065,5.145)):
        box('Motor datum rail',(x,SY,WZ-.1794),(.028,1.689,.0012),'titan',.0003)
        for j in range(51):
            y=SY+.032*(j-25)
            box('Reference graduation',(x,y,WZ-.17875),(.020 if j%5==0 else .011,.0013,.0001),'ivory',0)
    for x in (3.11,3.786,4.453,5.11):
        box('Statormount',(x,SY-.876,.886),(.114,.027,.035),'alu')
        for dx in (-.031,0,.031):cyl('Clamp bolt',(x+dx,SY-.89,.886),.007,.005,'steel',-Y,0,6)

def optics():
    # The existing trunnions locate the mirrors. Concentric piezo trim
    # sleeves and two scale pickups fit on the rear length of each tie.
    for tag in ['I'+str(j) for j in range(1,5)]+['P'+str(j) for j in range(1,7)]:
        v=O[tag+' tie']
        axis=v.rotation_quaternion@Z
        p=v.location+axis*(v.dimensions.z/2)
        for t in (.109,.174):
            ring('Piezo end '+tag,p-t*axis,.023,.038,.009,'alu',axis,48)
        ring('Trim stack '+tag,p-.1415*axis,.023,.034,.056,'oxide',axis,48)
        for i in range(7):
            ring('Actuator wafer '+tag,p-(.117+i*.008)*axis,.034,.035,.004,'steel',axis,48)
        # Grooved face ring indicates the bearing, not the optical aperture.
        cap=O[tag+' end cap']
        ring('Bearing race '+tag,cap.location-Y*.0085,.024,.032,.001,'titan',-Y,48)
        bolts(cap.location-Y*.009,-Y,.028,6,.0022)
        # Sensors terminate at the backing plane, away from clear optics.
        u=1 if tag not in ('P2','I1','I3') else -1
        q=V((p.x+u*.049,.242,p.z))
        box('Trim read head '+tag,q,(.019,.074,.032),'frame',.002)
        box('Read head foot '+tag,q+Y*.051,(.023,.028,.035),'steel',.002)
        box('Read window '+tag,q-Y*.038,(.010,.002,.014),'obsidian',.0006)
    # Thin machined ribs attached to the back face of each optical bench.
    for a,b,z in [(4.19,4.677,2.133),(4.198,4.592,1.695),(4.86,5.772,1.888),(4.905,5.806,2.032)]:
        box('Bench stiffener',((a+b)/2,.326,z),(b-a,.02,.025),'titan',.004)
        for t in (0.1,.3,.5,.7,.9):
            cyl('Stiffener nut',(a+(b-a)*t,.314,z),.006,.004,'steel',-Y,0,8)

def collector(tin,ax,focus):
    # Collar and thermal pickup lie outside the IF bore.
    b=O['Intermediate focus stop'].rotation_quaternion@Z
    for j in range(5):
        ring('IF spring return',focus+b*(.0365+j*.013),.055,.071,.0035,'oxide',b,80)
    for j in range(12):
        v=frame_axis(b)@V((.126*cos(A*j/12),.126*sin(A*j/12),0))
        ring('IF seat',focus+.102*b+v,.004,.009,.005,'titan',b,24)
        cyl('IF captive',focus+.098*b+v,.004,.007,'bright',b,0,6)
    for part in ['Sn feed','Catch tube']:
        c=O[part]
        d=(c.location-tin).normalized()
        for j in range(3):
            ring('Thermocouple sleeve',tin+d*(.36+.008*j),.021,.0228,.004,'cu' if j==1 else 'oxide',d,48)
        for h in (.449,.547):
            ring('Cartridge seam',tin+d*h,.059,.062,.003,'seal',d,72)
        ring('Reservoir cap',tin+.569*d,.013,.060,.006,'alu',d,64)
        bolts(tin+.572*d,d,.049,8,.005)
    for o in [v for v in bpy.context.scene.objects if v.name.startswith('Source jack')]:
        x,y,z=o.location
        ring('Jack seal',(x,y,z),.043,.055,.024,'seal')
        ring('Jack bushing',(x,y,z-.018),.043,.059,.012,'alu')
        ring('Jack foot',(x,y,.182),.043,.084,.024,'titan')
        bolts(V((x,y,.194)),Z,.066,8,.006)
    # The current section cuts through the two halves of a thermal shield.
    # Clocking follows the split of the existing vessel.
    for t,ra,rb in [(.225,.3384,.3404),(.376,.258,.260),(.482,.202,.204)]:
        ring('Heat shield band',tin+t*ax,ra-.005,rb+.006,.010,'titan',ax,84,sweep=pi)
        ring('Thermal witness',tin+t*ax,rb+.006,rb+.007,.004,'brass',ax,84,sweep=pi)
    for j in range(1,8):
        e=frame_axis(ax)@V((cos(j*pi/8),sin(j*pi/8),0))
        bar('Cone stiffener',tin+.201*ax+.355*e,tin+.509*ax+.191*e,.006,'titan',0,16)

def reticle():
    mount=O['RS Y drive']
    for side in (-1,1):
        fork=O['Seat rail '+str(side)]
        for y in (-.039,0,.039):
            add(fork,cyl('RS underside head',(side*.113,y,-.00685),.006,.0015,'titan',-Z,.0003,24),
                cyl('RS tool recess',(side*.113,y,-.00769),.003,.0002,'black',-Z,0,6))
        for j in (-1,1):
            add(mount,box('RS feedback',(side*.140,j*.091,.028),(.019,.042,.021),'frame',.002))
            bolts(V((side*.140,j*.091,.0175)),-Z,.0065,3,.00155,0,mount)
        for j in range(-4,5):
            add(fork,box('Ledge scale',(side*.093,j*.012,-.00618),(.013,.002,.00016),'oxide',0))

def assemble(layer,key,tin,ax,focus):
    for m in [('oxide','243142',.74,.28),('obsidian','122641',.61,.12),('SiC','687580',.78,.19),
              ('cobalt','14539A',.24,.25),('Graphite cable','222A37',.22,.41)]:
        mat(*m)
    layer('49 · 面板 / Dock & controls')
    controls()
    layer('50 · 轴系 / Servo and tooling')
    arms()
    layer('51 · 真空 / Valve internals')
    isolation(key)
    layer('52 · 夹持 / Chuck & optical scales')
    for tag in ('A','B'):contact_chuck(tag)
    reticle()
    layer('53 · 背板 / Rear services')
    rear()
    layer('54 · 高度 / Probe collars')
    metrology()
    layer('55 · 光机 / Mirror trim')
    optics()
    layer('56 · 光源 / Thermal shield')
    collector(tin,ax,focus)
