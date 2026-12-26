"""Audit the packed Blender file independently of the rendering workspace."""
from pathlib import Path
import bpy,sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from camera import shot,COUNT
from bow import mode,ROOT
s=bpy.context.scene
assert s.frame_end==COUNT and s.render.fps==24 and s.render.resolution_x==3840 and s.render.resolution_y==2160
external=bpy.utils.blend_paths(absolute=True,packed=False)
assert not external,external
vol=bpy.data.images['Sn · RGB emissivity + extinction']
assert vol.packed_file and vol.size[:]==(2928,1720)
pixels=np.empty(2928*1720*4,'f')
vol.pixels.foreach_get(pixels)
frames=pixels.reshape(20,86,24,122,4).transpose(0,2,1,3,4).reshape(480,86,122,4)[:,1:-1,1:-1]
assert np.isfinite(frames).all() and frames.min()>=0
m=np.genfromtxt(ROOT/'moments.csv',delimiter=',',names=True)
t=np.genfromtxt(ROOT/'energy.csv',delimiter=',',names=True)[16:16+COUNT]
bend=np.genfromtxt(ROOT/'bend.csv',delimiter=',',names=True)[16:16+COUNT]
vis=(frames[:,:,:,:3].mean(axis=3)*3.7e7*(np.arange(84)+.5)[None,:,None]).sum(axis=(1,2))
err=float(abs(vis/m['vis_sum']-1).max())
print('Packed emissivity max relative difference',err)
assert err<1.e-4
nodes={n.label:n for n in bpy.data.materials['Solved volume'].node_tree.nodes if n.type=='VALUE'}
o=bpy.data.objects['Sheet'];base=np.load(ROOT/'sheet.npz')['xyz']
phi,_,_=mode()
peakcam=peakbow=peakmesh=peakmask=0.
pop=np.load(ROOT/'spectrum.npz')['emissivity_weighted_ions']
errpop=errreg=0.
reg=bpy.data.objects['Diagnostic rail']
bars=[bpy.data.objects['Sn %02d+'%q] for q in range(17)]
assert s.render.engine=='CYCLES'
for name in ('Electron temperature','In-band radiance'):
    assert bpy.data.images[name+' · samples'].packed_file
for i in range(COUNT):
    s.frame_set(i+1)
    co,stage,focus,span=shot(i+1,t['shift_um'][i])
    peakcam=max(peakcam,np.linalg.norm(np.array(s.camera.location)-focus-co*1200),
           np.linalg.norm(np.array(s.camera.matrix_world.to_3x3().col[2])-co)*1200,abs(s.camera.data.ortho_scale-span))
    pos=np.array(o.matrix_world.translation)
    peakmask=max(peakmask,np.linalg.norm(pos-stage))
    v=nodes['Frame · column'].outputs[0].default_value*2928
    w=nodes['Frame · row'].outputs[0].default_value*1720
    assert abs(v-1-(i%24)*122)<.001 and abs(w-1-(i//24)*86)<.001,i
    z=bend['bow_um'][i]
    peakbow=max(peakbow,abs(nodes['Bow · µm'].outputs[0].default_value-z))
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts=np.empty(base.size,'f')
    ev.data.vertices.foreach_get('co',pts)
    actual=pts.reshape(-1,3)[:,0]*o.scale.x
    peakmesh=max(peakmesh,float(abs(actual-base[:,0]*o.scale.x-z*phi).max()))
    if 144<=i<360:
        # Check actual bar heights, including shared geometry. A repeated write
        # to a shared mesh can collapse a bar even when its scale is correct.
        values=np.array([b.dimensions.y/(reg.scale.y*140) for b in bars])
        errpop=max(errpop,float(np.max(abs(pop[i]-values))))
        errreg=max(errreg,abs(reg.location.x/s.camera.data.ortho_scale-s.camera.data.shift_x))
assert errpop<1.e-6 and errreg<1.e-6,(errpop,errreg)
assert peakcam<.002 and peakmesh<.001 and peakmask<.001 and peakbow<.001
report=dict(charge_bar_error=errpop,display_registration=errreg,blender=bpy.app.version_string,frames=COUNT,unpacked_paths=list(external),volume_power_relative=err,
     max_camera_um=float(peakcam),max_recoil_um=float(peakmask),max_surface_um=peakmesh,max_bow_um=peakbow)
print(report)
Path(sys.argv[-1]).write_text(json.dumps(report,indent=2)+'\n')
