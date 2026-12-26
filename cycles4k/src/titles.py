"""Chinese editorial overlay. The two images during the slow scan are simultaneous 3D cameras."""
import numpy as np,cv2
from PIL import Image,ImageFont,ImageDraw
from functools import lru_cache
from pathlib import Path
import os
from shots import *
from edit import RATE,TOTAL,master_time
CJK=Path(os.getenv('FILM_FONT_PATH','/usr/share/fonts/opentype/noto'))
MONO=Path(os.getenv('FILM_MONO_PATH','/usr/share/fonts/truetype/dejavu'))
white=(250,253,255); ice=(197,219,241); mint=(100,248,224); gold=(255,196,83); lilac=(216,168,255)
ink=(8,19,37)
@lru_cache(32)
def font(sz,mode):
    if mode=='num':return ImageFont.truetype(str(MONO/'DejaVuSansMono.ttf'),sz,layout_engine=ImageFont.Layout.BASIC)
    return ImageFont.truetype(str(CJK/('NotoSansCJK-'+mode+'.ttc')),sz,index=2,layout_engine=ImageFont.Layout.BASIC)
@lru_cache(340)
def glyph(line,sz,color,style):
    f=font(sz,style)
    l,t,r,b=f.getbbox(line)
    canvas=Image.new('RGBA',(r-l+6,b-t+6))
    ImageDraw.Draw(canvas).text((3-l,3-t),line,font=f,fill=color,stroke_width=1,stroke_fill=(0,9,25,76))
    rgba=np.array(canvas)
    alpha=np.repeat(rgba[:,:,3:4],3,axis=2).astype('f4')/255.
    return alpha,rgba[:,:,:3].astype('f4')*alpha
def annotate(im,sec,sample,inset):
    if sample:vp=np.asarray(sample['vp'])
    h,w=im.shape[:2]
    a=w/1920
    def pt(x,y):return round(x*a),round(y*a)
    def txt(x,y,line,sz,c=white,m='Regular',align='left'):
        alpha,rgb=glyph(line,max(9,round(sz*a)),c,m)
        r,d=alpha.shape[:2]
        xx,yy=pt(x,y)
        yy-=r//2
        if align=='right':xx-=d
        if align=='center':xx-=d//2
        xx=max(0,min(w-d,xx));yy=max(0,min(h-r,yy))
        crop=im[yy:yy+r,xx:xx+d]
        crop[:]=rgb+(1-alpha)*crop
    def block(x,y,b,d,c,alpha=1):
        x,y=pt(x,y);b,d=pt(b,d)
        roi=im[y:d,x:b]
        if alpha==1:roi[:]=c
        else:
            bg=np.broadcast_to(np.array(c,'u1'),roi.shape).copy()
            cv2.addWeighted(bg,alpha,roi,1-alpha,0,dst=roi)
    def line(x,y,b,d,c,th=2):cv2.line(im,pt(x,y),pt(b,d),c,max(1,round(th*a)),cv2.LINE_AA)
    def marker(pos,text,direction,c=gold):
        p=vp@(*pos,1)
        x=(p[0]/p[3]+1)*960;y=(1-p[1]/p[3])*540
        dx,dy=direction
        if not(36<x<1884 and 115<y<858):return
        if x+dx>1670:dx=-abs(dx)
        if x+dx<200:dx=abs(dx)
        u=x+dx;v=min(800,max(174,y+dy))
        line(x,y,u,v,c,2)
        cv2.circle(im,pt(x,y),max(2,round(7*a)),c,max(1,round(2*a)),cv2.LINE_AA)
        tw=76 if len(text)<5 else 128
        block(u-tw,v-26,u+tw,v+26,ink,.92)
        txt(u,v,text,27,c,'Bold','center')
    start,code,title,sub=shot(sec)
    idx=SHOTS.index(shot(sec))
    t=clock(sec)
    pose=handling(t)
    a0,b0,rs,scanrow=table(t)
    dx,dy,_,lit,k,done=scanrow
    body,angle,owner=pose[:3]
    outer,inner,pressure=gate(t)
    hue=lilac if 53<=sec<98 else gold if 9<=sec<53 or sec>=86 else mint
    block(64,52,361,115,ink,.92)
    block(64,52,71,115,hue)
    txt(90,82,'NXE:3800E',29,white,'num')
    txt(331,82,'/ %02d'%(idx+1),25,hue,'num','right')
    # A shot clock can jump scales many orders of magnitude; display units explicitly.
    if code in ('focus','relay','project'):descriptor='纳秒慢镜    /    EUV 伪彩'
    elif code=='flight':descriptor='锡滴放大    /    毫秒慢镜'
    elif code=='bts':descriptor='厂务层    /    光束示意'
    elif code=='mask':descriptor='批次准备    /    掩模仰视'
    elif code=='sync':descriptor='单场慢镜    /    双机位'
    elif code=='dose':descriptor='入射剂量    /    平顶狭缝近似'
    elif code=='map':descriptor='全片快放    /    潜像伪彩'
    elif code in ('outer','inner'):descriptor='气闸剖面    /    压力估算'
    elif code in ('vent','pump'):descriptor='双门互锁    /    压力估算'
    elif code in ('track','send','exit'):descriptor='涂胶显影轨道    /    设备边界'
    elif code in ('cut','front','panel'):descriptor='三维研究模型    /    工序演示'
    elif code in ('parallel','swap','back'):descriptor='W17  主片     /     W16  并行片'
    else:descriptor='W17    /    '+('已曝光' if t>=END else '曝光中' if t>=GATE else '待曝光')
    block(1422,52,1856,115,ink,.91)
    txt(1828,82,descriptor,26,hue,'Bold','right')
    if code in ('air','vac','vacout','send','swap','back','parallel','track','exit'):
        marker(sample['W17'],'W17',(-139,-153),gold)
        if code in ('swap','back','parallel'):
            marker(sample['W16'],'W16',(145,142 if a0[1]>=SY else -133),mint)
    if code=='flight':
        if sample['tin']:marker(sample['tin'],'Sn',(-96,-145),gold)
    if code=='cut' and sec>=4.31:
        for xyz,label_,color in [((1.69,-.24,1.14),'传片',gold),((4.07,-.24,1.13),'双台',mint),((6.47,-.24,.61),'光源',lilac)]:
            marker(xyz,label_,(93,-162),color)
    if code=='level':
        # Heights relative to an assumed tilted/bowed resist. Only on-wafer probes report.
        platform=sample['table']
        block(1400,152,1856,355,ink,.9)
        txt(1426,189,'相对片高   /   假设面形',27,mint,'Bold')
        for j,offset in enumerate([-.098,0,.098]):
            x=ME+offset-platform[0]
            y=SY-platform[1]
            reading=100*x-77*y+28*((x*x+y*y)/.15**2-.5)
            value=f'{reading:+z5.1f} nm' if sample['channels'][j] else '---'
            txt(1429,237+j*42,'Z%d'%(j+1),26,ice,'num')
            txt(1833,237+j*42,value,27,white,'num','right')
    if code=='mask':
        plate=sample['mask']
        delta=1000*hypot(plate[0]-RX,plate[1]-SY)
        block(71,160,489,221,ink,.91)
        txt(93,191,'粗定位偏差',26,mint,'Bold')
        txt(460,191,'%.2f mm'%delta,26,white,'num','right')
    if code=='pump':
        # Direct inspection camera inside the machined bore.
        u,v=pt(88,179);uw,vh=pt(453,255)
        block(80,171,549,502,ink,.94)
        im[v:v+vh,u:u+uw]=cv2.resize(inset,(uw,vh),interpolation=cv2.INTER_AREA)
        txt(99,466,'抽气蝶阀   /   内窥',26,mint,'Bold')
        txt(526,466,'%4.1f deg'%(sample['angle']*180/pi),25,white,'num','right')
    if code=='step':
        def project(p):
            q=vp@(*p,1)
            return ((q[0]/q[3]+1)*960,(1-q[1]/q[3])*540)
        for i,c,text in [(2,mint,'02   已曝光'),(3,gold,'03   待曝光')]:
            o=sample['f'+str(i)]
            edge=[project((o[0]+.013*x,o[1]+.0165*y,WZ)) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            for p1,p2 in zip(edge,edge[1:]+edge[:1]):line(*p1,*p2,c,2)
            q,r=project((o[0]+.013,o[1],WZ))
            if 135<r<845:
                line(q,r,q+94,r,c,2)
                block(q+94,r-28,q+295,r+28,ink,.93)
                txt(q+195,r,text,26,c,'Bold','center')
        block(68,157,481,236,ink,.9)
        txt(88,197,'步进量',26,gold,'Bold')
        txt(453,197,'%5.2f mm'%((SY-HALF-b0[1])*1000),29,white,'num','right')
    if code=='dose':
        # Follow the centre of the physical third field, not the screen centre.
        pos=sample['f3']
        d=DOSE*sat(.5+(pos[1]-SY)/SLIT) if t<CENTRE+ON/2 else DOSE
        marker((pos[0],pos[1],WZ+.00015),'P 03',(-165,-133),gold)
        block(1260,179,1857,743,ink,.961)
        txt(1292,223,'P 03    /    参考亮区',31,gold,'Bold')
        txt(1295,292,'表面入射剂量',28,ice)
        txt(1826,292,'%5.2f mJ/cm²'%d,31,white,'num','right')
        line(1297,342,1823,342,(54,79,108),10)
        if d>0:line(1297,342,1297+526*d/DOSE,342,lilac,10)
        txt(1292,407,'30 nm 胶层    /    吸收示例',27,ice)
        for i in range(16):
            fraction=exp(-ABSORB*THICK*(i+.5)/16)
            fill=d/DOSE*fraction
            tone=tuple(int(a+b*fill) for a,b in ((15,112),(36,144),(60,181)))
            block(1299,453+i*11,1668,463+i*11,tone)
        line(1298,635,1669,635,(129,153,186),8)
        txt(1818,465,'0 nm',25,ice,'num','right')
        txt(1818,619,'30 nm',25,ice,'num','right')
        txt(1292,691,'吸收光子期望值',26,ice)
        photons=d*10*(1-exp(-ABSORB*THICK))*13.5e-9/(6.62607015e-34*C)*1.e-18
        txt(1824,691,'%4.2f / nm²'%photons,28,mint,'num','right')
    if code=='sync':
        u,v=pt(1126,159);uw,vh=pt(730,411)
        block(1122,155,1861,631,ink,.96)
        im[v:v+vh,u:u+uw]=cv2.resize(inset,(uw,vh),interpolation=cv2.INTER_AREA)
        txt(1150,599,'掩模台   /   同步仰视',27,lilac,'Bold')
        txt(1836,599,f'{rs*1000:+z6.1f} mm',26,white,'num','right')
        block(1122,647,1861,797,ink,.93)
        for y,name,c,val in [(692,'RS',lilac,rs),(752,'WT',gold,dy+GRID[k][1])]:
            txt(1146,y,name,27,c,'num')
            line(1222,y,1816,y,(63,89,121),3)
            line(1519,y-15,1519,y+15,ice,2)
            line(1519,y,1519+val*3030,y,c,7)
            cv2.circle(im,pt(1519+val*3030,y),max(3,round(7*a)),c,-1,cv2.LINE_AA)
    # Chapter heading, process variable, status line.
    metric='';state=''
    if code in ('front','panel','cut','mask'):
        metric=['13.5 nm','RET  04','0.33 NA','104 × 132 mm'][idx]
        state=['极紫外光刻','批次联锁','反射式光学系统','掩模有效区'][idx]
    elif code in ('outer','inner','pump','vent'):
        metric=('%.1f Pa'%pressure if pressure<1000 else '%.2f kPa'%(pressure/1000))
        def tag(x):return '开启' if x>.999 else '关闭' if x<.001 else '移动'
        state='外门'+tag(outer)+'    /    内门'+tag(inner)
    elif code=='exit':
        metric='W17    /    61'
        state='曝光完成    ·    返回轨道'
    elif code in ('track','pickup','air','vac','seat','release','vacout','send'):
        metric='W17   /   '+owner
        state={'TRACK':'旋转托盘','AIR':'大气机械臂','LOCK':'气闸顶针','VAC':'真空机械臂','PIN':'工件台顶针','ESC':'静电吸附'}[owner]+'承载'
    elif code=='level':
        metric=f'X {(b0[0]-ME)*1000:+z4.0f}    Y {(b0[1]-SY)*1000:+z4.0f} mm'
        state='高度采样' if t<29.82 else '对准标记'
    elif code=='back':
        metric='61 / 61'
        state='完整场已曝光'
    elif code in ('swap','parallel','center'):
        metric='A   /   B'
        state='协同换位' if code in ('swap','back') else '曝光侧与测量侧'
    elif code=='flight':
        metric='%5.2f ms'%max(0,(t-SHOT+.004285327)*1000)
        state='飞行时间    /    70 m/s'
    elif code in ('focus','relay','project'):
        metric='%5.2f ns'%((t-SHOT)*1e9)
        state='自等离子体发光起'
    elif code=='dose':
        metric='%5.2f ms'%min(SLIT/VSCAN*1000,max(0.,1000*(t-CENTRE+SLIT/(2*VSCAN))))
        state='此点的累计照射时间'
    elif code=='bts':
        metric='CO2    /    BTS'
        state='脉冲串包络示意'
    else:
        metric='%02d / %02d'%(done,N)
        state='已完成场数' if code=='map' else '完成场数    /    匀速开光' if lit else '完成场数    /    关光定位'
    if code=='cut' and sec<4.31:
        title,sub='整机剖视','沿青色线展开数字剖面，机架与内部组件保持原位'
    if code=='dose' and sec>=96:
        sub='接下来回看一次完整扫描，再放大掩模图案和胶层内部'
    txt(65,917,title,62 if code=='front' else 53,white,'Bold')
    txt(66,994,sub,34,white)
    txt(1854,925,metric,42,hue,'num','right')
    txt(1854,994,state,30,ice,'Regular','right')
    block(66,1046,1854,1049,(78,99,128))
    block(66,1046,max(67,66+1788*master_time(sec)*RATE/TOTAL),1050,hue)
    for v in [5,9,20,31,39,47,53,60,69,80,90,98,110,123,132]:
        x=66+1788*master_time(v)*RATE/TOTAL
        block(x,1043,x+3,1053,ice)
