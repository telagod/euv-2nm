"""One sectioned exit assembly, dimensioned in mm for both the macro and the scanner."""
from math import asin,cos,sin,tan,hypot,pi,tau
import bpy
import geometry as g
from mathutils import Vector as V,Quaternion
from geometry import Z,Y

def assembly(parent,origin,scale):
    """Axial surfaces are kept at least 1.5 mm outside a conservative circular cone."""
    s=bpy.context.scene
    c=g.group('57 · 出瞳 / Exit shroud')
    s.collection.children.link(c)
    carrier=g.place('Exit axis',None,origin)
    carrier.parent=parent
    carrier.scale=(scale,)*3
    carrier.empty_display_size=30
    def disk(name,a,b,lo,hi,m,n=144):
        return g.ring(name,(0,0,(lo+hi)*.5),a,b,hi-lo,m,Z,n)
    def pt(r,a,z):
        return V((r*cos(a),r*sin(a),z))
    def turn(a):return Quaternion(Z,a)
    for name,code,metal,rough in [
        ('DLC · knife','121B28',.54,.36),('Mo · shield','27384B',.78,.25),
        ('Nickel · milled','A2ACB8',.86,.212),('Invar · barrel','6D7C8C',.76,.246),
        ('Nickel · bright','D3E2EA',.88,.139),('Cu · jacket','CB8343',.82,.23),
        ('Ring · ceramic','D5DCE2',.32,.29)]:
        g.mat(name,code,metal,rough)
    black='DLC · knife';slate='Mo · shield';steel='Nickel · milled'
    ti='Invar · barrel';white='Ring · ceramic';bright='Nickel · bright';cu='Cu · jacket'
    # Thin annular edge. For a ray starting at a slit corner r <= hypot(13,1)+tan(theta)*z.
    def edge(z):return hypot(13,1)+tan(asin(.33))*z+1.85
    g.lathe('Exit · conical barrel',(0,0,0),Z,
      [(46,17.5),(50,19.5),(50,22),(53.5,23.8),(53.5,29.5),(56,32),
       (56,37),(61,39),(61,56),(66,62),(66,84),(76,91),(76,116),
       (85,129),(85,139),(88,146),(88,163),(edge(163)+4,163),(edge(17.5)+4,17.5)],ti,192)
    # Re-entrant dark interior with real constricted knife edges.
    profile=[(edge(17.5)+4,17.5),(edge(163)+4,163),(edge(163)+1,163)]
    for j in range(16,-1,-1):
        h=19.+8.35*j
        profile.extend([(edge(h+3.5)+2.7,h+3.5),(edge(h)+.25,h),(edge(h-.46)+.25,h-.46)])
    profile.append((edge(17.5)+1,17.5))
    g.lathe('Exit · seventeen knife edges',(0,0,0),Z,profile,black,192)
    disk('Exit · inner lip',21.55,25.2,16.1,17.5,black)
    disk('Exit · witness annulus',25.2,26.4,16.1,17.5,cu)
    disk('Exit · replaceable skirt',26.4,43,16.6,17.5,slate)
    disk('Exit · ground rim',43,45.2,16.9,17.5,steel)
    for j in (27.0,27.6,28.1,40.4,41.1,41.5):
        disk('Exit · turned groove',j,j+.18,16.44,16.6,bright if j==27 else black)
    for a,b,z,h,m in [(50,50.6,20,.4,bright),(53.5,54.25,24.6,1.4,slate),
        (53.5,54.4,26,1.2,cu),(53.5,54.8,27.2,.42,black),(53.5,54.7,28,1.36,steel),
        (56,56.7,34.5,1.9,black),(61,79,39.5,4.45,steel),(61,77.2,43.95,1.8,black),
        (61,78,45.75,3,ti),(61,62.6,51.3,3.2,cu),(66,68,65.2,14.9,slate),
        (76,80,102,6,white),(76,80,108,4,ti),(85,87,131,1.6,bright),
        (88,101,146.5,12,steel),(88,100,158.5,2.5,slate)]:
        disk('Exit · datum',a,b,z,z+h,m)
    # Captive rings, recessed hex drives and insulating shoulders.
    def circ(r,n,z,d,sz):
        for j in range(n):
            a=tau*(j+.5)/n
            p=pt(r,a,z)
            g.ring('Exit · head seat',p+Z*d*.16*sz,.78*sz,1.32*sz,.32*sz,slate,Z,28)
            g.ring('Exit · floating head',p+Z*d*.28*sz,.46*sz,.78*sz,.56*sz,bright,Z,32)
            g.cyl('Exit · hex socket',p+Z*d*.27*sz,.47*sz,.54*sz,black,Z,0,6)
    circ(35.4,24,16.6,-1,1.65)
    circ(70.2,28,39.5,-1,2.45)
    circ(94.5,24,146.5,-1,3.25)
    for j in range(12):
        a=(j+.5)*tau/12
        u=pt(1,a,0)
        g.box('Exit · split clamp',pt(70.1,a,72.6),(4.2,11,14.8),ti,.62,turn(a))
        for z in (69.2,75.9):
            g.cyl('Exit · dog screw',pt(72.85,a,z),1.95,1.30,bright,u,.08,8)
            g.cyl('Exit · dog slot',pt(73.53,a,z),.91,.08,black,u,0,6)
    for i in range(3):
        z=94.3+2.60*i
        disk('Exit · thermal path',76,77.66,z,z+1.58,cu)
    for k in (-1,1):
        a=pi/2-.74*k
        n=pt(1,a,0)
        p=pt(76,a,97.8)
        g.cyl('Exit · service boss',p+n*4.8,5.66,9.6,steel,n,.13,8)
        g.cyl('Exit · thermal union',p+n*10.9,3.8,2.6,cu,n,.14,12)
        end=p+n*20
        g.pipe('Exit · temperature lead',[p+n*12.2,end,end+Z*18,(end.x,end.y,142.7)],1.53,slate,5)
        g.cyl('Exit · compression gland',(end.x,end.y,144.6),3.42,3.8,ti,Z,.09,8)
    # Marker divisions in the lower clamp land.
    for j in range(96):
        a=tau*j/96
        g.box('Exit · timing division',pt(54.77,a,28.67),(.16,.20,1.08 if j%4==0 else .54),
              black,.02,turn(a))
    for o in c.objects:
        if o!=carrier:o.parent=carrier
    return carrier
