"""Build an editable film scene on a private copy of the V3 assembly."""
import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from geometry import *
from layout import *
from cycle import *
from math import log,atan
import detail
import numpy as np
from collections import defaultdict

bpy.ops.wm.open_mainfile(filepath=str(ROOT/'base.blend'))
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.name='NXE • 一片晶圆的旅程 UHD'
for sc in list(bpy.data.scenes):
    if sc!=s:bpy.data.scenes.remove(sc)
O=bpy.data.objects
tin=O['Plasma marker · enlarged'].location.copy()
focus=O['Intermediate focus stop'].location.copy()
ax=(focus-tin).normalized()
opt=json.loads((ROOT/'base.json').read_text())['optical']
chief=[tin]+[V(p['hit_m']) for p in opt['EUV']]
bts=[V((9.48,SY,-1))]+[V(p['hit_m']) for p in opt['BTS']]+[tin]
# The animation gets three times the azimuthal resolution of the survey model.
# Keep the same tangent profile, focus spacing, source interfaces and mount.
sys.path.append(str(ROOT/'models/assembly/src'))
from optics import collector_profile
import geometry as g
def polish(ob):
    g.active=ob.users_collection[0]
    mats['mirror']=ob.data.materials[0]
    n=960
    profile,_=collector_profile(n)
    part=lathe('Polished ellipsoid',ob.location,Z,profile,'mirror',n,start=-pi/n,smooth=False)
    old=ob.data
    ob.data=part.data
    bpy.data.objects.remove(part,do_unlink=True)
    bpy.data.meshes.remove(old)
    # Smooth only the optical face. Preserve hard seats and use facet
    # normals for all ray paths and independently checked residuals.
    for f in ob.data.polygons:
        if f.normal.z>.5:f.use_smooth=True
    ob.data.update()
    s.view_layers[0].update()
polish(O['Face collector'])
# Trace 36 actual meridional rays on the saved, discrete ellipsoid.
# Their intersections with the IF plane are not snapped onto the ideal focus.
def fan_rays():
    obj=O['Face collector']
    m=obj.matrix_world.copy()
    M=m.inverted()
    tran=Y.cross(ax).normalized()
    for ring_i,radius in enumerate((.083,.191,.307)):
        z=.365-.645*sqrt(1-radius**2/(.645**2-.365**2))
        for j in range(12):
            phi=A*(j+ring_i*.23+.08)/12
            ray=(ax*z+radius*(tran*cos(phi)+Y*sin(phi))).normalized()
            ok,p,n,i=obj.ray_cast(M@tin,M.to_3x3()@ray)
            assert ok
            q=m@p
            d=ray.reflect((m.to_3x3()@n).normalized())
            yield (tin,q,q+d*((focus-q).dot(ax)/d.dot(ax)))
fan=list(fan_rays())
for c in list(bpy.data.collections):
    if c.name==CONST:
        s.collection.children.link(c)
    if c.name==BAYSLAB:
        s.collection.children.link(c)
for ob in list(O):
    if (ob.name not in s.objects or ob.type=='CAMERA' or ob.get('moving_arm') or
        ob.name.startswith(('Wafer ','Exposed fields','Flex return','Tin marker','Plasma marker','Lift pin',
                    'Lock viewport','Lock stud','V A C    /','Airlock roof',
                    'Gate status','Outer retracted','Inner retracted','Inner gate 1','Outer gate 1',
                    'Map cell','Module status','Mask witness','Mask bus','Blade retainer','Retainer screw','Kinematic clamp','Pod clamp'))):
        bpy.data.objects.remove(ob,do_unlink=True)
for c in list(bpy.data.collections):
    if len(c.objects)==0:bpy.data.collections.remove(c)
for d in list(bpy.data.texts): bpy.data.texts.remove(d)
mats.update({m.name:m for m in bpy.data.materials})
for args in [('Linework','97E9FF',.53,.22,.32),('Liquid alloy','97AEC3',.91,.15),('Gold ID','FFAD27',.23,.23,1.7),('Blue ID','19DFC7',.22,.25,1.4),('Spin','122C49',.4),
     ('Resist','293C77',.56,.185),('Latent','4878DA',.55,.235),('Glow','E1CCFF',.1,.22,2.5),
     ('Flux','AF64FF',.1,.24,2.5),('Ultra','6E30B6',.07,.34,1.15),('Mist','FF8C49',.14,.22,1.85),
     ('Blade','264467',.46,.34),('Bearing','E5EBF8',.68,.21),('Ghost','83A5C9',.39,.31)]:
    mat(*args)
for i,col in enumerate(('8F72FB','807EFD','698CFC','579CFA','43B8F8','29CCD9','33E2C0')):
    mat('Film band '+str(i),col,.36,.24,.21)
def layer(name):
    c=group(name)
    if name not in s.collection.children:s.collection.children.link(c)
    return c
def rig(n,p=(0,0,0),parent=None):
    o=place(n,None,p)
    o.empty_display_size=.018
    o.parent=parent
    return o
def attach(parent,*children):
    for c in children:c.parent=parent
def carried(parent,c,pos):
    c.location-=V(pos)
    c.parent=parent
def pack(parent,p,fn):
    import geometry
    c=geometry.active
    start=len(c.objects)
    fn()
    for o in list(c.objects)[start:]:
        carried(parent,o,p)
def key(o,prop,rows,method='LINEAR'):
    if not o.animation_data:
        o.animation_data_create()
        o.animation_data.action=bpy.data.actions.new(o.name+' • track')
    action=o.animation_data.action
    time,vals=zip(*rows)
    time=np.asarray(time,dtype=np.float32)
    vals=np.asarray(vals,dtype=np.float32)
    if vals.ndim==1: vals=vals[:,None]
    for j,v in enumerate(vals.T):
        keep=np.ones(len(v),dtype=bool)
        keep[1:-1]=(v[1:-1]!=v[2:])|(v[:-2]!=v[1:-1])
        xy=np.column_stack((time[keep],v[keep]))
        assert np.all(np.diff(xy[:,0])>0),(o,prop)
        f=action.fcurves.new(prop,index=j)
        f.keyframe_points.add(len(xy))
        f.keyframe_points.foreach_set('co',xy.ravel())
        for pt in f.keyframe_points:pt.interpolation=method
        f.update()
def switching(o,spans):
    data={1:(0,0,0)}
    for a,b in spans:
        data[max(1,a)]=(1,1,1)
        data[b]=(0,0,0)
    key(o,'scale',sorted(data.items()),'CONSTANT')
def sec(a):return 1+a*FPS
# Keep the viewport consistent with the camera cuts. Fixed mechanical geometry is
# shown in sections. All moving mechanisms, contacts and guides remain live.
layer('40 · 关节 / Motors')
stages={k:rig('Table '+k,(x,SY,WZ)) for k,x in [('A',EX),('B',ME)]}
for q in list(s.objects):
    if k:=q.get('moving_table'):
        carried(stages[k],q,(EX if k=='A' else ME,SY,WZ))
mount=rig('RS Y drive',(RX,SY,RZ))
substrate=rig('Plate Z seat',parent=mount)
for q in list(s.objects):
    if q.users_collection[0].name!=MASK: continue
    n=q.name.split('.')[0]
    if n in ('Face mask','Mask field','Alignment','Mask witness','Mask bus'):
        carried(substrate,q,(RX,SY,RZ))
    elif n in ('Reticle carriage','Electrostatic holder','Reticle shoe','Latch nut','Socket head'):
        carried(mount,q,(RX,SY,RZ))
clamps=[]
for sign in (-1,1):
    a=rig('Reticle latch '+str(sign),parent=mount)
    b=rig('Seat rail '+str(sign),parent=mount)
    clamps.append((sign,a,b))
    attach(a,box('RS slider',(sign*.086,0,.004),(.012,.135,.015),'titan',.002),
           box('RS pad',(sign*.078,0,.003),(.0036,.057,.006),'black',.0005))
    attach(b,box('Load ledge',(sign*.075,0,-.0031),(.017,.118,.006),'steel',.001),
           box('Load rail',(sign*.11,0,-.0031),(.054,.121,.006),'brass',.001),
           box('RS lifter',(sign*.138,0,.012),(.014,.117,.035),'alu',.002))
    for y in (-.049,.049):
        attach(a,cyl('Clamp screw',(sign*.087,y,-.0047),.004,.003,'brass',Z,0,8))
        attach(mount,cyl('Load guide',(sign*.14,y,.025),.007,.028,'black'))
    # Replace an overlapping carriage flange at either runner by a narrower shoulder.
O['Reticle carriage'].scale.x=.978
pattern=detail.field_pattern(mask=True)
pattern.parent=substrate
pattern.location.z=-.000021
for sign in (-1,1):
    for i in range(37):
        box('RS code',(RX+sign*.202,SY+.021*(i-18),RZ+.0487),(.012,.0025 if i%5 else .0055,.0008),'seal',0)
    attach(mount,box('RS optical reader',(sign*.161,0,.044),(.016,.046,.013),'frame',.002))

# Motion-independent chucks with real holes for pins on the B table.
holes=[(.039*cos(A*i/3),.039*sin(A*i/3)) for i in range(3)]
pins=rig('Lift B',parent=stages['B'])
layer('41 · 接触 / Contact hardware')
for u,v in holes:
    attach(pins,cyl('Stage pin',(u,v,-TH-.025),.0035,.046,'bright',Z,.00035),
           cyl('Pin tip',(u,v,-TH-.001),.0041,.002,'brass',Z,.00015))
    for q in [O['Airlock bed']]+[p for p in stages['B'].children if p.name.startswith(('Burl plate','Chuck B','Ceramic carrier B','Fine positioner B'))]:
        # The lock uses a blind stem well, the stage a through-bore.
        pos,r=((AIR+u,SY+v,LIFT-.057),.0054) if q.name=='Airlock bed' else ((ME+u,SY+v,WZ-.05),.0046)
        cut=cyl('Drill',pos,r,.125,'steel',Z,0,24)
        if q.data.users>1:q.data=q.data.copy()
        mod=q.modifiers.new('Lift clearance','BOOLEAN')
        q.modifiers.move(len(q.modifiers)-1,0)
        mod.object=cut
        mod.operation='DIFFERENCE'
        with bpy.context.temp_override(active_object=q,object=q):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cut,do_unlink=True)
for k,parent in stages.items():
    detail.table_readout(parent)
    for j in range(3):
        attach(parent,ring('Edge scale',(0,0,-.00117),.154,.158,.0006,'Gold ID' if k=='B' else 'Blue ID',Z,48,sweep=1.75,start=A*j/3))
    attach(parent,box('WT bezel',(0,-.194,-.017),(.114,.022,.004),'seal',.001),
           label('WT  '+k,(0,-.194,-.0146),.016,'ivory',Z,q=Quaternion((1,0,0,0)),th=.0001))
    for sign in [-1,1]:
        attach(parent,box('Metrology mark',(sign*.196,0,-.018),(.009,.071,.002),'black',.0005))
        for i in range(13):
            attach(parent,box('Encoder line',(sign*.196,.005*(i-6),-.0169),(.007 if i%3==0 else .004,.00065,.00013),'cyan',0))
lockpins=rig('Lift lock')
for x,y in holes:
    attach(lockpins,cyl('Load lock pin',(x,y,-TH-.039),.004,.074,'bright',Z,.00025),
           cyl('Lock tip',(x,y,-TH-.001),.0049,.002,'brass',Z,.00025))
    ring('Stem bushing',(AIR+x,SY+y,LIFT-.056),.0053,.013,.017,'brass')
# Valve blade travels in the channel between two separate guide plates.
doors=[]
for side,name in [(-1,'Outer'),(1,'Inner')]:
    x=AIR+side*.263
    d=rig(name+' slit',(x,SY,LIFT))
    doors.append(d)
    attach(d,box('Blade '+name,(0,0,0),(.013,.398,.108),'Blade',.003),
           box('Valve insert '+name,(side*.007,0,0),(.001,.368,.079),'steel',.0005),
           box('Valve trim '+name,(0,-.199,0),(.013,.003,.091),'Gold ID',0))
    # The moving gate needs clearance to the jambs. A fixed seating lip
    # closes the perimeter on its chamber side without entering the stroke.
    for j in (-1,1):
        box('LL · jamb seal '+name,(x-side*.008,SY+j*.196,LIFT),(.003,.010,.108),'seal',0)
        box('LL · sill seal '+name,(x-side*.008,SY,LIFT+j*.052),(.003,.382,.004),'seal',0)
        attach(d,cyl('Plunger',(0,.167*j,.118),.008,.128,'bright'))
        box('Guide block',(x+j*.026,SY,LIFT+.127),(.032,.538,.146),'alu',.009)
        box('Seal runner',(x+j*.011,SY,LIFT+.126),(.003,.425,.143),'brass',.001)
        for r in (-1,1):
            cyl('Retainer boss',(x+j*.026,SY+r*.206,LIFT+.206),.013,.012,'titan',Z,.001,8)
    for j in (-1,1):
        # Slot faces are cut open along the viewer side, with visible edge guides.
        box('Valve race',(x+.032*j,SY-.247,LIFT),(.017,.018,.115),'titan')
        box('Status block',(x+.019*j,SY-.281,LIFT-.093),(.03,.016,.041),'black')
    box('Valve LED',(x,SY-.291,LIFT-.093),(.034,.006,.009),'mint')
    box('Travel gauge',(x,SY-.281,LIFT+.12),(.064,.012,.117),'frame')
    for j in range(6):box('Travel tick',(x-.017,SY-.289,LIFT+.074+.018*j),(.016,.004,.003),'brass')
    attach(d,box('Stem flag',(0,-.293,.063),(.018,.009,.009),'mint'))
# The exposed header, pump coupling and pressure bellows orient the cutaway.
box('Lock lintel',(AIR,SY+.215,LIFT+.117),(.442,.092,.114),'alu',.0004)
back=O['Pump wall']
back.location=V((AIR,SY+.251,LIFT-.00125))
back.dimensions=(.441,.033,.1225)
bar('Vent line',(AIR-.156,SY+.125,LIFT+.18),(AIR+.163,SY+.125,LIFT+.18),.013,'cu')
for k in [-1,1]:
    bar('Vent flange',(AIR+.158*k,SY+.125,LIFT+.18),(AIR+.158*k,SY+.20,LIFT+.16),.019,'titan')
    cyl('Vent valve',(AIR+.107*k,SY+.125,LIFT+.18),.026,.046,'steel',X)
    studs((AIR+.158*k,SY+.223,LIFT+.17403),Z,.035,6,.006)
butterfly=detail.pump_port(rig)
# Instrument on pump front.
gauge=V((AIR,SY-.226,.773))
cyl('Dial',gauge,.086,.083,'titan',-Y)
cyl('Gauge face',gauge-Y*.043,.078,.005,'seal',-Y)
for j in range(31):
    ang=(-.8+1.6*j/30)*pi
    box('Division',gauge+V((sin(ang)*.065,-.046,cos(ang)*.065)),(.002,.002,.013 if j%5==0 else .007),'cyan',0,Quaternion(Y,ang))
needle=rig('Pressure',gauge-Y*.05)
attach(needle,box('Needle',(0,0,.03),(.005,.002,.060),'Gold ID',.001),cyl('Hub',(0,0,0),.009,.009,'brass',Y))
for j in range(3):
    x=AIR+(j-1)*.12
    cyl('Pump isolator',(x,SY-.197,.369),.024,.06,'seal')
pump=rig('Inlet drive',(AIR,SY-.171,.916))
attach(pump,cyl('Pump cam',(0,0,0),.045,.049,'brass',Y),box('Cam indicator',(0,-.027,0),(.07,.005,.014),'seal'))
bar('Pump shaft',(AIR,SY-.116,.916),(AIR,SY-.167,.916),.025,'steel')
# Entering track's shuttle is a small rotating vacuum chuck on a guided carriage.
layer('42 · 轨道与机械臂 / In-line')
track=rig('Track XZ')
truck=rig('Track X')
spin=rig('Prealign theta',parent=track)
attach(spin,cyl('Rotary nest',(0,0,-.009-TH),.044,.018,'seal',Z,.001),
    ring('Pre-align face',(0,0,-.01-TH),.044,.047,.015,'brass'),
    cyl('Pre spindle',(0,0,-.025-TH),.031,.014,'steel'))
attach(track,box('Track slider',(0,0,-.04-TH),(.121,.111,.016),'titan',.004))
# Replace a thick threshold by a slotted sill where the trolley crosses it.
for o in list(s.objects):
    if o.name.startswith(('Track sill','Track surround')) and o.location.z<LIFT-.08 and abs(o.location.y-SY)<.35:
        if o.name.startswith('Track sill'): bpy.data.objects.remove(o,do_unlink=True)
for sign in [-1,1]:
    y=SY+sign*.086
    box('Shuttle rail',(-.088,y,LIFT-.045),(.824,.017,.024),'steel')
    box('Shuttle insert',(-.088,y,LIFT-.032),(.81,.006,.003),'brass')
    box('Track guard',(-.24,SY+sign*.195,LIFT-.053),(.424,.027,.091),'slate')
    for j in range(7):
        cyl('Track screw',(-.43+j*.058,SY+sign*.195,LIFT-.006),.006,.005,'alu',Z,0,8)
    attach(track,box('Linear slide',(0,sign*.063,-.04-TH),(.11,.015,.011),'brass'))
    attach(truck,box('Moving carriage',(0,sign*.074,-.045),(.117,.007,.024),'titan',.001))
    for xx in [-.038,.038]:
        attach(truck,cyl('Shuttle wheel',(xx,sign*.086,-.024),.008,.014,'titan',Y,.001),
               box('Truck cheek',(xx,sign*.074,-.032),(.018,.007,.024),'alu'))
    box('Track leg',(-.388,SY+sign*.133,.513),(.076,.06,1.026),'titan')
box('Track base',(-.222,SY,LIFT-.107),(.461,.439,.026),'steel')
for x in (-.378,.20):
    box('Rail cross slide',(x,SY,LIFT-.077),(.067,.204,.038),'frame')
# Edge/notch gauge on the outside of the carrier.
box('Align head',(.239,SY+.163,LIFT+.053),(.071,.045,.049),'titan')
box('Align stand',(.239,SY+.185,LIFT+.024),(.05,.023,.087),'steel')
cyl('Edge lens',(.239,SY+.14915,LIFT+.028),.012,.008,'ruby')
arms=[]
for tag,x in [('AIR',.858),('VAC',2.58)]:
    a=rig(tag+' joint 1',(x,.1,.963))
    b=rig(tag+' joint 2',(.364,0,.064),a)
    c=rig(tag+' wrist',(.376,0,LIFT-.963-.064-.007),b)
    arms.append((a,b,c))
    for i,(p,length) in enumerate(((a,.364),(b,.376))):
        detail.bearing(p,(.094,.070)[i])
        rad=(.094,.070)[i]
        h=.107-.016*i
        attach(p,cyl('Axis '+tag,(0,0,0),rad,.078,'alu',Z,.007,48),
            cyl('Bearing '+tag,(0,0,.041),rad-.013,.011,'titan'),
            ring('Hub scale',(0,0,.047),rad-.033,rad-.029,.002,'brass'),
            box(tag+' arm '+str(i+1),(length*.5,0,0),(length,h,.051),'ivory',.021),
            box('Spine',(length*.5,0,.025),(length-.15,.045,.006),'slate'),
            cyl('Riser',(length,0,.022),.048-i*.007,.077,'steel'))
        for j in range(6):
            attach(p,cyl('Torx',((rad-.023)*cos(j*A/6),(rad-.023)*sin(j*A/6),.048),.004,.003,'bright',Z,0,6))
        for sign in (-1,1):
            attach(p,box('Inlay',(length*.5,sign*h/2,0),(.095,.002,.014),'blue',.001),
                   box('Line',(length*.53,sign*.013,.029),(.147,.004,.002),'brass'))
    attach(c,cyl('Blade bearing',(0,0,-.036),.046,.061,'alu'),
        cyl('Blade stack',(0,0,-.006),.041,.011,'titan'),
        box(tag+' neck',(.112,0,0),(.25,.056,.010),'titan',.004),
        box(tag+' yoke',(.234,0,0),(.047,.161,.010),'steel',.004),
        box('Fork insert',(.114,0,.005),(.152,.015,.001),'brass',.0003))
    for h in (-1,1):
        attach(c,box(tag+' tine',(.372,.067*h,0),(.289,.024,.009),'Bearing',.004),
               box('Fork lead',(.382,.067*h,.0046),(.137,.003,.0002),'slate',0))
        for dx in (-.079,.074):
            attach(c,cyl(tag+' contact',(BLADE+dx,h*.067,.0053625),.010,.001725,'black',Z,.0003),
                   ring('Pad lip',(BLADE+dx,h*.067,.005),.0099,.011,.0008,'brass'))
    attach(c,label(tag+'  /  300',(.10,-.018,.0051),.013,'ivory',Z,q=Quaternion((1,0,0,0)),th=.0001))

# Persistent wafer identities, edge codes and physical latent-image geometry.
layer('43 · 晶圆 / W17 + W16')
w17=rig('W17')
w16=rig('W16',parent=stages['A'])
def wafer(w,code,colour,start):
    attach(w,detail.notched(code),
        ring('ID rim '+code,(0,0,.00004),.147,.14875,.00008,colour,Z,256),
        ring('ID sector '+code,(0,0,.00011),.138,.147,.00015,colour,Z,26,sweep=.51,start=-pi/2-.255),
        label(code,(0,-.133,.00012),.010,colour,Z,q=Quaternion((1,0,0,0)),th=.00005))
    for j in range(9):
        ang=-pi/2+.034*(j+10)
        attach(w,box('Bit '+code,(.144*cos(ang),.144*sin(ang),.00012),(.007,.002 if j%3 else .0035,.00013),colour,0,Quaternion(Z,ang)))
    for i,x in enumerate((-.073,.073)):
        for dim in [(.006,.0008,.0001),(.0008,.006,.0001)]:
            attach(w,box('Fiducial '+code,(x,-.015,.00012),dim,'bright',0))
    # A display plane traverses a hidden 0.28 mm band around the surface.
    # The XY layout stays fixed. Its minute slope exposes each row in order.
    slope=.008
    for j,(x,y) in enumerate(GRID):
        sign=(-1)**j
        patch=rig(code+' field %02d'%(j+1),(x,y,0),w)
        model=detail.field_pattern(band=j*7//N)
        model.parent=patch
        model.rotation_euler.x=sign*atan(slope)
        model.scale.y=sqrt(1+slope*slope)
        t=start+OFF[j]+RAMP
        times=[t,t+ON]+[u for _,u in EDIT if t<u<t+ON]
        key(patch,'location',[(frame(u),(x,y,slope*(VSCAN*(u-t)-FIELD[1]/2))) for u in sorted(times)])
wafer(w17,'W17','Gold ID',SECOND)
wafer(w16,'W16','Blue ID',FIRST)
# Animated symbols, local actuators and a sectioned pressure gauge.
layer('44 · 计量 / Slit & metrology')
sense=rig('Z probes',(ME,SY,WZ))
def valid_level_times(x):
    # A complete 5.5 mm display footprint must lie in the useful 149 mm radius.
    # Determine the entry/exit times on each table's physical trajectory.
    for table_id,a,b in [(1,26.05,30.98),(0,SECOND,END)]:
        def on(t):
            u,v,_=table(t)[table_id]
            return hypot(u-ME-x,v-SY)<=.149-.0055
        start=a
        prev=a
        state=on(a)
        for t in np.linspace(a,b,1+int((b-a)*100))[1:]:
            if on(t)!=state:
                lo,hi=prev,t
                for _ in range(20):
                    m=(lo+hi)/2
                    if on(m)==state:lo=m
                    else:hi=m
                if state:yield frame(start),frame(lo)
                else:start=hi
                state=not state
            prev=t
        if state:yield frame(start),frame(b)

for xx in (-.098,0,.098):
    head=rig('Level channel',(xx,0,0),sense)
    attach(head,cyl('Probe beam',(0,0,.032),.0016,.064,'scan',Z,0,16),
        ring('Probe footprint',(0,0,.00065),.004,.0055,.0002,'ruby'))
    switching(head,valid_level_times(xx))
switching(sense,[(frame(26.05),frame(30.98)),(frame(SECOND),frame(END))])
clamped=ring('Clamp live',(0,0,-.0011),.1603,.1645,.0013,'mint',Z,128)
clamped.parent=stages['B']
switching(clamped,[(frame(25.95),frame(END+2.9))])
edge=cyl('Notch probe',(.239,SY+.14915,LIFT+.016),.00024,.016,'ruby')
switching(edge,[(frame(7.14),frame(8.38))])
valve_spans=[(frame(a+k+RAMP),frame(a+k+RAMP+ON)) for a in [FIRST,SECOND] for k in OFF]
slit=detail.slit('Slit WT',(EX,SY,WZ+.00019),1,'Glow')
rss=detail.slit('Slit RS',(RX,SY,RZ-.00033),MAG,'Flux')
switching(slit,valve_spans)
switching(rss,valve_spans)
# Console job acknowledgement and docking cover actuation.
layer('45 · 操作 / Batch')
hmi=O['HMI WAFER'].location
detail.instrument(hmi)
for i in range(-4,5):
    for j in range(-4,5):
        if i*i+j*j>18:continue
        p=hmi+V((.087+i*.023,-.057,.083+j*.023))
        box('Unlit',p,(.019,.003,.019),'slate',0)
        q=box('Lot state',p-.002*Y,(.017,.002,.017),'mint',0)
        switching(q,[(frame(.21+(.16*i+.8)+.131*(j+4)),FRAMES+1)])
# Two sliders recessed behind the front reticle port.
for i in (1,2):
    x=(P[i]+P[i+1])/2
    for side in [-1,1]:
        q=box('Pod gripper',(x+.156*side,F+.101,SPLIT+.095),(.038,.262,.048),'steel')
        key(q,'location',[(sec(t),(x+side*(.156-.027*ease(t,.22,1.95)),q.location.y,q.location.z)) for t in np.linspace(0,2,30)])
    if i==1:
        box('Sealed pod',(x,F+.106,SPLIT+.161),(.22,.244,.16),'frame',.022)
        box('Sealed lid',(x,F+.106,SPLIT+.244),(.229,.254,.018),'alu',.007)
        box('Pod badge',(x,F-.017,SPLIT+.17),(.122,.009,.051),'brass',.002)
        label('R  04',(x,F-.022,SPLIT+.17),.032,'seal')
# Bake the shared clock. Dense frames at contacts and during shortened mask strokes.
tape=defaultdict(list)
def note(target,prop,f,v):
    tape[target,prop].append((f,v))
def sample(f,t):
    pos,angle,owner,heights,w=handling(t)
    xx,az,h,l,b=heights
    note(w17,'location',f,pos)
    note(w17,'rotation_euler',f,(0,0,angle))
    note(track,'location',f,(xx,SY,h))
    note(truck,'location',f,(xx,SY,LIFT))
    note(spin,'rotation_euler',f,(0,0,az))
    note(pins,'location',f,(0,0,b-WZ))
    note(lockpins,'location',f,(AIR,SY,l))
    for joints,cmd,px in zip(arms,w,(.858,2.58)):
        for o,r in zip(joints,ik(*cmd,px)):note(o,'rotation_euler',f,(0,0,r))
    outer,inner,p=gate(t)
    for o,activation in zip(doors,(outer,inner)):
        note(o,'location',f,(o.location.x,SY,LIFT+.122*activation))
    note(needle,'rotation_euler',f,(0,pi*1.6*(log(p/5)/log(101325/5)-.5),0))
    pump_angle=pi/2*pump_fraction(t)
    note(pump,'rotation_euler',f,(0,pump_angle,0))
    note(butterfly,'rotation_euler',f,(pump_angle,0,0))
    z,jaw,lug=reticle(t)
    reg=1-ease(t,3.17,3.88)
    note(substrate,'location',f,(.0048*reg,-.0056*reg,z))
    for sign,a,c in clamps:
        note(a,'location',f,(sign*jaw,0,0))
        note(c,'location',f,(sign*lug+.0048*reg,-.0056*reg,z))
    a,c,d,sc=table(t)
    for name,point in zip('AB',(a,c)):note(stages[name],'location',f,(*point[:2],WZ))
    note(mount,'location',f,(RX,SY+d,RZ))
# Blender merges nearby keys during FCurve.update. Keep each independent time
# at least 0.02 frames apart. Exact contact/edit/scan instants have priority.
samples=[(float(f),0) for f in np.arange(1,FRAMES+1.01,.5)]
samples.extend((sec(v),3) for v,_ in EDIT)
for a,b in ((8.28,15.3),(18.35,26.3),(END+2.87,END+19.55)):
    samples.extend((frame(t),0) for t in np.linspace(a,b,int(200*(b-a))))
for start in [FIRST,SECOND]:
    for k in OFF:
        for t in [*np.linspace(0,RAMP,11),*np.linspace(RAMP+ON,SPAN,11),*np.linspace(SPAN,SPAN+STEP,11)]:
            u=start+k+t
            samples.append((frame(u),2 if t in (RAMP,RAMP+ON) else 1))
samples.extend((frame(t),2) for t in EVENT)
times=[]
for f,priority in sorted(samples):
    if times and f-times[-1][0]<.02:
        if priority>times[-1][1]:times[-1]=(f,priority)
    else:times.append((f,priority))
for f,_ in times:sample(f,clock((f-1)/FPS))
for (o,prop),rows in tape.items():key(o,prop,rows)
# Optical traversal is measured in metres from the saved, reflected chief ray.
layer('46 · 光源 / True paths, enlarged markers')
nozzle=O['Nozzle.001']
q0=nozzle.location.copy()
# Launch to the upstream point, leaving room for the prepulse recoil.
delta=tin-q0-ax*kick(PRE)
b=SPEED**2-G*delta.z
flight=sqrt(2*delta.length_squared/(b+sqrt(b*b-G**2*delta.length_squared)))
v0=delta/flight+Z*(G*flight/2)
nozzle.rotation_quaternion=Z.rotation_difference(-v0.normalized())
def ballistic(u):
    t=u+flight
    return q0+v0*t-Z*(.5*G*t*t)
def ball(name,r,m,centre=(0,0,0)):
    profile=[(max(.000001,cos(pi*(i/32-.5)))*r,r*sin(pi*(i/32-.5))) for i in range(33)]
    return lathe(name,centre,ax,profile,m,48,closed=False)
# A live droplet, a second unhit droplet in the catcher and subsampled neighbours.
drop=ball('Sn / 025 um',.0000125,'bright')
release=SHOT-flight
ts=sorted({*np.linspace(release,SHOT,161),SHOT-4e-6,*np.linspace(SHOT-PRE,SHOT-PRE+RISE,8)})
key(drop,'location',[(frame(t),ballistic(t-SHOT)+ax*kick(t-SHOT+PRE)) for t in ts])
switching(drop,[(frame(release),frame(SHOT))])
for j in range(-216,216,6):
    t0=release+j/COUNTRATE
    t1=SHOT+j/COUNTRATE
    if j<0:
        if j%36!=0:continue
        t1+=flight
    part=ball('Flight / sampled Sn',.00125 if j else .0039,'Gold ID' if j else 'Mist')
    lo=max(clock(56),t0)
    hi=min(SHOT,t1)
    if lo>=hi:
        bpy.data.objects.remove(part,do_unlink=True)
        continue
    ts=sorted({*np.linspace(lo,hi,15),*[u for _,u in EDIT if lo<u<hi]})
    key(part,'location',[(frame(t),ballistic(t-SHOT-j/COUNTRATE)) for t in ts])
    switching(part,[(frame(lo),frame(hi))])
# Missed targets are diagnostics in this selected train, not a failure-rate estimate.
# The true-scale particle stays at the source. A distant 3D inset expands both
# position and radius by 1,000 so the micro view doesn't suffer z-fighting.
MAGNIFY=1000
inset=rig('1000x microscope',(6,0,10))
target=detail.sheet(inset,ax)
def relative(t):
    u=t-SHOT
    return ((v0-Z*G*flight)*u-Z*(.5*G*u*u)+ax*(kick(u+PRE)-kick(PRE)))*MAGNIFY
micro=[(float(f),clock((f-1)/FPS)) for f in np.arange(sec(60),sec(66.5)+.1,.25)]
key(target,'location',[(f,relative(t)) for f,t in micro])
key(target,'scale',[(sec(60)-1,(0,0,0)),(sec(60),(1,1,1)),(frame(SHOT),(1,1,1)),(frame(SHOT)+1,(0,0,0))])
# A six percent projected spray budget. The sheet gives up exactly that volume.
normal=Y.cross(ax).normalized()
for i in range(48):
    phi=A*i/48+.027*sin(i*5.31)
    axis=Y*cos(phi)+normal*sin(phi)
    satellite=ball('Rim shedding',.0125*(.06/48)**(1/3),'Liquid alloy')
    satellite.parent=inset
    steps=np.linspace(.52,1,26)
    radii=[];centres=[]
    for u in steps:
        t=SHOT-PRE+u*PRE
        radius=.0125*(1+5*(1.5*u-.5*u**3))
        rr=radius+(.033+.019*sin(7*phi)+.007*sin(13*phi))*((u-.52)/.48)**1.7
        dr=ax*(.014*sin(17*phi)*((u-.52)/.48)**2)
        centres.append((frame(t),relative(t)+axis*rr+dr))
        radii.append((frame(t),(ease(u,.52,1)**(1/3),)*3))
    centres.append((sec(69),centres[-1][1]+(centres[-1][1]-centres[-2][1])*(1.e-9/(PRE*(steps[-1]-steps[-2])))))
    key(satellite,'location',centres)
    key(satellite,'scale',radii+[(sec(69),(1,)*3),(sec(69)+1,(0,)*3)])
for j,t0 in enumerate((SHOT-PRE,SHOT)):
    r=.006 if not j else .056
    p=relative(t0)
    beam=lathe('Prepulse' if not j else 'Drive pulse',p,ax,[(r*1.87,-.42),(r,0)],'pump',72,closed=False)
    beam.parent=inset
    onset=sec(60.47) if not j else sec(65.83)
    final=frame(t0)
    key(beam,'location',[(onset,p-ax*.205),(final,p),(final+18,p)])
    key(beam,'scale',[(onset-1,(0,0,0)),(onset,(.1,.1,1)),(final,(1,1,1)),(final+18,(0,0,1))])
# Emission envelope expands from the surface facing the driver. No live
# material from the primary sheet is retained once the plasma is fully lit.
for i in range(72):
    u=2*pi*i/72
    d=Y*cos(u)+normal*sin(u)
    origin=d*(.045+.022*cos(7*u))
    p=ball('Plasma front',.007+.003*sin(3*u),'Glow' if i%3 else 'Mist')
    p.parent=inset
    key(p,'location',[(frame(SHOT),origin),(sec(69),origin+d*(.029+.017*sin(17*u))-ax*(.045+.032*cos(5*u)))])
    key(p,'scale',[(frame(SHOT),(0,0,0)),(sec(67.13),(1.35,)*3),(sec(69),(.64,)*3)])
flash=ball('Plasma core',.078,'Sn')
flash.parent=inset
key(flash,'location',[(frame(SHOT),(0,0,0)),(sec(69),-ax*.032)])
key(flash,'scale',[(frame(SHOT),(0,0,0)),(frame(SHOT)+1,(.96,.96,.063)),(sec(67.45),(1.11,1.11,.39)),(sec(69),(1.33,1.33,.82))])
spot=ball('Plasma symbol',.016,'Sn',tin)
switching(spot,[(sec(69),frame(GATE+ON))])
# Static guides remain dim, bright fronts follow path length. Widths exaggerated.
def paths(points,name,material,r,begin=None):
    run=0
    for i,(x,y) in enumerate(zip(points,points[1:])):
        length=(y-x).length
        ob=cyl(name+' %02d'%i,(0,0,0),r,length,material,y-x,0,18)
        for v in ob.data.vertices:
            if not ob.data.get('zero_end'):v.co.z+=length/2
        ob.data['zero_end']=True
        ob.location=x
        # A pulse-train envelope on the red transmission line and visible, slow fronts
        # on the selected UV pulse. No kilohertz strobing in the edit.
        if begin is None:
            t1=sec(53+run/opt['BTS_included_m']*2.6)
            t2=sec(53+(run+length)/opt['BTS_included_m']*2.6)
            end=sec(69)
        else:
            t1=frame(begin+run/C)
            t2=frame(begin+(run+length)/C)
            end=frame(GATE+ON)
        stops=[(1,(0,0,0)),(t1-.025,(0,0,0)),(t1,(1,1,0))]
        if begin is not None:
            stops.extend((sec(sec0),(1,1,((t-begin)*C-run)/length)) for sec0,t in EDIT if t1<sec(sec0)<t2)
        stops.append((t2,(1,1,1)))
        # A camera cut enters the wafer close-up after the leading pulse has arrived.
        # Reduce only the radial display scale. Keep the endpoint at the wafer
        # until the slit closes, even on the last fractional camera frame.
        if name=='EUV' and i==len(points)-2:
            stops.extend([(sec(78)-.025,(1,1,1)),(sec(78),(.11,.11,1))])
        stops.append((end,(0,0,0)))
        key(ob,'scale',stops)
        for curve in ob.animation_data.action.fcurves:
            curve.keyframe_points[-2].interpolation='CONSTANT'
            curve.update()
        run+=length
    # Keep a thin, time-averaged context ray only for the distant dual-stage shot.
paths(bts,'CO2','pump',.008)
paths(chief,'EUV','Flux',.0032,SHOT)
for j,path in enumerate(fan):paths(path,'Fan %d'%j,('Ultra','Flux','EUV')[j//12],.00099,SHOT)
for i,(x,y) in enumerate(zip(chief,chief[1:])):
    spine=bar('Exposure envelope',x,y,.0017,'Flux',0,12)
    switching(spine,[(max(a,sec(39)),min(b,sec(47))) for a,b in valve_spans if a<sec(47) and b>sec(39)])
# A sparse guide for the incoming field. The slit edges and the integrated
# local dose are the quantities of interest, not an unverified wavefront.
# The first, wider camera needs a thicker guide. Only the radius changes.
fan_keys=[(1,(0,0,0)),(sec(78),(2.7,2.7,1)),(frame(GATE+ON),(0,0,0))]
for a,b in valve_spans:
    if a>=sec(80):fan_keys.extend(((a,(1,1,1)),(b,(0,0,0))))
for k in range(-9,10,2):
    xx=EX+k*.00139
    beam=bar('Slit fan',(xx+(.0015*k),SY,chief[-2].z),(xx,SY,WZ+.00019),.000057,'Flux',0,8)
    key(beam,'scale',fan_keys,'CONSTANT')
# A continuous passage marker is interpolated at each true mirror crossing.
marker=ball('EUV wave front',.026,'Glow')
tot=0
knots=[(frame(SHOT),tin)]
for x,y in zip(chief,chief[1:]):
    dt=(y-x).length/C
    for u,t in EDIT:
        if tot<t-SHOT<tot+dt:knots.append((sec(u),x.lerp(y,(t-SHOT-tot)/dt)))
    tot+=dt
    knots.append((frame(SHOT+tot),y))
key(marker,'location',knots)
switching(marker,[(sec(69),frame(SHOT+tot))])
import hardware
hardware.assemble(layer,key,tin,ax,focus)
import mechanisms
mechanisms.build(layer,key)
from shots import SHOTS, view
layer('47 · 剖视 / Sections')
def section(name,select,spans):
    cursor=rig(name)
    for q in list(s.objects):
        if q.parent is None and q!=cursor and select(q,q.users_collection[0].name):
            q.parent=cursor
    switching(cursor,[(sec(a),sec(b)) for a,b in spans])
section('Enclosure',lambda q,c:(q.name.startswith('Track aperture') and q.location.z>LIFT) or c.startswith('49 ') or c in [SHELL,SKINS,COVERS,VESSEL,BTSCOVER,'45 · 操作 / Batch'],[(0,3.5)])
section('Cleanroom',lambda q,c:c==ROOM,[(0,5)])
section('Superstructure',lambda q,c:(c==CORE and not q.name.startswith(('Stage rear wall','Handling wall','Access boss','Observation port')) and not (q.name.startswith('Socket') and q.location.y>.75)) or c in [PODS,BASE,UTIL,SERV],[(0,5)])
section('Service deck',lambda q,c:c==BAYSLAB,[(53,56)])
section('Folded mirrors',lambda q,c:c in [OPTICS,ILLUM] or c.startswith(('18 ','55 ','57 ','58 ')),[(0,5),(39,47),(51,53),(72,78)])
# Cut the lid and its hardware together only during the transfer close-ups.
section('Pressure cover',lambda q,c:c.startswith('68 '),[(0,16),(23.25,27.125),(31,118),(123,127.5),(132,137)])
# Keep the head installed over W16 in the relay and projection wide shots.
section('Sensor head',lambda q,c:c==SENSORS or c.startswith(('54 ','59 ')),[(0,5),(39,47),(51,110)])
section('Stage rear',lambda q,c:c==STAGES and q.name.startswith(('Feed shoe','Feed arm','Feed riser')),[(0,5),(39,47)])
# Camera optics use the same calibrated transforms in the viewport and in the film.
layer('48 · 机位 / Camera')
cam=camera('Program',(0,-7,1),(4,0,1),49)
s.camera=cam
cam.data.passepartout_alpha=1
aux=camera('RS • synchronized insert',(RX,SY,RZ-.53),(RX,SY,RZ),49)
aux.rotation_quaternion=Quaternion(Y,pi)
# Optical inspection inside the actual through-bore. No removal of the valve or lining.
port=camera('LL • butterfly',(AIR,SY-.089,1.066),(AIR,SY-.089,.957),37)
port.rotation_quaternion=Quaternion((1,0,0,0))
def pose(sec0):
    p,d,w=view(sec0)
    diff=V(d).normalized()*w*cam.data.lens/36
    return V(p)+diff,(-diff).to_track_quat('-Z','Y')
positions=[]
for j,(start,tag,title,sub) in enumerate(SHOTS):
    end=SHOTS[j+1][0] if j+1<len(SHOTS) else DURATION
    s.timeline_markers.new('%02d '%(j+1)+title,frame=int(sec(start)))
    for f in [*np.arange(sec(start),sec(end),1.),sec(end)-.025]:
        p,r=pose((f-1)/FPS)
        positions.append((f,p,r))
for k,index in [('location',1),('rotation_quaternion',2)]:
    key(cam,k,[(a[0],a[index]) for a in positions])
s.frame_start=1
s.frame_end=FRAMES
s.render.resolution_x=3840
s.render.resolution_y=2160
s.render.resolution_percentage=100
s.render.fps=FPS
s.render.filepath='//render/'
s.render.engine='CYCLES'
s.cycles.samples=32
s.sync_mode='FRAME_DROP'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.camera=cam
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=12
            sp.clip_start=.001
            sp.shading.show_cavity=False
            sp.overlay.show_overlays=False
guide=bpy.data.texts.new('00 · 播放与剪辑')
guide.write('空格播放  /  24 fps  /  3264 帧  /  轨道侧进出  /  W17 金色  W16 青色\n'
'时间轴按工序加了标记。选中 40–48 集合中的控制对象，打开曲线编辑器查看动作。\n'
'47 集合仅负责镜头剖切。单独移动零件前请另存副本。字幕和掩模画中画在输出成片时合成。\n'
'微观插图放大 1000 倍，彩色光路、锡滴与潜像仅供理解。演示动作和压力均含假设。\n')
guide.use_fake_user=True
s.frame_set(1)
s.view_layers[0].update()
print('ANIMATION',len(s.objects),'objects',len(tape),'animated tracks',flight)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Scanner.blend'),compress=True)
