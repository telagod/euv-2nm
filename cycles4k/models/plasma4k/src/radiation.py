"""Radiative postprocessor for the axisymmetric, charge-resolved Euler output.
Lengths µm inside the ray marcher. Angular source is per steradian.
"""
from pathlib import Path
import numpy as np
from atom import transitions, IP
from camera import COUNT
JEV=1.602176634e-19
HC=1239.841984
ROOT=Path(__file__).resolve().parents[1]
def read(path,dx=5):
    return np.memmap(str(path)+'.bin',dtype='<f4',mode='r').reshape(-1,round(420/dx),round(600/dx),22)
def xbar(w):
    def fit(m,l,r):
        return np.exp(-.5*((w-m)*np.where(w<m,l,r))**2)
    x=.362*fit(442.,.0624,.0374)+1.056*fit(599.8,.0264,.0323)-.065*fit(501.1,.049,.0382)
    y=.821*fit(568.8,.0213,.0247)+.286*fit(530.9,.0613,.0322)
    z=1.217*fit(437.,.0845,.0278)+.681*fit(459.,.0385,.0725)
    xyz=np.stack([x,y,z],axis=-1)
    return xyz@np.array([[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.204,1.057]]).T
def black(w,T):
    # Planck spectral radiance per nm.
    return 1.19104297e-16*1.e36/w**5/np.expm1(np.minimum(600.,HC/w/T))
# Optical transitions from NIST Handbook Sn I and II.
# q, air nm, Einstein A/ns^-1, lower & upper wavenumbers/cm^-1, gu
OPT=np.array([[0,452.4734,.026,17162.499,39257.053,3],
 [1,533.2339,.086,71493.275,90241.555,4],[1,556.191,.120,72377.450,90351.894,6],
 [1,558.8815,.085,71406.139,89294.052,6],[1,579.886,.081,72048.257,89288.248,8],
 [1,645.3542,.120,56886.365,72377.450,4],[1,684.4186,.066,56886.365,71493.275,2]])
def continuum(T,ne,Z2):
    return 1.426e-40*1.15*np.sqrt(T*11604.518)*ne*Z2*1.e48/(4*np.pi)
def ff_shape(w,t):
    return HC/(w*w*t)*np.exp(-HC/(w*t))
grid=np.geomspace(.05,3000.,2048)
waves=np.arange(380.,781.,5.)
rgb=(ff_shape(waves,grid[:,None])@xbar(waves))*5.
# Four-point Gauss quadrature for the 2%-wide in-band signal.
absc,weights=np.polynomial.legendre.leggauss(4)
EW=13.5+.135*absc
DW=weights*.135
LINES=transitions()

def state(x):
    data=x.astype('d')
    n,ne,T,vx,vr=data[...,:5].transpose(2,0,1)
    T=np.maximum(T,.05)
    pop=data[...,5:]
    Z2=pop@(np.arange(17.)**2)
    return n,ne,T,vx,vr,pop,continuum(T,ne,Z2)
def visible(x):
    n,ne,T,vx,vr,pop,ff=state(x)
    # CIE camera response to free-free continuum. Visible light transfer uses
    # scalar absorption at 550 nm; weak bound-bound contributions are thin.
    value=np.stack([np.interp(T,grid,y) for y in rgb.T],axis=-1)*ff[...,None]
    k=1.e-6*ff*ff_shape(550.,T)/black(550.,T)
    for q,w,A,el,eu,gu in OPT:
        # Statistical ground term, two-level quenching of thermal upper population.
        z=15. if q==0 else 6.
        C=80.1*ne/(gu*np.sqrt(T))
        upper=pop[...,int(q)]*(gu/z)*np.exp(-eu/(8065.544*T))*C/(C+A)
        power=upper*1.e33*A*HC/w*JEV/(4*np.pi)
        value+=power[...,None]*xbar(w)
    return np.dstack((np.maximum(value,0)*1.e-6,k))

def euv(x,waves=EW):
    n,ne,T,vx,vr,pop,ff=state(x)
    w=np.asarray(waves)
    T3=T[...,None]
    ff_j=ff[...,None]*ff_shape(w,T3)
    J=ff_j.copy();K=ff_j/black(w,T3)
    # Reduced free-bound closure. Recombination to ground, mean electron energy .7T.
    for q,ip in enumerate(IP):
        if ip>HC/w.min():break
        y=13.6057*(q+1)**2/T
        rr=ne*5.197e-5*(q+1)*np.sqrt(y)*(.4288+.5*np.log(y)+.469*y**(-1/3))
        en=HC/w
        fr=np.exp(-np.maximum(0.,en-ip)/(.7*T3))/(.7*T3)*(en>=ip)*(HC/w**2)
        J+=(pop[...,q+1]*rr)[...,None]*1.e33*JEV*en*fr/(4*np.pi)
    for q,w0,s,f,energy,A,C,sig in LINES:
        density=pop[...,int(q)]
        tau=sig*3.e19*density
        beta=np.divide(-np.expm1(-tau),tau,out=np.ones_like(tau),where=tau>0)
        down=C*ne/np.sqrt(T)
        up=3*down*np.exp(-energy/T)
        u=up/(A*beta+down+up)
        if np.min(abs(w-w0))>8*s:continue
        shape=np.exp(-.5*((w-w0)/s)**2)
        J+=(density*u)[...,None]*1.e33*(A*energy*JEV/(4*np.pi*s*np.sqrt(2*np.pi)))*shape
        K+=(density*(1.-4.*u/3.))[...,None]*(sig*1.e24)*shape
    # J in W m^-2 sr^-1 µm^-1 nm^-1 and optical depth per µm.
    return J*1.e-6,K*1.e-6

def project(J,K,dx):
    # Side view of concentric cylindrical shells. Exact half-chords, Beer transfer.
    r,x,ns=J.shape
    b=(np.arange(r)+.5)*dx
    half=np.sqrt(np.maximum((np.arange(r+1)[None,:]*dx)**2-b[:,None]**2,0.))
    path=np.diff(half,axis=1)
    out=np.zeros_like(J)
    for i in range(r-1,-1,-1):
        ds=path[:i+1,i,None,None]
        ext=K[i]
        alpha=-np.expm1(-ds*ext)
        out[:i+1]=out[:i+1]*(1.-alpha)+J[i]*np.divide(alpha,ext,
                out=np.broadcast_to(ds,alpha.shape).copy(),where=ext>1.e-20)
    for i in range(r):
        ds=path[:i+1,i,None,None]
        ext=K[i]
        alpha=-np.expm1(-ds*ext)
        out[:i+1]=out[:i+1]*(1.-alpha)+J[i]*np.divide(alpha,ext,
                out=np.broadcast_to(ds,alpha.shape).copy(),where=ext>1.e-20)
    return out

def preprocess(work):
    fields=read(work/'hydro')[16:16+COUNT]
    # Linear RGB source and opacity + four monochromatic transfer channels.
    cache=np.memmap(work/'light.bin',mode='w+',shape=(COUNT,84,120,12),dtype='<f4')
    metrics=[]
    for i,x in enumerate(fields):
        v=visible(x)
        j,k=euv(x)
        for b in (j,k,v):
            assert np.isfinite(b).all() and b.min()>=0
        cache[i]=np.dstack((v,j,k))
        J=j@DW
        weights=np.arange(84)[:,None]+.5
        n,ne,T,vx,vr,pop,ff=state(x)
        y=J*weights/np.sum(J*weights)
        metrics.append([i+1,-20+i*.125,(v[:,:,:3].mean(axis=2)*weights).sum(),np.sum(J*weights),
                        np.sum(ne*y),np.sum(T*y),np.sum(ne/n*y),np.sum(vx*y),
                        np.sum((np.arange(120)+.5)*5*y),np.sum(weights*5*y)])
        if i%60==0:print('light',i,flush=True)
    np.savetxt(ROOT/'moments.csv',metrics,delimiter=',',fmt='%.10g',comments='',
        header='frame,t_ns,vis_sum,euv_sum,ne24,temperature_eV,Zbar,vx_kms,x_um,r_um')
    cache.flush()
if __name__=='__main__':
    import sys
    preprocess(Path(sys.argv[1]))
