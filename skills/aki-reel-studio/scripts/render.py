"""30 fps Reels. Frames and audio share the edit list. All job assets are local."""
import os, re, shutil, subprocess
from pathlib import Path
from contextlib import contextmanager
from media import asset, check, digest, load, probe, sheet, storage, write, ff
import argparse, bisect, wave, contextlib, tempfile
import numpy as np, cv2 as cv
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from functools import lru_cache
from fractions import Fraction

cv.setNumThreads(3)
RATE=48000
F=30
A=RATE//F
FONT=Path(__file__).resolve().parents[1]/'assets/Bricolage.ttf'
TRACKS={'main':'Instrumental-clean.wav','switchback':'Switchback.wav',
        'daylight':'Daylight.wav','undercurrent':'Undercurrent.wav','licensed':'Licensed.wav'}
def read_audio(file):
    return np.frombuffer(ff('-i',file,'-vn','-ar',RATE,'-ac',2,'-f','f32le','-'),np.float32).reshape(-1,2)
def rms_scale(x,db):
    return x*(10**(db/20)/max(.001,np.sqrt(np.mean(x*x))))
def fade(x,start,end):
    a=min(len(x)//2,round(start*RATE))
    b=min(len(x)//2,round(end*RATE))
    if a:x[:a]*=np.linspace(0,1,a)[:,None]
    if b:x[-b:]*=np.linspace(1,0,b)[:,None]
    return x

def music_bed(job, selection, samples):
    # Keep existing timelines bit-for-bit compatible. No streams or remote assets.
    if selection is True:selection={'track':'main'}
    check(isinstance(selection,dict) and set(selection)<={'track','start_seconds','level_db'},
          'Use true, false or a named local music selection')
    name=selection.get('track')
    check(isinstance(name,str) and (name=='main' or name in TRACKS),'Unknown music track')
    start=selection.get('start_seconds',0)
    level=selection.get('level_db',-33)
    check(type(start) in (int,float) and 0<=start<86400,'Check the music start in seconds')
    check(type(level) in (int,float) and -60<=level<=-25,'Keep music below the voice')
    path=asset(job,'audio/'+TRACKS[name])
    check(path.is_file(),f'Missing local music file {path.name}. Restore the selected WAV or select an available track.')
    offset=round(start*RATE)
    bed=read_audio(path)[offset:offset+samples]
    check(len(bed)==samples,'Music ends before the cut. Choose an earlier point or edit the supplied track to length.')
    return fade(rms_scale(bed,level),.075,.46)

def soundtrack(job,parts,cfg,dst):
    cache={}
    pieces=[]
    for source,l,r,host in parts:
        if source not in cache:cache[source]=read_audio(source)
        x=cache[source][l*A:r*A].copy()
        n=(r-l)*A
        check(len(x)>=n-2*A,'Insufficient audio for '+source.name)
        x=np.pad(x,((0,n-len(x)),(0,0)))
        pieces.append(fade(x,.005,.012) if host else fade(rms_scale(x,-19),.009,.023))
    mix=rms_scale(np.concatenate(pieces),-18)
    n=len(mix)
    if cfg.get('music') is not None and cfg.get('music') is not False:
        mix+=music_bed(job,cfg['music'],n)
    for t,name,db in cfg.get('effects',[]):
        check(name in ['Combined-sting','Click','Shutter','Metallic-swipe','Short-whoosh','Rising-sting'] and db<=-18,'Check cue')
        k=round(t*RATE)
        check(0<=k<n,'Effect outside cut')
        x=read_audio(asset(job,'audio/'+name+'.wav'))[:n-k]
        mix[k:k+len(x)]+=fade(rms_scale(x,db),.002,.03)
    mix=fade(.95*np.tanh(mix/.95),.006,.09)
    with wave.open(str(dst),'wb') as f:
        f.setparams((2,2,RATE,n,'NONE','not compressed'))
        f.writeframes((mix*32767).astype('<i2').tobytes())

@lru_cache(48)
def face(size):
    font=ImageFont.truetype(str(FONT),size)
    font.set_variation_by_axes([96,800,100])
    return font

@lru_cache(64)
def title(phrase):
    tokens=phrase.split()
    for size in range(99,48,-2):
        font=face(size)
        widths=[round(font.getlength(s.lstrip('*')))+(34 if s.startswith('*') else 0) for s in tokens]
        width=sum(widths)+round(.22*size)*(len(tokens)-1)
        if width<=896:break
    check(width<=896 and tokens,'Shorten the caption '+phrase)
    img=Image.new('RGBA',(width+48,190))
    ctx=ImageDraw.Draw(img)
    x=24
    for s,w in zip(tokens,widths):
        if s.startswith('*'):
            ctx.rounded_rectangle((x,95-size*.64,x+w,95+size*.64),radius=int(.21*size),fill='#7C52FE')
        ctx.text((x+w//2,95+round(.32*size)),s.lstrip('*'),font=font,fill='#FFFEFC',anchor='ms')
        x+=w+round(.22*size)
    back=Image.new('RGBA',img.size,(14,5,25))
    back.putalpha(img.getchannel('A').filter(ImageFilter.GaussianBlur(6)).point(lambda i:i*.75))
    back.alpha_composite(img)
    q=np.asarray(back)
    return q[:,:,2::-1],q[:,:,3:4].astype('f')/255
def caption(frame,phrase,y):
    ink,a=title(phrase)
    h,w=ink.shape[:2]
    l,t=515-w//2,int(y)-h//2
    roi=frame[t:t+h,l:l+w]
    roi[:]=ink*a+roi*(1-a)
@lru_cache(1)
def color():
    y,x=np.mgrid[:288,:162].astype('f')
    fall=.51-.17*np.exp(-((y-42)/54)**2)-.09*((x-76)/83)**2
    tint=fall[:,:,None]*np.float32([1.16,.82,.66])
    lut=np.stack([np.interp(np.arange(256),[0,20,32,54,75,105,143,178,209,235,255],z)
                  for z in [[7,14,19,47,73,109,148,187,215,234,248],[4,10,15,40,67,100,142,179,209,231,247],
                            [6,10,14,36,61,95,136,175,205,226,243]]],axis=-1)[None].astype('uint8')
    shadow=np.interp(np.arange(1920),[0,348,655,881,1110,1255,1475,1655,1810,1919],
                     [.735,.966,1,.975,.8,.55,.42,.22,.06,0]).astype('f')[:,None,None]
    return tint,lut,shadow
def portrait(img,file,center,under=None):
    m=cv.imread(str(file),0)
    check(m is not None and m.max()>80,'Check person matte '+file.name)
    m=cv.GaussianBlur(cv.erode(m,np.ones((3,3),np.uint8)),(13,13),2.2)
    tint,lut,shadow=color()
    img=cv.LUT(img,lut)
    x,y=center
    if under is not None:
        lift=np.float32([[.60,0,505-.6*x],[0,.60,1040-.6*y]])
        mask=cv.warpAffine(cv.resize(m,(1080,1920)),lift,(1080,1920)).astype('f')/255
        return cv.blendLinear(cv.warpAffine(img,lift,(1080,1920)),under,mask,1-mask)
    sm=cv.resize(img,(162,288),interpolation=cv.INTER_AREA).astype('f')
    w=1-cv.dilate(cv.resize(m,(162,288)),np.ones((5,5),np.uint8)).astype('f')/255
    blur=cv.GaussianBlur(np.dstack([sm*w[:,:,None],w]),(0,0),6.5)
    bg=blur[:,:,:3]/np.maximum(.0001,blur[:,:,3:4])*tint+np.float32([22,6,9])
    bg=cv.resize(bg.clip(0,255).astype('uint8'),(1080,1920))
    m=cv.resize(m,(1080,1920)).astype('f')/255
    z=1.17
    trans=np.float32([[z,0,np.clip(540-z*x,1080*(1-z),0)],[0,z,np.clip(205-z*y,-660,0)]])
    q=cv.warpAffine(cv.blendLinear(img,bg,m,1-m),trans,(1080,1920),borderMode=cv.BORDER_REPLICATE)
    return (q*shadow).astype('uint8')
def track(maskdir,a,b):
    from scipy.ndimage import median_filter, gaussian_filter1d
    rows=[]
    for i in range(a,b):
        mask=cv.imread(str(maskdir/f'{i}.png'),0)
        check(mask is not None,'Missing mask '+str(i))
        y,x=np.where(mask[:570,55:485]>175)
        sample=x[(y>y.min()+35)&(y<y.min()+101)]+55 if len(y) else []
        if len(sample)>100 and np.ptp(sample)>65:rows.append([np.median(sample)*2,y.min()*2])
        else:rows.append(rows[-1] if rows else [540,240])
    return gaussian_filter1d(median_filter(np.array(rows,dtype='f'),(5,1)),6,axis=0)
@contextmanager
def frames(src,start,end):
    cmd=['ffmpeg','-nostdin','-v','error','-ss',str(start/F),'-i',str(src),'-vf','fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1','-frames:v',str(end-start),'-pix_fmt','bgr24','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as p:
        try:
            def stream():
                for i in range(end-start):
                    b=p.stdout.read(1080*1920*3)
                    check(len(b)==1080*1920*3,f'Short video {src.name}, frame {start+i}')
                    yield np.frombuffer(b,dtype='uint8').reshape(1920,1080,3).copy()
            yield stream()
        finally:
            if p.poll() is None:p.terminate()
            p.stdout.close()

def parts(job,src,cfg):
    out=[]
    for x in cfg['keep_30fps']:
        if isinstance(x,dict):
            path=asset(job,x['clip'])
            l,r=x['frames']
            host=False
        else:l,r=x;path=src;host=True
        check(isinstance(l,int) and isinstance(r,int) and r>l>=0,'Check frame ranges')
        out.append((path,l,r,host))
    check(out,'Empty cut')
    return out
def masks(job,src,info,blocks):
    check((info['width'],info['height'],info['rotation'])==(1080,1920,0) and abs(float(Fraction(info['fps']))-30)<.01,
          'Normalize to upright 1080x1920 constant 30 fps before intake for Apple Vision.')
    maskdir=job/'work/masks'
    maskdir.mkdir(parents=True,exist_ok=True)
    needed={k for path,a,b,host in blocks if host for k in range(a,b) if not (maskdir/f'{k}.png').exists()}
    if needed:
        storage(job,130+len(needed)//24)
        write(job/'work/index.txt',' '.join(map(str,sorted(needed))))
        import sys
        check(sys.platform=='darwin' and shutil.which('swift'),
              'Supply masks or explicitly use a plain portrait edit without host_over')
        subprocess.run(['swift',Path(__file__).resolve().with_name('matte.swift'),src],cwd=job,check=True)
        check(all((maskdir/f'{k}.png').is_file() for k in needed),
              'Apple Vision returned an incomplete matte. Check source orientation and local decoder.')
    return maskdir

def render(job,name):
    info=load(job/'take.json')
    src=asset(job,info['path'])
    check(digest(src)==info['sha256'],'Changed original')
    cfg=load(job/'timeline.json')
    check(cfg.get('verified_words') is True and cfg.get('captions'),'Correct captions against spoken audio first')
    blocks=parts(job,src,cfg)
    count=sum(r-l for _,l,r,_ in blocks)
    check(re.fullmatch('[A-Za-z0-9_-]+',name),'Use a unique export name')
    out=job/(name+'.mp4')
    check(not (job/(name+'-QA.jpg')).exists(), 'Preserve older QA')
    check(not out.exists(),'Export already exists. Use a new version name.')
    storage(job,75+round(count/30*3.8))
    use_masks=cfg.get('portrait_mattes',False)
    check(use_masks or not cfg.get('host_over'),'Host cutout requires real masks')
    maskdir=masks(job,src,info,blocks) if use_masks else None
    check(len(set(k for k,_,_,_ in cfg['inserts']))==len(cfg['inserts']),'Duplicate insert')
    check(all(off>=0 for _,_,_,off in cfg['inserts']),'Negative insert offset')
    inserts={int(start):(int(stop),asset(job,file),int(offset)) for start,stop,file,offset in cfg['inserts']}
    prev=0
    for k in sorted(inserts):
        check(prev<=k<inserts[k][0]<=count and inserts[k][1].is_file(),'Overlapping or missing insert')
        prev=inserts[k][0]
    check(set(cfg.get('host_over',[])) <= set(inserts), 'Host overlay missing insert')
    cues=cfg['captions']
    check(all(a[1]<=b[0] for a,b in zip(cues,cues[1:])),'Overlapping captions')
    starts=[round(c[0]*F) for c in cues]
    check(starts==sorted(set(starts)) and starts[0]>=0 and starts[-1]<count,'Caption timing')
    for start,end,line,y in cues:
        check(0<=start<end<=count/F+.05 and 300<=y<=1500,'Caption bounds')
        check(not re.search(r'(?i)\bsh[i]p(?:s|ped|ping)?\b',line),'Change wording')
        title(line)
    with tempfile.TemporaryDirectory(dir=job) as tmp:
        sound=Path(tmp)/'mix.wav'
        dst=Path(tmp)/'render.mp4'
        soundtrack(job,blocks,cfg,sound)
        cmd=['ffmpeg','-nostdin','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','1080x1920','-r','30','-i','-','-i',str(sound),'-c:v','libx264','-threads','4','-crf','17','-preset','veryfast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-movflags','+faststart',str(dst)]
        i=0
        marks=[k/F for k in inserts]+[r/F for r,_,_ in inserts.values()]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc,contextlib.ExitStack() as stack:
            stop=0
            for source,a,b,host in blocks:
                marks.append(i/F)
                centers=track(maskdir,a,b) if host and use_masks else None
                with frames(source,a,b) as footage:
                    for raw,frame in enumerate(footage,a):
                        if i in inserts:
                            stop,insert_path,off=inserts[i]
                            split=i in cfg.get('host_over',[])
                            layer=stack.enter_context(frames(insert_path,off,off+stop-i))
                        if i<stop:
                            plate=next(layer)
                            frame=portrait(frame,maskdir/f'{raw}.png',centers[raw-a],plate) if split and host else plate
                        elif host and use_masks:frame=portrait(frame,maskdir/f'{raw}.png',centers[raw-a])
                        j=bisect.bisect_right(starts,i)-1
                        if j>=0 and i<round(cues[j][1]*F):caption(frame,*cues[j][2:])
                        enc.stdin.write(frame.tobytes())
                        i+=1
            enc.stdin.close()
            check(enc.wait()==0 and i==count,'Render failed')
        check(abs(probe(dst)['seconds']-count/F)<.09,'Duration mismatch')
        os.replace(dst,out)
    sheet(out,job/(name+'-QA.jpg'),marks)
    print(out)
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('job',type=Path)
    cli.add_argument('name')
    a=cli.parse_args()
    render(a.job.resolve(),a.name)
