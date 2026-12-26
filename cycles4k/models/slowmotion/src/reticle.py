"""Section of a reflective mask. Slots are inverted and magnified four times."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from dynamics import smooth
from imaging import SLOTS,clear,PITCH
s=setup('03   |   Ta absorber · mask section',1e-6,144)
studio(s,True)
group('01   /   Coated substrate • cut sample')
for n,c,r in [('Blank','243346',.022),('Si','485C7D',.019),('Mo','B4CCDE',.026),
              ('Ru','E0E8F0',.012),('Ta','485568',.04)]:
    g.mat(n,c,1.,r*.47)
w=PITCH*.004
g.box('LTEM · section',(0,0,-.4175),(w,w,.278),'Blank',.002)
for i in range(40):
    z=-.2785+i*.0069
    g.box('Mo %02d'%(i+1),(0,0,z+.00145),(w,w,.0029),'Mo',.00004)
    g.box('Si %02d'%(i+1),(0,0,z+.0049),(w,w,.004),'Si',.00004)
g.box('Ru · 2.5 nm cap',(0,0,-.00125),(w,w,.0025),'Ru',.00004)
group('02   /   Patterned absorber')
xs=sorted(set([0,PITCH]+[x for slot in SLOTS for x in slot[::2]]))
ys=sorted(set([0,PITCH]+[y for slot in SLOTS for y in slot[1::2]]))
cells={(i,j) for i in range(len(xs)-1) for j in range(len(ys)-1)
       if not clear((xs[i]+xs[i+1])/2,(ys[j]+ys[j+1])/2)}
verts={};faces=[]
def vertex(i,j,k):
    xyz=((PITCH*.5-xs[i])*.004,(PITCH*.5-ys[j])*.004,k*.063)
    return verts.setdefault(xyz,len(verts))
for i,j in sorted(cells):
    a=[[vertex(i+u,j+v,k) for u,v in [(0,0),(1,0),(1,1),(0,1)]] for k in (0,1)]
    faces.extend([a[0][::-1],a[1]])
    for m,(u,v) in enumerate(((0,-1),(1,0),(0,1),(-1,0))):
        if (i+u,j+v) not in cells:
            n=(m+1)%4
            faces.append((a[0][m],a[0][n],a[1][n],a[1][m]))
ta=g.mesh('Ta-based · 63 nm',list(verts),faces,'Ta',b=.002)
side=g.mat('Etched Ta · walls','505A6C',.95,.245)
ta.data.materials.append(side)
for p in ta.data.polygons:
    if abs(p.normal.z)<.5:p.material_index=1
ta.modifiers[0].harden_normals=False
ta.modifiers[0].use_clamp_overlap=False
group('03   /   Inspection')
cam=g.camera('Section to plan',(-1,-1,1),(0,0,0),width=1.94)
cam.data.clip_start=.002;cam.data.clip_end=10
s.camera=cam
for f in range(1,145):
    p=smooth(f,8,136)
    q=smooth(f,1,82)
    theta=radians(19+70.93*p)
    a=radians(-42*(1-p)+7*sin(pi*p))
    target=Vector((0,-.204*(1-q),-.088*(1-q)))
    d=Vector((sin(a)*cos(theta),-cos(a)*cos(theta),sin(theta)))
    cam.location=target+d*3
    cam.rotation_quaternion=(-d).to_track_quat('-Z','Y')
    cam.data.ortho_scale=1.57+.82*p+.12*sin(pi*p)
    keys(cam,f,'location','rotation_quaternion')
    keys(cam.data,f,'ortho_scale')
s['note']='One periodic tile, physically magnified x4 and inverted vs the aerial image. Visible-light appearance of nanostructure is virtual.'
finish(s,'03-Reticle.blend',1)
