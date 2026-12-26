"""Chinese captions and calibrated overlays. Design space 1920 × 1080."""
from pathlib import Path
import os,math
import numpy as np,cv2
from functools import lru_cache
from PIL import Image,ImageFont,ImageDraw
from dynamics import *
from imaging import DWELL
WHITE=(247,249,248)
STEEL=(171,191,212)
GOLD=(255,193,113)
LIGHT=(111,224,230)
DARK=(4,12,22)
@lru_cache(32)
def font(size,face):
    if face=='Mono':
        return ImageFont.truetype(os.getenv('FILM_MONO','/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'),size,layout_engine=ImageFont.Layout.BASIC)
    path=Path(os.getenv('FILM_FONTS','/usr/share/fonts/opentype/noto'))
    return ImageFont.truetype(str(path/('NotoSansCJK-'+face+'.ttc')),size,index=2,layout_engine=ImageFont.Layout.BASIC)
@lru_cache(75)
def glyph(txt,size,face):
    F=font(size,face)
    l,t,r,b=F.getbbox(txt)
    im=Image.new('L',(r-l+4,b-t+4))
    ImageDraw.Draw(im).text((2-l,2-t),txt,font=F,fill=255)
    return np.asarray(im).copy()
class Page:
    def __init__(self,img,shade=False):
        self.im=img
        self.h,self.w=img.shape[:2]
        self.k=self.w/1920
        if shade:
            z=round(272*self.k)
            ramp=(1-.96*(1-np.linspace(0,1,z))**1.64).astype('f')
            for r,g in [(img[:z],ramp),(img[-z:],ramp[::-1])]:
                cv2.multiply(r,np.broadcast_to(g[:,None,None],r.shape).copy(),dst=r,dtype=cv2.CV_8U)
    def pt(self,x,y):return round(x*self.k),round(y*self.k)
    def txt(self,x,y,txt,sz,c=WHITE,b='Regular',align='left'):
        mask=glyph(txt,round(sz*self.k),b)
        h,w=mask.shape
        px,py=self.pt(x,y)
        px-={'left':0,'right':w,'mid':w//2}[align]
        py-=h//2
        assert 0<=px<=self.w-w and 0<=py<=self.h-h,(txt,px,py,w,h)
        p=self.im[py:py+h,px:px+w]
        a=mask[:,:,None].astype('f')/255.
        p[:]=p+a*(np.float32(c)-p)
    def line(self,x,y,u,v,c=WHITE,d=1):
        cv2.line(self.im,self.pt(x,y),self.pt(u,v),c,max(1,round(d*self.k)),cv2.LINE_AA)
    def dot(self,x,y,r,c):
        cv2.circle(self.im,self.pt(x,y),max(1,round(self.k*r)),c,-1,cv2.LINE_AA)
    def path(self,xy,c,d=1,closed=False):
        p=np.round(self.k*np.array(xy)).astype('i')
        cv2.polylines(self.im,[p],closed,c,max(1,round(self.k*d)),cv2.LINE_AA)
    def bar(self,x,y,w,label):
        self.line(x,y,x+w,y,WHITE,2)
        for xx in (x,x+w):self.line(xx,y-6,xx,y+6,WHITE,1.6)
        self.txt(x+w*.5,y-29,label,22,WHITE,'Mono','mid')
    def heading(self,chapter,main,tag,time,accent=GOLD):
        self.line(80,66,80,143,accent,4)
        self.txt(101,74,chapter,22,accent,'Mono')
        self.txt(99,126,main,39,WHITE,'Bold')
        self.txt(1839,74,tag,23,accent,'Regular','right')
        self.txt(1841,125,time,35,WHITE,'Mono','right')
    def subtitle(self,line,small):
        self.txt(80,966,line,33,WHITE,'Regular')
        self.txt(80,1021,small,23,STEEL)
    def progress(self,x,y,w,val,c):
        self.line(x,y,x+w,y,(50,68,91),4)
        self.line(x,y,x+val*w,y,c,4)
        self.dot(x+val*w,y,5,c)
def source(pic,f):
    t=time_sn(f)
    p=Page(pic)
    if f<73:
        title='液态锡滴'
        caption='一滴熔融锡进入激光焦区，直径约 25 μm。'
        note='跟随摄影机  /  锡滴速度约为 70 m/s  /  反射来自虚拟观察照明'
        tag='距预脉冲峰值'
    elif f<145:
        title='预脉冲与烧蚀反冲'
        caption='迎光面先汽化，向左喷出的物质使液滴向右反冲。'
        note='激光从左侧入射  /  暖白为宽带发光示意  /  预脉冲半高全宽取 10 ns'
        tag='相对预脉冲峰值'
    else:
        title='液膜展开'
        caption='液态锡横向铺展，边缘聚成液环并甩出小滴。'
        note='展开约 2 μs  /  液膜和小滴的总体积受约束'
        tag='预脉冲之后'
    value=(f'{abs(t):.1f} ns' if f<73 else f'{t:+.1f} ns' if f<145 else
           f'{t/1000:.3f} µs')
    p.heading('01    /    Sn     LASER PLASMA',title,tag,value)
    p.subtitle(caption,note)
    length=10 if view(t,f)[2]<153 else 25 if view(t,f)[2]<302 else 50
    p.bar(1644-length*960/view(t,f)[2],978,length*1920/view(t,f)[2],f'{length} µm')
    if 73<=f<145:
        x,y=1462,827
        a,b=(-25,45)
        p.txt(x,y-129,'激光功率  /  相对值',22,STEEL)
        p.line(x,y,x+362,y,(79,102,124),1.5)
        def pt(q):
            return x+362*(q-a)/(b-a),y-84*gaussian(q,10)
        p.path([pt(q) for q in np.linspace(a,b,130)],GOLD,2)
        u,v=pt(t);p.line(u,y+6,u,y-94,WHITE,1.25);p.dot(u,v,4,WHITE)
    elif 145<=f<313:
        p.txt(1484,489,'等效展宽直径',24,STEEL)
        p.txt(1480,552,'%.1f µm'%(2*radius(t)),39,WHITE,'Mono')
        p.progress(1482,600,281,t/2000,GOLD)
    return pic
def machine(pic,f):
    p=Page(pic,True)
    t,y,speed=scan(f)
    gate=RAMP<=t<=RAMP+ON
    if f<46:
        title='晶圆台进入扫描位置'
        cap='晶圆表面的色差来自薄膜和已有结构，最上方覆盖着连续的光刻胶。'
        note='W17  /  直径 300 mm  /  虚拟可见光观察  /  加速段关闭曝光'
    elif f<119:
        title='狭缝扫描'
        cap='固定的狭缝扫过晶圆上的一个曝光场，掩模以四倍速度反向运动。'
        note='金色标示不可见的 26 × 2 mm 曝光狭缝  /  晶圆 +0.30 m/s  /  掩模 −1.20 m/s'
    elif f<196:
        title='逐点累积剂量'
        cap='一个位置通过 2 mm 宽的狭缝约需 6.67 ms，对应约 333 次脉冲。'
        note='单场 26 × 33 mm  /  50 kHz 示例脉冲列  /  色层保持未显影状态'
    else:
        title='单场扫描结束'
        cap='曝光关闭，晶圆台减速。光刻胶内留下潜像，表面仍然平整。'
        note='接下来放大观察同一曝光场的掩模和晶圆局部  /  不含显影与刻蚀'
    p.heading('02    /    W17    FIELD SCAN',title,'开闸曝光' if gate else '曝光关闭',f'{t:06.2f} ms',LIGHT)
    p.subtitle(cap,note)
    p.txt(1840,955,'%.2f  m/s'%speed,31,WHITE,'Mono','right')
    p.txt(1840,1015,'晶圆台速度',22,STEEL,'Regular','right')
    return pic
def reticle(pic,f):
    p=Page(pic,True)
    p.heading('02    /    W17    RETICLE','反射式掩模','纳米结构放大示意','1.024 µm',LIGHT)
    if f<=66:
        p.subtitle('钼硅多层膜反射极紫外光，上方的钽基吸收层选择性地遮挡反射。','剖面样片  /  40 对钼硅层  /  钌盖层 2.5 nm  /  钽基吸收层 63 nm')
    else:
        p.subtitle('从掩模看向晶圆，图案反向投影，线性尺寸缩小为四分之一。','浅色开口对应反射区  /  单个周期从 1.024 μm 缩小到 256 nm')
    return pic
