"""Twin planar tables, scan head, air lock and planar-link handoff."""
from geometry import *
import math
from layout import *

BED=WZ-.18
def wafer(x,y,z,tag):
    cyl('Wafer '+tag,(x,y,z-.0003875),RADIUS,.000775,'Si',Z,.0001,128)
    # Each die is a separate face. Deliberately visible scribe lines. No textures.
    w,h=FIELD
    verts,faces,tones=[],[],[]
    for i in range(-6,7):
        for j in range(-5,6):
            if ((abs(i)+.5)*w)**2+((abs(j)+.5)*h)**2>(RADIUS-.001)**2:
                continue
            k=len(verts)
            for dx,dy in ((-1,-1),(1,-1),(1,1),(-1,1)):
                verts.append((w*i+dx*(w/2-.00049),h*j+dy*(h/2-.0005),.000012))
            faces.append((k,k+1,k+2,k+3))
            tones.append(round(5+.53*i+.82*j)%11)
    o=mesh('Exposed fields '+tag,verts,faces,'Film00',(x,y,z))
    for i in range(1,11):
        o.data.materials.append(mats['Film%02d'%i])
    for poly,tone in zip(o.data.polygons,tones):
        poly.material_index=tone

def table(x,tag):
    p=V((x,SY,WZ))
    def plate(n,u,v,w,h,d,m,b=.006):
        return box(n+' '+tag,p+V((u,v,-w)),(*h,d),m,b)
    plate('Mover',0,0,.143,(.543,.455),.067,'titan',.013)
    plate('Magnetic gap',0,0,.102,(.507,.402),.017,'black')
    plate('Fine positioner',0,0,.082,(.493,.412),.025,'alu')
    plate('Ceramic carrier',0,0,.044,(.478,.406),.049,'ivory',.011)
    for s in (-1,1):
        for t in (-1,1):
            pt=p+V((s*.205,t*.165,-.019))
            cyl('Fiducial',pt,.018,.002,'seal',Z,.0003)
            cyl('Fiducial inset',pt+Z*.0014,.009,.001,'steel',Z,0,8)
            box('Index X',pt+Z*.002,(.014,.001,.0002),'ivory',0)
            box('Index Y',pt+Z*.002,(.001,.014,.00021),'ivory',0)
            q=p+V((s*.249,t*.197,-.107))
            cyl('Motor cap',q,.016,.012,'brass',Z,.001,16)
            cyl('Stud',q+Z*.007,.007,.005,'steel',Z,0,6)
        plate('Encoder',s*.23,0,.072,(.019,.257),.008,'cu',.001)
        for j in range(3):
            pad=p+V((s*(.16+j*.01),.12,-.018))
            pipe('Sense lead',[pad,pad+Y*.062,pad+Y*.062-s*X*.081,
                 pad+Y*.11-s*X*.081,pad+Y*.11-s*X*.081-Z*.09],.0029,['tube','gold','steel'][j],.016)
        plate('Data port',s*.178,-.23,.145,(.092,.014),.036,'seal',.003)
        for k in range(8):
            plate('Contacts',s*.178+(k-3.5)*.01,-.238,.145,(.005,.002),.016,'cu',.0007)
    cyl('Chuck '+tag,p-Z*.011,.166,.017,'seal',Z,.002,96)
    ring('Clamp lip',p-Z*.003,.151,.159,.003,'titan',Z,96)
    cyl('Burl plate',p-Z*.00164,.149,.00173,'black',Z,.0001,96)
    wafer(x,SY,WZ,tag)
    label('WT   /   '+tag,p-Y*.229-Z*.143,.023,'ivory')
    # Stacked cable ribbons with a service loop and return anchor at the far rail.
    for j in range(6):
        xx=x+(j-2.5)*.017
        a=V((xx,SY+.22,WZ-.133))
        seq=[a,(xx,.41,a.z)]
        for k in range(1,14):
            t=k*pi/13
            seq.append((xx,.41+.081*sin(t),a.z+.081*(1-cos(t))))
        seq.extend([(xx,.407,a.z+.162),(xx,.39,a.z+.162)])
        pipe('Flex return',seq,.007,'trim' if j else 'gold',.013)
    box('Feed shoe',(x,.389,WZ+.032),(.123,.036,.031),'frame')
    box('Feed arm',(x,.533,WZ+.032),(.067,.27,.024),'steel')
    box('Feed riser',(x,.671,WZ-.073),(.117,.049,.231),'frame')

def decks():
    for i,c in enumerate(('6B355E','493A7A','304584','215F9E','238788','3C9091','837859','995A56','823559','463779','265591')):
        mat('Film%02d'%i,c,.53,.205)
    group(STAGES)
    for x in (3.185,5.025):
        for y in (-.91,.53):
            cyl('Foundation pad',(x,y,.086),.177,.161,'frame')
            cyl('Pneumatic pedestal',(x,y,.342),.136,.38,'steel')
            for j in range(6):
                ring('Isolator bellows',(x,y,.205+j*.048),.132,.164,.03,'seal')
            for z in (.161,.517):
                flange((x,y,z),Z,.176,.095,.036,count=8)
            cyl('Upper isolator',(x,y,.568),.121,.099,'alu')
    box('Reaction mass',(4.105,SY,BED-.194),(2.204,1.765,.248),'slate',.033)
    box('Magnet stator',(4.105,SY,BED-.061),(2.193,1.747,.091),'black',.014)
    box('Motor platen',(4.105,SY,BED-.009),(2.155,1.729,.018),'steel',.007)
    # Machined port array, batched in a single object to avoid 500+ modifiers.
    v,f=[],[]
    for i in range(-13,14):
        for j in range(-10,11):
            f.append(tuple(range(len(v),len(v)+10)))
            v.extend([(.078*i+.0035*cos(t*A/10),.078*j+.0035*sin(t*A/10),0) for t in range(10)])
    mesh('Stator port array',v,f,'seal',(4.105,SY,BED+.0001))
    for s in (-1,1):
        y=SY+s*.891
        box('Cable tray',(4.105,y,.835),(2.135,.058,.072),'alu')
        for j in range(5):
            bar('Coolant rail',(3.08,y+s*.027,.712+j*.018),(5.149,y+s*.027,.712+j*.018),.007,'tube' if j%2 else 'cu')
        for x in (3.095,3.556,4.107,4.657,5.137):
            box('Coolant tie',(x,y+s*.028,.759),(.029,.034,.128),'slate')
    deck=group(STAGES)
    for x,tag in ((EX,'A'),(ME,'B')):
        first=len(deck.objects)
        table(x,tag)
        for obj in list(deck.objects)[first:]:
            if not obj.name.startswith(('Flex return','Feed ')):
                obj['moving_table']=tag
    group(SENSORS)
    head=V((ME,SY,WZ))
    # Open bridge over the wafer provides space for the load fork and lift.
    box('Metrology socket',(ME,.715,1.41875),(.391,.247,.1205),'titan',.022)
    for side in (-1,1):
        strut('Brace',(ME+side*.139,.76,1.405),(ME+side*.139,.522,1.856),.062,.064,'steel')
    box('Metrology tower',(ME,.438,1.673),(.357,.307,1.01),'steel',.03)
    box('Sensor bridge',(ME,.082,1.914),(.429,.826,.199),'alu',.028)
    box('Sensor backplane',head+Z*.563,(.474,.368,.302),'slate',.037)
    for dz,r,h,m in ((.41,.222,.117,'alu'),(.332,.199,.056,'titan'),(.24,.183,.144,'trim'),(.153,.196,.032,'steel'),(.123,.155,.028,'seal')):
        cyl('Level head',head+Z*dz,r,h,m,Z,.009,64)
    studs(head+.137*Z,-Z,.177,14,.008)
    for dx in (-.098,0,.098):
        cyl('Height sensor',head+Z*.092+X*dx,.036,.051,'titan',Z,.003)
        cyl('Sensor return',head+Z*.066+X*dx,.026,.004,'ruby',Z,.0004)
    for dx in (-.169,.169):
        box('Optical pickup',head+.293*Z+X*dx-Y*.082,(.059,.141,.187),'alu',.014)
    label('LEVEL    /    XY',head+.572*Z-Y*.185,.047,'ivory')
    for j in range(3):
        x=ME+.238
        z=1.548+.034*j
        pipe('Sensor leads',[(ME+.202,SY-.038,z),(x,SY-.038,z),(x,.182,z),(3.616,.182,z),(3.616,.413,z)],.01,'tube' if j==1 else 'cu',.032)
    group(ROUTE)
    for i in (-1,0,1):
        bar('Height beam',head+X*(i*.098)+Z*.065,head+X*(i*.098),.0017,'scan',0,12)
    box('Max field at wafer',(EX,SY,WZ+.00003),(*FIELD,.000015),'EUV',0)

ARM_LEN=(.364,.376)
FORK=.415
def handler(tag,px,wx,theta,loaded):
    # Two-link horizontal pick-and-place plus rotary blade. Solve one continuous IK branch.
    a=V((px,.10,.963))
    c=V((wx,SY,a.z))
    v=(c-a).normalized()
    l,r=ARM_LEN
    d=(c-a).length
    foot=(l*l-r*r+d*d)/(2*d)
    b=a+foot*v+sqrt(l*l-foot*foot)*Z.cross(v)
    cyl(tag+' tower',(px,.1,.65),.147,.548,'ivory',Z,.023)
    for z in (.396,.813,.844,.912):
        cyl('Rotary cuff',(px,.1,z),.158,.021,'steel',Z,.004)
    studs((px,.1,.923),Z,.124,12,.008)
    collection=group(ROBOT if loaded else HANDLER)
    first=len(collection.objects)
    for i,joint in enumerate([a,b,c]):
        loc=joint+Z*(i*.064)
        cyl(tag+(' shoulder',' elbow',' wrist')[i],loc,[.094,.07,.048][i],.078,'alu',Z,.006,48)
        cyl(tag+' joint cap',loc+Z*.04,[.077,.057,.041][i],.012,'titan',Z,.002)
        studs(loc+Z*.046,Z,[.06,.045,.029][i],6,.004)
        if i==2: break
        target=(b,c)[i]+Z*(i*.064)
        q=Quaternion(Z,math.atan2((target-loc).y,(target-loc).x))
        mid=(loc+target)/2
        box(tag+' link '+str(i+1),mid,((target-loc).length,.107-i*.016,.051),'ivory',.021,q)
        box('Arm spine',mid+.025*Z,((target-loc).length-.131,.047,.005),'trim',.003,q)
        box('Axis mark',mid+q@V((0,-.053+.008*i,0)),(.085,.002,.012),'blue',.001,q)
        bar('Coupler',target,target+Z*.058,.052-i*.009,'titan')
    q=Quaternion(Z,theta)
    spindle=V((wx,SY,LIFT-.007))
    # Fork blades outside ±50 mm leave the central pin nest free.
    def at(x,y=0,z=0):
        return spindle+q@V((x,y,z))
    box(tag+' fork neck',at(.112),(.25,.056,.010),'titan',.004,q)
    box('Blade yoke',at(.234),(.047,.161,.010),'steel',.004,q)
    for s in (-1,1):
        box(tag+' blade',at(.372,s*.067),(.289,.024,.009),'alu',.004,q)
        for dx in (-.079,.074):
            cyl('Edge pad',at(FORK+dx,s*.067,.005),.011,.00245,'black',Z,.0005)
    if loaded:
        dest=at(FORK)
        wafer(dest.x,dest.y,LIFT,tag)
    for obj in list(collection.objects)[first:]:
        obj['moving_arm']=tag
    box('Transfer deck '+tag,(px,-.147,.328),(.879,1.75,.107),'steel',.018)
    for s in (-1,1):
        for u in (-1,1):
            box('Deck leg',(px+s*.345,-.147+u*.694,.143),(.083,.087,.286),'frame')
    for j in range(4):
        x=px-.06+.045*j
        pipe('Motor harness',[(x,.221,.54),(x,.51,.54),(x,.51,.401),(x,.657,.401),(x,.657,1.345)],.012,'tube' if j%2 else 'black',.08)
    for side in (-1,1):
        for t in (-1,1):
            cyl('Deck pad',(px+.23*side,-.147+.803*t,.389),.027,.019,'titan')
            cyl('Anchor',(px+.23*side,-.147+.803*t,.401),.016,.012,'bright',Z,0,6)
    flange((px,.1,.401),Z,.203,.146,.031,'steel',12)
    for i in range(2):
        cyl('Encoder ring',(px,.1,.67+i*.018),.151,.013,'titan')
    box('Controller fascia',(px,.563,1.386),(.381,.019,.107),'steel')
    for i in range(3):
        box('Controller slot',(px+.081,.551,1.358+i*.028),(.146,.014,.012),'seal')
    label(('VAC' if loaded else 'AIR')+'   /   Z',(px-.086,.551,1.39),.033,'ivory')
    box('Electrical post',(px,.718,.869),(.124,.084,1.026),'frame')
    box('Transfer drive',(px,.654,1.389),(.412,.164,.147),'slate')

def transfer():
    group(ROBOT)
    handler('Vacuum',TRANSFER,2.72,-1.80,True)
    group(HANDLER)
    handler('Atmosphere',.858,.664,-pi,False)
    for x in (.108,1.294):
        box('Transfer rib',(x,.807,.881),(.091,.185,1.333),'frame')
    for y in (SY-.22,SY+.22):
        box('Track runner',(.1595,y,LIFT-.077),(.201,.048,.151),'alu')
    for z in (LIFT-.105,LIFT+.105):
        box('Track aperture',(.167,SY,z),(.207,.392,.053),'titan')
    group(LOCK)
    for x,tag in ((AIR-.263,'Outer'),(AIR+.263,'Inner')):
        for s in (-1,1):
            box(tag+' jamb '+str(s),(x,SY+s*.237,LIFT),(.085,.072,.108),'steel')
            box(tag+' gate '+str(s),(x,SY,LIFT+s*.125),(.085,.548,.142),'alu',.008)
        box(tag+' retracted slide',(x,SY,LIFT+.138),(.086,.479,.153),'frame',.008)
        for t in (-1,1):
            cyl('Valve piston',(x,SY+t*.167,LIFT+.252),.032,.149,'titan')
            cyl('Stem socket',(x,SY+t*.167,LIFT+.327),.045,.021,'brass')
    box('Airlock bed',(AIR,SY,LIFT-.126),(.454,.535,.127),'steel',.018)
    box('Airlock roof',(AIR,SY,LIFT+.122),(.45,.539,.129),'trim',.013)
    box('Pump wall',(AIR,SY+.258,LIFT),(.46,.047,.209),'slate')
    for i in range(3):
        cyl('Lift pin',(AIR+cos(A*i/3)*.039,SY+sin(A*i/3)*.039,LIFT-.038),.005,.052,'brass')
    for s in (-1,1):
        for t in (-1,1):
            cyl('Lock stud',(AIR+s*.179,SY-.193*t,LIFT+.192),.012,.018,'titan',Z,0,6)
        box('Gate status',(AIR+s*.176,SY-.271,LIFT),(.022,.004,.039),'mint',.002)
    box('Lock viewport',(AIR,SY-.257,LIFT),(.442,.024,.127),'glass')
    label('V A C    /    01',(AIR,SY-.272,LIFT),.048,'cyan')
    ring('Lock port',(AIR,SY,LIFT+.19),.08,.136,.038,'steel')
    cyl('Optical viewport',(AIR,SY,LIFT+.192),.08,.034,'glass')
    studs((AIR,SY,LIFT+.21),Z,.112,10,.009)
    cyl('Dry pump',(AIR,SY,.609),.19,.581,'titan',Z,.02)
    for j in range(8):
        ring('Pump fins',(AIR,SY,.436+.044*j),.186,.212,.022,'alu')
    cyl('Isolation valve',(AIR,SY,.913),.152,.092,'steel')
    box('Pump foot',(AIR,SY,.232),(.541,.638,.185),'frame',.016)
    for s in (-1,1):
        box('Pump support',(AIR+s*.19,SY,.084),(.074,.454,.148),'slate')
    pipe('Backing line',[(AIR,SY,.526),(AIR,.56,.526),(AIR,.56,.213),(1.924,.56,.213),(1.924,1.12,.213)],.041,'steel',.1)
    flange((1.924,1.107,.213),Y,.079,.039,.028,'alu',8)
    cyl('Foreline valve',(1.924,1.199,.213),.089,.159,'titan',Y,.008)
    box('Foreline shoe',(1.924,1.196,.07),(.17,.148,.14),'frame',.008)
    cyl('Valve stem',(1.924,1.204,.321),.029,.072,'brass')
    box('Valve actuator',(1.924,1.204,.386),(.102,.141,.065),'steel')
    group(PODS)
    box('Pod mezzanine',(1.087,-.214,1.59),(1.847,2.204,.084),'frame')
    for x in (.252,1.924):
        box('Pod beam',(x,-.219,3.083),(.131,2.264,.184),'alu')
        for y in (-1.163,.787):
            box('Pod leg',(x,y,2.347),(.102,.098,1.43),'steel')
    for x in (.802,1.359):
        box('Pod lock',(x,-.984,1.719),(.43,.524,.164),'slate',.019)
        box('Pod shutter',(x,-.998,1.805),(.397,.431,.027),'steel',.008)
        for dx in (-.16,.16):
            box('Guide',(x+dx,-.703,1.819),(.027,1.013,.036),'bright')
            cyl('Position pin',(x+dx,-1.106,1.852),.013,.036,'brass')
        box('Pod slot',(x,-1.254,1.722),(.32,.014,.039),'black')
        for y in (-.982,-.587):
            cyl('Slide follower',(x-.165,y,1.836),.037,.039,'titan')
    box('Robot crossbeam',(1.084,-.317,3.046),(1.645,.383,.19),'steel')
    box('Suspended wrist',(1.16,-.317,2.914),(.425,.356,.197),'ivory',.042)
    joints=[(1.16,-.317,2.824),(.678,-.486,2.655),(.904,-.787,2.209),(.904,-.787,1.981)]
    for i,(a,b) in enumerate(zip(joints,joints[1:])):
        cyl('Pod joint',a,.13-i*.018,.19,'ivory',Y,.019)
        cyl('Rotor',V(a)-Y*.098,.091-i*.011,.021,'alu',-Y,.006)
        studs(V(a)-Y*.11,-Y,.072-i*.012,7,.006)
        strut('Pod link',a,b,.149-i*.018,.156-i*.015,'ivory',.041)
    cyl('Pod chuck',joints[-1],.091,.069,'slate')
    box('Pod fork',(.904,-.822,1.928),(.257,.237,.042),'alu')
    for k in range(3):
        pipe('Swing conduit',[(1.17+k*.04,-.202,2.894),(.667+k*.04,-.321,2.894),(.522+k*.04,-.349,2.729),(.645+k*.04,-.401,2.624)],.012,'black' if k else 'tube',.172)
    group(ROUTE)
    line=[(.154,SY,LIFT),(.858-FORK,SY,LIFT)]
    line.extend((.858-FORK*cos(pi*i/48),SY-FORK*sin(pi*i/48),LIFT) for i in range(1,49))
    line.append((2.72-FORK,SY,LIFT))
    line.extend((2.72-FORK*cos(pi*i/48),SY-FORK*sin(pi*i/48),LIFT) for i in range(1,49))
    line.append((ME,SY,LIFT))
    pipe('Wafer centre · load',line,.0045,'route',0)
    for x in (.349,1.381,2.13,3.194):
        lathe('Load direction',(x,SY,LIFT),X,[(.018,0),(.001,.047)],'route',18,closed=False)
    group(SWAP)
    for s in (-1,1):
        seq=[]
        for j in range(81):
            a=pi*j/80
            seq.append(((EX+ME)/2-s*(EX-ME)*.5*cos(a),SY-.385*s*sin(a),WZ+.033))
        pipe('Exchange sweep',seq,.0032,'route',0)
        lathe('Swap direction',seq[40],X*s,[(.016,0),(.001,.056)],'route',16,closed=False)
