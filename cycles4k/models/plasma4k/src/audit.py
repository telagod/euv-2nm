"""Independent tests of the gas solver, charge conservation, energy and line transfer."""
from pathlib import Path
import json,sys
import numpy as np
from scipy.optimize import brentq
from radiation import ROOT,euv,EW,DW,read,project,COUNT
from diagnostics import axis
from atom import pot,rates
work=Path(sys.argv[1])
def shock():
    g=5/3;B=(g-1)/(g+1);a=np.sqrt(g)
    # Rarefaction to the left and a shock to the right. p/rho units choose m=1.
    def ul(p):return 2*a/(g-1)*(1-p**((g-1)/(2*g)))
    def ur(p):return (p-.1)*np.sqrt(2/((g+1)*.125)/(p+.1*B))
    p=brentq(lambda p:ul(p)-ur(p),.1,1)
    speed=np.sqrt(g*.1/.125)*np.sqrt((g+1)/(2*g)*p/.1+(g-1)/(2*g))
    post=.125*(p/.1+B)/(B*p/.1+1.)
    result=[]
    for nx in (60,120,240):
        x,n,_,_=np.loadtxt(work/('sod%d.txt'%nx)).T
        xi=(x-300)/90
        exact=np.select([xi<-a,xi<ur(p)-a*p**((g-1)/(2*g)),xi<ur(p),xi<speed],
          [1.,np.maximum(0,2/(g+1)-(g-1)/(g+1)*xi/a)**(2/(g-1)),p**(1/g),post],default=.125)
        loc=np.interp((.125+post)/2,n[::-1],x[::-1])
        result.append(dict(dx_um=600/nx,L1_mean=float(abs(n-exact).mean()),shock_um=loc))
    assert np.all(np.diff([r['L1_mean'] for r in result])<0)
    return dict(exact_shock_um=300+90*speed,steps=result)
def channels():
    # Exact isothermal cylinder solution for uniform j and kappa.
    j=np.full((60,2,4),2.5);k=np.full_like(j,.012)
    p=project(j,k,5.)[:,0,0]
    L=2*np.sqrt(300**2-((np.arange(60)+.5)*5)**2)
    residual=float(abs(p-2.5/.012*(-np.expm1(-.012*L))).max())
    assert residual<1.e-9
    return residual
def sensitivity(label,d):
    table=read(work/label,d)
    ratio=int((len(table)-1)/72)
    series=[]
    for x in table[::ratio]:
        j,k=euv(x)
        series.append(float((axis(j,k,d)@DW).sum()*d))
    data=np.genfromtxt(work/(label+'.csv'),delimiter=',',names=True)
    return dict(dx_um=d,signal_integral=float(np.trapezoid(series)),peak_ns=int(np.argmax(series)-22),
                end_recoil_kms=float(data['recoil_kms'][-1]),
                emitted_lines_mJ=float(data['lines_J'][-1]*1e3))
def fields():
    data=read(work/'hydro')
    truth=np.genfromtxt(ROOT/'energy.csv',delimiter=',',names=True)
    assert len(truth)==len(data)==577
    volume=(2*np.pi*(np.arange(84)+.5)*5**3)[:,None]
    m=nerr=qerr=Eerr=0
    for x,row in zip(data,truth):
        assert np.isfinite(x).all() and x[...,5:].min()>=0 and x[...,2].min()>0
        n,ne,T,vx,vr=x[...,:5].astype('d').transpose(2,0,1)
        pops=x[...,5:].astype('d')
        qerr=max(qerr,float(abs(ne-pops@np.arange(17.)).max()))
        nerr=max(nerr,float(abs(n-pops.sum(axis=2)).max()))
        m=max(m,abs((n*volume).sum()*1.e6/row['nuclei']-1))
        lab=1.5*(ne+n)*T+pops@pot+.5*1.23035*n*((vx-row['recoil_kms'])**2+vr**2)
        Eerr=max(Eerr,abs((volume*lab).sum()*1.602176634e-13/row['lab_gas_J']-1))
    errors={key:float(abs(truth[key]).max()) for key in
        ('mass_residual','momentum_residual','lab_energy_residual','limiter_weighted')}
    assert max(m,Eerr)<1.e-6 and max(errors.values())<2.e-5
    # Save small exact slices at key times. Reconstruct every frame with the solver.
    pick=np.arange(16,497,40)
    np.savez_compressed(ROOT/'fields.npz',time_ns=truth['ns'][pick],gas=data[pick])
    return dict(ledger=errors,charge_sum_abs_e24=qerr,ion_sum_abs_e24=nerr,nuclei_relative=m,
        recomputed_lab_energy_relative=Eerr,peak_radiation_cell_q16_fraction=float((data[176,:,:,21]/data[176,:,:,0]).max()))
def instrument():
    d=np.load(ROOT/'spectrum.npz')
    w=d['wavelength_nm']
    ref=np.loadtxt(ROOT/'tanaka_spectrum.csv',delimiter=',',skiprows=1)
    spectra=d['observed']
    peak=int(d['band'].argmax())
    # The independent reference is integrated over time. The last interval
    # is shorter than the others, so use the recorded spectral frame numbers.
    fluence=np.trapezoid(spectra,x=(d['frame']-1)*.125,axis=0)
    peak_spectrum=np.argmin(abs(d['frame']-(peak+1)))
    y=d['emissivity_weighted_ions'][peak]
    f=read(work/'hydro')[16+peak]
    j,k=euv(f);u=(axis(j,k,5)@DW).sum()
    a,b=np.polynomial.legendre.leggauss(32)
    j,k=euv(f,13.5+.135*a)
    ref32=(axis(j,k,5)@(.135*b)).sum()
    # Stationary charge balance under the independent conditions at the Tanaka profile maximum.
    C,B,R=rates(25.6)
    z=np.r_[1.,np.cumprod(C/(B*9.73+R))];z/=z.sum()
    P=np.genfromtxt(ROOT/'moments.csv',delimiter=',',names=True)
    return dict(peak_band_t=(peak-160)*.125,peak_visible_volume_ns=float(P['t_ns'][P['vis_sum'].argmax()]),
          peak_euv_volume_ns=float(P['t_ns'][P['euv_sum'].argmax()]),
          transmission_at_peak=float(d['band'][peak]/d['band_thin'][peak]),
          volume_weights_ions=list(y),charge_norm=float(abs(d['emissivity_weighted_ions'].sum(axis=1)-1).max()),
          spectra_peak_nm=float(w[spectra[peak_spectrum].argmax()]),
          spectra_peak_frame=int(d['frame'][peak_spectrum]),integrated_peak_nm=float(w[fluence.argmax()]),
          reference_peak_nm=float(ref[ref[:,1].argmax(),0]),
          stationary_Z_at_25p6eV_ne9p73=float(z@np.arange(17)),reference_Z=10.3,
          observed_gate_4_vs_32_relative=float(u/ref32-1))
if __name__=='__main__':
    report=dict(shock=shock(),isothermal_cylinder_absolute=channels(),fields=fields(),diagnostic=instrument())
    runs={}
    for name,dx in (('hydro',5),('dx7',7.5),('dx3',3.75),('abs24',5),('abs36',5),
                    ('ion50',5),('ion200',5),('cool50',5),('cool200',5)):
        runs[name]=sensitivity(name,dx)
        runs[name]['ratio']=runs[name]['signal_integral']/runs['hydro']['signal_integral']
        print(name,runs[name]['ratio'],flush=True)
    report['sensitivity']=runs
    (ROOT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
