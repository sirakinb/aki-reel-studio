"""Stage aggregate results from Aki's Mac archive. Only explicitly classified observations are eligible."""
import csv
import json
from pathlib import Path
import sys
import argparse
import io
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/aki-reel-studio/scripts'))
from review import FIELDS, read, require, WINDOW

def stage(archive, selection, destination):
    data = json.loads(archive.read_text())
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=FIELDS,lineterminator='\n')
    writer.writeheader()
    with selection.open(encoding='utf-8') as f:
        for sel in csv.DictReader(f):
            matches=[p for p in data.values() if p['name']==sel['file']]
            require(len(matches)==1,'Missing or ambiguous local film')
            reel=matches[0]
            for h in sel['hours'].split():
                hour=int(h)
                snaps=[v for v in reel['history'] if v.get('hours') is not None and
                       hour<=v['hours']<=hour+WINDOW[hour]]
                require(snaps,'No observed checkpoint at '+h+' for '+sel['episode'])
                x=snaps[0]
                dm=x.get('dm') or {}
                writer.writerow(dict(episode=sel['episode'],family=sel['family'],platform='instagram',
                    provider='post-social',mode=sel['mode'],format=reel['format'],duration_s=reel['duration'],
                    published_at=reel['published'],as_of=x['as_of'],observed_at=x['observed'],
                    checkpoint_h=hour,views=x['views'],reach=x.get('reach'),shares=x.get('shares'),
                    saves=x.get('saves'),watch_s=x.get('watch'),triggers=dm.get('triggered'),
                    sent=dm.get('sent'),taps=dm.get('tapped'),passed=dm.get('followed'),
                    emails=dm.get('emails'),completed=dm.get('completed'),clicks=dm.get('people_clicked'),
                    failed=dm.get('failed')))
    with destination.open('x',encoding='utf-8',newline='') as f:
        f.write(out.getvalue())
    print('Staged',len(read(destination)),'observations for review')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['archive','selection','destination']:
        p.add_argument(key,type=Path)
    stage(**vars(p.parse_args()))
