"""A raised-floor bay and a separate subfab interface, outside the scanner envelope."""
from geometry import *
from layout import *
from optics import FOLD, START, LTURN

def floor():
    group(ROOM)
    x,y=FOLD.x,SY
    r=.148
    for a,b,c,d in [(-14,x-r,-16,5),(x+r,23,-16,5),(x-r,x+r,-16,y-r),(x-r,x+r,y+r,5)]:
        box('Raised floor',((a+b)/2,(c+d)/2,-.089),(b-a,d-c,.178),'floor',0)
    ring('BTS penetration',(x,y,-.088),.108,.147,.181,'steel')
    for i in range(-10,30):
        for a,b in ((-9,-1.63),(1.63,5)):
            box('Tile reveal',(i*.60,(a+b)/2,.0001),(.0034,b-a,.0002),'slate',0)
    for i in range(-12,8):
        if abs(i)<3: continue
        box('Tile joint',(5,.6*i,.0001),(30,.0034,.0002),'slate',0)
    for i in range(-4,24):
        x=i*.6+.3
        for y in (-3.9,2.7):
            box('Return cassette',(x,y,.00032),(.586,.291,.0006),'steel',0)
            for j in range(8):
                box('Return slot',(x,y+(j-3.5)*.031,.0008),(.535,.011,.0008),'seal',0)
    for x,s in ((-.53,1),(10.83,-1)):
        for y,t in ((-2.075,1),(2.075,-1)):
            box('Access corner',(x+s*.24,y,.001),(.48,.041,.001),'gold',0)
            box('Access corner',(x,y+t*.24,.001),(.041,.48,.001),'gold',0)
    for dx in (.0,.095):
        box('Aisle line',(5,-3.35+dx,.00065),(29,.049,.001),'blue' if dx else 'ivory',0)

def room():
    floor()
    group(ROOM)
    for i in range(-7,16):
        x=.17+i*1.24
        box('Modular wall',(x,4.72,2.81),(1.232,.119,5.632),'wall')
        box('Wall skirting',(x,4.635,.15),(1.237,.084,.286),'steel')
        box('Horizon',(x,4.642,3.733),(1.237,.052,.072),'tube')
        box('Wash light',(x,4.617,3.808),(1.233,.027,.039),'whiteLED')
        if i not in (-2,-1,4,5,10,11):
            box('Air return frame',(x,4.631,1.95),(1.14,.101,2.002),'steel',.024)
            box('Observation glass',(x,4.572,1.95),(1.064,.021,1.91),'window',.016)
            box('Frosted strip',(x,4.56,1.4),(1.064,.003,.148),'frost',0)
            for j in range(2):
                box('Light strip',(x,4.55,2.50+j*.103),(.979,.021,.023),'frost')
    for x in (-1.451,12.873):
        box('Door jamb',(x,4.551,1.134),(1.58,.154,2.264),'steel',.02)
        for k in (-1,1):
            xx=x+.37*k
            box('Room door',(xx,4.448,1.091),(.735,.084,2.182),'shell',.012)
            box('Glazing',(xx,4.402,1.554),(.49,.041,.695),'window',.027)
            box('Latch',(xx-.265*k,4.382,1.021),(.079,.042,.365),'steel',.013)
            bar('Handle',(xx-.265*k,4.327,.863),(xx-.265*k,4.327,1.174),.019,'bright')
        box('Room marker',(x,4.53,2.634),(1.51,.082,.436),'blue')
        label('BAY   /   12',(x,4.479,2.631),.199,'ivory')
        box('Interlock status',(x+.841,4.501,1.404),(.085,.075,.216),'mint')
    for z in (3.954,4.16):
        bar('CDA main',(-6,4.433,z),(18,4.433,z),.067,'alu')
        for i in range(13):
            x=i*1.74-4
            cyl('CDA hanger',(x,4.433,z),.085,.069,'steel',X)
            box('Support strap',(x,4.565,z),(.044,.169,.057),'steel')
    for i in range(-5,14):
        x=i*1.46
        box('Ceiling beam',(x,.314,4.91),(.073,9.2,.115),'steel')
        for j in range(4):
            y=3.482-j*2.11
            box('FFU module',(x+.729,y,4.99),(1.36,2.079,.141),'trim')
            box('Light panel',(x+.735,y,4.909),(.185,1.86,.029),'whiteLED')
    # 0.9 m service trolley with rails, four casters and an amber covered carrier.
    x,y=11.452,-.8
    for h in (.204,.867):
        box('Cart shelf',(x,y,h),(.696,.551,.041),'alu',.013)
        for j in (-1,1):
            box('Shelf lip',(x,y+j*.264,h+.026),(.687,.016,.042),'trim')
    for s in (-1,1):
        for t in (-1,1):
            p=V((x+s*.288,y+t*.219,0))
            bar('Cart rail',p+.114*Z,p+.915*Z,.019,'bright')
            cyl('Caster',p+.062*Z,.061,.05,'black',Y,.009)
            cyl('Hub',p+.062*Z,.032,.061,'alu',Y)
    for j in range(2):
        box('Transport tray',(x-.137+j*.274,y,.304),(.229,.361,.161),'slate',.018)
    box('Cassette foot',(x,y,.918),(.411,.397,.061),'seal',.023)
    box('Dust cover',(x,y,1.108),(.376,.355,.348),'resin',.041)
    for j in range(12):
        cyl('Pocket',(x,y,.99+j*.019),.149,.003,'cu',Z,.0005,48)
    cyl('Handoff boss',(x,y,1.302),.087,.046,'steel')
    box('Handoff head',(x,y,1.33),(.19,.183,.019),'trim',.01)
    pipe('Push rail',[(x+.31,y-.21,.857),(x+.409,y-.21,1.076),(x+.409,y+.21,1.076),(x+.31,y+.21,.857)],.019,'bright')

def plant():
    group(BAYSLAB)
    # Section of the floor over the service bay with a physical beam opening.
    for a,b,c,d in ((-.156,FOLD.x-.148,-1.756,1.76),(FOLD.x+.148,11.24,-1.756,1.76),
                    (FOLD.x-.148,FOLD.x+.148,-1.756,SY-.148),(FOLD.x-.148,FOLD.x+.148,SY+.148,1.76)):
        box('Slab section',((a+b)/2,(c+d)/2,-.089),(b-a,d-c,.178),'steel',.004)
    for x in (5.172,6.309,8.151,9.766,10.73):
        box('Deck rib',(x,-1.76,-.086),(.122,.018,.166),'slate',.002)
        for sign in (-1,1):
            cyl('Through bolt',(x,-1.775,-.083+sign*.045),.013,.018,'bright',-Y,0,6)
    label('SUBFAB   /   BEAM TRANSPORT',(7.197,-1.763,-.088),.078,'ink')
    group(PLANT)
    light('BTS softbox',(8.386,-2.814,-.51),(8.373,-.127,-1.26),132,4.112,(.78,.91,1),.677)
    box('Subfab floor',(7.91,0,-2.047),(6.62,3.794,.092),'slate',.014)
    for x in (5.354,6.165,10.793):
        for y in (-1.589,1.441):
            box('Service strut',(x,y,-1.09),(.107,.134,1.823),'steel')
            box('Base flange',(x,y,-1.981),(.294,.288,.04),'alu')
        box('Service girder',(x,0,-.228),(.121,3.542,.099),'steel')
    # Support the output tube on a saddle and the turning frame on a rear cleat.
    for x,top in ((START.x-.125,-1.166),(LTURN.x,-1.123)):
        base=top-.079
        box('BTS pier',(x,.131,(base-2.001)/2),(.249,.468,base+2.001),'frame',.016)
        box('BTS platform',(x,-.051,top-.0395),(.426,.724,.079),'alu',.015)
    ring('BTS adapter',START+.046*X,.118,.166,.082,'steel',X,40,sweep=pi/2,start=-pi/4)
    box('BTS adapter',LTURN+.20*Y-.073*Z,(.219,.08,.10),'steel')
    for x in (7.461,8.744):
        box('BTS suspension',(x,.121,-.855),(.065,.049,1.188),'steel')
        box('Hold-down',(x,-.041,-1.129),(.065,.409,.051),'steel')
        ring('Pipe bridge',(x,SY,-1),.091,.12,.057,'alu',X)
    box('Laser terminal',(10.156,SY,-1.2),(1.166,1.285,1.493),'trim',.041)
    bar('Output port',START,START+X*.093,.118,'alu')
    ring('Drive gasket',START-.022*X,.076,.152,.044,'steel',X)
    for i in range(3):
        z=-.708-i*.378
        box('Drive module',(10.149,-.894,z),(.978,.079,.351),'frame',.012)
        for j in range(6):
            box('Exhaust',(10.195,-.938,z+.088-j*.035),(.653,.01,.015),'steel')
        cyl('Active',(9.779,-.945,z),.024,.018,'mint',-Y)
    for x in (9.748,10.569):
        box('Drive feet',(x,SY,-1.971),(.154,1.206,.06),'frame')
    label('CO2    /    BTS',(10.167,-.895,-1.817),.102,'ink')
    for x in (5.13,6.37,8.87,10.997):
        box('Header support',(x,1.18,-1.738),(.077,.427,.53),'steel')
        box('Header seat',(x,1.165,-1.486),(.164,.421,.069),'titan')
    for y in (1.267,1.064):
        bar('Plant water main',(4.79,y,-1.4),(11.142,y,-1.4),.059,'tube')
        for j in range(5):
            ring('Coupling',(5.14+j*1.31,y,-1.4),.059,.089,.072,'alu',X)
    for j in range(2):
        x=9.555+.248*j
        pipe('Subfab feed',[(x,1.267-.203*j,-1.4),(x,1.267-.203*j,-.763),(x,.309,-.763)],.037,'steel',.114)
