"""Build one skill ZIP and a text fallback. Only the explicit file list is packaged."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import re
import csv
import io
import argparse

ROOT=Path(__file__).resolve().parents[1]
NAME='aki-reel-studio'
SKILL=ROOT/'skills'/NAME
DOCS=['SKILL.md']+['references/'+x+'.md' for x in ('voice','scout','production','release','learning','casebook')]
FILES=DOCS+['assets/Bricolage.ttf','assets/OFL.txt']+[
    'scripts/'+x for x in ('media.py','render.py','matte.swift','tiktok_cover.py','review.py')]
MEMORY=['memory/NOW.md','memory/Decisions.md','memory/Results.csv']

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def build(private, dest):
    files={}
    if private:
        require(dest and not dest.resolve().is_relative_to(ROOT),'Keep private builds outside Git')
        require(not private.resolve().is_relative_to(ROOT),'Keep private inputs outside Git')
    else:
        require(not dest,'Public build goes at the repo root')
        dest=ROOT
    visual=['memory/'+x+'.jpg' for x in ('tutorial','interview','list','traffic','traffic-frames')]
    if private:
        for name in visual:
            path=private/name
            if path.is_file():
                require(path.resolve().is_relative_to(private.resolve()),'Outside private inputs')
                files[name]=path.read_bytes()
    for name in FILES+MEMORY+(['memory/Archive.md'] if private and (private/'memory/Archive.md').is_file() else []):
        base=private if private and name.startswith('memory/') else SKILL
        path=base/name
        require(not path.is_symlink() and path.resolve().is_relative_to(base.resolve()),'Outside skill')
        data=path.read_bytes()
        if name.endswith(('.txt','.md','.py','.swift','.csv')):
            text=data.decode()
            require(not re.search(r'(?i)\bsh[i]p(?:s|ped|ping)?\b|/Users/|/home/|github_pat_|ghp_|sk-proj-|BEGIN .*PRIVATE KEY',text),'Review '+name)
            if not private:
                require(not re.search(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|https?://[^ ]*\?[^ ]*=',text),'Check public contact data in '+name)
        files[name]=data
    if not private:
        require(len(list(csv.reader(io.StringIO(files['memory/Results.csv'].decode()))))==1,'Never distribute results')
        require(b'This public copy' in files['memory/NOW.md'] and b'Decision log template' in files['memory/Decisions.md'],'Use public defaults')
    require(sum(x.endswith('SKILL.md') for x in files)==1,'Only one skill')
    for name,data in files.items():
        if name.endswith('.md'):
            for target in re.findall(r'\]\(([^)]+)\)',data.decode()):
                if not target.startswith(('https://','#')):
                    require(str(Path(name).parent/target) in files,f'Missing {target}')
    dest.mkdir(parents=True,exist_ok=True)
    text=['# Sir AkinB Reel Studio','Use this as one workflow. Read the latest private project handoff first. A synced text document supplies context only. Use the corresponding installed skill for bundled code and font assets. Never infer any live permission from these notes.']
    for name in DOCS+[x for x in files if x.startswith('memory/') and not x.endswith('.jpg')]:
        block=files[name].decode()
        if name=='SKILL.md':
            block=block.split('---',2)[-1]
        if name.endswith('.csv'):
            block='\n~~~csv\n'+block+'~~~'
        text.append('## '+name+'\n\n'+re.sub(r'\[([^\]]+)\]\((?!https://)([^)]+)\)',r'\1 (\2)',block).strip())
    for target in [dest/'Project.md',dest/(NAME+'.zip')]:
        require(not target.is_symlink(),'Output must be a local file')
    (dest/'Project.md').write_text('\n\n'.join(text)+'\n',encoding='utf-8')
    with ZipFile(dest/(NAME+'.zip'),'w') as z:
        for name,data in sorted(files.items()):
            info=ZipInfo(NAME+'/'+name,(2026,12,30,0,0,0))
            info.external_attr=0o100644 << 16
            z.writestr(info,data,compress_type=ZIP_DEFLATED)
    print('Private copy' if private else 'Public template',len(files),'files',dest)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',type=Path)
    p.add_argument('--dest',type=Path)
    args=p.parse_args()
    build(args.private,args.dest)
