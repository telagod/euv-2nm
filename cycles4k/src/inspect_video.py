"""Decode the entire film, check PTS continuity, save actual frames and chapter sheets."""
from edit import *
from shots import SHOTS,INTERIOR_N,INTERIOR_TOTAL,interior_chapters
import sys,subprocess,json
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(2)
out=ROOT/'preview';out.mkdir(exist_ok=True)
def inspect(movie,total,labels,idx,cuts):
    def probe(*fields):
        return json.loads(subprocess.check_output(['ffprobe','-v','error',*fields,'-of','json',str(movie)]))
    info=probe('-show_entries','stream=codec_type,codec_name,width,height,r_frame_rate,duration,pix_fmt,color_space,nb_frames,time_base','-show_chapters')
    assert not any(s['codec_type']=='audio' for s in info['streams'])
    video,=[v for v in info['streams'] if v['codec_type']=='video']
    assert (video['codec_name'],video['width'],video['height'],video['pix_fmt'],video['color_space'],video['r_frame_rate'],
            int(video['nb_frames']),float(video['duration']))==('h264',3840,2160,'yuv420p','bt709','24/1',total,total/RATE)
    assert len(info['chapters'])==len(labels)
    for row,entry in zip(labels,info['chapters']):
        assert abs(float(entry['start_time'])-row[0]/RATE)<.001 and row[-1] in entry['tags']['title']
    times=sorted(int(p['pts']) for p in probe('-select_streams','v:0','-show_entries','packet=pts')['packets'])
    assert len(times)==total and times[0]==0 and (np.diff(times)==times[1]).all()
    cuts.update(a for a,*_ in labels)
    black=[];deltas=[];prev=None;thumb={};tiles=[]
    p=['ffmpeg','-nostdin','-v','error','-xerror','-threads','6','-i',str(movie),'-map','0:v:0',
       '-filter_threads','3','-vf','scale=640:360:flags=area','-f','rawvideo','-pix_fmt','rgb24','-']
    with subprocess.Popen(p,stdout=subprocess.PIPE) as proc:
        for k in range(total):
            rgb=np.frombuffer(proc.stdout.read(640*360*3),'u1').reshape(360,640,3)
            if k in idx:thumb[idx[k]]=Image.fromarray(rgb)
            if rgb.max()<60:black.append(k+1)
            # Separate rapid translation of fine lines from large, short luminance reversals.
            tiles.append(cv2.resize(rgb,(16,9),interpolation=cv2.INTER_AREA)@np.array([.2126,.7152,.0722]))
            if k not in cuts and prev is not None:deltas.append((float(cv2.absdiff(rgb,prev).mean()),k+1))
            prev=rgb
            if k%600==0:print('DECODED',k,flush=True)
        assert not proc.stdout.read(1)
        assert proc.wait()==0
    assert not black
    report=dict(stream=video,decoded=total,chapters=len(labels),pts_step=times[1],black=black,
                identical_pairs=[i for d,i in deltas if d==0],largest_steps=sorted(deltas,reverse=True)[:12],inspected_frames=sorted(idx))
    delta=np.diff(tiles,axis=0)
    # The middle frame of three is i+2 in one-based film coordinates.
    rise,fall=delta[:-1],delta[1:]
    swings=(rise*fall<0)&(np.minimum(abs(rise),abs(fall))>=40)
    peaks=[(int(n),i+2) for i,n in enumerate(swings.sum(axis=(1,2))) if n]
    report['brief_reversals']=dict(grid=[16,9],min_change=40,frames=len(peaks),
                                   largest_tiles_frame=sorted(peaks,reverse=True)[:12])
    return report,thumb

movie=ROOT/'NXE-Cycles-4K.mp4'
samples=[1.5,6.25,9.28,11.72,14.8,20.6,22.83,25.6,29,32.2,36.5,41.4,
         45.05,49.28,52.4,57,60.6,62.85,66.6,69.72,71.99,79.8,85.9,87.792,
         98.1,101.7,106.6,109.6,111.5,115.25,120.2,126,131.2,134.6,141.8,148,
         159.8,165.35,174.55,177.92,180.17,184.11,188.6,193.6,195,198.5,201.5,203.73]
idx={round(t*RATE):i for i,t in enumerate(samples)}
cuts={round(master_time(t)*RATE) for t,*_ in SHOTS}
cuts.update(round(t*RATE) for t in (71,74,163))
report,thumb=inspect(movie,TOTAL,list(chapters()),idx,cuts)
for j in range(3):
    page=Image.new('RGB',(4*500+5*10,4*281+5*10),'#091323')
    for i in range(16):
        page.paste(thumb[16*j+i].resize((500,281),Image.Resampling.LANCZOS),(10+i%4*510,10+i//4*291))
    page.save(out/('board-%02d.jpg'%(j+1)),quality=94)
key={0:'整机',3:'机内剖视',7:'传片',9:'真空隔离',12:'顶针交接',15:'双台换位',21:'液态锡',23:'等离子体',27:'投影光路',29:'同步扫描',36:'胶层吸收',46:'出片'}
canvas=Image.new('RGB',(1944,1760),'#08111e')
font=lambda n:ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',n,index=2)
draw=ImageDraw.Draw(canvas)
draw.text((32,18),'W17    /    一片晶圆的曝光之旅',font=font(47),fill='#f4f7fa')
draw.text((1902,41),'NXE:3800E      ·      2 nm      /      4K UHD      /      03:24',font=font(25),anchor='ra',fill='#6fe2d5')
reader=cv2.VideoCapture(str(movie))
for k,(i,label) in enumerate(key.items()):
    x=24+(k%3)*636;y=115+(k//3)*411
    canvas.paste(thumb[i].resize((624,351),Image.Resampling.LANCZOS),(x,y))
    sec=int(samples[i])
    draw.text((x+2,y+358),'%02d:%02d'%(sec//60,sec%60),font=font(24),fill='#6fe2d5')
    draw.text((x+94,y+358),label,font=font(24),fill='#f1f4fa')
    reader.set(cv2.CAP_PROP_POS_FRAMES,round(samples[i]*RATE))
    ok,frame=reader.read();assert ok and frame.shape==(2160,3840,3)
    assert cv2.imwrite(str(out/('%02d-%04d.jpg'%(k+1,round(samples[i]*RATE)+1))),frame,[1,96])
reader.release()
canvas.save(ROOT/'Overview.jpg',quality=95)
picks={i*INTERIOR_N+35:i for i in range(9)}
details,thumb=inspect(ROOT/'Interior-4K.mp4',INTERIOR_TOTAL,list(interior_chapters()),picks,set())
page=Image.new('RGB',(1944,1104),'#091323')
for i,img in thumb.items():page.paste(img,(4+i%3*648,4+i//3*368))
page.save(out/'interior.jpg',quality=96)
report['interior']=details
print(report)
(ROOT/'video.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
