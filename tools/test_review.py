"""Offline checks with invented data. No connected accounts needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/aki-reel-studio/scripts'))
from review import FIELDS,read,compare

def sample(i):
    return dict(episode=f'example-{i}',family=f'idea-{i}',platform='instagram',provider='post-social',
        mode='trial',format='tutorial',duration_s=40,published_at=f'2026-01-{i:02}T10:00:00Z',
        as_of=f'2026-01-{i+1:02}T10:00:00Z',observed_at=f'2026-01-{i+1:02}T10:10:00Z',
        checkpoint_h=24,views=200,reach=100,shares=1,saves=0)

def check(data):
    with TemporaryDirectory() as td:
        f=Path(td)/'check.csv'
        with f.open('w',newline='') as out:
            w=csv.DictWriter(out,fieldnames=FIELDS)
            w.writeheader()
            w.writerows(data)
        return read(f)

rows=[sample(i) for i in range(1,10)]
rows[3]['duration_s']=12
rows[4]['mode']='public'
rows[5]['mode']='mixed'
rows[6]['family']='idea-9'
rows[7]['provider']='native'
target,peers=compare(check(rows),'example-9',24)
assert len(peers)==3
assert target['shares_per_1k_reach']==10 and target['shares_per_1k_views']==5
assert target['follows_per_1k_reach'] is None and target['saves_per_1k_reach']==0
assert check([dict(rows[0],reach=0)])[0]['shares_per_1k_reach'] is None
for bad in (rows+[rows[0]],[dict(rows[0],checkpoint_h=6)],[dict(rows[0],views=-1)]):
    try:
        check(bad)
    except ValueError:
        continue
    raise AssertionError('Invalid observation accepted')
print('Review checks passed')
