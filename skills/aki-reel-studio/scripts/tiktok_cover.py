"""Local TikTok derivative only. No uploads, approvals or changes to the master."""
import argparse
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from media import check, ff, probe, write


def sample(path, ms=0):
    seek = ['-ss', f'{ms / 1000:.3f}'] if ms else []
    return ff(*seek, '-i', path, '-frames:v', '1', '-vf', 'scale=144:256',
              '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-')


def prepare(job, master, cover, caption, kind):
    job = job.resolve()
    check(not job.exists(), 'Use a fresh TikTok job directory.')
    master, cover, caption = (p.resolve(strict=True) for p in (master, cover, caption))
    v, c = probe(master), probe(cover)
    check(all((p['width'], p['height'], p['rotation']) == (1080, 1920, 0)
              for p in (v, c)), 'Use upright 1080 × 1920 assets.')
    check(v['codec'] == 'h264' and v['audio'] == 'aac' and c['codec'] == 'mjpeg',
          'Expected an H.264/AAC master and a JPEG cover.')
    fps = Fraction(v['fps']).limit_denominator(1001)
    check(20 <= fps <= 60, 'Check the frame rate of the clean master.')
    job.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=job.parent) as tmp:
        work = Path(tmp)
        video = work / (master.stem + '-TikTok.mp4')
        ff('-i', master, '-loop', '1', '-framerate', str(fps), '-t', '0.20', '-i', cover,
           '-filter_complex',
           '[0:v]setsar=1,setpts=PTS-STARTPTS[main];'
           '[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1[tail];'
           '[main][tail]concat=n=2:v=1:a=0[out]',
           '-map', '[out]', '-map', '0:a:0', '-c:a', 'copy', '-r', str(fps),
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p',
           '-colorspace', 'bt709', '-movflags', '+faststart', video)
        end = probe(video)['seconds']
        check(abs(end - v['seconds'] - .2) <= .055, 'Unexpected cover duration. Check sync.')
        ms = round((end - .10) * 1000)
        actual, expected = sample(video, ms), sample(cover)
        check(len(actual) == len(expected) == 144 * 256 * 3 and
              sum(abs(a-b) for a,b in zip(actual, expected)) / len(actual) < 6,
              'Selected frame does not match the approved cover.')
        write(work / 'cover-settings.json', dict(video=video.name, cover=str(cover), format=kind,
              captions={'tiktok': str(caption)}, cover_time_ms=ms))

        work.rename(job)
    print(job / video.name, '· cover at', ms, 'ms · prepared locally')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('job', 'master', 'cover', 'caption'):
        cli.add_argument(key, type=Path)
    cli.add_argument('kind', choices=['tutorial', 'cinematic', 'challenge', 'perspective'])
    prepare(**vars(cli.parse_args()))
