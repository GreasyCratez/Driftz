// Driftz | GreasyCratez | MIT
// Stereo input -> record gate -> prime-spaced tapes -> moving playback heads
// -> damping + diffusion -> dynamics and saturation in the return -> width/mix/output.
// Only the audio thread touches the tapes. Erase forgets their valid range in O(1).
#include "mpc_plugin.h"
#include "gc_preset_report.h"
#include <atomic>
#include <algorithm>
#include <cmath>
#include <vector>

namespace {
enum { Out, In, Mix, FB, Engine, Time, Blur, Drift, Drive, Dynamics, HP, LP, Width, Reverse, Record, Erase, Count };
constexpr int capacity=447*9600;
float limit(float x) {
    // Unity through the quiet region, continuous slope at the knee.
    float a=std::abs(x);
    if(a<=.65f) return x;
    float d=a-.65f;
    return std::copysign(.65f+.35f*d/(.35f+d),x);
}
int prime(int n) {
    for(n|=1;;n-=2) {
        int j=3;
        while(j*j<=n && n%j) j+=2;
        if(j*j>n) return n;
    }
}
// Short allpasses spread the first reflections before the eight hall returns.
struct Diffuser {
    float data[4096]={};
    int pos=0,filled=0;
    float tick(float x,int n,float g) {
        float z=filled<n?0:data[pos];
        float y=z-g*x;
        data[pos]=x+g*y;
        if(++pos>=n) pos=0;
        if(filled<n) ++filled;
        return y;
    }
};
struct Head {
    int cursor=0;
    float phase=0, cycle=0, jitter[2]={}, hp=0, lp=0, delay=0;
    float read(const float* tape,int size,int pos,int valid,float d) const {
        d=mpc::clamp(d,2.f,float(size-2));
        int k=int(d);
        if(k>valid) return 0;
        int p=pos-k;
        if(p<0) p+=size;
        float prev=k<valid?tape[p?p-1:size-1]:0.f;
        return tape[p]+(d-k)*(prev-tape[p]);
    }
};
}
class Driftz :public mpc::Plugin {
    std::vector<float> tape;
    std::atomic<int> rate{44100};
    std::atomic<bool> pending{true};
    Head head[8];
    Diffuser ap[2][4];
    int bases[12][8]={};
    int valid=0,mode=0,erase=0;
    float fs=44100,fade=1,env=0,level=0,v[Count]={};
    uint32_t seed=12345;
    float noise() {
        seed=seed*1664525u+1013904223u;
        return (seed>>8)*(2.f/16777216.f)-1;
    }
    void clear(int m,int e) {
        for(auto& side:ap) for(auto& a:side) a.pos=a.filled=0;
        valid=0; mode=m; erase=e; env=level=0; seed=12345;
        for(int j=0;j<8;++j) {
            head[j]=Head{};
            head[j].phase=j*.113f;
            head[j].cycle=j*.117f;
        }
    }
    static mpc::PluginInfo makeInfo() {
        mpc::PluginInfo p;
        p.name="Driftz"; p.vendor="GreasyCratez"; p.uniqueId=MPC_FOURCC('G', 'F', 'e', 'M');
        p.version=100; p.isInstrument=false; p.numInputs=p.numOutputs=2;
        p.tailSamples=44100*120;
        return p;
    }
public:
    Driftz():mpc::Plugin(makeInfo()),tape(capacity) {
        using namespace mpc;
        addParam(floatParam("output","Output",-60,6,0,"dB",1)); // final trim
        addParam(floatParam("input","Input",-36,12,0,"dB",1)); // recording level
        addParam(floatParam("mix","Mix",0,100,40,"%",0)); // linear wet blend
        addParam(floatParam("feedback","Feedback",0,105,79,"%",0)); // regeneration
        addParam(choiceParam("engine","Engine",{"Duo 2.5","Duo 9.5","Duo 22","Quad 2.5","Quad 8.5","Quad 11.5","Hall I","Hall II","Hall III","Grain I","Grain II","Grain III"}));
        addParam(floatParam("time","Time",5,100,100,"%",0)); // scale tap positions
        addParam(floatParam("blur","Blur",0,100,32,"%",0)); // crossfeed / diffusion / scatter
        addParam(floatParam("drift","Drift",0,100,38,"%",0)); // independent wow and pan
        addParam(floatParam("drive","Drive",0,100,8,"%",0)); // nonlinear return
        addParam(floatParam("dynamics","Sup Comp",-100,100,0,"%",0)); // duck left, compress right
        addParam(choiceParam("hpf","HPF",{"Off","80 Hz","250 Hz","700 Hz"}));
        addParam(choiceParam("lpf","LPF",{"Off","8 kHz","4 kHz","1.6 kHz"}));
        addParam(floatParam("width","Width",0,150,100,"%",0)); // wet side gain
        addParam(boolParam("reverse","Reverse",false)); // overlapping backward heads
        addParam(boolParam("record","Record",true)); // disable new writes from input
        addParam(boolParam("erase","Erase",false)); // both edges clear
        addProgram("Pink Horizon",{0,0,40,79,0,100,32,38,8,0,0,0,100,0,1,0});
        addProgram("Long Division",{-1,0,45,91,2,100,18,15,4,-33,1,1,117,0,1,0});
        addProgram("Four Corners",{0,0,43,74,3,34,54,47,14,-18,1,1,120,0,1,0});
        addProgram("Rose Cathedral",{-2,0,46,94,7,85,88,27,3,12,1,1,128,0,1,0});
        addProgram("Glass Orchard",{-1,0,48,75,10,62,66,53,9,8,1,0,128,0,1,0});
        addProgram("Backscatter",{-2,0,51,84,11,43,82,70,22,-25,1,1,109,1,1,0});
        // Reference primes at 44.1 kHz. Retain their time ratios at other rates.
        const float seconds[]={2.5f,9.5f,22.f,2.5f,8.5f,11.5f,.083f,.181f,.397f,.24f,.92f,3.3f};
        const float ratio[]={.317f,.457f,.551f,.613f,.701f,.799f,.907f,1.f};
        for(int m=0;m<12;++m) {
            int n=lines(m);
            for(int j=0;j<n;++j)
                bases[m][j]=prime(int(44100*seconds[m]*ratio[7-(n-1-j)*(8/n)]));
        }
    }
    static int lines(int m) {return m<3?2:m<6?4:m<9?8:m==11?6:4;}
    void prepare(double hz,int) override {rate.store(int(mpc::clamp(hz,8000.,192000.))); reset();}
    void reset() override {pending.store(true);}
    void process(mpc::ProcessContext& c) override {
        float target[Count];
        for(int i=0;i<Count;++i) target[i]=get(i);
        int m=getInt(Engine),e=getBool(Erase);
        bool start=pending.exchange(false);
        if(start) {fs=float(rate.load()); clear(m,e); fade=1;}
        target[In]=std::pow(10.f,target[In]*.05f);
        target[Out]=std::pow(10.f,target[Out]*.05f);
        constexpr float highs[]={0,80,250,700},lows[]={0,8000,4000,1600};
        target[HP]=1-std::exp(-6.283185f*highs[getInt(HP)]/fs);
        target[LP]=getInt(LP)?1-std::exp(-6.283185f*lows[getInt(LP)]/fs):1;
        for(int k:{Mix,FB,Blur,Time,Drive,Drift,Dynamics,Width}) target[k]*=.01f;
        if(start) std::copy(target,target+Count,v);
        const float smooth=150/fs,step=250/fs;
        for(int i=0;i<c.numFrames;++i) {
            for(int k=0;k<Count;++k) v[k]+=smooth*(target[k]-v[k]);
            // Fade out before repartitioning the tape. Never sweep a buffer on reset.
            if(m!=mode || e!=erase) {
                fade-=step;
                if(fade<=0) {clear(m,e); fade=0;}
            } else fade=std::min(1.f,fade+step);
            int n=lines(mode),total=std::min(capacity,int(fs*44.7f));
            // The last Quad tape borrows 125 ms from each of its three neighbours.
            int stride=total/n-(n==4 && mode==5?total/358:0);
            bool hall=mode>=6 && mode<9,grain=mode>=9;
            float dry[2]={};
            for(int ch=0;ch<2;++ch) {
                float x=c.inputs && ch<c.numInputs && c.inputs[ch]?c.inputs[ch][i]:dry[0];
                dry[ch]=std::isfinite(x)?mpc::clamp(x,-8.f,8.f):0;
            }
            float input=v[In]*v[Record]*fade;
            float peak=input*std::max(std::abs(dry[0]),std::abs(dry[1]));
            env+=(peak-env)*(peak>env?700.f:3.f)/fs;
            float tap[8],sum=0,wet[2]={};
            for(int j=0;j<n;++j) {
                auto& h=head[j];
                const float* buf=tape.data()+stride*j;
                int size=j==n-1?total-stride*j:stride;
                int pos=h.cursor;
                h.phase+=(.051f+.02371f*j)/fs;
                if(h.phase>=1) h.phase-=1;
                float tri=4*std::abs(h.phase-.5f)-1;
                float wave=tri*(1.5f-.5f*tri*tri)*v[Drift];
                float desired=bases[mode][j]*(fs/44100.f)*v[Time];
                if(!h.delay) h.delay=desired;
                h.delay+=(desired-h.delay)*(14/fs);
                float d=h.delay*(1+wave*(hall?.009f:grain?.058f:.0014f));
                float x=0;
                if(!grain && v[Reverse]<.99999f) x=h.read(buf,size,pos,valid,d);
                if(grain || v[Reverse]>.00001f) {
                    // Two complementary cubic windows. Latch scatter only at a silent seam.
                    float span=grain?fs*(mode==9?.064f:mode==10?.161f:.343f):std::min(.72f*fs,d*.43f);
                    span=std::min(span,d*.8f);
                    float old=h.cycle;
                    h.cycle+=1.f/std::max(16.f,span);
                    if(h.cycle>=1) {h.cycle-=1;h.jitter[0]=noise();}
                    if(old<.5f && h.cycle>=.5f) h.jitter[1]=noise();
                    float t=h.cycle,u=t<.5f?t+.5f:t-.5f;
                    float w=1-std::abs(2*t-1); w=w*w*(3-2*w);
                    float wander=grain?d*v[Blur]*.50f:0;
                    float slope=span*(2*v[Reverse]+(grain?.026f*wave:0));
                    float centre=mpc::clamp(d,2.f+.5f*slope+wander,size-2.f-.5f*slope-wander);
                    float a=h.read(buf,size,pos,valid,centre+(t-.5f)*slope+wander*h.jitter[0]);
                    float b=h.read(buf,size,pos,valid,centre+(u-.5f)*slope+wander*h.jitter[1]);
                    x+=((b+(a-b)*w)-x)*(grain?1.f:v[Reverse]);
                }
                h.lp+=v[LP]*(x-h.lp);
                h.hp+=v[HP]*(h.lp-h.hp);
                if(target[HP]==0) h.hp*=1-smooth;
                tap[j]=h.lp-h.hp;
                sum+=tap[j];
                float pan=.19f*wave;
                wet[j&1]+=tap[j]*(1-pan);
                wet[1-(j&1)]+=tap[j]*pan;
            }
            float norm=n==2?1.f:n==4?.707107f:n==6?.57735f:.5f;
            float detector=peak+norm*std::max(std::abs(wet[0]),std::abs(wet[1]));
            level+=(detector-level)*(detector>level?480.f:5.f)/fs;
            float duck=1/(1+12*env*std::max(0.f,-v[Dynamics]));
            float comp=1+std::max(0.f,v[Dynamics])*(1.55f/(1+2.8f*level)-1);
            float send[2]={dry[0]*input,dry[1]*input};
            if(hall) {
                constexpr int lengths[2][4]={{151,359,613,991},{211,401,709,887}};
                for(int ch=0;ch<2;++ch)
                    for(int k=0;k<4;++k)
                        send[ch]=ap[ch][k].tick(send[ch],std::min(4096,int(lengths[ch][k]*fs/48000)),.44f+.26f*v[Blur]);
            }
            for(int j=0;j<n;++j) {
                // Householder reflection and permutation preserve energy in the hall.
                float cross=hall?2*sum/n-tap[(j+1)%n]:tap[(j+1)%n];
                float amt=hall?.93f+.07f*v[Blur]:v[Blur]*.74f;
                float ret=tap[j]+amt*(cross-tap[j]);
                float feed=(send[j&1]*.84f+send[1-(j&1)]*.16f)*norm;
                float z=feed+ret*v[FB]*duck;
                float drive=v[Drive]*3;
                int& cursor=head[j].cursor;
                tape[j*stride+cursor]=limit(z*(1+drive))/(1+drive);
                if(++cursor>=(j==n-1?total-stride*j:stride)) cursor=0;
            }
            if(valid<total) ++valid;
            float mid=.5f*(wet[0]+wet[1]),side=.5f*(wet[0]-wet[1])*v[Width];
            for(int ch=0;ch<std::min(2,c.numOutputs);++ch) {
                float y=(mid+(ch?-side:side))*norm*comp*fade;
                c.outputs[ch][i]=v[Out]*(dry[ch]+v[Mix]*(y-dry[ch]));
            }
        }
    }
};
GC_PLUGIN_ENTRY(Driftz)




