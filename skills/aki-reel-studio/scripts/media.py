"""Local media utilities. No network or publishing actions."""
import hashlib, io, json, os, re, shutil, subprocess, tempfile
from pathlib import Path

def asset(job, name):
    path=(job/name).resolve(strict=True)
    check(path.is_relative_to(job.resolve()) and path.is_file(), 'Use a regular file inside this job')
    return path

def digest(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(path,default=None):
    return json.loads(path.read_text()) if path.exists() else default
def write(path,val):
    path.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as f:
        f.write(val if isinstance(val,str) else json.dumps(val,indent=2,ensure_ascii=False)+'\n')
    os.replace(f.name,path)
def check(ok,why):
    if not ok:raise ValueError(why)
def probe(path):
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
    video=next(x for x in meta['streams'] if x['codec_type']=='video')
    a=next((x for x in meta['streams'] if x['codec_type']=='audio'),{})
    return dict(width=video['width'],height=video['height'],codec=video['codec_name'],audio=a.get('codec_name'),
                seconds=float(meta['format'].get('duration') or 0),fps=video['avg_frame_rate'],
                rotation=next((r['rotation'] for r in video.get('side_data_list',[]) if 'rotation' in r),0))
def storage(path,need_mb):
    free=shutil.disk_usage(path).free//1048576
    check(free>=need_mb,f'{free} MiB free. This step needs {need_mb} MiB including reserve. Keep the source and all past edits.')
def ff(*args):
    return subprocess.check_output(['ffmpeg','-v','error','-nostdin',*map(str,args)])
def sheet(src,dst,marks=None):
    from PIL import Image,ImageDraw
    dur=probe(src)['seconds']
    times=sorted(set(round(min(max(0,dur-.1),float(t)),2) for t in [0,.5,1,2,3,4,5,6,*range(8,int(dur),4),dur-.1,*(marks or [])] if t>=0))
    out=Image.new('RGB',(5*162,306*((len(times)+4)//5)),(20,17,29))
    draw=ImageDraw.Draw(out)
    for i,t in enumerate(times):
        data=ff('-ss',t,'-i',src,'-frames:v',1,'-vf','scale=162:288:force_original_aspect_ratio=decrease,pad=162:288:(ow-iw)/2:(oh-ih)/2','-c:v','mjpeg','-q:v',3,'-f','image2pipe','-')
        x,y=i%5*162,i//5*306
        out.paste(Image.open(io.BytesIO(data)),(x,y))
        draw.text((x+6,y+289),f'{t:.2f}s',fill='#DECCFF')
    out.save(dst,quality=87)
    print(dst)


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description="Start a fresh edit in a private folder with an upright take.")
    cli.add_argument('source', type=Path)
    source=cli.parse_args().source.resolve(strict=True)
    job=source.parent
    check(not (job/'take.json').exists(),'Preserve previous intake. Use a new folder.')
    info=probe(source)
    check(info['audio'] and info['seconds']>0,'Missing audio or video')
    write(job/'take.json',dict(path=source.name,sha256=digest(source),**info))
    print(info)
