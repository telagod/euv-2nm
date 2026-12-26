"""blender -b --factory-startup --python-exit-code 1 -P src/build.py"""
import sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from geometry import *
from layout import *
from housing import housing
from optics import optics
from stages import decks,transfer
from facility import room,plant
from chambers import casing,utilities,WALL,BACK

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
materials()
housing()
optics()
decks()
transfer()
casing()
utilities()
room()
plant()
group(CONST)
light('Bench key',(3.26,-2.334,2.645),(4.97,.03,1.403),91,1.661,(.79,.91,1),.52)
light('Collector key',(6.29,-1.786,1.791),(6.492,-.29,.61),47,.821,(1,.807,.654),.424)
light('Bench rim',(4.39,.26,1.486),(4.154,-.557,1.234),24,1.496,(.385,.615,1),.13)
group(LAMP)
light('Ceiling',(4,-2.3,6),(5,0,1),860,9,(.89,.95,1),2.8)
light('Key',(-2,-6,4.4),(4,0,1.8),950,6,(1,.94,.85),3.4)
light('Fill',(11,-5,5),(7,0,2),740,5,(.72,.87,1),4)
light('Rim',(6,3.6,5.2),(5,.1,2),1100,8,(.7,.88,1),2.1)
world=bpy.data.worlds.new('Clean air')
world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.67,.8,1,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.48

def scene(name,coll,p,target,lens=54,width=None,res=(2200,1140)):
    s=bpy.context.scene if name.startswith('01') else bpy.data.scenes.new(name)
    s.name=name
    s.unit_settings.system='METRIC'
    s.unit_settings.length_unit='METERS'
    s.unit_settings.scale_length=1
    s.world=world
    s.render.engine='CYCLES'
    s.cycles.samples=48
    s.cycles.use_denoising=False
    s.cycles.max_bounces=6
    s.cycles.transparent_max_bounces=12
    s.cycles.sample_clamp_indirect=3
    s.render.resolution_percentage=100
    s.render.resolution_x,s.render.resolution_y=res
    s.render.image_settings.file_format='PNG'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    for item in coll:
        s.collection.children.link(groups[item])
    s.collection.children.link(group('CAM · '+name))
    s.camera=camera(name,p,target,lens,width)
    s.camera.data.passepartout_alpha=.85
    return s

core=[WALL,BACK,CORE,UTIL,SERV,BASE,ILLUM,OPTICS,MASK,SOURCE,DRIVE,STAGES,SENSORS,ROBOT,LOCK,HANDLER,PODS]
front=scene('01  整机 · Cleanroom',[SHELL,SKINS,COVERS,VESSEL,ROOM,LAMP,BTS,BTSCOVER,PLANT]+core,(-3.5,-17.7,4.04),(4.76,.02,1.68),52)
scene('02  拆壳 · Cutaway',core+[ROOM,LAMP,FLOW,ROUTE,SWAP,CONST,EMISSION,BTS,BTSCOVER,PLANT],(3.4,-17,3.62),(5.12,0,1.63),49.8)
scene('03  光路 · False color',[WALL,ILLUM,OPTICS,MASK,SOURCE,DRIVE,STAGES,LAMP,FLOW,MARKS,CONST,EMISSION],(5.15,-7.4,2.315),(5.17,-.21,1.599),65,5.36,(2110,1550))
scene('04  晶圆 · Twin stage',[STAGES,SENSORS,ILLUM,OPTICS,WALL,FLOW,ROUTE,SWAP,LAMP],(3.428,-3.07,2.47),(4.04,-.19,1.134),56,res=(2000,1200))
scene('05  传片 · Hand-off',[STAGES,ROBOT,LOCK,HANDLER,SENSORS,ROUTE,LAMP],(3.226,-3.716,3.272),(2.507,-.159,1.009),54,res=(1940,1160))
scene('06  集光 · Collector',[SOURCE,DRIVE,EMISSION,LAMP,CONST],(5.738,-2.904,1.78),(6.434,SY,.73),42,res=(1850,1410))
scene('07  厂务 · Subfab',core+[PLANT,BAYSLAB,BTS,EMISSION,FLOW,LAMP],(9.651,-9,.804),(7.903,0,-.388),43,res=(2020,1280))
scene('08  掩模 · Reticle underside',[MASK,LAMP,FLOW,CONST],(RX+.17,SY-.401,RZ-.661),(RX,SY,RZ+.027),59,res=(1840,1210))
scene('09  检修 · Closed chambers',core+[COVERS,VESSEL,LAMP,CONST],(13.8,-17,6.8),(5.53,.0,1.62),52,res=(2200,1150))
for s in bpy.data.scenes:
    if s.name[:2] in ('03','04','05','06','07','08','09'):
        s.world=world.copy()
        s.world.name='Inspection · '+s.name[:2]
        nodes=s.world.node_tree.nodes
        lightpath=nodes.new('ShaderNodeLightPath')
        mix=nodes.new('ShaderNodeMixRGB')
        mix.inputs[1].default_value=(.474,.611,.798,1)
        mix.inputs[2].default_value=(.012,.025,.058,1)
        s.world.node_tree.links.new(lightpath.outputs['Is Camera Ray'],mix.inputs[0])
        s.world.node_tree.links.new(mix.outputs[0],nodes['Background'].inputs[0])
        s.world.node_tree.nodes['Background'].inputs[1].default_value=.36
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.overlay.show_overlays=False
            sp.clip_start=.015
            sp.clip_end=150
            sp.shading.type='SOLID'
            sp.shading.light='STUDIO'
            sp.shading.studio_light='paint.sl'
            sp.shading.color_type='MATERIAL'
            sp.shading.show_cavity=True
            sp.shading.cavity_type='SCREEN'
            sp.shading.curvature_ridge_factor=.45
            sp.shading.curvature_valley_factor=1.32
            sp.shading.studiolight_rotate_z=.4
            sp.region_3d.view_location=(4.9,0,1.61)
            sp.region_3d.view_distance=11
            sp.region_3d.view_rotation=front.camera.rotation_quaternion
            sp.region_3d.view_perspective='CAMERA'
            sp.region_3d.view_camera_zoom=21
guide=bpy.data.texts.new('00  阅读 · 操作指南')
guide.write("""NXE:3800E    |    0.33 NA    |    13.5 nm
公开图像定标的 1:1 研究模型。内部结构与光学面均含示意假设。
右上角场景选择器切换 01 整机 / 02 拆壳 / 03 光路 / 04 双台 / 05 传片
06 集光 / 07 厂务 / 08 掩模仰视 / 09 检修。小键盘 0 回到当前相机。
01、02 隐藏 80 洁净室可从上方和下方观察。按小键盘 / 隔离选中部件。
紫色 EUV，红色 CO2 或测量束，青色晶圆路径。束宽、锡滴、测试图形示意放大。
同名集合与零件跨场景共享。编辑前请另存副本。完整资料见 README.md 和 VALIDATION.md。
""")
guide.use_fake_user=True
bpy.context.view_layer.update()
print('BUILD',len(bpy.data.objects),'objects',len(bpy.data.collections),'collections')
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'NXE3800E.blend'),compress=True)
