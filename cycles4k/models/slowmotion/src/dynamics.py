"""Time is ns in the source and ms at the scan. Lengths in um and mm respectively."""
from math import pi, sqrt, exp, erf, sin,cos,radians
import numpy as np

def smooth(t,a,b):
    x=np.clip((t-a)/(b-a),0.,1.)
    return x*x*(3-2*x)
def gaussian(t,width):
    return exp(-4*np.log(2)*(t/width)**2)
def fluence(t,w):
    return .5*(1+erf(2*sqrt(np.log(2))*t/w))
def time_sn(f):
    return float(np.interp(f,[1,73,145,313,577],[-410,-25,45,1970,2060]))
def displacement(t):
    sigma=10/2.354820045
    return t*fluence(t,10)+sigma/sqrt(2*pi)*gaussian(t,10)
def centre(t):
    return np.array([.018*displacement(t),0.,-.070*t-4.903325e-12*t*t])
def radius(t):
    x=min(1,displacement(t)/2000)
    return 12.5+62.5*(1.5*x-.5*x**3)
def view(t,f):
    # Slow orbit to reveal the sheet first, then resolve the illuminated side.
    ang=radians(27+26*smooth(f,55,229)-36*smooth(f,236,411)-8*smooth(f,412,576))
    tilt=radians(11-18*smooth(f,1,353))
    eye=np.array([-sin(ang)*cos(tilt),-cos(ang)*cos(tilt),sin(tilt)])
    aim=centre(t)+np.array([-48*smooth(f,302,501),0.,-10*(1-smooth(f,1,73))])
    width=(2*radius(t)*4.42-32*smooth(f,1,115))*(1-.36*smooth(f,145,246)) + 172*smooth(f,334,550)
    return eye,aim,width
def spray():
    rng=np.random.default_rng(61)
    a=np.array([j*2*pi/17-.026+rng.normal(0,.025) for j in range(17) for k in range(4)])
    t=rng.uniform(850,1760,len(a))
    r=rng.uniform(.37,1.48,len(a))
    v=rng.uniform(.027,.060,len(a))
    dx=rng.uniform(-.008,.006,len(a))
    return a,t,r,v,dx
A0,T0,R0,V0,DX=spray()
def fragments(t):
    dt=np.maximum(t-T0,0)
    rr=np.array([radius(q) for q in T0]) + dt*V0
    rr*=1+.052*(.7*np.sin(17*A0+.45)+.3*np.sin(11*A0-.83))
    p=np.column_stack((DX*dt,rr*np.cos(A0),rr*np.sin(A0)))
    return p,R0*smooth(t,T0,T0+112)
def liquid(t):
    # Relative dense liquid fraction after onset. Only a visual proxy above 2 us.
    return exp(-4.4*fluence(t-2000,15))
def source_clock(t):
    return gaussian(t,10),gaussian(t-2000,15)

RAMP=34.
SPEED=.30
ON=35/SPEED
SPAN=ON+2*RAMP
def scan(f):
    t=(f-1)/239*SPAN
    a=min(t,SPAN-t)
    s=min(a,RAMP)/RAMP
    y=-22.6+.5*SPEED*RAMP*(s-sin(pi*s)/pi)+SPEED*max(0,a-RAMP)
    return t,(y if t<=SPAN/2 else -y),SPEED*.5*(1-cos(pi*s))
