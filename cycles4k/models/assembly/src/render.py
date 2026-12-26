"""Reopen the project. After -- give two-digit scene numbers, --draft or --cuda."""
import sys
from pathlib import Path
import bpy
root=Path(bpy.data.filepath).parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
draft='--draft' in args
out=root/('.work' if draft else 'preview/static')
out.mkdir(parents=True,exist_ok=True)
if '--cuda' in args:
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='CUDA'
    p.refresh_devices()
    assert any(d.type=='CUDA' for d in p.devices)
    for d in p.devices:
        d.use=d.type=='CUDA'
ids=[a for a in args if a.isdigit()]
for s in bpy.data.scenes:
    sid=s.name[:2]
    if ids and sid not in ids: continue
    s.cycles.device='GPU' if '--cuda' in args else 'CPU'
    s.cycles.samples=6 if draft else 56
    s.cycles.use_denoising='--no-denoise' not in args
    s.render.resolution_percentage=50 if draft else 100
    s.render.filepath=str(out/(sid+'.png'))
    bpy.ops.render.render(scene=s.name,write_still=True)
