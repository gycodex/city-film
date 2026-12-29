"""Prepare, inspect, assemble and decode a 24 fps city film. Python 3.10+, FFmpeg."""
import argparse
import csv
import json
import os
import re
import subprocess
import wave
from pathlib import Path

FF = os.environ.get('FFMPEG', 'ffmpeg')
TABLE = Path(__file__).resolve().parents[1] / 'references' / 'edit.csv'

def run(*args, capture=False):
    result = subprocess.run([FF,'-nostdin','-loglevel','error','-xerror','-n',*map(str,args)],
                            check=True,stdout=subprocess.PIPE if capture else None)
    return result.stdout

def init(root, city, width):
    if width < 16 or width % 16:
        raise ValueError('Width must be a multiple of 16')
    root.mkdir(parents=True, exist_ok=False)
    for folder in ['research','scenes','frames','clips','audio','review','exports']:
        (root/folder).mkdir()
    with TABLE.open(encoding='utf8') as f:
        shots=[dict(id=row['id'],frames=int(row['frames']),role=row['role'],place='',
                    source='',camera='',scene='',notes='') for row in csv.DictReader(f)]
    cfg=dict(city=city,width=width,height=width*9//16,fps=24,total=3024,shots=shots)
    (root/'film.json').write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf8')
    print('Created plan only:',root/'film.json')

def inspect(root, cfg):
    seen=set()
    for a in cfg['shots']:
        key=a['id']
        if not re.fullmatch(r'S[0-9]{2,4}',key) or key in seen or type(a['frames']) is not int or a['frames']<1:
            raise ValueError('Bad shot '+key)
        seen.add(key)
        for k in ['place','source','camera','scene']:
            if not a[k].strip():
                raise ValueError(f'{key} missing {k}')
        if not (root/'clips'/(key+'.mp4')).is_file():
            raise FileNotFoundError(key+'.mp4')
    n=sum(a['frames'] for a in cfg['shots'])
    if cfg['fps']!=24 or n!=cfg['total'] or n<=0 or cfg['width']*9!=16*cfg['height']:
        raise ValueError('Check total duration, fps and dimensions')
    for stem in ('score','ambience'):
        with wave.open(str(root/'audio'/(stem+'.wav'))) as w:
            if (w.getnchannels(),w.getframerate(),w.getnframes())!=(2,48000,2000*n):
                raise ValueError('Need aligned 48 kHz stereo PCM: '+stem)
    return n

def master(root, cfg):
    n=inspect(root,cfg)
    dest=root/'exports'
    # The editor checks clip FPS and frame counts before assembly.
    if not (root/'edit.blend').is_file():
        raise RuntimeError('First run edit.py in Blender to check durations and save the editable timeline')
    playlist=dest/'clips.ffconcat'
    with playlist.open('x',encoding='utf8') as f:
        f.write('ffconcat version 1.0\n')
        for s in cfg['shots']:
            f.write("file '../clips/%s.mp4'\n"%s['id'])
    # Inputs have identical codec, geometry, constant fps and time base.
    out=dest/'film.mp4'
    run('-f','concat','-safe','0','-i',playlist,'-i',root/'audio/score.wav','-i',root/'audio/ambience.wav',
        '-filter_complex','[1:a][2:a]amix=inputs=2:normalize=0,alimiter=limit=0.89:level=0:latency=1[mix]',
        '-map','0:v:0','-map','[mix]','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',out)
    verify(root,cfg,out,n)

def verify(root,cfg,out,n):
    stats=run('-i',out,'-map','0:v:0','-map','0:a:0','-progress','pipe:1','-f','null','-',capture=True).decode()
    count=int(re.findall(r'^frame=(\d+)',stats,re.M)[-1])
    if count!=n:
        raise ValueError(f'Expected {n}, decoded {count}')
    marks=set()
    first=0
    for s in cfg['shots']:
        length=s['frames']
        marks.update([first,first+(length-1)//2,first+length-1])
        first+=length
    folder=root/'review'/out.stem
    folder.mkdir(parents=True,exist_ok=False)
    filt='+'.join('eq(n\\,%s)'%i for i in sorted(marks))
    run('-i',out,'-vf','select='+filt+',scale=800:-2','-fps_mode','vfr','-q:v','2',folder/'%04d.jpg')
    if len(list(folder.glob('*.jpg'))) != len(marks):
        raise ValueError('Missing review frames')
    report={'frames':count,'frame_numbers_1_based':[i+1 for i in sorted(marks)],
            'note':'Open the actual frames and listen to the soundtrack. Decoding alone is not visual approval.'}
    (folder/'index.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('Decoded',count,'frames. Inspect',folder)

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['init','check','master','verify'])
    p.add_argument('root',type=Path)
    p.add_argument('--city')
    p.add_argument('--width',type=int,default=1920)
    p.add_argument('--video',type=Path)
    a=p.parse_args()
    root=a.root.resolve()
    if a.action=='init':
        if not a.city:
            p.error('--city required')
        init(root,a.city,a.width)
    else:
        cfg=json.loads((root/'film.json').read_text(encoding='utf8'))
        if a.action=='check':
            print('Plan and tracks:',inspect(root,cfg))
        elif a.action=='master':
            master(root,cfg)
        else:
            verify(root,cfg,a.video or root/'exports/film.mp4',cfg['total'])
