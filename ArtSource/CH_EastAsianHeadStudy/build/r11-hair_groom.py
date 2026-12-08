"""Continuous swept coiffure with a directional sculpt field.
The scalp shell carries the broad masses; only the loose temple lock and tail
need separate volumes. Diagnostic lighting is owned by build_study.py.
"""
import math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAU = math.tau

def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def build(ctx):
    mesh, bvh = ctx['mesh'], ctx['bvh']
    center = Vector((0, .015, 1.667))
    material = ctx['mat']('Hair_SweptBlack', (.052, .044, .038), .60)
    nt = material.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Specular IOR Level'].default_value = .14
    bs.inputs['Anisotropic'].default_value = .24
    uv = nt.nodes.new('ShaderNodeTexCoord')
    scale = nt.nodes.new('ShaderNodeVectorMath'); scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (450, 4, 1)
    nt.links.new(uv.outputs['UV'], scale.inputs[0])
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 1
    noise.inputs['Detail'].default_value = 2
    nt.links.new(scale.outputs[0], noise.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .20
    bump.inputs['Distance'].default_value = .00018
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])

    def skin(direction):
        d = Vector(direction).normalized()
        hit = bvh.ray_cast(center + d * .6, -d)[0]
        if hit is None:
            raise RuntimeError('Scalp surface projection missed')
        return hit

    # The strand coordinate is longitude around a tilted front-to-nape axis.
    # Continuous relief eliminates the disconnected straight-cut ribbon roots.
    def flow(d):
        angle = math.atan2(d.x, d.z + .30 * d.y)
        travel = math.acos(max(-1., min(1., -d.y))) / math.pi
        angle += .11 * math.sin(travel * math.pi) + .035 * math.sin(angle * 3 + travel * 4)
        return angle, travel

    n, rows = 384, 112
    vs, fs, uv_coords = [], [], []
    vs.append(tuple(skin((0, 0, 1)) + Vector((0, 0, .011))))
    uv_coords.append((.5, .5))
    for j in range(1, rows + 1):
        u = j / rows
        for i in range(n):
            phi = TAU * i / n
            front = max(0, math.cos(phi))
            side = abs(math.sin(phi))
            boundary = 1.10 + .91 * (1 - math.cos(phi)) / 2
            boundary -= .12 * side * front
            boundary += .024 * math.sin(phi * 3) * front + .010 * math.sin(phi * 17 + .6)
            theta = u * boundary
            d = Vector((math.sin(theta) * math.sin(phi), -math.sin(theta) * math.cos(phi), math.cos(theta)))
            angle, travel = flow(d)
            edge = smooth((1 - u) / .105)
            bulk = .006 + .014 * front * math.sin(math.pi * u) ** 1.2 + .004 * side
            # Non-uniform broad groups and shallow finer channels follow one field.
            broad = .0015 * (math.cos(angle * 19 + .5 * math.sin(travel * 5)) + .4 * math.sin(angle * 31 + 1))
            fine = 0.0 # subpixel strands are shader relief; avoid geometric aliasing
            offset = .0008 + edge * (bulk + broad + fine)
            q = skin(d) + d * offset
            q.z += .005 * max(0, -math.sin(phi)) * math.sin(math.pi * u) * edge
            vs.append(tuple(q)); uv_coords.append((angle / TAU + .5, travel))
    for i in range(n):
        fs.append((0, 1 + i, 1 + (i + 1) % n))
    for j in range(rows - 1):
        for i in range(n):
            a = 1 + j * n + i; b = 1 + j * n + (i + 1) % n
            fs.append((a, b, b + n, a + n))
    cap = mesh('Hair_ContinuousSweep', vs, fs, material, uv_coords)
    shell = cap.modifiers.new('Hairline inward shell', 'SOLIDIFY'); shell.thickness = .004; shell.offset = -1
    surface = BVHTree.FromPolygons([Vector(v) for v in vs], fs)

    def bezier(ctrl, count=52):
        a,b,c,d = map(Vector, ctrl)
        return [a*(1-t)**3 + b*(3*(1-t)**2*t) + c*(3*(1-t)*t*t) + d*t**3 for t in [j/(count-1) for j in range(count)]]

    def lock(name, ctrl, width, depth, root=.45):
        pts = bezier(ctrl)
        if name == 'Hair_LooseTemple':
            fitted=[]
            for j,p in enumerate(pts):
                d=(p-center).normalized();hit=surface.ray_cast(center+d*.6,-d)[0]
                if hit is None or (hit-center).dot(d)<=0:hit=skin(d)
                t=j/(len(pts)-1)
                fitted.append(hit+d*(.0004+.0025*math.sin(math.pi*t)))
            pts=fitted
        verts=[]; faces=[]; tex=[]; ring=32
        for j,p in enumerate(pts):
            t=j/(len(pts)-1)
            tangent=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
            radial=Vector((0,-1,0)) if name.startswith('Hair_Tail') else (p-center).normalized()
            cross=tangent.cross(radial).normalized(); normal=cross.cross(tangent).normalized()
            shape=(root+(1-root)*math.sin(math.pi*t)**.55)*(1-smooth((t-.82)/.18))+.025
            for k in range(ring):
                angle=TAU*k/ring
                relief=1+.055*math.sin(7*angle+t*4)+.020*math.sin(15*angle-t*3)
                q=p+cross*(width*shape*math.cos(angle))+normal*(depth*shape*math.sin(angle)*relief)
                verts.append(tuple(q));tex.append((k/ring,t))
        for j in range(len(pts)-1):
            for k in range(ring):
                a=j*ring+k;b=j*ring+(k+1)%ring;faces.append((a,b,b+ring,a+ring))
        faces.append(tuple(reversed(range(ring))))
        faces.append(tuple((len(pts)-1)*ring+k for k in range(ring)))
        return mesh(name,verts,faces,material,tex)

    # A small off-center lock leaves the cap and lies against the left temple.
    lock('Hair_LooseTemple',[(-.021,-.097,1.750),(-.050,-.132,1.742),(-.075,-.123,1.703),(-.094,-.082,1.678)],.0048,.0028,.45)
    for j in range(5):
        x=(j-2)*.011
        lock('Hair_Tail_%02d'%j,[(x*.6,.087,1.664),(x,.149,1.634),(x+.009,.162,1.539),(x+.008,.113+j*.004,1.483+(j%3)*.012)],.016,.010,.7)
    for k in range(3):
        verts=[];faces=[];tex=[]
        for i in range(64):
            a=TAU*i/64
            for j in range(10):
                b=TAU*j/10
                verts.append(((.033+.0017*math.cos(b))*math.cos(a),.133+(.019+.0017*math.cos(b))*math.sin(a),1.617+k*.0035+.0017*math.sin(b)))
                tex.append((i/64,j/10))
        for i in range(64):
            for j in range(10):faces.append((i*10+j,i*10+(j+1)%10,((i+1)%64)*10+(j+1)%10,((i+1)%64)*10+j))
        mesh('Hair_Tie_%d'%k,verts,faces,ctx['ROPE'],tex)
