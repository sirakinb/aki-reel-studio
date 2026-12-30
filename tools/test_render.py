"""Local smoke test of a throwaway cut, insert, captions and TikTok cover."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parents[1]/'skills/aki-reel-studio/scripts'
sys.path.insert(0,str(here))
from media import ff, probe

def run(tool,*args):
    subprocess.run([sys.executable,'-B',here/tool,*args],check=True)

with tempfile.TemporaryDirectory() as tmp:
    job=Path(tmp)
    ff('-f','lavfi','-i','color=c=navy:s=1080x1920:d=2:r=30','-f','lavfi','-i',
        'sine=frequency=300:duration=2','-c:v','libx264','-preset','ultrafast','-c:a','aac',job/'take.mp4')
    ff('-f','lavfi','-i','color=c=purple:s=1080x1920:d=1:r=30','-c:v','libx264',job/'example.mp4')
    ff('-i',job/'example.mp4','-frames:v',1,job/'cover.jpg')
    run('media.py',job/'take.mp4')
    timeline=dict(keep_30fps=[[0,20],[30,55]],inserts=[[15,33,"example.mp4",1]],
        captions=[[0,.5,'*Aki Studio',1290],[.5,1.5,'Example',1050]],
        music=False, effects=[], verified_words=True)
    (job/'timeline.json').write_text(json.dumps(timeline))
    run('render.py',job,'first')
    assert (job/'first-QA.jpg').stat().st_size>0
    assert abs(probe(job/'first.mp4')['seconds']-1.5)<.06
    (job/'test.txt').write_text('Demo')
    run('tiktok_cover.py',job/'test',job/'first.mp4',job/'cover.jpg',job/'test.txt','tutorial')
    cfg=json.loads((job/'test/cover-settings.json').read_text())
    assert 1550 < cfg['cover_time_ms'] < 1660
    assert 1.65 <= probe(job/'test'/cfg['video'])['seconds']<=1.76
    print('Video checks passed')
