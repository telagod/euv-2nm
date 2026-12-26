"""Physical seconds, metres and pascals. Piecewise-linear edit clock in seconds."""
from math import pi, sin, cos, sqrt, exp, atan2, hypot
from bisect import bisect_right
from layout import ME, EX, SY, LIFT, WZ, FIELD, AIR, MAG

FPS=24
TH=.000775
PICK=.249
BLADE=.415
# Neighbouring grid sites in concentric square rings, inner field first.
def cells():
    w,h=FIELD
    for k in range(3):
        group=[(i,j) for i in range(-k,k+1) for j in range(-k,k+1)
            if max(abs(i),abs(j))==k and hypot((abs(i)+.5)*w,(abs(j)+.5)*h)<=.149]
        for i,j in sorted(group,key=lambda p:atan2(p[1],p[0])%(2*pi)):
            yield i*w,j*h
    # Visit each outer crescent on the same pass instead of crossing the wafer.
    wing=[(3,-2),(4,-2),(4,-1),(5,0),(4,0),(3,-1),(3,0),(3,1),(4,1),(4,2),(3,2)]
    for sign in (1,-1):
        for i,j in wing: yield i*w*sign,j*h*sign
        for i in range(3,-4,-1): yield i*w*sign,3*h*sign
GRID=list(cells())
N=len(GRID)
VSCAN=.30
SLIT=.002
RAMP=.034
ON=(FIELD[1]+SLIT)/VSCAN
SPAN=ON+2*RAMP
HALF=(FIELD[1]+SLIT+VSCAN*RAMP)/2
STEP=.186
# All moves to adjacent fields use the same time including settling.
OFF=[i*(SPAN+STEP) for i in range(N)]
LENGTH=OFF[-1]+SPAN
SECOND=34.
FIRST=30.32-LENGTH
END=SECOND+LENGTH
GATE=SECOND+RAMP
SHOT=GATE+.048
G=9.80665
SPEED=70.
PRE=2e-6
RECOIL=18.0          # illustrative net kick along the driver
RISE=60.e-9          # smooth acceleration by the prepulse
DOSE=30.             # mJ/cm² at an unobscured point
ABSORB=4.e6          # 1/m
THICK=30.e-9         # example resist layer
COUNTRATE=50000.
CENTRE=SECOND+OFF[2]+RAMP+ON/2
def fluence(t):
    return DOSE*sat(.5+(t-CENTRE)*VSCAN/SLIT)

def kick(dt):
    if dt<=0:return 0.
    if dt>=RISE:return RECOIL*(dt-.5*RISE)
    return .5*RECOIL*(dt-RISE*sin(pi*dt/RISE)/pi)
C=299792458.
# The pre-pulse arrives 2 us before the centre of one selected pulse.
# Flight time is measured separately from the saved nozzle pose.
EDIT=[(0,0),(3,1.9),(5,3.1),(9,6),(13,8.4),(16,10),(20,13.15),
      (23,14.5),(27.5,19.3),(31,21.65),(35,24.1),(39,26),(43,28.35),
      (47,31),(51,33.2),(53,GATE+.002),(56,SHOT-.00430),
      (60,SHOT-4e-6),(61.25,SHOT-PRE),(66.5,SHOT),(69,SHOT+1e-9),
      (72,SHOT+4.5e-9),(75,SHOT+20e-9),(78,SHOT+40e-9),
      (80,SECOND+OFF[1]),(87,SECOND+OFF[1]+SPAN),(90,SECOND+OFF[2]),
      (92,CENTRE-.004),(96,CENTRE+.004),(98,SECOND+OFF[2]+SPAN),
      (110,END+.55),(114,END+2.95),(118,END+5.05),(123,END+9.64),
      (127.5,END+13.35),(132,END+17.65),(136,END+19.65)]
DURATION=EDIT[-1][0]
FRAMES=DURATION*FPS
def clock(x,inverse=False):
    i=int(inverse)
    k=max(0,min(len(EDIT)-2,bisect_right([p[i] for p in EDIT],x)-1))
    a,b=EDIT[k:k+2]
    return a[1-i]+(x-a[i])*(b[1-i]-a[1-i])/(b[i]-a[i])
def frame(t):
    return 1+FPS*clock(t,True)
def sat(u):
    return max(0.,min(1.,u))
def ease(t,a,b):
    x=sat((t-a)/(b-a))
    return x*x*x*(10+x*(-15+6*x))
def curve(t,path):
    for (a,p),(b,q) in zip(path,path[1:]):
        if t<b:
            return p+(q-p)*ease(t,a,b)
    return path[-1][1]

def stroke(t):
    # Integral of a half-cosine velocity ramp; no acceleration steps.
    if t<0: return -HALF
    if t>SPAN: return HALF
    if t>RAMP+ON: return -stroke(SPAN-t)
    if t>=RAMP: return VSCAN*(t-RAMP-ON*.5)
    u=t/RAMP
    return -HALF+.5*VSCAN*RAMP*(u-sin(pi*u)/pi)

def scan(t,start):
    a=t-start
    k=max(0,bisect_right(OFF,a)-1)
    f=a-OFF[k]
    side=(-1)**k
    x,y=GRID[k]
    z=stroke(f)*side
    if k+1<N and f>SPAN:
        b,c=GRID[k+1]
        u=ease(a,OFF[k]+SPAN,OFF[k+1])
        x+=(b-x)*u
        y+=(c-y)*u
    power=RAMP<=f<RAMP+ON
    done=k+int(f>=RAMP+ON)
    u=ease(a,-.52,0)-ease(a,LENGTH,LENGTH+.50)
    return (-x*u,(z-y)*u,-z*u*MAG,power,k,done)
# Stop at the plane of each fork hand-off before the carrier pulls away.
def change(t,center):
    return .5*(ease(t,center-.2,center)+ease(t,center,center+.2))

def table(t):
    swap=ease(t,31,33.2)-ease(t,END+.55,END+2.75)
    mid=(ME+EX)*.5
    spread=.5*(EX-ME)*cos(pi*swap)
    dy=.385*sin(pi*swap)
    a=scan(t,FIRST)
    b=scan(t,SECOND)
    def sample(s):
        # Three level passes with a cross-axis shift, then a pair of alignment marks.
        px=curve(s,[(0,0),(.55,-.043),(1.35,-.043),(1.8,.044),(2.65,.044),
                    (3.1,0),(3.82,0),(4.14,-.073),(4.65,.073),(4.96,0)])
        py=curve(s,[(0,0),(.55,-.107),(1.35,.107),(1.8,.107),(2.65,-.107),
                    (3.1,-.107),(3.82,.107),(4.14,.015),(4.65,.015),(4.96,0)])
        return px,py
    u,v=sample(t-26)
    x,y=sample((t-SECOND)/LENGTH*4.96)
    return ((mid+spread+a[0]+x,SY+dy+a[1]+y,0),
            (mid-spread+b[0]+u,SY-dy+b[1]+v,0),a[2]+b[2],a if t<31 else b)

# Round the independently measured chamber volume (vessel.py) to a litre.
LOCK_VOLUME_L=41.
PUMP_L_S=164.        # at the chamber, not a nominal pump rating
VENT_RATE=4.          # separate equalization assumption, per second
OPEN=(14.96,15.10)
CLOSE=(18.68,18.815)
def pump_fraction(t):
    return ease(t,*OPEN)-ease(t,*CLOSE)
def effective_time(t):
    def integral(a,b):
        u=sat((t-a)/(b-a))
        return max(0,t-b)+(b-a)*u**4*(2.5-3*u+u*u)
    return integral(*OPEN)-integral(*CLOSE)
def gate(t):
    v=t-END
    outer=ease(t,8.6,9.1)-ease(t,14.50,14.95)+ease(v,12.9,13.35)-ease(v,17.35,17.8)
    inner=ease(t,18.85,19.3)-ease(t,21.7,22.15)+ease(v,6.05,6.5)-ease(v,9.64,10.09)
    # Lumped ideal gas, effective aperture follows the valve motion.
    high,low=101325.,5.
    p=low+(high-low)*exp(-effective_time(t)*(PUMP_L_S/LOCK_VOLUME_L))
    if t>=CLOSE[1]: p=low
    if v>10.12: p=high-(high-low)*exp(-(v-10.12)*VENT_RATE)
    if v>12.86: p=high
    return outer,inner,p

def wrists(t):
    # Exact reverse legs on return. The blade stays horizontal throughout.
    v=t-END
    if t<40:
        ax=curve(t,[(0,.858),(8.94,.858),(9.55,.664),(10,.664),(10.55,.858),
            (12.2,.858),(13.15,1.305),(13.60,1.305),(14.45,.858)])
        ay=curve(t,[(0,-pi/2),(8.3,-pi/2),(8.94,-pi),(10.55,-pi),(12.2,0),(14.45,0),(15.2,-pi/2)])
        bx=curve(t,[(0,2.72),(19.3,2.72),(20.25,2.135),(20.65,2.135),(21.65,2.72),
            (23.3,2.72),(24.1,ME-BLADE),(24.5,ME-BLADE),(25.3,2.72)])
        by=curve(t,[(0,-pi/2),(18.4,-pi/2),(19.24,-pi),(21.65,-pi),(23.3,0),(25.3,0),(26.1,-pi/2)])
    else:
        ax=curve(v,[(0,.858),(13.35,.858),(14.2,1.305),(14.6,1.305),(15.45,.858),
              (17.1,.858),(17.65,.664),(18.05,.664),(18.6,.858)])
        ay=curve(v,[(0,-pi/2),(12.55,-pi/2),(13.32,0),(15.45,0),(17.1,-pi),(18.6,-pi),(19.45,-pi/2)])
        bx=curve(v,[(0,2.72),(3.65,2.72),(4.45,ME-BLADE),(4.85,ME-BLADE),(5.65,2.72),
             (7.3,2.72),(8.25,2.135),(8.65,2.135),(9.6,2.72)])
        by=curve(v,[(0,-pi/2),(2.93,-pi/2),(3.64,0),(5.65,0),(7.3,-pi),(9.6,-pi),(10.32,-pi/2)])
    return (ax,ay),(bx,by)

def handling(t):
    v=t-END
    # Heights refer to wafer TOP when carried by each nest.
    x=curve(t,[(0,-.40),(6,-.40),(7.14,PICK),(END+18.62,PICK),(END+19.65,-.40)])
    az=-1.13*(1-ease(t,7.17,8.27))
    rail=LIFT+.008-.016*change(t,9.75)+.016*change(v,17.85)
    lock=LIFT-.008+.016*(change(t,13.35)-change(t,20.45)+change(v,8.45)-change(v,14.4))
    pins=curve(t,[(0,WZ-.003),(22.34,WZ-.003),(23.2,LIFT-.008),(24.1,LIFT-.008),
           (24.3,LIFT),(24.5,LIFT+.008),(25.30,LIFT+.008),(25.94,WZ),(26,WZ),(26.15,WZ-.003),
           (END+2.78,WZ-.003),(END+2.94,WZ),(END+3.59,LIFT+.008),
           (END+4.45,LIFT+.008),(END+4.65,LIFT),(END+4.85,LIFT-.008),(END+5.71,LIFT-.008),(END+6.27,WZ-.003)])
    arms=wrists(t)
    def blade(k):
        w,a=arms[k]
        return (w+cos(a)*BLADE,SY+sin(a)*BLADE,LIFT),a+(1+k)*pi,('AIR','VAC')[k]
    if t<9.75 or v>=17.85: result=(x,SY,rail),az,'TRACK'
    elif t<13.35 or v>=14.4: result=blade(0)
    elif t<20.45 or v>=8.45: result=(AIR,SY,lock),pi,'LOCK'
    elif t<24.3 or v>=4.65: result=blade(1)
    elif t<25.94 or v>=2.94: result=(ME,SY,pins),2*pi,'PIN'
    else: result=(*table(t)[1][:2],WZ),2*pi,'ESC'
    pos,angle,support=result
    # Unwrap at the roller pickup, never rotate the wafer at an ownership change.
    return pos,angle,support,(x,az,rail,lock,pins),arms

def ik(x,angle,px):
    dx,dy=x-px,SY-.1
    l,m=.364,.376
    d=hypot(dx,dy)
    assert abs(l-m)<d<l+m
    h=(l*l-m*m+d*d)/(2*d)
    a=atan2(dy,dx)+atan2(sqrt(l*l-h*h),h)
    b=atan2(dy-l*sin(a),dx-l*cos(a))
    if b>0: b-=2*pi
    return a,b-a,angle-b

def reticle(t):
    # Array of upper carry shoes accepts the arriving mask at the batch boundary.
    z=-.023*(1-ease(t,3.7,4.66))
    jaw=.010*(1-ease(t,4.67,5.2))
    lug=.029*ease(t,5.22,5.78)
    return z,jaw,lug

# Exact contacts and switching instants supplement the uniform animation samples.
EVENT=[*OPEN,*CLOSE,6,7.14,7.17,8.27,8.3,8.6,8.94,9.1,9.55,9.75,9.95,10,10.55,12.2,13.15,13.35,13.55,
       13.6,14.45,14.5,14.95,15,15.2,18.4,18.8,18.85,19.24,19.3,20.25,20.45,20.65,
       21.65,21.7,22.15,22.34,23.2,23.3,24.1,24.3,24.5,25.3,25.94,26,26.1,26.15,31,33.2]
EVENT += [END+s for s in (.5,.55,2.75,2.78,2.93,2.94,3.59,3.64,3.65,4.45,4.65,4.85,5.65,
          5.71,6.05,6.27,6.5,7.3,8.25,8.45,8.65,9.6,9.64,10.09,10.12,10.32,12.55,
          12.86,12.9,13.32,13.35,14.2,14.4,14.6,15.45,17.1,17.35,17.65,17.8,17.85,18.05,18.6,18.62,19.45,19.65)]
