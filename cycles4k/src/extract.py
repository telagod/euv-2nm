"""Provide the two slow-motion reels without re-encoding a single frame."""
from pathlib import Path
import json,subprocess
from edit import ROOT,RATE,TOTAL,frames,chapters,chapter_text

def packets(file):
    raw=subprocess.check_output(['ffprobe','-v','error','-of','json','-select_streams','v:0',
        '-show_packets','-show_data_hash','sha256','-show_entries','packet=flags,data_hash',str(file)])
    return json.loads(raw)['packets']

def cut(source,all_packets,dest,start,end,title):
    segment=all_packets[start:end]
    assert 'K' in segment[0]['flags'] and start%RATE==0
    local=[(a-start,b-start,g,o,t) for a,b,g,o,t in chapters() if start<=a<end]
    assert local[0][0]==0 and local[-1][1]==len(segment)
    subprocess.run(['ffmpeg','-v','error','-xerror','-nostdin','-y','-ss',str(start//RATE),'-i',str(source),
        '-f','ffmetadata','-i','pipe:0','-map','0:v:0','-map_chapters','1','-map_metadata','1',
        '-c:v','copy','-frames:v',str(len(segment)),
        '-movflags','+faststart',str(dest)],input=chapter_text(title,local).encode(),check=True)
    assert packets(dest)==segment
    subprocess.run(['ffmpeg','-v','error','-xerror','-nostdin','-threads','4','-i',str(dest),'-f','null','-'],check=True)
    return dict(file=dest.name,first=start+1,last=end,frames=len(segment),seconds=len(segment)/RATE,
                h264_packets_match=True,chapters=len(local))

if __name__=='__main__':
    src=ROOT/'NXE-Cycles-4K.mp4'
    whole=packets(src)
    assert len(whole)==TOTAL
    feed=list(frames())
    proof=[]
    for a,name,title in [('Tin','Source','锡靶与等离子体'),('Field','Exposure','晶圆曝光')]:
        start=feed.index((a,1))
        end=next(k for k in range(start,len(feed)) if feed[k][0]=='Machine')
        proof.append(cut(src,whole,ROOT/(name+'-4K.mp4'),start,end,title))
    (ROOT/'excerpts.json').write_text(json.dumps(proof,indent=2)+'\n')
