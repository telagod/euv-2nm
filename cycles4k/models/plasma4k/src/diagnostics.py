"""Synthetic side-view spectrometer along the central diameter."""
from radiation import *
def axis(J,K,d):
    # First traverse the back half from high radius to zero, then the front to the detector.
    tau=K*d
    front=np.cumsum(tau[::-1],axis=0)[::-1]-tau
    back=2*(front[0]+tau[0])-front-tau
    beta=np.divide(-np.expm1(-tau),tau,out=np.ones_like(tau),where=tau>1.e-12)
    return (J*d*beta*(np.exp(-front)+np.exp(-back))).sum(axis=0)
def run(work):
    fields=read(work/'hydro')[16:16+COUNT]
    cache=np.memmap(work/'light.bin',mode='r',shape=(COUNT,84,120,12),dtype='<f4')
    w=np.linspace(12.6,16.2,181)
    take=np.r_[np.arange(0,COUNT,4),COUNT-1]
    charge=[];profiles=[];thin=[];gated=[];peak=[]
    for i,x in enumerate(fields):
        J=cache[i,...,4:8].astype('d');K=cache[i,...,8:].astype('d')
        weight=(J@DW)*(np.arange(84)+.5)[:,None]
        charge.append(((weight/weight.sum()/x[...,0])[...,None]*x[...,5:]).sum((0,1)))
        gated.append((axis(J,K,5)@DW).sum()*5)
        peak.append((J@DW).sum()*50)
        if i in take:
            j,k=euv(x,w)
            profiles.append(axis(j,k,5).sum(axis=0)*5.)
            thin.append(j.sum(axis=(0,1))*50.)
        if i%80==0:print('spectrum',i,flush=True)
    np.savez_compressed(ROOT/'spectrum.npz',wavelength_nm=w,frame=take+1,
            observed=profiles,thin=thin,emissivity_weighted_ions=charge,band=gated,band_thin=peak)
if __name__=='__main__':
    import sys
    run(Path(sys.argv[1]))
