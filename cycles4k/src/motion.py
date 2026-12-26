"""Conservative static collision sampling on the evaluated, reopened geometry."""
from math import sqrt,cos,sin,pi
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import bpy

B=bpy.data.objects
Z=V((0,0,1))
def bounds(obj):
    points=[obj.matrix_world@V(v) for v in obj.bound_box]
    return V(map(min,zip(*points))),V(map(max,zip(*points)))

def solid(points):
    n=len(points)//2
    return BVHTree.FromPolygons(points,[tuple(range(n)),tuple(range(n,n*2))]+
        [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])

def rect(c,x,y,z,w=V((1,0,0))):
    return solid([c+w*(i*x)+Z.cross(w)*(j*y)+Z*(t*z)
                  for t in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])

def puck(p,r,h,n=32):
    return solid([p+V((r*cos(i*2*pi/n)/cos(pi/n),r*sin(i*2*pi/n)/cos(pi/n),s*h))
                  for s in (-1,1) for i in range(n)])

