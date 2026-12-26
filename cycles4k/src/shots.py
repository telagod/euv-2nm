"""Edit decision list. Seconds, shot code, title, short annotation."""
from cycle import *
from layout import RX,RZ
SHOTS=[
(0,'front','一片晶圆的曝光之旅','NXE:3800E   /   2 nm 逻辑节点   ·   EUV 13.5 nm   ·   NA 0.33'),
(2,'panel','批次启动','操作端确认任务，前方双口供掩模使用'),
(3.5,'cut','进入曝光机','左侧传片，中部测量与曝光，右侧产生极紫外光'),
(5,'mask','掩模就位','每批次准备一次，从下方观察掩模托举、夹紧与对准'),
(9,'track','进片与预对准','外部轨道送来涂胶晶圆，旋转托盘定位边缘标记'),
(13,'pickup','大气侧取片','叉片插入，中心托盘下降，四个接触垫承接晶圆'),
(16,'air','送往气闸','两段关节协同，腕部带片转向外门'),
(20,'outer','外门隔离','顶针接片，叉片退出后外门下落'),
(23.25,'pump','抽气与均压','双门闭锁，压差降至模型阈值才允许开内门'),
(27.125,'inner','真空侧取片','内门升起，顶针下降，把 W17 交给真空机械臂'),
(31,'vac','进入工件台','腕部转向测量位，内门复闭'),
(35,'seat','顶针与静电吸附','三针抬片，叉片退出，晶圆下降贴合 B 台'),
(39,'level','测量与对准','测高光用红色示意，越出片边的通道关闭，横移读取对准标记'),
(43,'parallel','双台并行','左侧 B 台测量 W17，右侧 A 台同步曝光 W16'),
(47,'swap','双台换位','两台保持姿态，沿相反的半椭圆轨迹绕行'),
(51,'center','锁定首场','W17 到达投影物镜下方，工件台进入扫描起点'),
(53,'bts','楼下的驱动激光','二氧化碳激光经两面转折镜，穿过集光镜中心孔抵达锡滴'),
(56,'flight','锡滴飞行','供锡端按重力补偿角发射，对侧接收未命中的示意锡滴'),
(60,'micro','预脉冲展靶','锡滴受到反冲，展开为薄液片，边缘形成液环并甩出小滴'),
(66.5,'plasma','主脉冲激发','展靶被加热，形成发射 13.5 nm 极紫外光的等离子体'),
(69,'focus','集光与中间焦点','回到主脉冲发光时刻，观察反射光线向中间焦点汇聚'),
(72,'relay','四镜照明','沿紫色主光线观察 I1 至 I4，光束向上入射反射式掩模'),
(75,'project','六镜投影','掩模反射后，经 P1 至 P6 抵达晶圆面'),
(78,'land','首场曝光','伪彩光线加粗显示，潜像沿狭缝扫过的方向累积'),
(80,'sync','反向同步扫描','固定狭缝下，掩模与晶圆反向运动，位移比 4 ∶ 1'),
(87,'step','关光步进','移动一个场距后反向扫描，曝光只在匀速段开启'),
(90,'dose','狭缝下的一点','跟随第三场中心，观察局部入射剂量与胶层吸收'),
(98,'map','逐场写入','回到 W17 全片，蓝紫至青绿标记写入顺序，省略边缘场'),
(110,'back','完成曝光，返回交接位','B 台携 W17 绕回测量侧，A 台同步避让'),
(114,'release','解除吸附','静电夹持释放，三根顶针抬片，真空叉片承接'),
(118,'vacout','返回气闸','真空机械臂反向运送，外门保持关闭'),
(123,'vent','隔离与复压','内门关闭后通气，恢复至外部压力再开启外门'),
(127.5,'send','大气侧接回','回到外门取片，已曝光的 W17 仍在同一副叉片上'),
(132,'exit','送出曝光机','托盘接片，返回外部轨道进行后续显影')]
def shot(sec):
    return next(row for row in reversed(SHOTS) if sec>=row[0])

# Target, viewing direction from target and field width, in metres.
def view(t):
    sec0,code,_,_=shot(t)
    t1=next((item[0] for item in SHOTS if item[0]>t),DURATION)
    k=sat((t-sec0)/(t1-sec0))
    e=ease(k,0,1)
    x,y,z=handling(clock(t))[0]
    if code=='front':return (4.77,0,1.66),(-.58+.16*k,-1,.157),14.6-1.2*k
    if code=='panel':return (3.00,-1.60,1.32+.015*k),(-.26+.24*k,-1,.047),2.12-.28*k
    if code=='cut':return (5.0-1.15*e,0,1.55),(-.12+.15*k,-1,.19),12.1-3.84*e
    if code=='mask':return (RX,SY,RZ+.008),(.21-.29*e,-.84+.39*e,-1),.474-.094*k
    if code=='track':return (x*.70+.015,SY,1.12),(-.39+.5*k,-1,1.12),1.40-.58*e
    if code=='pickup':return (.36,SY,1.118),(.26-.25*k,-1,.23-.17*k),.87-.23*e
    if code=='air':return (.895+.50*(x-.87),-.36+.4*(y-SY),1.06),(.05-.29*k,-1,1.46),1.68
    if code in ('outer','inner'):
        a=code=='outer'
        return (1.58 if a else 1.96,SY,1.137),((-1 if a else 1)*(.65-.46*k),-1,.69),1.21+.22*k
    if code in ('pump','vent'):return (AIR,-.286,.987),(-.35+.72*k,-1,.51),1.84-.14*k
    if code=='vac' or code=='vacout':
        return (2.69+.6*(x-2.67),-.34+.41*(y-SY),1.08),(.04-.34*k,-1,1.22),1.92
    if code=='seat' or code=='release':return (ME-.034,SY,1.112),(-.33+.44*k,-1,.088+.112*k),.676-.131*k
    if code=='level':return (ME,SY,1.12),(-.32+.61*k,-1,.21),.90+.11*k
    if code=='parallel':return (4.09,SY,1.14),(-.17+.26*k,-1,.48),2.43-.19*k
    if code in ('swap','back'):return (4.105,SY,1.025),(-.16+.30*k,-.51,1),2.74-.25*sin(pi*k)
    if code=='center':return (EX,SY,WZ),(-.5+.4*k,-1,.87),1.28-.61*k
    if code=='bts':return (8.27-k*.98,SY,-.453+.42*e),(.14-.24*k,-1,.16),5.94-.53*k
    if code=='flight':return (6.514-.067*k,SY,.616),(-.69+.41*k,-1,.32),1.48-.46*k
    if code=='micro':
        # Follow the moving droplet, including the axial momentum kick.
        dt=(clock(t)-SHOT)*1e6
        d=(kick(dt*1e-6+PRE)-kick(PRE))*1000
        return (6-.04770*dt-.405*d,.04668*dt,9.997-.0211*dt+.9143*d-.012*e),(-.81+.56*e,-1,.19+.23*e),.115+.285*ease(dt,-2.54,-.17)
    if code=='plasma':return (6,0,9.985-.022*k),(-.25+.46*k,-1,.42+.31*k),.400+.09*k
    if code=='focus':return (6.48-.27*e,SY,.49+.68*e),(-.38+.54*k,-1,.36-.25*k),1.72-.70*ease(k,.55,1)
    if code=='relay':return (5.61-.49*e,SY,1.79),(.05-.16*k,-1,.046),3.96-.66*e
    if code=='project':return (4.66-.18*k,SY,1.92-.15*e),(-.16+.26*k,-1,.03),3.42-.30*k
    if code=='land':return (EX,SY,WZ),(.24-.2*k,-1,.98),.53-.25*e
    if code=='sync':return (EX+.017,SY-.003+.3*(y-SY),WZ),(-.018+.035*k,-.43,1),.112-.008*e
    if code=='step':return (EX+.012,SY-.033,WZ),(.115-.16*k,-.27,1),.221-.009*k
    if code=='dose':
        a=ease(k,0,.27)-ease(k,.76,1)
        uy=table(clock(t))[1][1]+GRID[2][1]-SY
        return (EX+.0026*a,SY+uy*a-.00075*a,WZ),(-.24+.43*k,-.45+.09*k,1),.072-.052*a
    if code=='map':return (EX+ .71*(x-EX),SY+.71*(y-SY),WZ),(-.11+.22*k,-.39,1),.912-.074*sin(pi*k)
    if code=='send':return (.912+.59*(x-.90),-.31+.4*(y-SY),1.08),(.18-.4*k,-1,1.29),1.86
    if code=='exit':return (x*.76+.061,SY,1.12),(-.26-.3*k,-1,1.03),.83+.67*e
    raise KeyError(code)

# Static inspection shots. Output name, title, camera frame, subject, direction and width in metres.
CLOSEUPS=[
    ('A-Track','进片与预对准',484,(.249,SY,1.129),(.35,-1,.56),.535),
    ('B-Robot','大气机械臂',738,(.944,.007,.938),(.29,-1,1.12),.908),
    ('C-Valve','气闸与执行器',804,(1.689,-.236,1.363),(-.56,-1,1.13),1.135),
    ('D-Chuck','顶针与静电吸附盘',999,(ME+.02,SY,WZ+.005),(.42,-1,.44),.154),
    ('E-Probe','晶圆测高探头',1166,(ME-.008,SY,WZ+.097),(.27,-1,-.14),.625),
    ('F-Exchange','双台交错换位',1364,((EX+ME)*.5,SY,WZ-.07),(-.29,-.65,1),2.45),
    ('G-Source','集光与供接锡',1593,(6.46,SY,.57),(-.43,-1,.72),1.91),
    ('H-Relay','照明级镜架',1441,(5.39,.009,2.302),(.36,-1,-.395),1.035),
    ('I-Projection','投影出射筒',1441,(EX-.036,SY,WZ+.119),(.32,-1,.74),.797)]

# Continuous rephotography. Each shot maps a Machine frame interval to 3 seconds.
INTERIOR_N=72
INTERIOR_WINDOWS=[(436,502),(578,671),(736,766),(1081,1128),(1134,1201),
                  (1322,1414),(1849,1920),(1921,1992),(2115,2279)]
INTERIOR_TOTAL=INTERIOR_N*len(INTERIOR_WINDOWS)
def interior_chapters():
    for j,(_,title,*_) in enumerate(CLOSEUPS):
        yield j*INTERIOR_N,(j+1)*INTERIOR_N,'Interior',j*INTERIOR_N,title
