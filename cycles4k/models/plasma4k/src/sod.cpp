// The same hydro update as the tin simulation, with no laser or atomic source.
#define TEST_SOLVER
#include "solver.cpp"
int main(int argc,char** argv){
    if(argc!=2)throw runtime_error("output directory");
    for(double h:{10.,5.,2.5}){
        d=h;init();
        for(auto& a:u){a={};a[0]=1.;a[E]=1.5*mass;}
        flow();hydro(.025);
        for(auto& a:u){
            if(abs(a[0]-1)>1.e-12||abs(a[R])+abs(a[X])>1.e-12)
                throw runtime_error("constant cylindrical state");
        }
        for(int k=0;k<nx*nr;++k){
            State &a=u[k];a={};
            bool left=k%nx<nx/2;
            a[0]=left?1.:.125;
            a[E]=1.5*mass*(left?1.:.1);
        }
        double t=0.;
        while(t<90.){
            double dt=min(.41*d/flow(),90.-t);
            hydro(dt);t+=dt;
        }
        ofstream f(string(argv[1])+"/sod"+to_string(nx)+".txt");
        for(int i=0;i<nx;++i){
            auto g=primitive(u[i]);
            f<<setprecision(14)<<(i+.5)*d<<" "<<g.n<<" "<<g.P/mass<<" "<<g.u<<"\n";
            for(int j=1;j<nr;j++)
                if(abs(u[j*nx+i][0]-g.n)>1.e-10)throw runtime_error("not planar");
        }
        if(!f)throw runtime_error("Sod output");
    }
}
