"""Rephotograph native scenes against small CPU renders or the archived Cycles UHD plates."""
from pathlib import Path
import argparse,os,subprocess,tempfile,json
from PIL import Image
import numpy as np
from edit import ROOT
from shots import INTERIOR_N,CLOSEUPS

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('project',type=Path)
parser.add_argument('--originals',action='store_true',help='Compare full-resolution shots to the camera/ originals')
args=parser.parse_args()
cold=args.project.resolve()
if args.originals:
    plan={}
    for plate in sorted((ROOT/'camera').glob('*.png')):
        name,number=plate.stem.split('-')
        plan[name]=[int(number)]
    assert len(plan)==8
    width,device,options=3840,os.getenv('DEVICE','OPTIX'),[]
    output='originals.json'
else:
    assert cold!=ROOT
    plan={'Machine':[281,804,1166,1593,1987,2076,2148,2513],'Tin':[294],'Plasma':[171],
          'Field':[110],'Mask':[107],'Focus':[69],'Resist':[266],
          'Interior':[1+INTERIOR_N*i+INTERIOR_N//2 for i in range(len(CLOSEUPS))]}
    width,device,options=768,'CPU',['--width','768','--samples','3']
    output='retakes.json'
size=(width,width*9//16)
report={'engine':'CYCLES','device':device,'size':size,'pairs':[]}
with tempfile.TemporaryDirectory() as tmp:
    for reel,frames in plan.items():
        def render(label,path):
            folder=Path(tmp,label,reel)
            subprocess.run([os.environ.get('BLENDER','blender'),'-b','--factory-startup','-t','4',
                '--python-exit-code','1',str(path/'reels'/(reel+'.blend')),'-P',str(path/'src/trace.py'),
                '--',str(folder),','.join(map(str,frames)),*options],check=True,env=dict(os.environ,DEVICE=device))
            return folder
        if not args.originals:reference=render('shoot',ROOT)
        target=render('rebuilt',cold)
        for f in frames:
            name='%04d.png'%f
            original=ROOT/'camera'/(reel+'-'+name) if args.originals else reference/name
            images=[]
            samples=3 if not args.originals else (36 if reel in ('Field','Mask') else 24)
            for path in (original,target/name):
                with Image.open(path) as a:
                    assert a.size==size and a.mode=='RGB' and int(a.info['Frame'])==f
                    assert int(a.info['cycles.ViewLayer.samples'])==samples
                    images.append(np.asarray(a,dtype='f'))
            d=abs(images[0]-images[1])
            row=dict(reel=reel,frame=f,samples=samples,rms=float(np.sqrt(np.mean(d*d,dtype='d'))),
                     max=int(d.max()),different_pixels=int((d.max(axis=2)>0).sum()))
            print('PAIR',row,flush=True)
            report['pairs'].append(row)
(ROOT/output).write_text(json.dumps(report,indent=2)+'\n')
assert max(r['rms'] for r in report['pairs'])<4.
