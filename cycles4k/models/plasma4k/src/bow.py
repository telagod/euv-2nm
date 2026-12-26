"""One-way pressure response of the liquid, with an exact zero-volume bending mode."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
import numpy as np
def mode():
    sample=np.load(ROOT/'sheet.npz')
    p=sample['xyz'].astype('d')
    tri=sample['tri']
    a,b,c=p[tri].transpose(1,0,2)
    area=np.cross(b-a,c-a)[:,0]/2
    # Projected signed areas are the derivatives of volume w.r.t. axial motion.
    w=np.bincount(tri.flatten(),np.repeat(area/3,3),minlength=len(p))
    measure=w*p[:,0]
    measure/=measure.sum()
    phi=1.-(p[:,1]**2+p[:,2]**2)/75**2
    # Compensate the tiny front/back quadrature mismatch of the triangular panels.
    phi-=p[:,0]*(w@phi)/(w@p[:,0])
    mean=measure@phi
    var=measure@((phi-mean)**2)
    assert abs(w@(phi-mean))<1.e-7
    return phi-mean,mean,var
def response(work):
    from radiation import read
    from scipy.integrate import cumulative_trapezoid
    ledger=np.genfromtxt(ROOT/'energy.csv',delimiter=',',names=True)
    t=ledger['ns']
    n,ne,T=read(work/'hydro')[:,:15,0,:3].astype('d').transpose(2,0,1)
    r=(np.arange(15)+.5)*5.
    shape,mean,var=mode()
    f=(n+ne)*T*r[None,:]
    total=np.gradient(ledger['recoil_kms'],t)
    # Project the resolved radial pressure profile onto the zero-mean mode.
    projection=(f@(1.-(r/75.)**2-mean))/f.sum(axis=1)
    acc=total*projection/var
    v=cumulative_trapezoid(acc,t,initial=0.)
    amp=cumulative_trapezoid(v,t,initial=0.)
    np.savetxt(ROOT/'bend.csv',np.array([t,amp,v,acc]).T,delimiter=',',header='t_ns,bow_um,speed_kms,accel',comments='')
    print('mean, variance, end, power correction',mean,var,amp[-1],var*v[-1]**2/ledger['recoil_kms'][-1]**2)
if __name__=='__main__':
    from pathlib import Path
    import sys
    response(Path(sys.argv[1]))
