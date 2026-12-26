"""Binary thin-mask projection, sampled pupils, individual photon counts. SI constants."""
import numpy as np
PITCH=256              # wafer sampling window, nm
N=512
DX=PITCH/N
WL=13.5
NA=.33
D=30.                 # mJ/cm^2 at an unpatterned, clear site
ATT=.004              # nm^-1
THICK=30.             # nm
Q=6.62607015e-34*299792458/(WL*1e-9)
PHI=D*10e-18/Q
PABS=-np.expm1(-THICK*ATT)
DWELL=2/.30
# The reflective openings of one periodic test motif in wafer coordinates (nm).
SLOTS=((12,12,32,152),(12,180,32,244),
       (56,12,76,104),(76,84,120,104),(100,12,120,84),
       (144,12,164,104),(188,12,244,32),(188,56,244,76),
       (188,100,244,120),(56,128,164,148),(56,148,76,244),
       (100,172,120,244),(144,172,164,244),(188,148,208,244),
       (224,148,244,244))

def clear(x,y):
    a=False
    for l,b,r,t in SLOTS:a=a|((x>=l)&(x<r)&(y>=b)&(y<t))
    return a
def mask():
    y,x=np.indices((N,N))
    return clear((x+.5)*DX,(N-y-.5)*DX)
def abbe(m,z=0.,n=24):
    # Circular annulus, equal source powers. Sum intensities, not fields.
    M=np.fft.fft2(m)
    f=np.fft.fftfreq(N,DX)
    fc=NA/WL
    img=np.zeros_like(m,dtype=float)
    for i in range(n):
        a=(i+.5)*2*np.pi/n
        k2=(f[None,:]+.67*fc*np.cos(a))**2+(f[:,None]+.67*fc*np.sin(a))**2
        pupil=(k2<=fc**2)
        if z:
            pupil=pupil*np.exp(2j*np.pi*z*(np.sqrt(1/WL**2-np.minimum(k2,fc**2))-1/WL))
        img+=abs(np.fft.ifft2(M*pupil))**2/n
    return img

def events(im,seed=1709):
    # Rectangular gate. Independent marked Poisson processes, sorted by pulse.
    rng=np.random.default_rng(seed)
    pulses=np.arange(.010,DWELL,.020)    # ms
    count=rng.poisson(im*DX**2*PHI*PABS)
    pix=np.repeat(np.arange(N*N),count.ravel())
    j=np.sort(rng.integers(len(pulses),size=len(pix)))
    rng.shuffle(pix)
    y,x=np.divmod(pix,N)
    z=-np.log1p(-PABS*rng.random(len(j)))/ATT
    xyz=np.column_stack(((x+rng.random(len(j)))*DX,(N-y-rng.random(len(j)))*DX,z))
    return pulses,j,xyz,count

def tilt(fr):
    # Elevation measured as departure from plan view, in radians.
    x=np.clip((fr-1)/287,0,1)
    return np.deg2rad(68*np.sin(np.pi*x)**2),np.deg2rad(23*np.sin(np.pi*x)**2)
def local_ms(fr):
    return DWELL*min(1,max(0,(fr-1)/287))
