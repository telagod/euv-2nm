"""Vacuum structure, removable cut faces and source-side utility train."""
from geometry import *
from layout import *
from optics import FOCUS
WALL='18  光学底板 · Mirror bulkhead'
BACK='04  后壁 · Service frame'

def panel(name,profile,y,d,m,b=.006):
    vs=[(x,v,z) for v in (y-d/2,y+d/2) for x,z in profile]
    n=len(profile)
    faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
    faces += [(j,i,i+n,j+n) for i in range(n) for j in [(i+1)%n]]
    return mesh(name,vs,faces,m,b=b)

def casing():
    group(BACK)
    for x,w,offset in ((1.086,1.938,.659),(4.782,5.229,1.778),(8.82,2.574,1.08)):
        # Seat the skin on the uprights, between the lower and upper rails.
        box('Rear service skin',(x,1.537,1.709),(w,.030,3.064),'slate')
        for s in (-1,1):
            box('Rear lath',(x+offset*s,1.45175,1.709),(.054,.1405,3.064),'titan')
    for z in (.269,1.703,2.973):
        box('Service rail',(5.137,1.347,z),(9.974,.069,.054),'alu')
    group(WALL)
    outline=[(4.156,1.176),(5.623,1.176),(5.956,1.435),(6.137,1.764),(6.137,2.284),
             (5.905,2.519),(4.067,2.519),(3.807,2.315),(3.807,1.654),(4.156,1.449)]
    panel('Optics bulkhead',outline,.409,.12,'titan',.014)
    # Machined inset bays. Mirror mounts finish at y=.35 m.
    panel('Projection bench',[(4.184,1.218),(4.807,1.218),(4.678,2.462),(4.081,2.462),
         (3.874,2.292),(3.874,1.705),(4.184,1.464)],.343,.014,'slate')
    panel('Illuminator bench',[(4.842,1.218),(5.602,1.218),(6.075,1.779),(6.075,2.252),
         (5.879,2.461),(4.701,2.461)],.343,.014,'frame')
    ties=((4.024,2.475),(5.916,2.476),(3.828,1.704),(6.109,1.766),(4.195,1.218),(5.519,1.215))
    for i,(x,z) in enumerate(outline):
        nx,nz=outline[(i+1)%len(outline)]
        d=V((nx-x,0,nz-z))
        perp=V((-d.z,0,d.x)).normalized()
        for j in range(max(1,round(d.length/.121))):
            v=V((x,.338,z))+d*((j+.5)/max(1,round(d.length/.121)))+.029*perp
            # Keep the full bolt count and slide conflicting holes along the seal.
            for tx,tz in ties:
                delta=v-V((tx,v.y,tz))
                if delta.length<.04:
                    v+=d.normalized()*(.03 if delta.dot(d)>0 else -.03)
            cyl('Seal bolt',v,.012,.024,'bright',-Y,0,8)
    for x in (3.94,5.929):
        box('Bench bracket',(x,.589,2.089),(.158,.28,.565),'steel',.025)
        box('Suspension column',(x,.707,2.346),(.157,.158,1.849),'frame',.017)
        box('Column shoe',(x,.707,3.178),(.265,.251,.155),'alu')
    box('Suspension yoke',(4.94,.697,3.168),(2.31,.26,.133),'steel',.011)
    for x in (4.012,5.632):
        box('Yoke bridge',(x,0,3.189),(.135,2.781,.083),'titan')
    for j in range(4):
        x=4.973+j*.072
        pipe('Active optics cooling',[(x,.47,1.907),(x,1.082,1.907),(x,1.082,2.857),(x,1.347,2.857)],.017,'tube' if j%2 else 'bright')
    group(CORE)
    # Wall sections stop short of the optical ports and the mask's scan aperture.
    for x0,x1 in ((3.993,4.575),(4.93,5.952)):
        box('Optical cap',((x0+x1)/2,-.207,2.498),(x1-x0,1.056,.051),'steel',.008)
    for x0,x1 in ((4.145,4.31),(4.81,5.577)):
        box('Port shoulder',((x0+x1)/2,-.21575,1.205),(x1-x0,1.1035,.064),'steel')
    for x,h,z in ((3.825,.684,1.965),(6.111,.603,2.01)):
        box('Column wall',(x,-.203,z),(.061,1.081,h),'alu')
        for j in (-1,1):
            box('Wall rib',(x,-.133+j*.367,z),(.095,.061,h),'titan')
    for x,z in ties:
        cyl('Vacuum tie',(x,-.196,z),.024,1.094,'bright',Y)
        cyl('Port boss',(x,-.758,z),.044,.041,'alu',Y)
        cyl('Port fastener',(x,-.783,z),.018,.009,'seal',Y,0,6)
    # Handler and stages share a contiguous chamber below the optics column.
    box('Stage rear wall',(3.821,.943,.852),(3.425,.114,1.013),'titan',.026)
    box('Sensor beam',(3.432,.7905,1.26575),(.821,.191,.1855),'titan')
    box('Handling wall',(2.876,.884,1.63375),(1.48,.091,.5505),'slate',.018)
    for x in (2.547,3.156):
        cyl('Access boss',(x,.823,1.571),.19,.067,'alu',Y)
        cyl('Observation port',(x,.786,1.571),.142,.034,'glass',Y)
        studs((x,.79,1.571),-Y,.168,12,.011)
    for x in (2.18,2.896):
        box('Handler roof rail',(x,-.062,1.429),(.083,1.951,.081),'steel')
        box('Handler rail foot',(x,-.944,.896),(.066,.069,1.03),'steel')
    box('Curb',(3.742,-1.194,.361),(3.217,.084,.122),'steel')
    box('Stage sill',(4.147,-1.182,.534),(2.357,.087,.288),'titan',.013)
    for x in (3.16,3.832,4.504,5.176):
        for z in (.473,.583):
            cyl('Chamber screw',(x,-1.231,z),.013,.024,'alu',-Y,0,8)
    box('Deck socket',(5.455,.522,.522),(.31,.812,.163),'slate')
    box('Deck footing',(5.455,.522,.228),(.17,.491,.456),'frame')
    box('Stage return',(5.335,-.108,.868),(.081,2.13,.615),'steel',.018)
    box('Load sill',(2.053,-.138,.718),(.05,1.967,.647),'steel')
    for s in (-1,1):
        box('Load flange',(2.053,SY+s*.528,1.152),(.05,.63,.239),'steel')
    for i,x in enumerate((3.472,4.829)):
        box('Stage ID',(x,-1.24,.543),(.396,.012,.081),'frame',.004)
        label(('METROLOGY','EXPOSURE')[i],(x,-1.248,.543),.039,'ivory')
    # Closed lids live in their own toggleable collection.
    group(COVERS)
    panel('Opening · POB',outline,-.831,.079,'alu',.015)
    box('Stage cover',(4.137,-1.234,.966),(2.377,.09,.574),'trim',.021)
    box('Handler cover',(2.535,-1.092,.949),(.829,.098,1.074),'trim',.021)
    box('Robot cover plate',(2.537,-.284,1.499),(.834,1.586,.055),'steel')
    for z,x,w in ((.967,4.144,2.288),(1.879,4.98,2.017)):
        for sign in (-1,1):
            y=-1.29 if z<1.3 else -.88
            box('Ribbed cover',(x+w*sign*.239,y,z),(.426*w,.041,.522),'shell',.016)
            for j in range(6):
                box('Latch',(x+w*sign*.239,y-.026,z-.184+j*.064),(.382*w,.016,.017),'trim')
            for side in (-1,1):
                for k in (-1,1):
                    cyl('Catch',(x+w*sign*.239+side*w*.198,y-.027,z+k*.221),.013,.025,'titan',-Y,0,6)
            xx=x+w*sign*.239
            box('Vacuum tag',(xx,y-.023,z+.183),(.283,.013,.059),'gold')
            label('VAC   /   SEALED',(xx,y-.032,z+.183),.028,'seal')
    group(SERV)
    # Two reticle buffer slots between loader and ceiling-mounted reticle stage.
    box('Buffer frame',(2.978,.714,2.515),(1.439,.198,1.229),'titan',.014)
    for x in (2.329,3.597):
        box('Buffer stile',(x,-.091,2.603),(.127,1.585,.841),'steel',.018)
        box('Buffer crown',(x,-.084,3.115),(.127,1.539,.23),'alu')
    for j in range(3):
        z=2.222+j*.314
        box('Buffer floor',(2.955,-.027,z),(1.197,1.677,.074),'alu',.013)
        box('Buffer elevator',(2.936,-.051,z+.092),(.547,.732,.099),'slate',.016)
        box('Buffer seat',(2.936,-.21,z+.169),(.337,.456,.052),'steel',.012)
        cyl('Rotor',(2.936,-.276,z+.21),.134,.038,'titan')
        for s in (-1,1):
            box('Pod rail',(2.936+s*.163,-.209,z+.207),(.018,.425,.033),'brass')
        box('Index strip',(2.966,-.874,z),(.833,.017,.032),'seal')
        box('Slot status',(3.445,-.876,z),(.035,.017,.034),'mint')
    box('Buffer cable cleat',(2.287,.47,1.588),(.429,.147,.067),'steel')
    box('Buffer conduit',(2.193,-.51,1.859),(.156,.116,.396),'slate')
    box('Conduit upper tie',(2.193,-.15,2.026),(.119,.716,.076),'titan')
    for j in range(5):
        x=2.242+j*.052
        pipe('Buffer harness',[(2.188,-.542,1.832),(x,-.832,1.832),(x,-.832,1.586),(x,.472,1.586)],.014,'tube' if j%2 else 'black',.084)
    for x in (3.807,5.701,6.27,6.893):
        box('Control tray',(x,-.253,2.945),(.404,1.561,.401),'slate',.016)
        box('Servo supply',(x,-1.047,2.945),(.365,.039,.402),'trim',.008)
        for j in range(3):
            box('Controller vent',(x-.082,-1.074,3.107-j*.048),(.129,.012,.019),'seal')
        for j in range(3):
            dx=x+.034+j*.049
            cyl('Servo connector',(dx,-1.079,2.927),.023,.025,'titan',-Y,0,8)
            pipe('Bus harness',[(dx,-1.086,2.927),(dx,-1.165-j*.032,2.927),(dx,-1.165-j*.032,2.702),
                 (x-.105,-1.165-j*.032,2.663),(x-.105,-.606,2.655)],.011,'tube' if j==1 else 'black',.078)

def utilities():
    group(UTIL)
    # Two independent vacuum pump stacks with elbows into a common backing header.
    for ix,x in enumerate((7.973,8.757)):
        y=-.394
        box('Pump skid',(x,y,.149),(.684,1.189,.145),'frame',.019)
        for dy in (-.473,.473):
            box('Skid foot',(x,y+dy,.047),(.594,.157,.094),'steel')
        cyl('Pump body',(x,y,.781),.235,1.113,'steel',Z,.023,64)
        for j in range(12):
            ring('Water jacket',(x,y,.384+.051*j),.232,.267,.023,'titan',Z)
        for z,r,m in [(.303,.277,'alu'),(1.039,.26,'alu'),(1.175,.242,'titan'),(1.311,.277,'alu')]:
            flange((x,y,z),Z,r,.209,.047,m,12)
        cyl('TMP neck',(x,y,1.437),.174,.221,'titan')
        ring('Shutoff',(x,y,1.512),.166,.227,.071,'alu')
        pipe('Foreline',[(x,y,1.507),(x,y,1.819),(x,.824,1.819),(x,.824,2.464)],.123,'alu',.269)
        for j in range(6):
            ring('Expansion joint',(x,.012+.052*j,1.819),.122,.163,.026,'titan',Y)
        for z in (1.47,2.419):
            flange((x,y if z<2 else .824,z),Z,.181,.126,.039,count=8)
        cyl('Inspection boss',(x,y-.239,1.117),.101,.092,'steel',-Y)
        cyl('Glass gauge',(x,y-.287,1.117),.074,.008,'glass',-Y)
        studs((x,y-.286,1.117),-Y,.089,9,.006)
        box('Inverter',(x,y-.29,.681),(.231,.164,.468),'slate',.025)
        box('Inverter face',(x,y-.38,.683),(.176,.022,.406),'trim')
        box('Vacuum indicator',(x,y-.397,.765),(.122,.016,.062),'screen')
        label('TMP 0%d'%(ix+1),(x,y-.409,.766),.024,'mint')
        for j in range(5):
            box('Coolant slot',(x,y-.398,.548+.019*j),(.112,.015,.008),'titan')
        pipe('Pump backing',[(x,y,.277),(x,.742,.277),(x,.742,.64),(x,1.34,.64)],.042,'steel',.116)
        for j in range(2):
            yy=-.857-.111*j-.071*ix
            xx=x+.19-.332*j
            pipe('Coolant loop',[(xx,y,.999),(xx,yy,.999),(xx,yy,1.939+j*.115-.23*ix),(9.044+j*.069,yy,1.939+j*.115-.23*ix),(9.044+j*.069,.722,1.939+j*.115-.23*ix)],.018,'tube' if j==0 else 'cu',.088)
            cyl('Fluid nut',(xx,yy+.029,.999),.035,.059,'brass',Y,0,6)
    bar('Backing header',(7.834,1.34,.64),(8.905,1.34,.64),.066,'titan')
    box('Loop header',(9.081,.808,1.899),(.134,.204,.487),'titan')
    pipe('Exhaust collector',[(6.31,.81,2.209),(6.31,.81,2.518),(8.779,.81,2.518)],.116,'steel',.17)
    cyl('Exhaust outlet',(6.217,.81,2.197),.119,.256,'steel',X)
    for x in (6.417,7.11,7.68,8.225,8.649):
        flange((x,.81,2.518),X,.168,.109,.039,count=8)
    # Removable half-shell access panel on the source diagnostics module.
    box('Source diagnostics',(6.771,.724,1.973),(1.061,.425,.671),'slate',.027)
    for j in range(3):
        x=6.449+.326*j
        box('Access instrument',(x,.435,1.971),(.298,.18,.618),'trim',.012)
        cyl('Readout',(x,.33,2.048),.103,.067,'titan',-Y)
        cyl('Readout window',(x,.293,2.048),.078,.012,'glass',-Y)
        for i in range(3):
            box('Instrument slot',(x,.342,1.781+.042*i),(.196,.016,.016),'steel')
        cyl('Health LED',(x,.335,2.219),.015,.024,'mint',-Y)
        pipe('Sensor cable',[(x,.401,1.68),(x,.401,1.552),(x,1.014,1.552),(x,1.014,1.418)],.017,'black',.067)
    box('Service block',(6.882,1.007,1.403),(.626,.134,.095),'steel')
    for i in range(6):
        x=7.021+i*.063
        y=-.88-.038*i
        pipe('Valve return',[(6.649,.41,1.853+i*.048),(6.687,y,1.853+i*.048),(x,y,1.853+i*.048),
            (x,y,.405),(x,1.21,.405)],.016,'tube' if i%3==0 else 'bright',.139)
        for z in (.776,1.492):
            cyl('Line clip',(x,y,z),.026,.04,'titan',Z,0,8)
    for z in (.76,1.49):
        box('Service comb',(7.184,-.935,z),(.474,.056,.069),'steel')
    group(SERV)
    # Cooling distribution and control rack. Tie both to a rail and the aft manifold.
    for x in (9.344,9.884):
        box('Cabinet skid',(x,-.144,.092),(.164,1.576,.18),'frame',.015)
        box('Cabinet toe',(x,-.946,.088),(.112,.042,.107),'steel')
    for x in (9.204,10.024):
        box('Rack stile',(x,-.136,1.711),(.079,1.756,2.981),'titan',.015)
    for z in (.227,1.61,3.164):
        box('Shelf',(9.614,-.13,z),(.869,1.786,.092),'steel')
    for x in (9.418,9.811):
        cyl('Coolant separator',(x,-.354,.937),.147,1.276,'alu',Z,.027)
        for i in range(4):
            ring('Canister band',(x,-.354,.477+i*.327),.145,.162,.039,'titan')
        box('Sight strip',(x,-.51,.938),(.07,.022,.659),'glass')
        box('Liquid level',(x,-.525,.87),(.026,.011,.457),'teal')
        pipe('Water feed',[(x,-.354,.396),(x,.743,.396),(x,.743,1.191),(x,1.347,1.191)],.034,'tube',.117)
    for i in range(5):
        z=1.812+.276*i
        box('Power cassette',(9.612,-.116,z),(.728,1.531,.252),'slate',.012)
        box('Drive plate',(9.612,-.916,z),(.714,.071,.248),'alu',.007)
        for j in range(5):
            box('Card vent',(9.516,-.956,z-.065+j*.031),(.346,.014,.016),'seal',.002)
        for x in (9.786,9.867):
            cyl('Power connector',(x,-.974,z),.028,.047,'titan',-Y,0,8)
        cyl('Power LED',(9.745,-.965,z+.08),.012,.018,'mint',-Y)
        for j in range(2):
            x=9.786+j*.081
            pipe('Power loom',[(x,-.983,z),(x,-1.132-j*.048,z),(10.042+j*.058,-1.132-j*.048,z),
                 (10.042+j*.058,-1.132-j*.048,1.586),(10.042+j*.058,.727,1.586)],.012,'black' if j==0 else 'tube',.052)
    for k in range(5):
        x=7.586+k*.302
        box('Heat exchanger',(x,-.08,2.812),(.28,.994,.766),'steel',.012)
        for j in range(12):
            box('Exchanger louver',(x,-.594,2.521+j*.052),(.238,.036,.023),'titan',.003)
        for j in range(2):
            dx=x-.068+.136*j
            pipe('Return',[(dx,-.149,2.459),(dx,-.149,2.255),(dx,.292,2.255),(dx,.292,2.412)],.021,'cu' if j else 'tube',.081)
    bar('Coil header',(7.456,.292,2.412),(8.957,.292,2.412),.036,'steel')
    for x in (6.844,8.359):
        box('Cabinet rail',(x,0,3.201),(1.494,2.694,.064),'frame')
