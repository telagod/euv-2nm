"""Illustrative chief ray and mechanically supported mirror surrogates."""
from geometry import *
from layout import *

TIN=V((6.47,SY,.61))
AX=V((-.405,0,sqrt(1-.405**2)))
TR=V((AX.z,0,-AX.x))
GAP=.73
FOCUS=TIN+GAP*AX
MAJOR=.28+GAP/2
MINOR=sqrt(MAJOR**2-(GAP/2)**2)
RAY_R=.135
def sag(r):
    return GAP/2-MAJOR*sqrt(1-(r/MINOR)**2)
HIT=TIN+AX*sag(RAY_R)+TR*RAY_R
RET=V((RX,SY,RZ))
def xs(x,z):
    return V((x,SY,z))
slope=sin(radians(6))/cos(radians(6))
PATH=[TIN,HIT,FOCUS+(FOCUS-HIT)*(2.265-FOCUS.z)/(FOCUS.z-HIT.z),
      xs(5.42,1.38),xs(5.2,2.273),xs(RX+slope*(RZ-1.408),1.408),RET,
      xs(RX-slope*(RZ-1.83),1.83),xs(4.44,2.30),xs(4.405,1.837),
      xs(4.060,2.335),xs(4.467,1.29),xs(EX,1.614),xs(EX,WZ)]
RADII=(.13,.119,.103,.091,0,.064,.092,.068,.121,.067,.127)
FOLD=TIN-.48*AX
LTURN=V((FOLD.x,SY,-1.0))
START=V((9.48,SY,-1.0))

def mirror(i,p,normal,r):
    tag=('I%d'%(i-1)) if i<6 else ('P%d'%(i-6))
    group(ILLUM if i<6 else OPTICS)
    m='alu' if i<6 else 'brass'
    back=p-normal*.042
    cyl('Face '+tag,p-normal*.007,r,.014,'mirror',normal,.001,80)
    ring(tag+' edge cell',p-normal*.013,r,r+.012,.023,m,normal)
    cyl(tag+' carrier',back,r+.017,.035,'titan',normal,.004,64)
    ring(tag+' flexure',p-normal*.029,r+.015,r+.021,.012,'bright',normal)
    cyl(tag+' piston',p-normal*.071,r*.62,.028,'steel',normal)
    ring(tag+' actuator',p-normal*.083,r*.44,r*.68,.013,m,normal)
    studs(p-normal*.091,-normal,r*.53,6,.005)
    # Flanged trunnion across the cell, rear member seated into a genuine bulkhead.
    bar(tag+' bearing',back-Y*(r+.024),back+Y*(r+.027),.029,'titan')
    cyl(tag+' end cap',back-Y*(r+.031),.035,.016,m,-Y)
    cyl(tag+' center',back-Y*(r+.041),.022,.007,'seal',-Y)
    label(tag,back-Y*(r+.046),.021,'ivory')
    p0=back+Y*(r+.019)
    p1=V((back.x,.32,back.z+(.078 if i==11 else 0)))
    bar(tag+' tie',p0,p1,.023,'bright')
    for w in (.025,.072):
        cyl('Linear isolator',p1-Y*w,.044,.032,'slate',Y)
    box(tag+' mount',p1,(.13,.03,.12),'steel',.012)
    studs(p1-.015*Y,-Y,.055,4,.007,phase=pi/4)

def reticle():
    group(MASK)
    # Six-inch substrate. The exposed window is 4x the nominal scanner field.
    box('Face mask',RET+.003175*Z,(.1524,.1524,.00635),'mirror',.00035)
    for i in (-1,1):
        for j in range(2):
            size=[MAG*d for d in FIELD]
            shift=i*(size[j]/2+.001)
            size[j]=.0014
            box('Mask field',RET-Z*.00012+[X,Y][j]*shift,(*size,.00024),'brass',.00004)
        box('Kinematic clamp',RET+.083*i*X+.004*Z,(.013,.124,.016),'steel')
        box('Y runner',RET+.202*i*X+.10*Z,(.065,.858,.092),'titan')
        box('Encoder band',RET+.202*i*X+.052*Z,(.016,.814,.006),'brass')
        box('RS stator',RET+.261*i*X+.157*Z,(.059,.918,.155),'slate')
        for dy in (-.282,.282):
            box('Hanger',RET+.261*i*X+.30*Z+dy*Y,(.054,.087,.149),'alu')
    for i in (-1,1):
        for j in (-1,1):
            v=RET+X*(i*.128)+Y*(j*.094)+Z*.038
            ring('Reticle shoe',v,.009,.024,.009,'titan',Z)
            cyl('Latch nut',v,.011,.014,'brass',Z,0,8)
            studs(v-.005*Z,-Z,.018,6,.002)
            v=RET+X*(i*.065)+Y*(j*.057)-Z*.0003
            for k in (-1,1):
                box('Alignment',v+Y*k*.003,(.011,.001,.0002),'slate',.00007)
            box('Alignment',v,(.001,.011,.0002),'slate',.00007)
        box('Blade retainer',RET+X*(i*.086)+.009*Z,(.022,.161,.015),'titan',.003)
        for j in range(7):
            cyl('Retainer screw',RET+X*(i*.088)+Y*(.021*(j-3))-.002*Z,.003,.003,'brass',Z,0,8)
    # Registration test pattern, enlarged for an underside inspection.
    for i in (-1,1):
        for j in (-1,1):
            c=RET+X*(i*.026)+Y*(j*.032)-Z*.000021
            for k in range(5):
                p=c+X*(i*(k-2)*.0094)
                for m in range(4):
                    w=.0064 if (k+m)%2 else .0077
                    a=p+Y*(.0144*(m-1.5))
                    box('Mask witness',a,(w,.0116,.000032),'titan',0)
                    for u in (-1,1):
                        box('Mask bus',a+X*(u*.00168)-Z*.000019,(.00077,.009,.000009),'brass',0)
    box('Electrostatic holder',RET+.023*Z,(.195,.194,.033),'black')
    box('Reticle carriage',RET+.066*Z,(.345,.286,.053),'alu',.011)
    box('RS bridge',(RX,SY+.142,RZ+.403),(1.247,1.32,.107),'steel',.014)
    for sign in (-1,1):
        for y in (-.58,.324):
            box('Reaction post',(RX+sign*.514,y,3.116),(.115,.119,.23),'frame')
        box('Duct',(RX+sign*.4,SY,2.819),(.178,.95,.135),'alu',.013)
        for j in range(4):
            x=RX+sign*(.34+.036*j)
            pipe('RS cooling',[(x,SY-.44,2.813),(x,-.978,2.813),(x,-.978,3.056),(x,.352,3.056)],.009,'tube' if j%2 else 'black')
            cyl('Elbow fitting',(x,SY-.492,2.813),.015,.04,'brass',Y,0,6)
    box('Servo housing',(RX,SY+.433,2.766),(.934,.154,.183),'slate')
    label('R S    /    04',(RX,-.761,2.948),.048,'ivory')

def collector_profile(n):
    # Intersect adjacent tangents, instead of splicing one tuned face into a chord mesh.
    # Polygon vertices sit half a sector either side of the tangent meridian.
    tangents=[]
    for i in range(144):
        r=.047+.002*i
        k=MAJOR*r/(MINOR**2*sqrt(1-(r/MINOR)**2))
        tangents.append((k*cos(pi/n),sag(r)-k*r))
    face=[(.046,.046*tangents[0][0]+tangents[0][1])]
    for (m,h),(k,t) in zip(tangents,tangents[1:]):
        r=(h-t)/(k-m)
        face.append((r,m*r+h))
    face.append((.334,.334*k+t))
    rs=[.046+.008*i for i in range(37)]
    prof=[(r,sag(r)-.017) for r in rs]+list(reversed(face))
    return prof,rs

def collector():
    group(SOURCE)
    n=320
    prof,rs=collector_profile(n)
    lathe('Face collector',TIN,AX,prof,'mirror',n,start=-pi/n,smooth=False)
    lathe('Collector backing',TIN,AX,[(r,sag(r)-.043) for r in rs]+
          [(r,sag(r)-.0175) for r in reversed(rs)],'titan',128)
    # Stepped seats match the shell lip and the central laser bore.
    lathe('Collector gasket',TIN,AX,[(.365,-.184),(.365,-.17),(.342,-.17),
          (.342,sag(.334)),(.334,sag(.334)),(.334,-.184)],'brass',n,start=-pi/n)
    seat=sag(.046)-.043
    lathe('CO2 stop',TIN,AX,[(.061,-.324),(.061,seat),(.045,seat),(.045,-.276),
          (.032,-.276),(.032,-.324)],'steel')
    b=(FOCUS-HIT).normalized()
    # Cut the opposed injector and catcher ports in both half-shells before assembly.
    feed=TR*cos(.73)-Y*sin(.73)
    bore=cyl('Temporary feed cutter',TIN,.0235,1,'steel',feed,0,64)
    work=bpy.context.scene.collection.objects
    work.link(bore)
    # Split shell is displayed as a genuine 180-degree section.
    for c,angle in [(SOURCE,0),(VESSEL,pi)]:
        group(c)
        shape=[(.365,-.17),(.391,-.117),(.391,.09),(.357,.19),
               (.18,.523),(.093,.669),(.093,.714),(.076,.714),
               (.076,.66),(.158,.51),(.34,.178),(.373,.086),(.373,-.11),(.343,-.17)]
        vessel=lathe('Plasma vessel',TIN,AX,shape,'steel',56,sweep=pi,start=angle)
        # Mitre the neck to the tilted upstream face of the IF aperture.
        bn=frame(AX).inverted()@b
        for vertex in vessel.data.vertices:
            if vertex.index%len(shape) in (6,7):
                p=vertex.co
                p.z=GAP-(.014+p.x*bn.x+p.y*bn.y)/bn.z
        vessel.data.update()
        work.link(vessel)
        cut=vessel.modifiers.new('Feed port','BOOLEAN')
        cut.operation='DIFFERENCE'
        cut.object=bore
        with bpy.context.temp_override(active_object=vessel,object=vessel):
            bpy.ops.object.modifier_apply(modifier=cut.name)
        work.unlink(vessel)
        for d,r,m in [(-.114,.391,'alu'),(.057,.391,'alu'),(.179,.36,'titan'),(.522,.18,'alu')]:
            if d==.057:
                # Interrupt the hoop at the injector service flange.
                for begin,stop in ((0,pi-.99),(pi-.47,pi)):
                    ring('Vessel stiffener',TIN+d*AX,r-.003,r+.028,.029,m,AX,41,sweep=stop-begin,start=angle+begin)
            else:
                ring('Vessel stiffener',TIN+d*AX,r-.003,r+.028,.029,m,AX,56,sweep=pi,start=angle)
        for j in range(12):
            a=angle+(j+.5)*pi/12
            if abs(a-angle-pi+.73)<.26: continue
            c=TIN+.073*AX+.403*(TR*cos(a)+Y*sin(a))
            cyl('Flange stud',c,.009,.021,'bright',AX,0,6)
    bpy.data.objects.remove(bore,do_unlink=True)
    group(SOURCE)
    for k in (-1,1):
        # Tie each thermal return to an independent bulkhead fitting.
        v=V((7.326,.758+k*.057,1.44+k*.046))
        box('Reservoir interface',v,(.158,.081,.085),'steel')
        cyl('Thermal socket',v-.096*X,.036,.064,'brass',X,0,8)
        bar('Bracket',v,(v.x,1.333,v.z),.019,'titan')
    # Outside the reflected cone, without moving either vessel feedthrough.
    standoff=.300
    g=-9.80665*Z
    launch=TIN+standoff*feed
    # Low ballistic arc to the plasma. The nominal speed is 70 m/s.
    h=70**2+g.dot(TIN-launch)
    flight=sqrt(2*standoff**2/(h+sqrt(h*h-g.length_squared*standoff**2)))
    velocity=(TIN-launch)/flight-.5*g*flight
    for side in (-1,1):
        d=feed*side
        q=TIN+d*.416
        tip=TIN+d*standoff
        shoulder=standoff+.042
        ring('Sn feed' if side==1 else 'Catch tube',TIN+d*(shoulder+.422)/2,
             .004 if side==1 else .008,.021,.422-shoulder,'bright',d)
        if side==1:
            # Pitched insert, protective aperture and a pilot into the 4 mm bore.
            lathe('Nozzle',tip,-velocity,[(.004,0),(.008,.009),(.008,.028),
                  (.011,.031),(.011,.0419),(.0038,.0419),(.0038,.045),
                  (.0027,.045),(.0027,.013),(.0006,.003),(.0006,0)],'brass')
        else:
            # Open catcher, 14 mm mouth radius, tapering to the return bore.
            lathe('Nozzle',tip,d,[(.018,0),(.018,.005),(.013,.021),(.013,.036),
                  (.016,.038),(.016,.042),(.008,.042),(.008,.023),(.014,0)],'steel')
        ring('Cartridge lock',TIN+d*(shoulder+.005),.021,.024,.01,'brass',d)
        ring('Injector flange',q,.021,.087,.053,'alu',feed)
        studs(q+side*.027*feed,side*feed,.069,8,.008)
        cyl('Reservoir',q+feed*side*.078,.059,.144,'titan',feed)
        for s in range(5):
            ring('Thermal fin',q+feed*side*(.04+s*.022),.058,.073,.01,'cu',feed)
        v=q+feed*side*.135
        end=v+feed*side*.126
        y=.758+side*.057
        pipe('Sn thermal loop',[v,end,(end.x,y,end.z),(end.x,y,1.44+side*.046),(7.22,y,1.44+side*.046)],.013,'cu',.069)
    # Keep the four near-focus markers in the assembly. Only the long illustrative
    # train is in the ray overlay, so its enlarged symbols are not treated as tubing.
    for j in range(4,int(flight*50000),4):
        t=flight-j/50000
        position=launch+t*velocity+.5*t*t*g
        if j<=16:
            cyl('Tin marker · enlarged',position,.00155,.003,'bright',feed,.0013,20)
        else:
            group(EMISSION)
            cyl('Tin flight · one in four',position,.0013,.0026,'gold',feed,.0011,16)
    group(SOURCE)
    # A real open bore along the ray to I1, tilted relative to collector axis.
    ring('Intermediate focus stop',FOCUS,.041,.116,.028,'brass',b)
    studs(FOCUS+b*.014,b,.089,10,.008)
    for i in range(6):
        ring('IF bellows',FOCUS+b*(.03+i*.013),.054,.078,.009,'steel',b)
    ring('Intermediate collar',FOCUS+b*.063,.048,.055,.103,'titan',b)
    flange(FOCUS+.119*b,b,.144,.052,.029)
    bar('IF saddle',FOCUS+Y*.106,V((FOCUS.x,.354,FOCUS.z)),.047,'steel')
    for s in (-1,1):
        base=TIN+TR*s*.164
        for y in (-.704,.212):
            box('Source plinth',(base.x,y,.085),(.28,.338,.17),'frame',.012)
            top=(base.x,y,base.z-.018)
            bar('Source jack',(base.x,y,.152),top,.043,'titan')
            cyl('Source flange',top,.086,.1,'alu',Y)
            if y<0:
                cyl('Jack trunnion',V(top)-Y*.052,.053,.011,'titan',Y)
                studs(V(top)-Y*.051,-Y,.07,8,.006)
                cyl('Pivot',V(top)-Y*.062,.023,.013,'brass',Y,0,8)
            sign=1 if y>0 else -1
            # A shallow seating in the 373–391 mm shell. Keep the tip outside vacuum.
            dy=sqrt(.389**2-((V(top)-TIN).dot(TR))**2)
            bar('Cradle pin',V(top)-sign*Y*.05,(base.x,SY+sign*dy,base.z-.018),.039,'steel')
    for tag,p,prev,nxt in [('Lower turn',LTURN,START,FOLD),('FFA',FOLD,LTURN,TIN)]:
        group(BTS if p==LTURN else DRIVE)
        norm=((prev-p).normalized()+(nxt-p).normalized()).normalized()
        cyl('Face '+tag,p-norm*.009,.055,.018,'cu',norm)
        cyl(tag+' back',p-norm*.028,.06,.02,'steel',norm)
        bar('Mount',p-.03*norm,p-.03*norm+Y*.12,.024,'alu')
        box('Turn frame',p+.14*Y,(.256,.04,.246),'frame')
    # End flanges butt up to the tube, with the stud heads facing back over its OD.
    # Both legs clear the lower mirror by 144 mm, beyond the 123 mm flange radius.
    for p,t,r,start_gap,end_gap in [(START,LTURN,.079,.044,.144),
            (LTURN,FOLD,.079,.144,.134),(FOLD,TIN,.032,.072,.324)]:
        d=(t-p).normalized()
        length=(t-p).length
        first=p+d*start_gap
        last=t-d*end_gap
        mid=(first+last)/2
        span=(last-first).length-.044
        group(DRIVE if t==TIN else BTS)
        if t==TIN:
            ring('BTS vacuum pipe',mid,r,r+.009,span,'titan',d)
        else:
            for c,start in ((BTS,0),(BTSCOVER,pi)):
                group(c)
                ring('BTS vacuum pipe',mid,r,r+.012,span,'titan',d,36,sweep=pi,start=start)
            group(BTS)
        for point,normal in ((first,d),(last,-d)):
            flange(point+.011*normal,normal,r+.044,r,.022,count=6)
        if length>.8:
            for j in range(1,5):
                ring('BTS collar',p+d*(length*j/5),r+.012,r+.027,.026,'alu',d)
    group(DRIVE)
    pipe('FFA support',[FOLD+Y*.14,(6.973,-.10,FOLD.z),(6.973,.61,FOLD.z)],.039,'steel')
    box('FFA feet',(6.973,.577,FOLD.z/2),(.194,.085,FOLD.z),'frame')

def rays():
    for i,(p,t) in enumerate(zip(PATH,PATH[1:])):
        group(EMISSION if i<2 else FLOW)
        bar('EUV %02d'%i,p,t,.0032,'EUV',0,16)
    # Thin transparent bundles convey sequence only; their widths are not apertures.
    sizes=[.005,.048,.082,.067,.066,.047,.024,.043,.056,.039,.087,.031,.092,.004]
    for i,(p,t) in enumerate(zip(PATH,PATH[1:])):
        group(EMISSION if i<2 else FLOW)
        if i==1:
            spans=[(p,FOCUS,sizes[1],.002),(FOCUS,t,.002,sizes[2])]
        else:
            spans=[(p,t,sizes[i],sizes[i+1])]
        for a,b,r,h in spans:
            lathe('Pseudocolour envelope',a,b-a,[(r,0),(h,(b-a).length)],'EUV_fan',32,closed=False)
    group(EMISSION)
    # Show secondary rays only over the true two-focus collector.
    for n,r in [(5,.225),(18,.285),(28,.313),(50,.253),(72,.301),(90,.285),(114,.281),(137,.273)]:
        a=2*pi*n/160
        p=TIN+sag(r)*AX+r*(TR*cos(a)+Y*sin(a))
        pipe('Collected EUV',[TIN,p,FOCUS],.00165,'EUV',0)
    for p,t in [(START,LTURN),(LTURN,FOLD),(FOLD,TIN)]:
        bar('CO2',p,t,.005,'pump',0,16)
    cyl('Plasma marker · enlarged',TIN,.016,.025,'Sn',AX,.012)
    group(MARKS)
    box('Ray key',(5.35,-1.33,.134),(3.54,.028,.157),'seal')
    for x,title,material in [(3.73,'13.5 nm   /   EUV','EUV'),(4.86,'CO2   /   DRIVE','pump'),(5.96,'FALSE COLOR   /   NTS','ivory')]:
        label(title,(x,-1.346,.134),.068,material,align='LEFT')

def optics():
    collector()
    for i in range(2,len(PATH)-1):
        if i==6: continue
        p=PATH[i]
        normal=((PATH[i-1]-p).normalized()+(PATH[i+1]-p).normalized()).normalized()
        mirror(i,p,normal,RADII[i-2])
    reticle()
    rays()
