"""Metres. Public envelope, image measurements, and explicit schematic choices."""
W,D,H = 10.30,3.20,3.40
F = -D/2
# ASML 1920 x 1080 left view. Undo perspective from two end heights.
SEAMS = (439,520,598,674,736,796,895,972,1045,1114,1180,1243,1305,1364,1421,1475,1526)
def xfront(px):
    u=(px-SEAMS[0])/(SEAMS[-1]-SEAMS[0])
    return W*u/(u+(1-u)*504/346)
P=[xfront(px) for px in SEAMS]
SPLIT=H*(749-507)/504
STEP=H*(646-405)/346
# P62 slide 16, rasterized at width 1550. X,Z from lower-left of enclosure.
def fx(px):
    return W*(px-84)/(982-84)
def fz(py):
    return H*(595-py)/(595-297)
EX,ME=round(fx(490),3),round(fx(393),3)
SY=-.24
WZ=round(fz(498),3)
RX,RZ=round(fx(498),3),round(fz(372),3)
RADIUS=.150
FIELD=(.026,.033)
MAG=4
AIR,TRANSFER=1.72,2.58
LIFT=WZ+.031
SHELL='01  外罩 · Front & service doors'
SKINS='02  围护 · Roof and end panels'
BASE='03  机架 · Isolation & chassis'
ROOM='80  洁净室 · Bay and access'
LAMP='90  摄影 · Bay softboxes'

OPTICS='14  投影 · Six mirrors'
ILLUM='13  照明 · Relay optics'
MASK='12  掩模 · Reticle stage'
CORE='15  腔体 · Vacuum backbone'
COVERS='16  前盖 · Chamber lids'
SOURCE='10  光源 · Tin & collector'
VESSEL='11  剖开 · Vessel front half'
DRIVE='17  传输 · CO2 beam transport'
FLOW='60  伪彩 · Rays not to scale'
MARKS='61  色标 · Ray key'
STAGES='20  双台 · Planar motors'
SENSORS='21  测量 · Level sensor'
ROBOT='22  交接 · Vacuum SCARA'
LOCK='23  气闸 · Slit valves'
HANDLER='24  进片 · Track handoff'
PODS='25  掩模装载 · Pod shuttle'
ROUTE='62  伪彩 · Wafer route'
UTIL='30  配套 · Pumps and cooling'
SERV='31  接口 · Gas & electronics'
PLANT='81  厂务层 · Subfab'
CONST='91  摄影 · Inspection lights'
SWAP='63  伪彩 · Stage exchange'
BTS='19  地下 · BTS lower section'
BTSCOVER='32  管罩 · BTS front half'
EMISSION='64  伪彩 · Plasma and CO2'
BAYSLAB='82  剖面 · Service slab'
