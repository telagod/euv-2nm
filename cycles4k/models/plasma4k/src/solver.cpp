// Cylindrical finite-volume Euler + charge-resolved, non-equilibrium Sn.
// Coordinates µm and ns. n in 10^24 m^-3. Total energy eV per normalized volume.
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;
constexpr int Q=17, X=17, R=18, E=19, V=20;
constexpr double PI=3.141592653589793, mass=1.23035, EU=1.602176634e-13;
using State=array<double,V>;
struct Primitive { double n,ne,z2,u,v,P,c,U,T; };
struct Line { int q; double dE,A,C,sigma; };
struct Rates{double ci[16],tb[16],rr[16];};
vector<Line> lines;
Rates table[4097];
double pot[Q],d,eta=0.30,perIon=980,rateScale=1.,coolScale=1.;
int nx,nr;
vector<State> u,update;
vector<Primitive> gas;
struct Ledger{double nuclei=0,energy=0,lossMass=0,lossE=0,ff=0,rr=0,bb=0,ib=0,limited=0,charged=0;};
Ledger budget;
// The solid reservoir excludes the 3.34% of liquid already carried by satellites.
// Recoil speed is positive away from the laser. Grid x grows toward the laser.
const double initialTin=4.*PI/3.*pow(12.5,3)*6970./(118.71*1.6605390666e-27)*1.e-24*(1.-.03337419);
double recoil=0.,position=0.,impulse=0.,outMomentum=0.,outLab=0.,work=0.;

Primitive primitive(const State& a){
    double n=0,ne=0,z2=0,ion=0;
    for(int q=0;q<Q;++q){
        n+=a[q];ne+=q*a[q];z2+=q*q*a[q];ion+=a[q]*pot[q];
    }
    double vx=a[X]/n,vr=a[R]/n;
    double U=a[E]-ion-.5*mass*n*(vx*vx+vr*vr);
    if(!(U>0 && n>0))throw runtime_error("negative internal energy or density");
    double p=U*(2./3.);
    return {n,ne,z2,vx,vr,p,sqrt((5./3.)*p/(mass*n)),U,p/(ne+n)};
}
double vol(int j){return 2*PI*(j+.5)*d*d*d;}
double flow(){
    double maxv=0;
    for(int i=0;i<nx*nr;i++){
        Primitive g=gas[i]=primitive(u[i]);
        maxv=max(maxv,abs(g.u)+abs(g.v)+2*g.c);
    }
    return maxv;
}
void flux(int ia,int ib,int dir,double left,double right){
    // Local Lax-Friedrichs flux, integrated with exact radial face areas.
    const State &a=u[ia],&b=u[ib];
    const auto &l=gas[ia],&r=gas[ib];
    double vl=dir==X?l.u:l.v,vr=dir==X?r.u:r.v;
    double s=max(abs(vl)+l.c,abs(vr)+r.c);
    for(int k=0;k<V;k++){
        double F=(.5*(vl+s))*a[k]+(.5*(vr-s))*b[k];
        if(k==dir)F+=.5*(l.P+r.P)/mass;
        if(k==E)F+=.5*(l.P*vl+r.P*vr);
        update[ia][k]-=left*F;update[ib][k]+=right*F;
    }
}
void edge(int i,int dir,double weight,double volume){
    const auto& g=gas[i];
    double v=max(0.,dir==X?g.u:g.v);
    for(int k=0;k<V;k++)update[i][k]-=weight*v*u[i][k];
    update[i][dir]-=weight*g.P/mass;update[i][E]-=weight*g.P*v;
    budget.lossMass+=volume*weight*v*g.n;
    double px=v*u[i][X]+(dir==X?g.P/mass:0.);
    outMomentum+=volume*weight*(px-v*g.n*recoil);
    outLab+=volume*weight*(v*(u[i][E]+g.P+.5*mass*g.n*recoil*recoil)-mass*px*recoil);
    budget.lossE+=volume*weight*v*(u[i][E]+g.P);
}
void hydro(double dt){
    update=u;impulse=0.;
    for(int j=0;j<nr;j++)impulse+=vol(j)*(dt/d)*gas[j*nx].P/mass;
    double c=dt/d;
    for(int j=0;j<nr;++j){
        for(int i=0;i<nx;++i){
            int k=j*nx+i;
            if(i==0)update[k][X]+=c*gas[k].P/mass;
            if(i+1<nx)flux(k,k+1,X,c,c);
            else edge(k,X,c,vol(j));
            // Metric pressure source. A uniform motionless state stays motionless.
            update[k][R]+=c*gas[k].P/(mass*(j+.5));
            if(j+1<nr)flux(k,k+nx,R,c*(j+1)/(j+.5),c*(j+1)/(j+1.5));
            else edge(k,R,c*(j+1)/(j+.5),vol(j));
        }
    }
    u.swap(update);
}
double irradiance(double t,double r){
    double edge=.5*(1.+tanh((75.-r)/3.));
    return 4.e13*exp(-4*log(2.)*t*t/225.-2*r*r/40000.)*edge;
}
void laser(double t,double dt){
    // Applied energy is prescribed. Partition it between the already ablated gas
    // and the dense, unresolved skin. Flux reaching the wall powers fresh ions.
    for(int j=0;j<nr;j++){
        double r=(j+.5)*d;
        double beam=irradiance(t,r);
        double inp=beam*eta*dt/(1.602176634e-19*1e24*1.e3*d);
        if(inp<1.e-19)continue;
        // An unresolved ablation layer supplies ions in stationary charge balance
        // at ne = 1e25/m³. Its enthalpy and excess energy decrease in the wings.
        double power=cbrt(beam/4.e13);
        double v=1.+4.*power;
        double Ts=4.+28.*power;
        int kT=int(round((log(Ts)-log(.05))*(4096./log(60000.))));
        const Rates& b=table[kT];
        double sum=1.,ion=0.,ze=0.,pop[Q]={1.};
        for(int q=0;q<16;q++){
            pop[q+1]=pop[q]*b.ci[q]/(10.*b.tb[q]+b.rr[q]/rateScale);
            sum+=pop[q+1];ion+=pop[q+1]*pot[q+1];ze+=pop[q+1]*(q+1);
        }
        double base=ion/sum+.5*mass*v*v+1.5*(1.+ze/sum)*Ts;
        double count=inp/(base+perIon*power*power);
        double seed=count*base;
        double avail=inp-seed;
        // Inverse bremsstrahlung, restricted to underdense plasma.
        for(int i=nx-1;i>=0;i--){
            int k=j*nx+i;
            const auto& g=gas[k];
            if(g.ne<1.e-7)continue;
            double x=g.ne/9.922;
            if(x>=1)break;
            double nu=2.91e12*4*g.z2/pow(max(1.,g.T),1.5);
            double tau=nu/2.99792458e14*d*x/sqrt(1.-x);
            double gain=avail*(-expm1(-tau));
            u[k][E]+=gain;avail-=gain;
        }
        State &a=u[j*nx];
        for(int q=0;q<Q;q++)a[q]+=count*(pop[q]/sum);
        a[X]+=v*count;a[E]+=seed+avail;
        impulse+=vol(j)*count*v;
        budget.energy+=inp*vol(j);budget.nuclei+=count*vol(j);
        budget.ib+=(inp-seed-avail)*vol(j);
    }
}
void accelerate(double dt){
    double remaining=initialTin-budget.nuclei;
    if(!(remaining>0))throw runtime_error("target mass exhausted");
    double dv=impulse/remaining;
    for(int i=0;i<nx*nr;i++){
        double n=0;
        for(int q=0;q<Q;q++)n+=u[i][q];
        double dK=mass*dv*(u[i][X]+.5*n*dv);
        u[i][X]+=n*dv;
        u[i][E]+=dK;
        work+=dK*vol(i/nx);
    }
    position+=dt*(recoil+.5*dv);recoil+=dv;
}
void react(State& a,double dt,double volume){
    const auto g=primitive(a);
    if(g.n<1.e-8 || g.ne<1.e-10)return;
    double T=g.T,ne=g.ne;
    double xt=clamp((log(T)-log(.05))*(4096./log(60000.)),0.,4096.);
    int lo=min(4095,int(xt));double h=xt-lo;
    double up[Q]={},dn[Q]={},rr[Q]={};
    const Rates &b=table[lo],&e=table[lo+1];
    for(int q=0;q<16;q++){
        up[q]=dt*ne*rateScale*((1-h)*b.ci[q]+h*e.ci[q]);
        rr[q+1]=dt*ne*((1-h)*b.rr[q]+h*e.rr[q]);
        dn[q+1]=rr[q+1]+dt*ne*ne*rateScale*((1-h)*b.tb[q]+h*e.tb[q]);
    }
    // Thomas solve of the implicit birth/death M-matrix with frozen ne and T.
    double pop[Q],k[Q];
    for(int q=0;q<Q;q++){
        double lower=q?-up[q-1]:0.;
        double inv=1./(1.+up[q]+dn[q]-(q?lower*k[q-1]:0.));
        k[q]=q+1<Q?-dn[q+1]*inv:0.;
        pop[q]=(a[q]-(q?lower*pop[q-1]:0.))*inv;
    }
    for(int q=Q-2;q>=0;--q)pop[q]-=k[q]*pop[q+1];
    double ion=0,recomb=0,line=0;
    for(int q=0;q<Q;q++){
        ion+=pot[q]*(pop[q]-a[q]);
        if(q)recomb+=(pot[q]-pot[q-1]+.7*T)*rr[q]*pop[q];
    }
    double ff=dt*1.15*.0000959*ne*g.z2*sqrt(T);
    // Quasi-stationary upper manifolds; local escape length is 30 µm.
    double root=sqrt(T);
    for(auto l:lines){
        if(pop[l.q]<1.e-12*g.n)continue;
        double qdown=l.C*ne/root,qup=3.*qdown*exp(-l.dE/T);
        double tau=l.sigma*3.e19*pop[l.q];
        double beta=tau<1.e-6?1.:-expm1(-tau)/tau;
        double decay=l.A*beta;
        line+=dt*pop[l.q]*l.dE*qup*decay/(decay+qdown+qup);
    }
    line*=coolScale;
    double delta=ion+recomb+ff+line;
    // Positive thermal reservoir even at the initially discontinuous surface.
    double fac=delta>.82*g.U?.82*g.U/delta:1.;
    if(fac<1)budget.limited+=volume*g.n*dt;
    budget.charged+=volume*g.n*dt;
    for(int q=0;q<Q;q++){
        a[q]+=fac*(pop[q]-a[q]);
        if(!(a[q]>=0))throw runtime_error("charge population lost positivity");
    }
    a[E]-=fac*(ff+recomb+line);
    budget.ff+=volume*fac*ff;budget.rr+=volume*fac*recomb;budget.bb+=volume*fac*line;
}
void load(string path){
    ifstream file(path+"/rates.bin",ios::binary);
    if(!file.read(reinterpret_cast<char*>(table),sizeof(table)))throw runtime_error("rate table");
    ifstream p(path+"/potentials.txt");
    for(auto& ip:pot)if(!(p>>ip))throw runtime_error("threshold table");
    ifstream f(path+"/lines.txt");Line line;double w,s,osc;
    while(f>>line.q>>w>>s>>osc>>line.dE>>line.A>>line.C>>line.sigma)lines.push_back(line);
    if(lines.size()!=20)throw runtime_error("transition rows");
}
void init(){
    nx=int(round(600/d));nr=int(round(420/d));
    u.resize(nx*nr);gas.resize(nx*nr);update.resize(nx*nr);
    for(auto& a:u){a[4]=1.e-11;a[E]=a[4]*(pot[4]+7.5);}
}
void write_frame(ofstream &f){
    // All densities are linear and in 10^24 m^-3, including those for each charge state.
    for(auto &a:u){
        auto g=primitive(a);
        float z[22]={float(g.n),float(g.ne),float(g.T),float(g.u),float(g.v)};
        for(int q=0;q<Q;q++)z[5+q]=float(a[q]);
        f.write(reinterpret_cast<char*>(z),sizeof(z));
    }
    if(!f)throw runtime_error("failed to save fields");
}
array<double,3> inventory(){
    double n=0,e=0,px=0;
    for(int k=0;k<nx*nr;k++){
        double dv=vol(k/nx);n+=dv*primitive(u[k]).n;e+=dv*u[k][E];px+=dv*u[k][X];
    }
    return {n,e,px};
}
#ifndef TEST_SOLVER
int main(int argc,char** argv){
    if(argc!=9)throw runtime_error("tables output-prefix dx_um interval_ns eta extra_eV_at_peak ionScale lineScale");
    load(argv[1]);string out=argv[2];d=stod(argv[3]);double output=stod(argv[4]);
    eta=stod(argv[5]);perIon=stod(argv[6]);rateScale=stod(argv[7]);coolScale=stod(argv[8]);
    init();auto a=inventory();
    ofstream data(out+".bin",ios::binary),report(out+".csv");
    report<<setprecision(13)<<"ns,steps,nuclei,advected_nuclei,gas_J,advected_J,absorbed_J,IB_J,RR_J,FF_J,lines_J,mass_residual,lab_energy_residual,limiter_weighted,recoil_kms,shift_um,momentum_residual,lab_gas_J,lab_out_J,lab_target_J,frame_work_J\n";
    double t=-26;int steps=0;
    for(int frame=0;frame<=lround(72./output);frame++){
        double target=-22+frame*output;
        while(t<target-1.e-10){
            double speed=flow();
            double dt=min({.025,.41*d/speed,target-t});
            if(!(dt>=1.e-11))throw runtime_error("CFL");
            hydro(dt);
            laser(t+.5*dt,dt);
            accelerate(dt);
            for(int k=0;k<nx*nr;k++)react(u[k],dt,vol(k/nx));
            t+=dt;steps++;
        }
        write_frame(data);auto z=inventory();
        auto& b=budget;
        double m=initialTin-b.nuclei;
        double pResidual=(z[2]-recoil*z[0]+outMomentum-m*recoil)/(m*recoil);
        double labGas=z[1]+mass*recoil*(.5*recoil*z[0]-z[2]);
        double labTarget=.5*m*mass*recoil*recoil;
        report<<t<<','<<steps<<','<<z[0]*1.e6<<','<<b.lossMass*1.e6<<','<<z[1]*EU<<','<<b.lossE*EU<<','<<b.energy*EU<<','<<b.ib*EU<<','
              <<b.rr*EU<<','<<b.ff*EU<<','<<b.bb*EU<<','<<(z[0]+b.lossMass-a[0]-b.nuclei)/b.nuclei<<','
              <<(labGas+outLab+labTarget+b.ff+b.rr+b.bb-a[1]-b.energy)/b.energy<<','<<b.limited/b.charged
              <<','<<recoil<<','<<position<<','<<pResidual<<','<<labGas*EU<<','<<outLab*EU<<','<<labTarget*EU<<','<<work*EU<<'\n';
        if(frame%10==0){cout<<"t(ns) "<<t<<" steps "<<steps<<" budget "<<b.energy*EU<<endl;report.flush();}
    }
    if(!report)throw runtime_error("energy record");
}
#endif
