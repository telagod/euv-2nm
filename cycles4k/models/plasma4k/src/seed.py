"""Optional import of the expanded sheet from the previous, editable tin model."""
import bpy,numpy as np
from pathlib import Path
s=bpy.context.scene;s.frame_set(313)
dg=bpy.context.evaluated_depsgraph_get()
B=bpy.data.objects
o=B['Tin · closed lamella'].evaluated_get(dg)
verts=np.array([v.co[:] for v in o.data.vertices],'f')
tri=np.array([p.vertices[:] for p in o.data.polygons],'i')
jets=[b for b in B if b.name.startswith('Jet ')]
sat=np.array([list(b.location)+[b.scale.x,b['release_ns']] for b in jets])
np.savez_compressed(Path(__file__).resolve().parents[1]/'sheet.npz',xyz=verts,tri=tri,jets=sat)
