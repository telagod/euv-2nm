"""Save the retimed, relit production scanner used for every full-size camera and inset."""
from pathlib import Path
import bpy,numpy as np,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from photography import ROOT,configure,save,Nodes,put,inspection_range
import geometry as g
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'Scanner.blend'))
s=bpy.context.scene
s.name='01 · Machine  /  W17'
O=s.objects
def retime(u):
    return np.interp(u,[1,49,85,121,10000],[1,121,193,313,10192])
for action in bpy.data.actions:
    for curve in action.fcurves:
        keys=curve.keyframe_points
        pts=np.empty(2*len(keys),'f')
        keys.foreach_get('co',pts)
        pts[0::2]=retime(pts[0::2])
        keys.foreach_set('co',pts)
        curve.update()
# Keep the shot index in the text editor and label the full-width ruler by process.
cuts=sorted((round(float(retime(m.frame))),m.name) for m in s.timeline_markers)
s.timeline_markers.clear()
stages={1:'启动',3:'剖面',4:'备版',6:'传片',8:'抽气',10:'真空',12:'落座',
        14:'并行',17:'光源',19:'展靶',21:'集光',24:'扫描',27:'剂量',28:'整片',
        29:'回程',31:'气闸',33:'出片'}
for index,name in stages.items():s.timeline_markers.new(name,frame=cuts[index-1][0])
s.frame_end=3456

def metal_finish():
    # Relative reflectance is controlled by the finish. Coordinate in mm
    # follows the original machined blank even when parts are batched.
    mats={bpy.data.materials[n] for n in ('alu','steel','titan','bright','brass','cu')}
    for m in bpy.data.meshes:
        if not mats.intersection(m.materials):continue
        xyz=np.empty(len(m.vertices)*3,'f')
        m.vertices.foreach_get('co',xyz)
        xyz=xyz.reshape((-1,3))*1000
        if len(xyz)==8:xyz[:,0]*=.052
        elif any(face.use_smooth for face in m.polygons):xyz[:,:2]*=.085
        m.attributes.new('Tool path','FLOAT_VECTOR','POINT').data.foreach_set('vector',xyz.ravel())
    for m in mats:
        net=Nodes(m)
        surface=next(n for n in net.nt.nodes if n.type=='BSDF_PRINCIPLED')
        input=surface.inputs['Roughness']
        assert not input.is_linked
        t=net.node('Attribute',-8,4)
        t.attribute_name='Tool path'
        n=net.node('TexNoise',-6,4)
        put(n.inputs['Vector'],t.outputs['Vector'])
        n.inputs['Scale'].default_value=1.55
        n.inputs['Detail'].default_value=1
        dist=net.node('CameraData',-8,1).outputs['View Distance']
        mask=net.op('MULTIPLY_ADD',-6,1,dist,-.55,1.54)
        mask.node.use_clamp=True
        spread=.08 if m.name=='bright' else .138
        rough=net.op('MULTIPLY_ADD',-4,4,n.outputs['Fac'],spread,-.5*spread)
        put(input,net.op('MULTIPLY_ADD',-2,4,mask,rough,input.default_value))

metal_finish()

def step(obj,prop,*pairs):
    for frame,val in pairs:
        setattr(obj,prop,val)
        obj.keyframe_insert(data_path=prop,frame=frame)
    for fc in obj.animation_data.action.fcurves:
        if fc.data_path==prop:
            for k in fc.keyframe_points:k.interpolation='CONSTANT'

step(s.camera.data,'lens',(1,54.5),(121,49))
configure(s,24,.034)
s.cycles.adaptive_min_samples=7
s.cycles.max_bounces=4
s.cycles.glossy_bounces=2
s.cycles.sample_clamp_indirect=2.35
s.view_settings.exposure=-.27
s.view_settings.look='AgX - Medium High Contrast'
# A cool, two-tone inspection tent. Only the unobstructed camera background
# sees the darker gradient. Specular reflections see the light tent and area lamps.
s.world=bpy.data.worlds.new('Goniometer tent')
s.world.use_nodes=True
net=Nodes(s.world)
t=net.node('TexCoord',-6,0)
v=net.node('SeparateXYZ',-5,0,t.outputs['Normal'])
theta=net.op('MULTIPLY_ADD',-4,0,v.outputs[2],.47,.5)
fill=net.node('MixRGB',-3,1,theta,(.12,.175,.237,1),(.45,.52,.60,1))
bg=net.node('MixRGB',-3,-1,theta,(.007,.014,.029,1),(.044,.081,.139,1))
is_cam=net.node('LightPath',-3,3).outputs[0]
blend=net.node('MixRGB',-2,1,is_cam,fill.outputs[0],bg.outputs[0])
bs=net.nt.nodes['Background']
put(bs.inputs[0],blend.outputs[0])
bs.inputs[1].default_value=.77
# Photon guides, tiny status lamps and readout fonts are surface symbols.
# Disable direct-light importance sampling of these small emitters only.
for m in bpy.data.materials:
    if m.use_nodes and m.name not in ('whiteLED','frost'):
        m.cycles.emission_sampling='NONE'
# Do not reflect false-colour guides behind the physical mirror faces or wafer.
# The optics themselves retain their full specular response.
for o in O:
    if o.name.startswith(('EUV ','Slit fan','Exposure envelope','Probe beam','Fan ')):
        o.visible_glossy=o.visible_diffuse=o.visible_shadow=o.visible_transmission=False
# Separate illumination of the outer panels and the revealed mechanisms.
s.collection.children.link(g.group('92 · 布光 / Inspection tent'))
for name,power,col in [
    ('Ceiling',560,(.93,.96,1.)),('Key',610,(1.,.957,.88)),('Fill',455,(.7,.82,1.)),('Rim',800,(.66,.85,1.)),
    ('Bench key',57,(.98,.89,.81)),('Collector key',31,(1,.88,.75)),('Bench rim',14,(.61,.79,1.))]:
    d=O[name].data
    d.color=col
    step(d,'energy',(1,d.energy if name in ('Ceiling','Key','Fill','Rim') else 0),(193,power))
# Match the two camera cuts. Move the virtual strip's reflection off field 01.
rim=O['Bench rim']
x,y,z=rim.location
step(rim,'location',(1,(x,y,z)),(2065,(x,y+.27,z)),(2113,(x,y,z)))
for name,p,target,watts,w,h,rgb in [
   ('Track bank',(.94,-1.21,2.22),(.97,-.19,.96),47,2.3,.44,(1,.93,.86)),
   ('Transfer rim',(2.31,.45,1.98),(1.38,-.19,1.08),54,2.41,.29,(.53,.76,1)),
   ('Actuator flank',(.17,-.43,1.77),(1.5,-.32,1.13),12,.42,1.06,(.7,.85,1)),
   ('Chamfer light',(4.98,-.38,2.03),(4.52,-.18,1.08),14,1.15,.195,(1,.88,.74)),
   ('Projection edge',(6.05,.17,2.52),(5.1,-.10,1.86),48,.31,1.9,(.69,.85,1.)),
   ('Collector rim',(6.96,.17,1.58),(6.34,-.38,.61),45,.96,.22,(.55,.82,1.)),
   ('Pickup fill',(3.28,-1.16,1.18),(3.58,-.16,1.1),8,.43,.08,(.55,.78,1.)),
   ('Butterfly inspection',(1.72,-.332,1.033),(1.72,-.329,.947),.17,.022,.010,(1.,.95,.88))]:
    lamp=g.light(name,p,target,watts,w,rgb,h)
    step(lamp.data,'energy',(1,0),(193,watts))
s['render_notes']='3840 × 2160 · 24 fps · Cycles. Editorial insert replaces frames 1633–1848 with the Tin and Plasma reels.'
guide=bpy.data.texts['00 · 播放与剪辑']
guide.clear()
guide.write('整机原生镜头  /  24 fps  /  3456 帧  /  1 BU = 1 m\n'
            'W17 为主晶圆，金色标记。W16 为并行晶圆，蓝色标记。空格播放，小键盘 0 切换相机。\n'
            '40–48 为机构与控制组，47 控制数字剖切。新增镜架、执行件和监测器见 57–59、65–68。第 804 帧看完整气闸，第 857 帧看数字剖面。\n'
            '成片使用 1–1632、1849–2544、2545–3456，三段之间分别插入锡靶和曝光慢镜。\n'
            '完整工序与两个慢镜请打开上层目录 Timeline.blend。示意光线、彩色潜像不表示可见光。\n')
guide.write('\n整机镜头表  /  帧号与镜头名\n'+''.join(f'{f:04d}   {name}\n' for f,name in cuts))
guide.cursor_set(0,character=0)
inspection_range(s,.004)
save(s,'Machine')
