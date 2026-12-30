"""Compare aggregate snapshots. Reads a CSV, never contacts a platform."""
import csv
from datetime import datetime
from pathlib import Path
from statistics import median
import argparse
import math
import re

WINDOW = {1: 1, 2: .25, 6: 3, 24: 4, 48: 4, 72: 5, 168: 12}
META = 'episode family platform provider mode format duration_s published_at as_of observed_at checkpoint_h'.split()
COUNTS = 'views reach shares saves follows triggers sent taps passed emails completed clicks failed'.split()
FIELDS = META + COUNTS + ['watch_s', 'hold6_pct']
METRICS = ['views','reach','watch_s','hold6_pct'] + [
    f'{x}_per_1k_{base}' for base in ['reach','views'] for x in ['shares','saves','follows']]

def require(test, reason):
    if not test:
        raise ValueError(reason)

def read(path):
    seen = set()
    rows = []
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == FIELDS, 'Wrong CSV header or column order')
        for n, row in enumerate(reader, 2):
            require(None not in row and None not in row.values(), f'Bad CSV width on line {n}')
            for key in META[:6]:
                require(re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', row[key]), f'Bad {key} on line {n}')
            require(row['mode'] in ('trial','public','mixed','unknown'), 'Unknown mode')
            for key in ('published_at','as_of','observed_at'):
                t = datetime.fromisoformat(row[key].replace('Z','+00:00'))
                require(t.utcoffset() is not None, 'Use timestamps with timezone')
                row[key] = t
            require(row['observed_at'] >= row['as_of'], 'Observation predates update')
            age = (row['as_of'] - row['published_at']).total_seconds()/3600
            h = row['checkpoint_h'] = int(row['checkpoint_h'])
            require(h in WINDOW and h <= age <= h + WINDOW[h], f'Outside window on line {n}')
            key = (row['episode'],row['platform'],row['provider'],h)
            require(key not in seen, f'Duplicate checkpoint on line {n}')
            seen.add(key)
            for k in COUNTS + ['watch_s','hold6_pct','duration_s']:
                value = row[k]
                row[k] = None if not value else (int(value) if k in COUNTS else float(value))
                if row[k] is not None:
                    require(row[k] >= 0 and math.isfinite(row[k]), f'Invalid {k}')
            require(row['duration_s'] and row['duration_s'] > 0,'Missing duration')
            require((row['hold6_pct'] or 0) <= 100, 'Invalid percentage')
            for base in ['reach','views']:
                for x in ['shares','saves','follows']:
                    row[f'{x}_per_1k_{base}'] = (1000 * row[x] / row[base]
                        if row[base] and row[x] is not None else None)
            rows.append(row)
    return rows

def band(seconds):
    return sum(seconds >= x for x in (15, 35, 51, 76))

def compare(rows, episode, hour, provider='post-social', platform='instagram'):
    target, = [r for r in rows if (r['episode'],r['checkpoint_h'],r['provider'],r['platform'])
               == (episode,hour,provider,platform)]
    peers = sorted([r for r in rows if
        target['mode'] in ('public','trial') and r['published_at'] < target['published_at']
        and r['family'] != target['family'] and r['observed_at'] <= target['observed_at']
        and band(r['duration_s']) == band(target['duration_s'])
        and all(r[k] == target[k] for k in ['platform','provider','format','mode','checkpoint_h'])],
        key=lambda r:r['published_at'], reverse=True)[:10]
    return target, list({p["family"]:p for p in reversed(peers)}.values())

def display(x):
    return 'unknown' if x is None else str(round(x,2))

def report(target, peers):
    print(target['episode'],target['mode'],target['provider'],target['as_of'].isoformat())
    print('Prior comparable episodes', ', '.join(x['episode'] for x in peers) or 'none')
    print('| Metric | Actual | Prior median | Known peers |')
    print('|---|---:|---:|---:|')
    for k in METRICS:
        vals = [p[k] for p in peers if p[k] is not None]
        typical = display(median(vals)) if len(vals)>=3 else 'insufficient'
        print(f'| {k} | {display(target[k])} | {typical} | {len(vals)} |')
    print('Raw counts', ' '.join(f'{k}={display(target[k])}' for k in COUNTS))
    if target['triggers'] == 0:
        print('No requests recorded. Delivery steps untested.')
    if target['failed']:
        print('Inspect delivery failures before changing the offer.')
    if target['checkpoint_h']==6 and target['views'] is not None and target['views']<=5:
        print('Check visibility and eligibility. Keep the live post in place.')

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv')
    p.add_argument('episode')
    p.add_argument('checkpoint', type=int)
    p.add_argument('provider', nargs='?', default='post-social')
    p.add_argument('--platform', default='instagram')
    args=p.parse_args()
    report(*compare(read(args.csv), args.episode, args.checkpoint, args.provider, args.platform))
