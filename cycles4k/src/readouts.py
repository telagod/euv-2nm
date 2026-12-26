"""Editorial typography for the native microscope and 3D diagnostics. Design coordinates 1920 × 1080."""
from pathlib import Path
import sys,numpy as np
from edit import ROOT
models=ROOT/'models'
sys.path.insert(0,str(models/'slowmotion'/'src'))
from imaging import local_ms,DWELL
from captions import Page,source,machine,reticle,GOLD,WHITE,STEEL,LIGHT
sys.path.insert(0,str(models/'plasma4k'/'src'))
from camera import shot
spectra=dict(np.load(models/'plasma4k'/'spectrum.npz'))
euv=np.genfromtxt(models/'plasma4k'/'moments.csv',delimiter=',',names=True)
absorbed=np.load(models/'slowmotion'/'absorption.npz')
pulse=absorbed['time_ms']
counts=np.r_[0,np.cumsum(np.bincount(absorbed['pulse']))]

def plasma(pic,f):
    p=Page(pic)
    i=f-1
    row=euv[i]
    t=row['t_ns']
    signal=100*spectra['band'][i]/spectra['band'].max()
    if t<-9:
        title='主脉冲抵达'
        text='波长 10.6 μm 的红外激光从左侧照射锡靶，迎光面开始电离。'
    elif t<0:
        title='加热与碰撞电离'
        text='电子与锡离子碰撞，更多电子获得足够能量离开离子。'
    elif t<9:
        title='锡离子的极紫外辐射'
        text='多种电荷态的锡离子共同辐射，部分光子又被等离子体吸收。'
    elif t<22:
        title='膨胀与降温'
        text='等离子体向迎光一侧膨胀。随着温度下降，窄带辐射逐渐减弱。'
    else:
        title='复合与冷却'
        text='离子重新俘获电子，平均电荷下降。右侧液态锡膜仍在反冲。'
    p.heading('01    /    Sn    RADIATION HYDRODYNAMICS',title,'相对主脉冲峰值   /   纳秒慢镜',f'{t:+07.3f} ns')
    for k,(title_,value) in enumerate((('电子温度',f"{row['temperature_eV']:.1f} eV"),
                ('平均电荷',f"{row['Zbar']:.2f} e"),('轴向流速',f"{row['vx_kms']:.1f} km/s"))):
        p.txt(88,235+46*k,title_,22,STEEL)
        p.txt(410,235+46*k,value,24,WHITE,'Mono','right')
    p.txt(89,382,'窄带信号',22,GOLD)
    p.txt(412,382,f'{signal:.2f} %',24,GOLD,'Mono','right')
    p.progress(91,418,317,signal/100,GOLD)
    distance=50*1920/shot(f,0)[3]
    p.bar(92,850,distance,'50 µm')
    if 145<=f<=360:
        p.txt(1168,174,'电子温度与流速',24,WHITE,'Bold')
        p.txt(1513,174,'13.5 nm  /  窄带伪彩',24,WHITE,'Bold')
        p.txt(1167,482,'0 – 40 eV',18,LIGHT,'Mono')
        p.txt(1475,482,'箭长按流速缩放',17,STEEL,'Regular','right')
        p.txt(1513,482,'相对辐亮度  /  对数显示',18,STEEL)
        p.txt(1168,529,'离子电荷态',23,WHITE,'Bold')
        p.txt(1816,529,'按窄带发射率加权',18,STEEL,'Regular','right')
        for j in range(0,17,2):p.txt(1187+j*38.25,652,str(j),18,STEEL,'Mono','mid')
        p.txt(1168,692,'侧视光谱',23,WHITE,'Bold')
        p.txt(1428,692,'含自吸收',19,GOLD)
        p.txt(1586,692,'光学薄极限',19,STEEL)
        p.txt(1818,692,'nm',19,STEEL,'Mono','right')
        for j in range(5):p.txt(1169+162*j,858,'%.1f'%(12.6+.9*j),18,STEEL,'Mono','mid')
        note='温度、流速和电荷按窄带发射率加权  /  光谱用平方根显示  /  蓝条为 2% 带宽  /  窄带信号按侧视峰值归一'
    else:
        note='可见光体渲染与虚拟照明  /  左栏为窄带发射率加权量，信号按侧视峰值归一  /  每帧 125 ps'
    p.subtitle(text,note)

def instrument(pic,f,focus):
    p=Page(pic)
    if focus:
        z=-100*(1-(f-1)/119)**1.55
        p.heading('02    /    W17    AERIAL IMAGE','从掩模图案到空中像','离焦量  /  晶圆面',f'{z if f!=120 else 0:+06.1f} nm',LIGHT)
        names=('理想反射开口  /  折算到晶圆面','相对光强  /  高度与亮度')
        p.subtitle('逐步回到焦平面，观察圆形光瞳怎样改变线条和间隙。','256 nm 方形窗口  /  λ = 13.5 nm  /  NA = 0.33  /  环形照明标量近似  /  起伏仅表示强度')
    else:
        time=local_ms(f)
        n=int(np.searchsorted(pulse,time,'right'))
        names=('累计入射剂量','胶层中的光子吸收' if f<289 else '吸收计数  /  每格 2 × 2 nm')
        p.heading('02    /    W17    PHOTORESIST','光刻胶中的曝光记录',
                 '参考亮区  /  累计剂量',f'{30*n/len(pulse):05.2f} mJ/cm²',LIGHT)
        if f<289:
            title='随晶圆移过狭缝，局部剂量逐次累积。每个亮点代表一个被吸收的光子。'
            note='30 nm 光刻胶  /  金色为上半层，青色为下半层  /  点的大小为显示所需  /  左侧高度表示相对剂量'
            p.txt(1408,923,f'{counts[n]:,}  events',25,GOLD,'Mono','mid')
        else:
            title='同一组吸收事件在不同观察尺度下呈现不同的颗粒感。'
            note='右侧高度表示计数  /  改变读出平滑宽度，用于观察光子统计起伏  /  不模拟酸扩散、显影或刻蚀'
            p.txt(1408,923,'读出宽度  σ = %.2f nm'%((f-289)*3/71),24,GOLD,'Regular','mid')
        p.txt(514,923,f'{n} / 333     {time:.3f} ms',25,LIGHT,'Mono','mid')
        p.subtitle(title,note)
    for i,x in enumerate((514,1406)):
        p.txt(x,184,names[i],26,GOLD if i==int(not focus) else LIGHT,'Bold','mid')

def apply(pic,reel,f):
    if reel=='Tin':source(pic,f)
    elif reel=='Field':machine(pic,f)
    elif reel=='Mask':reticle(pic,f)
    elif reel=='Plasma':plasma(pic,f)
    else:
        assert reel in ('Focus','Resist')
        instrument(pic,f,reel=='Focus')
