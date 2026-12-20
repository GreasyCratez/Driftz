"""Original plucked motif through four Driftz programs. Render with the SDK simulator."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
import subprocess,os
os.chdir(Path(__file__).resolve().parents[1])
fs=44100
phrase=np.zeros((fs*8,2))
for start,midi,pan in [(0,45,.3),(.34,64,.6),(.51,71,.4),(.85,76,.7),(1.37,79,.25),(1.71,74,.63),(2.4,59,.39),(2.74,67,.58),(3.08,71,.5)]:
    t=np.arange(3*fs)/fs
    p=2*np.pi*t*440*2**((midi-69)/12)
    hit=(1-np.exp(-600*t))*np.exp(-2.4*t)*(.29*np.sin(p+.8*np.sin(2.002*p)*np.exp(-6*t))+.053*np.sin(3.001*p)*np.exp(-4*t))
    i=round(start*fs)
    phrase[i:i+len(t)]+=hit[:,None]*np.sqrt([1-pan,pan])
wavfile.write('build/phrase.wav',fs,(phrase*32767).astype('int16'))
clips=[phrase[:4*fs]]
for n in [0,2,3,5]:
    path='build/program%d.wav'%n
    subprocess.run(['../../.sdk-tools/host_sim.exe','build/native/driftz.dll','render','--program',str(n),'--input','build/phrase.wav','--seconds','8','--out',path],check=True,stdout=subprocess.DEVNULL)
    sr,x=wavfile.read(path)
    assert sr==fs and x.shape==phrase.shape
    x=x/32768.
    print(n,'peak',np.max(np.abs(x)),'tail RMS',np.mean(x[fs*4:]**2)**.5)
    clips.append(x)
for clip in clips:
    clip[-fs//2:]*=np.linspace(1,0,fs//2)[:,None]
audio=np.concatenate(clips)
wavfile.write('docs/Driftz-demo.wav',fs,(audio*28000/np.max(np.abs(audio))).astype('int16'))
