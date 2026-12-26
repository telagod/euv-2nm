"""Read back the reflected linework and the slit detail from matched Interior plates."""
from pathlib import Path
import sys,json
import numpy as np
from PIL import Image
from edit import ROOT
from photo_sheet import sheet
points=json.loads((ROOT/'interior.json').read_text())['projected_optics']

def evaluate(folder):
    mirror=[];film=[]
    for frame,items in points.items():
        with Image.open(folder/(frame.zfill(4)+'.png')) as im:
            assert im.info['Camera']=='Inspection' and int(im.info['Frame'])==int(frame)
            w,h=im.size
            assert (w,h)==(3840,2160)
            for key,(u,v) in items.items():
                def patch(dx,dy,hx,hy):
                    x,y=w*u+w*dx,h*v+w*dy
                    return np.asarray(im.crop((round(x-w*hx),round(y-w*hy),round(x+w*hx),round(y+w*hy))),dtype='f')
                if key.startswith('EUV'):
                    def purple(sign):
                        r,g,b=patch(0,sign*.019,.047,.009).transpose(2,0,1)
                        return float(((r>130)&(b>205)&(b-g>25)).mean())
                    mirror.append(dict(frame=int(frame),object=key,above=purple(-1),below=purple(1)))
                else:
                    def level(dx):
                        return float((patch(dx,0,.027,.004)@np.array([.2126,.7152,.0722])).mean())
                    a,b=level(0),level(-.13)
                    film.append(dict(frame=int(frame),field=a,adjacent=b,difference=abs(a-b)))
    return dict(mirror=mirror,film=film)
old,new=map(Path,sys.argv[1:3])
before,after=evaluate(old),evaluate(new)
out=Path(sys.argv[3])
out.write_text(json.dumps(dict(before=before,after=after),indent=2)+'\n')
shots={559:'I1 与 I3    /    校正光路示意线在镜面中的倒影',
       575:'两次反射    /    看镜面中心与折转方向',
       600:'晶圆上方    /    出射筒侧面的掠射补光',
       620:'扫描时刻    /    潜像和狭缝的显示亮度'}
rows=[(f,label,old/f'{f:04d}.png',new/f'{f:04d}.png') for f,label in shots.items()]
sheet(out.with_suffix('.jpg'),'光路与出射筒近景','同一时刻    ·    Cycles    4K',('首次试拍','调整后'),rows,'Interior')
for a,b in zip(before['mirror'],after['mirror']):
    assert a['above']>.05 and b['above']<.01 and abs(a['below']-b['below'])<.01,(a,b)
for a,b in zip(before['film'],after['film']):
    assert b['difference']>a['difference'],(a,b)
