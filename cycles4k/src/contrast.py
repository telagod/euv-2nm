"""Compare the first-field highlights and the third-field camera move in the original Cycles plates."""
from pathlib import Path
from PIL import Image
import cv2,numpy as np,json,sys
from edit import ROOT
from photo_sheet import sheet
masks=json.loads((ROOT/'landing.json').read_text())['field_view']
def series(folder):
    rows={}
    settings=set()
    for frame,regions in masks.items():
        with Image.open(Path(folder,frame+'.png')) as image:
            assert int(image.info['Frame'])==int(frame) and image.mode=='RGB'
            settings.add((image.width,image.height,int(image.info['cycles.ViewLayer.samples'])))
            rgb=np.asarray(image)
        means={}
        for tag,uv in regions.items():
            pts=np.rint(np.array(uv)*image.size).astype('i')
            x,y,w,h=cv2.boundingRect(pts)
            patch=np.zeros((h,w),'u1')
            cv2.fillConvexPoly(patch,pts-np.array([x,y],'i'),1)
            pixels=rgb[y:y+h,x:x+w][patch>0]
            means[tag]=float((pixels@np.array([.2126,.7152,.0722])).mean())
        bg=(means['left']+means['right'])/2
        rows[frame]=dict(field=means['field'],adjacent=bg,difference=abs(means['field']-bg))
    setup,=settings
    d=[row['difference'] for row in rows.values()]
    return dict(setup=setup,minimum=min(d),median=float(np.median(d)),maximum=max(d),frames=rows)
before,after=map(series,sys.argv[1:3])
assert before['setup']==after['setup']
assert all(after['frames'][k]['difference']>before['frames'][k]['difference'] for k in masks)
print(len(masks),before['setup'],before['median'],after['median'])

def motion(folder):
    crops=[]
    for f in range(2511,2516):
        with Image.open(Path(folder,'%04d.png'%f)) as im:
            a=im.resize((768,432),Image.Resampling.LANCZOS)
            crops.append(np.asarray(a,dtype='f')[54:310,56:540]@np.array([.2126,.7152,.0722]))
    values=np.array(crops)
    def variation(axis,order=1):
        return float(np.abs(np.diff(values,n=order,axis=axis)).mean())
    return dict(mean=float(values.mean()),time=variation(0),second_difference=variation(0,2),
                space=.5*(variation(1)+variation(2)))
for result,folder in zip((before,after),sys.argv[1:3]):result['motion']=motion(folder)
dest=Path(sys.argv[3])
dest.write_text(json.dumps(dict(before=before,after=after),indent=2)+'\n')
shots={2065:'首场曝光    /    末段光束及晶圆上的镜像',
       2076:'最后一个开光整帧    /    检查光束是否抵达晶圆',
       2098:'首场结束    /    移开遮挡潜像的灯光反射',
       2513:'第三场拉远    /    从瞬时采样到 126° 快门'}
rows=[(f,label,Path(sys.argv[1],f'{f}.png'),Path(sys.argv[2],f'{f}.png')) for f,label in shots.items()]
sheet(dest.with_suffix('.jpg'),'曝光镜头对照','同一时刻    ·    未加字幕的 Cycles 底片',
      ('首次试拍','调整后'),rows)
