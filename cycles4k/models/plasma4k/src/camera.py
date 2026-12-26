from math import radians,sin,cos,sqrt,pi
import numpy as np
def s(x,a,b):
    u=max(0,min(1,(x-a)/(b-a)))
    return u*u*(3-2*u)
START=-20.
COUNT=480
def shot(f,recoil):
    t=START+(f-1)*.125
    a=radians(61-49*s(f,1,156)+36*s(f,222,480))
    b=radians(11-22*s(f,1,286)+9*s(f,296,480))
    eye=np.array([-sin(a)*cos(b),-cos(a)*cos(b),sin(b)])
    width=324+154*s(f,1,170)+71*s(f,185,289)-173*s(f,320,480)
    stage=np.array([recoil+.018*t,0.,-.07*t])
    focus=np.array([-12-57*s(f,12,172)+67*s(f,284,480),0.,0.])
    return eye,stage,focus,width
