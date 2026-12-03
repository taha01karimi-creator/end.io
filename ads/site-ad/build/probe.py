import os, struct, subprocess, wave, json
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); SR=8000
def load(p):
    w=os.path.join(HERE,"_p.wav")
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",p,"-vn","-ac","1","-ar",str(SR),w],check=True)
    with wave.open(w) as fh: raw=fh.readframes(fh.getnframes())
    os.remove(w); return struct.unpack("<%dh"%(len(raw)//2), raw)
def pear(a,b,off,n):
    sa=sb=saa=sbb=sab=0.0
    for i in range(n):
        x=a[off+i]; y=b[i]
        sa+=x; sb+=y; saa+=x*x; sbb+=y*y; sab+=x*y
    den=((n*saa-sa*sa)*(n*sbb-sb*sb))**0.5
    return (n*sab-sa*sb)/den if den else 0.0
clip=load(os.path.join(ROOT,"audio","s1.mp3")); n=min(len(clip),2*SR)
for name in ("mix.m4a","ad.mp4"):
    a=load(os.path.join(HERE,name))
    best=(-2,0)
    for off in range(int(0*SR), int(1.2*SR), 8):
        if off+n>len(a): break
        c=pear(a,clip,off,n)
        if c>best[0]: best=(c,off/SR)
    print(name,"best corr",round(best[0],3),"at",round(best[1],3),"s")
