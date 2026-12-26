"""Caption the Cycles plates, encode a complete silent movie and retain per-frame provenance."""
import argparse,csv,gzip,hashlib,io,json,subprocess
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from edit import ROOT,TOTAL,RATE,chapter_text,chapters,frames,camera_frame,extra,INSETS
from cycle import ease
from shots import INTERIOR_TOTAL,interior_chapters
import titles,readouts
cv2.setNumThreads(1)
with gzip.open(ROOT/'telemetry.json.gz','rt') as file:poses=json.load(file)

def shade(im):
    # Only the lower text band. Do not tone-map the central photographic image.
    h,w=im.shape[:2]
    bg=np.empty((w,3),'u1')
    bg[:]=(5,14,31)
    for i in range(int(h*.711),h):
        a=min(1.,(h-1-i)/(.289*h))**1.74
        cv2.addWeighted(im[i],a,bg,1.-a,0,dst=im[i])

def caption(pic,r,f,aux=None):
    if r=='Machine':
        sec=(camera_frame(f)-1)/RATE
        if extra(f)=='Shell':
            h,w=pic.shape[:2]
            edge=int(w*ease(sec,3.5,4.31))
            pic[:,edge:]=aux[:,edge:]
            if .02*w<edge<.98*w:
                cv2.line(pic,(edge,0),(edge,h-1),(105,235,225),max(1,w//1200),cv2.LINE_AA)
        shade(pic)
        titles.annotate(pic,sec,poses.get(str(f)),aux)
    else:readouts.apply(pic,r,f)
    return pic

def stamp(s):
    # Blender stores its UTF-8 bytes as Latin-1 PNG text chunks.
    return s.encode('latin1').decode('utf8')

def load(folder,r,f,res,log):
    p=folder/r/('%04d.png'%f)
    raw=p.read_bytes()
    with Image.open(io.BytesIO(raw)) as a:
        info=a.info
        cap=next(k for k in info if k.startswith('cycles.') and k.endswith('.samples'))
        width=768 if res==768 else INSETS[r][2] if r in INSETS else 3840
        assert int(info['Frame'])==f and a.size==(width,width*9//16),(p,a.size,info['Frame'])
        camera=stamp(info['Camera'])
        wanted={'Machine':'Program','Shell':'Program','Valve':'LL • butterfly',
                'Reticle':'RS • synchronized insert','Interior':'Inspection'}
        if r in wanted:assert camera==wanted[r],(camera,p)
        prefix=cap[:-7]
        log.writerow([r,f,width,a.height,int(info[cap]),camera,info['Date'],info[prefix+'total_time'],
                      info[prefix+'render_time'],info[prefix+'synchronization_time'],hashlib.sha256(raw).hexdigest(),info.get('Note','')])
        assert a.mode=='RGB',(p,a.mode)
        pic=np.array(a)
    return pic

def assemble(folder,dest,width,interior=False):
    draft=width!=3840
    meta=dest.with_suffix('.ffmeta')
    title='机内近看' if interior else '一片晶圆的曝光之旅'
    meta.write_text(chapter_text(title,interior_chapters() if interior else chapters()),encoding='utf8')
    total=INTERIOR_TOTAL if interior else TOTAL
    order=(('Interior',j+1) for j in range(total)) if interior else frames()
    ff=['ffmpeg','-v','error','-xerror','-y','-f','rawvideo','-pix_fmt','rgb24',
        '-s','%dx%d'%(width,width*9//16),'-r',str(RATE),'-i','-','-f','ffmetadata','-i',str(meta),
        '-map','0:v:0','-map_metadata','1','-map_chapters','1','-an',
        '-filter_threads','2','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
        '-c:v','libx264','-threads','4','-crf','18' if draft else '15','-preset','veryfast' if draft else 'fast',
        '-g','48','-force_key_frames','chapters','-movflags','+faststart',str(dest)]
    with dest.with_suffix('.csv').open('w',encoding='utf8',newline='') as index,subprocess.Popen(ff,stdin=subprocess.PIPE) as proc:
        log=csv.writer(index)
        log.writerow(['reel','frame','width','height','cycles_sample_limit','camera','rendered_local','cycles_total_mm_ss','cycles_render_mm_ss','sync_mm_ss','png_sha256','cycles_note'])
        try:
            for n,(r,f) in enumerate(order,1):
                label=extra(f) if r=='Machine' else None
                a=load(folder,r,f,width,log)
                aux=load(folder,label,f,width,log) if label else None
                pic=a if interior else caption(a,r,f,aux)
                proc.stdin.write(memoryview(pic))
                if n%48==0:
                    index.flush()
                    print(n,'/',total,r,f,flush=True)
        finally:
            proc.stdin.close()
        assert n==total
        if proc.wait():raise subprocess.CalledProcessError(proc.returncode,ff)
    meta.unlink()

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('frames',type=Path)
    parser.add_argument('dest',type=Path)
    parser.add_argument('--draft',action='store_true')
    parser.add_argument('--interior',action='store_true')
    args=parser.parse_args()
    assemble(args.frames,args.dest,768 if args.draft else 3840,args.interior)
