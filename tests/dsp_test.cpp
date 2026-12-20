#include "Driftz.cpp"
#include <cstdio>
#include <cstdlib>
void check(bool ok,const char* name) {
    if(!ok) {std::fprintf(stderr,"FAIL %s\n",name);std::exit(1);}
}
int main() {
    Driftz fx;
    float l[512],r[512];
    float* io[]={l,r};
    mpc::ProcessContext c;
    c.inputs=io;c.outputs=io;c.numInputs=c.numOutputs=2;
    auto run=[&](int count,int signal,int* last=nullptr) {
        double energy=0;
        for(int k=0;k<count;) {
            int len=std::min(count-k,32+(k*7)%481);
            c.numFrames=len;
            for(int i=0;i<len;++i)
                l[i]=r[i]=signal==1?(i+k==0?.3f:0):signal==2?.27f*std::sin(.017f*(k+i)):0;
            fx.process(c);
            for(int i=0;i<len;++i) {
                check(std::isfinite(l[i]+r[i]) && std::abs(l[i])+std::abs(r[i])<16,"bounds");
                energy+=l[i]*l[i]+r[i]*r[i];
                if(last && std::abs(l[i])+std::abs(r[i])>.01f) *last=k+i;
            }
            k+=len;
        }
        return energy;
    };
    fx.set(Mix,100);fx.set(FB,0);fx.set(Drift,0);fx.set(Drive,0);fx.set(Blur,0);
    const float sec[]={2.5f,9.5f,22.f,2.5f,8.5f,11.5f};
    for(int j=0;j<6;++j) {
        fx.set(Engine,float(j));fx.prepare(44100,512);
        int last=-1;
        run(int((sec[j]+.1f)*44100),1,&last);
        std::printf("Mode %d last impulse %.5f s\n",j,last/44100.);
        check(std::abs(last/44100.-sec[j])<.001,"tap length");
    }
    fx.set(Time,12);fx.set(FB,90);fx.set(Blur,58);fx.set(Drift,72);
    for(int hz:{44100,48000,96000}) for(int j=0;j<12;++j) {
        fx.set(Engine,float(j));fx.set(Reverse,0);fx.prepare(hz,512);
        check(run(hz*3,2)>1,"forward wet");
        fx.set(Reverse,1);
        run(hz/4,2);
        check(run(hz*2,2)>1,"reverse wet");
        fx.set(Erase,!fx.getBool(Erase));run(hz/20,0);
        check(run(hz,0)<1e-9,"erase silence");
        fx.set(Record,0);fx.reset();
        check(run(hz,2)<1e-9,"record disabled");
        fx.set(Record,1);
    }
    std::puts("PASS 12 modes x 3 rates, reverse, erase, record, in-place variable blocks");
}
