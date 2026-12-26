"""24 fps negative cuts. Half-open frame intervals, zero-based from source."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RATE=24
# The machine has 8 s of extra establishing shots before the mask. Replace
# the old, purely illustrative cloud and keep the two nested microscope views.
BATCH=[
    ('Load',0,312,'洁净室、控制台与整机剖视'),
    ('Load',312,408,'批次准备与掩模就位'),
    ('Load',408,672,'进片、预对准与大气传片'),
    ('Load',672,843,'外门闭合、抽气均压'),
    ('Load',843,1128,'真空交接、顶针与静电夹持'),
    ('Load',1128,1320,'测高、对准与双台并行'),
    ('Load',1320,1464,'双台换位与首场定位'),
    ('Load',1464,1632,'驱动光传输、供锡与接锡'),
    ('Tin',0,312,'预脉冲、液膜和边缘飞散'),
    ('Plasma',0,144,'主脉冲加热锡靶'),
    ('Plasma',144,360,'温度、速度、电荷与光谱'),
    ('Plasma',360,480,'膨胀、复合与冷却'),
    ('Project',0,216,'回看一次发光、集光与投影'),
    ('Project',216,504,'首场完成、第二场同步和步进'),
    ('Project',504,696,'第三场中心的剂量累积'),
    ('Scan',0,240,'单场回看与曝光窗口'),
    ('Scan',240,384,'反射掩模剖面'),
    ('Scan',384,504,'空中像与离焦对照'),
    ('Scan',504,864,'光刻胶吸收与潜像'),
    ('Return',0,288,'回到整片、逐场写入'),
    ('Return',288,480,'双台回程、解吸取片'),
    ('Return',480,708,'返回气闸、隔离复压'),
    ('Return',708,912,'接回晶圆、送回轨道')]
SEGMENTS={'Load':(1,1632),'Project':(1849,2544),'Return':(2545,3456)}
def chapters():
    at=0
    for group,start,stop,name in BATCH:
        yield at,at+stop-start,group,start,name
        at+=stop-start
TOTAL=sum(b-a for _,a,b,_ in BATCH)
def master_time(t):
    if t<2:return t*2.5
    if t<3.5:return 5+(t-2)*2.
    if t<5:return 8+(t-3.5)*5/1.5
    return t+8+(24 if t>=69 else 0)+(36 if t>=98 else 0)
def camera_frame(n):
    # Feed additional samples into Blender before the first handling action.
    # 0.025-frame hold keys bracket each angular cut.
    j=n-1
    if j<120:return 1+j*48/120
    if j<192:return 49+(j-120)*.5
    if j<312:return 85+(j-192)*36/120
    return n-192

# Native scene ranges, one-based and inclusive. Local time never resets at
# a chapter within the same reel. The extra plates use the same camera time.
REELS=[('Machine',1,1632),('Tin',1,312),('Plasma',1,480),('Machine',1849,2544),
       ('Field',1,240),('Mask',1,144),('Focus',1,120),('Resist',1,360),('Machine',2545,3456)]
INSETS={'Shell':(193,257,3840),'Valve':(751,843,1152),'Reticle':(2113,2280,1664)}
def extra(frame):
    for label,(a,b,w) in INSETS.items():
        if a<=frame<=b:return label
def frames():
    for r,start,end in REELS:
        for f in range(start,end+1):yield r,f

def shutter(camera,frame):
    # Only the two fast camera moves in the third-field macro, clear of the cuts.
    if camera=='Program' and (2354<=frame<=2405 or 2499<=frame<=2543):
        return .35
    return 0

def chapter_text(title,entries):
    txt=f';FFMETADATA1\ntitle=W17 · {title}  /  Cycles 4K\n'
    for k,(a,b,g,o,name) in enumerate(entries,1):
        txt+='[CHAPTER]\nTIMEBASE=1/24\nSTART=%d\nEND=%d\ntitle=%02d  %s\n'%(a,b,k,name)
    return txt
