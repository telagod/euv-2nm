"""Validate render provenance and retain one unchanged Cycles PNG from each native scene."""
from pathlib import Path
import csv,hashlib,json,shutil,sys
from PIL import Image
from edit import ROOT,INSETS,TOTAL,frames,extra,shutter
from shots import INTERIOR_TOTAL

# Keep the browser's native transport controls off the opening captions.
if len(sys.argv)>1:
    (ROOT/'preview').mkdir(exist_ok=True)
    with Image.open(Path(sys.argv[1])/'Machine'/'0037.png') as im:
        im.resize((1920,1080),Image.Resampling.LANCZOS).save(ROOT/'preview'/'cover.jpg',quality=95)
    import numpy as np
    from compose import caption
    for frame,field in [(2076,'01'),(2832,'61')]:
        with Image.open(Path(sys.argv[1])/'Machine'/f'{frame}.png') as im:
            image=Image.fromarray(caption(np.array(im),'Machine',frame))
            image.save(ROOT/'preview'/f'W17-{field}.jpg',quality=97)

pick={'Machine':281,'Tin':294,'Plasma':171,'Field':110,'Mask':107,'Focus':69,'Resist':266,'Interior':243}
camera=ROOT/'camera'
camera.mkdir(exist_ok=True)
def seconds(spec):
    total=0.
    for part in spec.split(':'):total=60*total+float(part)
    return total

def plan():
    for r,f in frames():
        yield r,f
        if r=='Machine' and extra(f):yield extra(f),f

    for f in range(1,INTERIOR_TOTAL+1):yield 'Interior',f

data=[]
for name in ('NXE-Cycles-4K','Interior-4K'):
    with (ROOT/(name+'.csv')).open(encoding='utf8') as src:
        data.extend(csv.DictReader(src))
assert [(row['reel'],int(row['frame'])) for row in data]==list(plan())
assert len({row['png_sha256'] for row in data})==len(data)
summary={}
for row in data:
    r,f=row['reel'],int(row['frame'])
    w,h,limit=map(int,(row['width'],row['height'],row['cycles_sample_limit']))
    assert limit==(36 if r in ('Field','Mask') else 24)
    if r=='Machine':
        t=shutter(row['camera'],f)
        assert row['cycles_note']==(f'Cycles shutter {t} frame' if t else ''),(f,row['cycles_note'])
    assert w==(INSETS[r][2] if r in INSETS else 3840) and h==w*9//16
    take=summary.setdefault(r,dict(frames=0,resolution=[w,h],samples=limit,seconds=0.,camera=row['camera']))
    take['frames']+=1
    take['seconds']+=seconds(row['cycles_total_mm_ss'])
    if pick.get(r)!=f:continue
    target=camera/(r+'-%04d.png'%f)
    if len(sys.argv)>1:
        shutil.copyfile(Path(sys.argv[1])/r/('%04d.png'%f),target)
    assert hashlib.sha256(target.read_bytes()).hexdigest()==row['png_sha256']
    with Image.open(target) as im:
        assert im.size==(w,h) and int(im.info['Frame'])==f
        assert int(im.info['cycles.ViewLayer.samples'])==limit
        assert im.info['Camera'].encode('latin1').decode('utf8')==row['camera']
        im.verify()
    take['example']=str(target.relative_to(ROOT))
for row in summary.values():row['seconds']=round(row['seconds'],2)
assert all('example' in summary[r] for r in pick)
report=dict(main=TOTAL,finite_shutter=sum(row['cycles_note'].startswith('Cycles shutter ') for row in data),additional=len(data)-TOTAL-INTERIOR_TOTAL,interior=INTERIOR_TOTAL,plates=len(data),reels=summary)
index=ROOT/'provenance.json'
if len(sys.argv)>1:
    index.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
else:
    assert json.loads(index.read_text())==report,'rendering summary differs from the plate index'
print('Verified',TOTAL,'main,',report['additional'],'auxiliary,',INTERIOR_TOTAL,'interior frames,',len(pick),'originals')
