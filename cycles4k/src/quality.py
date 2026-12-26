"""Measure the actual encoded luma against re-captioned UHD negatives."""
import json,math,subprocess
from PIL import Image
import numpy as np
from compose import caption
from edit import frames,ROOT,RATE

def compare(movie,n,ref):
    # n is the zero-based frame at 24 fps. Use the decoded limited-range Y
    # plane directly, with no chroma upsampling or player RGB conversion.
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','4',
        '-ss','%.9f'%(n/RATE),'-i',str(movie),'-frames:v','1','-pix_fmt','yuv420p','-f','rawvideo','-'])
    h,w=ref.shape[:2]
    assert (w,h)==(3840,2160) and len(raw)==w*h*3//2
    y=np.frombuffer(raw,'u1',count=w*h).reshape(h,w)
    target=np.rint(16+ref.astype('f')@np.array([.2126,.7152,.0722],'f')*(219/255))
    diff=abs(y-target)
    rms=math.sqrt(float(np.mean(diff**2,dtype='d')))
    return dict(frame=n+1,Y_rms=rms,Y_psnr_db=20*math.log10(219/rms),
                Y_MAE=float(diff.mean(dtype='d')),Y_error_p99=float(np.percentile(diff,99)))

if __name__=='__main__':
    report={}
    order=list(frames())
    for name,row in json.loads((ROOT/'provenance.json').read_text())['reels'].items():
        if 'example' not in row:continue
        with Image.open(ROOT/row['example']) as img:
            f=int(img.info['Frame'])
            expected=np.array(img) if name=='Interior' else caption(np.array(img),name,f)
        if name=='Interior':
            result=compare(ROOT/'Interior-4K.mp4',f-1,expected)
        else:
            result=compare(ROOT/'NXE-Cycles-4K.mp4',order.index((name,f)),expected)
        report[name]=result
        print(name,result,flush=True)
    assert len(report)==8 and max(row['Y_rms'] for row in report.values())<4.
    (ROOT/'quality.json').write_text(json.dumps(report,indent=2)+'\n')
