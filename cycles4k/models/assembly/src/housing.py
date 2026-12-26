from geometry import *
from layout import *

def console(x,z,id):
    w=.595
    box('HMI '+id,(x,F-.025,z),(w,.064,.765),'seal',.018)
    box('Keyboard shutter',(x,F-.06,z-.211),(.526,.021,.262),'slate',.012)
    box('Pull rail',(x,F-.073,z-.099),(.424,.015,.013),'steel')
    box('Touch glass',(x,F-.065,z+.11),(.515,.015,.374),'glass',.012)
    box('Status UI',(x,F-.074,z+.111),(.48,.006,.319),'screen')
    box('Head bar',(x,F-.078,z+.242),(.476,.003,.051),'blue')
    label('TWINSCAN   /   '+id,(x-.217,F-.081,z+.243),.023,'ivory',align='LEFT')
    for i in range(7):
        box('Module status',(x-.164,F-.079,z+.186-i*.033),(.120-i%3*.02,.003,.008),'trim',0)
        box('Run light',(x-.079,F-.079,z+.186-i*.033),(.009,.003,.009),'mint' if i!=5 else 'amber',0)
    if id=='WAFER':
        cyl('Lot map',(x+.087,F-.079,z+.083),.112,.003,'tube',-Y,0)
        for i in range(-4,5):
            for j in range(-4,5):
                if i*i+j*j<=18:
                    box('Map cell',(x+.087+i*.023,F-.082,z+.083+j*.023),(.018,.002,.018),'mint' if i<=1 else 'slate',0)
    else:
        for i in range(3):
            ring('Dose indicator',(x+.087,F-.079,z+.08),.098-i*.025,.11-i*.025,.003,'cyan' if i==1 else 'steel',-Y,36,sweep=5.2-i*.56)
        label('EUV',(x+.088,F-.081,z+.084),.028,'mint')
    for dx in (-.277,.277):
        for dz in (-.342,.342):
            cyl('Bezel screw',(x+dx,F-.058,z+dz),.005,.004,'bright',-Y,0,12)

def stop(x,y,z):
    cyl('Emergency legend',(x,y-.006,z),.046,.015,'gold',-Y)
    cyl('Emergency stem',(x,y-.024,z),.017,.024,'black',-Y)
    cyl('Emergency stop',(x,y-.044,z),.028,.023,'stop',-Y,.006)

def housing():
    group(SHELL)
    # Two terminal bands, a raised split in the source access wing, and a recessed two-place port.
    for i,(x0,x1) in enumerate(zip(P,P[1:])):
        c=(x0+x1)/2
        t=SPLIT if i<11 else STEP
        if i not in (1,2):
            box('Reveal %02d'%i,(c,F+.044,1.727),(x1-x0,.018,3.265),'seal',.001)
        for j,(a,b) in enumerate([(.059,t-.013),(t+.013,H)]):
            if i in (1,2) and j: continue
            if not j and i in (1,2):
                box('Dock reveal',(c,F+.044,(b+.091)/2),(x1-x0,.018,b-.091),'seal')
            box('Door %02d.%d'%(i,j),(c,F+.016,(a+b)*.5),(x1-x0-.012,.032,b-a),'shell',.004)
            if i not in (1,2,5,12):
                xx=x0+.038 if i%2 else x1-.038
                zz=(a+b)*.5+.122
                cyl('Key escutcheon',(xx,F-.002,zz),.011,.004,'steel',-Y,.001,20)
                cyl('Quarter turn',(xx,F-.005,zz),.006,.003,'seal',-Y,0,6)
    l,r=P[1],P[3]
    c=(l+r)/2
    box('Reticle port reveal',(c,F+.305,(SPLIT+H-.039)/2),(r-l,.05,H-SPLIT-.039),'seal')
    box('Inset shutter',(c,F+.26,(SPLIT+H+.151)/2),(r-l-.074,.052,H-SPLIT-.229),'ivory',.008)
    for x in (l+.018,r-.018):
        box('Dock return',(x,F+.15,(H+SPLIT-.166)/2),(.035,.29,H-SPLIT-.166),'trim')
    box('Port header',(c,F+.03,H-.094),(r-l-.009,.025,.183),'shell')
    box('Port sill',(c,F+.116,SPLIT),(r-l,.31,.035),'alu')
    for i in (1,2):
        x=(P[i]+P[i+1])/2
        box('Pod base',(x,F+.105,SPLIT+.048),(.393,.278,.061),'seal',.012)
        for s in (-1,1):
            box('Pod clamp',(x+.156*s,F+.101,SPLIT+.095),(.038,.262,.048),'steel')
        box('Port controls',(x,F-.017,SPLIT-.04),(.426,.043,.073),'steel')
        for j,m in enumerate(('blue','cyan','mint','gold','amber')):
            cyl('Interlock',(x+(j-2)*.046,F-.042,SPLIT-.04),.013,.012,m,-Y,.002,16)
    x=xfront(842)
    console(x,1.40,'WAFER')
    console(xfront(1335),1.32,'SOURCE')
    label('ASML',(x,F-.002,3.192),.186,'blue',th=.002).data.offset=.004
    label('NXE:3800E',(x+.197,F-.003,1.85),.055,'ink',th=.001)
    stop(xfront(781),F,1.33)
    stop(xfront(1212),F,1.36)
    box('Lamp plinth',(x,F-.038,2.82),(.06,.077,.045),'steel')
    cyl('Beacon shaft',(x,F-.079,2.90),.018,.170,'alu')
    for i,m in enumerate(['tube','mint','gold','stop']):
        cyl('Stack light',(x,F-.079,2.857+.04*i),.029,.036,m)
    group(SKINS)
    for n in range(10):
        x=(n+.5)*W/10
        box('Roof hatch',(x,.015,H-.019),(W/10-.008,D-.09,.038),'trim',.005)
        for y in (-1.37,1.37):
            box('Lift recess',(x,y,H-.001),(.148,.036,.004),'steel',.002)
    for x in (.018,W-.018):
        for i in range(6):
            y=-1.54+(i+.5)*3.09/6
            for z0,z1 in ((.06,SPLIT-.012),(SPLIT+.012,3.367)):
                if x<1 and i in (2,3) and z0<1: continue
                box('End hatch',(x,y,(z1+z0)/2),(.036,.506,z1-z0),'shell')
        for z in (.41,.94,2.62):
            if x>1:
                for j in range(12):
                    box('Vent return',(W,1.03,z+.012*j),(.009,.327,.006),'seal',.002)
    for xa,xb in zip(P,P[1:]):
        box('Rear hatch',((xa+xb)/2,1.58,1.724),(xb-xa-.01,.04,3.324),'shell')
    # Track opening on the left end, separated from the two front pod stations.
    for y0,y1,z0,z1 in [(-.51,.52,.06,LIFT-.101),(-.51,.52,LIFT+.101,SPLIT-.01),
                           (SY+.206,.52,LIFT-.101,LIFT+.101),(-.51,SY-.206,LIFT-.101,LIFT+.101)]:
        box('Track surround',(.019,(y0+y1)/2,(z0+z1)/2),(.038,y1-y0,z1-z0),'trim')
    for z in (LIFT+.084,LIFT-.084):
        box('Track sill',(.004,SY,z),(.11,.42,.035),'steel')
    for z in (.32,.64,.89):
        box('Equipment link',(-.004,-.13,z),(.018,.524,.196),'frame')
        for j in range(8):
            box('Exhaust louver',(-.017,-.13,z-.067+.019*j),(.016,.457,.008),'steel',.001)
    group(BASE)
    for y in (-1.46,1.46):
        box('Lower beam',(W/2,y,.106),(W-.1,.136,.142),'frame',.012)
        box('Upper beam',(W/2,y,H-.103),(W-.12,.138,.112),'frame',.009)
        for x in (.113,2.12,7.45,W-.107):
            box('Upright',(x,y,1.706),(.118,.124,3.103),'frame',.009)
            for z in (.218,3.218):
                box('Gusset',(x,y-.066,z),(.143,.016,.258),'slate')
                for t in (-1,1):
                    cyl('Mount',(x+t*.043,y-.079,z),.014,.014,'alu',-Y,0,6)
        for x in (.26,1.93,3.03,5.04,6.92,8.54,10.01):
            cyl('Floor socket',(x,y,.029),.083,.058,'black')
    for x in (.114,2.125,5.3,7.46,10.18):
        for z in (.107,3.294):
            box('Cross member',(x,0,z),(.126,2.79,.116),'frame',.009)
    box('Kick rail',(W/2,F+.066,.06),(W-.11,.025,.055),'seal')
