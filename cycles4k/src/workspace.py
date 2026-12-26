"""Fit the complete movie or the native action's full time range in a Blender workspace."""
import bpy,sys
from pathlib import Path
dest=Path(sys.argv[-1]).resolve()
assert not bpy.app.background and dest.parent==Path(bpy.data.filepath).parent
assert dest.stat().st_size==0
bpy.context.preferences.filepaths.save_version=0
# The view and area operators require initialized regions. Let the isolated
# window finish drawing between the move and the framing operations.
bpy.context.preferences.view.show_splash=False
def fit():
    try:
        window=bpy.context.window_manager.windows[0]
        editors={a.spaces.active.view_type:a for a in window.screen.areas if a.type=='SEQUENCE_EDITOR'}
        if editors:
            seq=editors['SEQUENCER']
            delta=-round(.42*seq.height)
        else:
            seq=next(a for a in window.screen.areas if a.ui_type=='TIMELINE')
            delta=117-seq.height
        x,y=seq.width//2,seq.y+seq.height
        window.cursor_warp(x,y)
        yield .4
        with bpy.context.temp_override(window=window):
            if delta:assert bpy.ops.screen.area_move(x=x,y=y,delta=delta)=={'FINISHED'}
        yield .4
        if not editors:
            for area in window.screen.areas:
                if area.type not in {'OUTLINER','DOPESHEET_EDITOR'}:continue
                region=next(r for r in area.regions if r.type=='WINDOW')
                with bpy.context.temp_override(window=window,area=area,region=region):
                    if area==seq:
                        assert bpy.ops.action.view_all()=={'FINISHED'}
                    else:
                        assert bpy.ops.outliner.show_one_level(open=False)=={'FINISHED'}
        for view,area in editors.items():
            preview=view=='PREVIEW'
            region=next(r for r in area.regions if r.type==('PREVIEW' if preview else 'WINDOW'))
            with bpy.context.temp_override(window=window,area=area,region=region):
                op=bpy.ops.sequencer.view_all_preview if preview else bpy.ops.sequencer.view_all
                assert op()=={'FINISHED'}
        yield .55
        assert bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,check_existing=False)=={'FINISHED'}
    finally:
        bpy.ops.wm.quit_blender()
steps=fit()
bpy.app.timers.register(lambda:next(steps,None),first_interval=.7)
