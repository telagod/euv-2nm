"""One editable video timeline with in-file, native Blender scene strips."""
import bpy,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edit import *
video=Path(sys.argv[-2]).resolve()
dest=Path(sys.argv[-1]).resolve()
assert video.parent==dest.parent
bpy.ops.wm.read_factory_settings(use_empty=True,app_template='Video_Editing')
bpy.context.preferences.filepaths.save_version=0
# Establish the project-relative base before appending any library. Even
# Blender's source history then points at the portable inputs.
with tempfile.NamedTemporaryFile(dir=dest.parent,suffix='.blend') as tmp:
    bpy.ops.wm.save_as_mainfile(filepath=tmp.name,check_existing=False)
s=bpy.context.scene
s.name='00 · 全片  /  23 章'
s.frame_end=TOTAL;s.frame_start=1
s.render.resolution_x=3840;s.render.resolution_y=2160;s.render.resolution_percentage=100
s.render.fps=RATE;s.render.fps_base=1
s.render.engine='CYCLES'
s.render.use_sequencer=True;s.sync_mode='FRAME_DROP'
s.view_settings.view_transform='Standard'
s.sequencer_colorspace_settings.name='sRGB'
s.render.filepath='//render/'
sources={}
for reel,_,_ in REELS:
    if reel in sources:continue
    source=ROOT/'reels'/(reel+'.blend')
    with bpy.data.libraries.load(str(source),link=False) as (available,loaded):
        assert len(available.scenes)==1,available.scenes
        loaded.scenes=available.scenes
    sc=loaded.scenes[0]
    sc.name={'Machine':'01 · 整机  /  W17','Tin':'02 · 预脉冲与锡膜','Plasma':'03 · 等离子体与反冲',
             'Field':'04 · 单场扫描','Mask':'05 · 反射式掩模','Focus':'06 · 空中像与离焦','Resist':'07 · 光刻胶吸收'}[reel]
    assert sc.render.engine=='CYCLES'
    sc.frame_set(1)
    sc.render.filepath='//render/'
    sources[reel]=sc
native=list(frames())
seq=s.sequence_editor_create().sequences
def movie(n,channel,start):
    st=seq.new_movie(n,str(video),channel,start)
    st.filepath='//'+video.name
    return st
for at,end,group,off,title in chapters():
    s.timeline_markers.new(title,frame=at+1)
    reel,first=native[at]
    lo=first-1
    assert native[end-1]==(reel,lo+end-at)
    src=seq.new_scene(title,sources[reel],1,at+1-lo)
    src.scene_input='CAMERA'
    src.frame_offset_start=lo
    src.frame_final_end=end+1
    src.select=False
    src.color_tag={'Load':'COLOR_05','Tin':'COLOR_03','Plasma':'COLOR_02','Project':'COLOR_07',
                   'Scan':'COLOR_04','Return':'COLOR_06'}[group]
    assert src.frame_final_start==at+1 and src.frame_final_end==end+1
preview=movie('成片  /  Cycles 4K · W17   24 fps',2,1)
assert preview.frame_duration==TOTAL
s.sequence_editor.channels[1].name='1  原生镜头'
s.sequence_editor.channels[1].mute=True
s.sequence_editor.channels[2].name='2  全片'
preview.color_tag='COLOR_05'
s.sequence_editor.active_strip=preview
doc=bpy.data.texts.new('播放与编辑')
doc.write('W17    /    300 mm    /    2 nm 逻辑节点\n\n'
  '空格播放，时间码可拖动。\n频道 2 是同目录的 4K 成片。\n频道 1 保存各段三维场景，默认静音。\n'
  '关闭 2 并启用 1，可切到原生相机。\n'
  '切换场景，Shift F5 查看三维。\n'
  '整机可直接打开 reels/Machine.blend。\n'
  '每段均有原生 Cycles 场景。字幕、两组画中画和剖视过渡见 src/compose.py。\n\n'
  +'\n'.join('%02d:%02d  %s'%(a//1440,(a//24)%60,title) for a,_,_,_,title in chapters()))
doc.use_fake_user=True
doc.cursor_set(0,character=0)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='FILE_BROWSER':
            area.type='TEXT_EDITOR'
            area.spaces.active.text=doc
            area.spaces.active.top=0
            area.spaces.active.show_line_numbers=False
            area.spaces.active.show_syntax_highlight=False
            area.spaces.active.font_size=13
            area.spaces.active.show_word_wrap=True
        elif area.type=='SEQUENCE_EDITOR':
            editor=area.spaces.active
            editor.show_region_ui=False
            editor.show_gizmo=False
            editor.timeline_overlay.show_strip_source=False
            editor.timeline_overlay.show_strip_duration=False
s.frame_set(1)
bpy.ops.file.make_paths_relative()
assert bpy.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=False,compress=True)=={'FINISHED'}
