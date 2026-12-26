"""In-memory render optimization for the scanner. Never save the joined objects."""
from collections import defaultdict
import bpy

def groups(scene):
    parents={o.parent for o in scene.objects if o.parent}
    flags=('visible_camera','visible_diffuse','visible_glossy','visible_transmission','visible_shadow','visible_volume_scatter')
    batches=defaultdict(list)
    for o in scene.objects:
        if o.type not in {'MESH','FONT','CURVE'} or o in parents or o.hide_render or o.hide_viewport:continue
        if o.animation_data or o.data.animation_data or o.data.shape_keys or o.constraints:continue
        # Preserve the collector's local frame and the individual wafer texture coordinates.
        if o.name=='Face collector' or o.name.startswith('Silicon ') or o.matrix_world.to_3x3().determinant()<1.e-10:continue
        batches[o.parent,tuple(getattr(o,n) for n in flags)].append(o)
    return [obs for obs in batches.values() if len(obs)>4]

def combine(scene):
    scene.frame_set(1)
    work=groups(scene)
    before=len(scene.objects)
    bpy.ops.object.select_all(action='DESELECT')
    count=sum(map(len,work))
    for objects in work:
        for o in objects:
            # Convert and Join both edit meshes. Duplicate shared instances
            # first to preserve per-object bevels and the two independent chucks.
            if o.data.users>1:o.data=o.data.copy()
            o.select_set(True)
    bpy.context.view_layer.objects.active=work[0][0]
    assert len(bpy.context.selected_objects)==count
    # Apply the native curves, type and bevels. Join in the reference frame of
    # each rigid attachment, without touching its parent, motion or ray flags.
    assert bpy.ops.object.convert(target='MESH')=={'FINISHED'}
    for objects in work:
        ob=objects[0]
        assert all(o.type=='MESH' and not o.modifiers for o in objects)
        with bpy.context.temp_override(active_object=ob,object=ob,selected_objects=objects,selected_editable_objects=objects):
            assert bpy.ops.object.join()=={'FINISHED'}
    scene.frame_set(1)
    assert len(scene.objects)==before-count+len(work)
    print('CYCLES scanner fixed parts',count,'groups',len(work),flush=True)
