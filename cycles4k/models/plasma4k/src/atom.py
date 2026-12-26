"""Reduced Sn collisional/radiative coefficients. Energies eV, times ns, n in 1e24/m³."""
from pathlib import Path
import numpy as np
# Successive thresholds: Kramida et al., NIST ASD v5.12.
IP=np.array([7.343918,14.63307,30.506,40.74,77.03,94.,112.9,135.,156.,184.,208.,232.,258.,282.,379.,407.])
EMPTY=np.array([2,1,2,1,10,9,8,7,6,5,4,3,2,1,6,5])
# Subshell weights. This approximation ignores excited configurations in the partition sum.
G=np.array([15,6,1,2,1,10,45,120,210,252,210,120,45,10,1,6,15])
# q, centroid / nm, array sigma / nm, effective absorption oscillator strength.
# 5..10: Scheers et al. Cowan moments, 11/12: interpolation model,
# 13: four groups informed by observed lines. 14,15: measured features.
arrays=np.array([
 (5,19.4,.6,.55),(6,17.1,.5,.58),(7,15.8,.7,.55),(7,15.1,.6,.29),
 (8,15.,.7,.58),(8,14.3,.7,.53),(9,14.4,.7,.68),(9,13.9,.6,.78),
 (10,13.9,.4,.84),(10,13.6,.5,.94),
 (11,13.58,.32,1.02),(11,13.48,.24,.94),
 (12,13.50,.23,1.10),(12,13.40,.21,.71),
 (13,13.137,.066,.19),(13,13.304,.072,.54),(13,13.415,.054,.37),(13,13.532,.058,.54),
 (14,13.344,.048,.48),(15,13.393,.055,.35)])
# Cumulative potential is part of each cell's conserved energy.
pot=np.r_[0.,np.cumsum(IP)]
grid=np.exp(np.linspace(np.log(.05),np.log(3000.),4097))
def rates(T):
    from scipy.special import exp1
    t=np.asarray(T)[...,None]
    u=IP/t
    # Maxwell-averaged Lotz ionization. Use scaled E1 at large argument.
    x=np.minimum(u,50.)
    v=np.where(u>50,(1-1/u+2/u**2-6/u**3)/u,np.exp(x)*exp1(x))
    C=4.5e-18*np.sqrt(8*1.602176634e-19/(np.pi*9.1093837e-31))*1.e15*EMPTY*v/(IP*np.sqrt(t))
    S=6.037e3*(G[1:]/G[:-1])*t**1.5
    z=np.arange(1.,17.)
    q=13.6057*z**2/t
    rr=5.197e-5*z*np.sqrt(q)*(.4288+.5*np.log(q)+.469*q**(-1/3))
    return C*np.exp(-u),C/S,rr

# Units: down in ns^-1 per 10^24 m^-3, A in ns^-1, sigma0 in m².
def transitions():
    q,w,s,f=arrays.T
    a=6.670e4*f/(3*w*w)
    sig0=2.654e-6*f*w*w*1.e-9/(np.sqrt(2*np.pi)*299792458*s)
    return np.stack([q,w,s,f,1239.841984/w,a,80.1*.055*f,sig0],axis=-1)

if __name__=='__main__':
    out=Path(__import__('sys').argv[1])
    out.mkdir(exist_ok=True,parents=True)
    np.column_stack(rates(grid)).astype('<f8').tofile(out/'rates.bin')
    np.savetxt(out/'potentials.txt',pot)
    np.savetxt(out/'lines.txt',transitions(),fmt=['%d']+['%.16e']*7)
