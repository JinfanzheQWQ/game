"""Continuous swept coiffure with a directional sculpt field.
The scalp shell carries the broad masses; only the loose temple lock and tail
need separate volumes. Diagnostic lighting is owned by build_study.py.
"""
import math
import random
import json
import groom_cleanup
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAU = math.tau

def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def hairline(phi):
    """Scalp contour with temple coverage before the visible ear opening."""
    front=max(0,math.cos(phi));side=abs(math.sin(phi))
    angle=abs(math.atan2(math.sin(phi),math.cos(phi)))
    boundary=1.10+.91*(1-math.cos(phi))/2-.12*side*front
    boundary+=.024*math.sin(phi*3)*front+.010*math.sin(phi*17+.6)
    return boundary+.18*math.exp(-((angle-1.16)/.25)**2)


def build(ctx):
    mesh, bvh = ctx['mesh'], ctx['bvh']
    center = Vector((0, .015, 1.667))
    material = ctx['mat']('Hair_SweptBlack', (.060, .047, .039), .61)
    nt = material.node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bs.inputs['Specular IOR Level'].default_value = .19
    bs.inputs['Anisotropic'].default_value = .45
    bs.inputs['Anisotropic Rotation'].default_value = .25
    tangent = nt.nodes.new('ShaderNodeTangent'); tangent.direction_type = 'UV_MAP'; tangent.uv_map = 'UVMap'
    nt.links.new(tangent.outputs['Tangent'], bs.inputs['Tangent'])
    uv = nt.nodes.new('ShaderNodeTexCoord')
    scale = nt.nodes.new('ShaderNodeVectorMath'); scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = (220, 2, 1)
    nt.links.new(uv.outputs['UV'], scale.inputs[0])
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 1
    noise.inputs['Detail'].default_value = 2
    nt.links.new(scale.outputs[0], noise.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .32
    bump.inputs['Distance'].default_value = .00024
    nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    rough = nt.nodes.new('ShaderNodeMapRange')
    rough.inputs['To Min'].default_value=.53;rough.inputs['To Max'].default_value=.72
    nt.links.new(noise.outputs['Fac'],rough.inputs['Value']);nt.links.new(rough.outputs[0],bs.inputs['Roughness'])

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

    n, rows = 192, 64
    vs, fs, uv_coords = [], [], []
    vs.append(tuple(skin((0, 0, 1)) + Vector((0, 0, .010))))
    uv_coords.append((.5, .5))
    for j in range(1, rows + 1):
        u = j / rows
        for i in range(n):
            phi = TAU * i / n
            front = max(0, math.cos(phi))
            side = abs(math.sin(phi))
            boundary = hairline(phi)
            theta = u * boundary
            d = Vector((math.sin(theta) * math.sin(phi), -math.sin(theta) * math.cos(phi), math.cos(theta)))
            angle, travel = flow(d)
            edge = smooth((1 - u) / .105)
            bulk = .006 + .014 * front * math.sin(math.pi * u) ** 1.2 + .004 * side
            # Non-uniform broad groups and shallow finer channels follow one field.
            # Visible, uneven bundles follow the same swept flow. A hierarchy
            # of large masses and smaller channels replaces the smooth cap.
            phase = angle * 15 + .9 * math.sin(travel * 4) + .6 * math.sin(angle * 3)
            broad = .00025 * (math.cos(phase) + .23 * math.cos(phase * 2.1 + .8))
            broad *= .60 + .40 * math.sin(math.pi * travel)
            fine = 0.0 # subpixel strands are shader relief; avoid geometric aliasing
            offset = .0008 + edge * (bulk + broad + fine)
            offset=.010+smooth(u/.13)*(offset-.010)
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
    # The last few millimetres are a root transition, not a hard helmet edge.
    # It is authored on this cap only; the tail keeps an opaque volume.
    coverage=cap.data.color_attributes.new(name='HairlineCoverage',type='FLOAT_COLOR',domain='POINT')
    for vi,value in enumerate(coverage.data):
        u=0 if vi==0 else ((vi-1)//n+1)/rows
        alpha=smooth((1-u)/.048)
        value.color=(alpha,alpha,alpha,1)
    scalp_mat=material.copy();scalp_mat.name='Hair_ScalpRoots'
    cap.data.materials[0]=scalp_mat
    root_nt=scalp_mat.node_tree;root_bs=next(n for n in root_nt.nodes if n.type=='BSDF_PRINCIPLED')
    root_color=root_nt.nodes.new('ShaderNodeVertexColor');root_color.layer_name='HairlineCoverage'
    root_nt.links.new(root_color.outputs['Color'],root_bs.inputs['Alpha'])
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

    # Individual tapered fibers carry highlights. Substrate only supplies volume.
    fiber_mats=[]
    for k,color in enumerate([(.055,.042,.032),(.071,.055,.040),(.087,.063,.044),(.048,.038,.031)]):
        fm=ctx['mat']('Hair_Fiber_%d'%k,color,.47+.025*k)
        fbs=next(n for n in fm.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        fbs.inputs['Specular IOR Level'].default_value=.33
        fbs.inputs['Anisotropic'].default_value=.55
        tangent=fm.node_tree.nodes.new('ShaderNodeTangent');tangent.direction_type='UV_MAP';tangent.uv_map='UVMap'
        fm.node_tree.links.new(tangent.outputs['Tangent'],fbs.inputs['Tangent'])
        fiber_mats.append(fm)
    fiber_v=[];fiber_f=[];fiber_uv=[];fiber_material=[];fiber_spans=[]
    rng=random.Random(34811)
    def add_fiber(points,radius,shade):
        base=len(fiber_v);first_face=len(fiber_f);count=len(points);ring=4
        for j,p in enumerate(points):
            t=j/(count-1)
            tan=(points[min(j+1,count-1)]-points[max(0,j-1)]).normalized()
            normal=p-center
            normal=(normal-tan*normal.dot(tan)).normalized();bitan=tan.cross(normal).normalized()
            taper=(.48+.52*math.sin(math.pi*t)**.35)*(1-.90*smooth((t-.82)/.18))
            for k in range(ring):
                a=TAU*k/ring;q=p+(normal*math.cos(a)+bitan*math.sin(a))*max(.000028,radius*taper)
                fiber_v.append(tuple(q));fiber_uv.append((t,k/ring))
        for j in range(count-1):
            for k in range(ring):
                a=base+j*ring+k;b=base+j*ring+(k+1)%ring
                fiber_f.append((a,b,b+ring,a+ring));fiber_material.append(shade)
        fiber_f.append(tuple(base+k for k in reversed(range(ring))));fiber_material.append(shade)
        fiber_f.append(tuple(base+(count-1)*ring+k for k in range(ring)));fiber_material.append(shade)
        fiber_spans.append((base,len(fiber_v),first_face,len(fiber_f)))
    def direction(theta,phi):
        tilt=.27
        return Vector((math.sin(theta)*math.sin(phi),-math.cos(theta)*math.cos(tilt)+math.sin(theta)*math.cos(phi)*math.sin(tilt),math.cos(theta)*math.sin(tilt)+math.sin(theta)*math.cos(phi)*math.cos(tilt)))
    def allowed(d):
        phi=math.atan2(d.x,-d.y)
        boundary=hairline(phi)
        return math.acos(max(-1,min(1,d.z)))<=boundary
    import hair_clumps
    primary=hair_clumps.build(ctx,surface,center,direction,allowed,material)
    # Fine strands follow the visible primary masses, including their overlap.
    combined_v=[Vector(v) for v in vs];combined_f=list(fs)
    for ob in primary:
        base=len(combined_v);combined_v.extend(v.co.copy() for v in ob.data.vertices)
        combined_f.extend(tuple(base+i for i in poly.vertices) for poly in ob.data.polygons)
    surface=BVHTree.FromPolygons(combined_v,combined_f)
    for strand in range(820):
        phi=-math.pi+TAU*(strand+rng.random()*.65)/820
        candidates=[i*math.pi/240 for i in range(1,240) if allowed(direction(i*math.pi/240,phi))]
        if len(candidates)<12:continue
        begin,end=min(candidates),min(max(candidates),math.pi-.37)
        if end-begin<.10:continue
        pts=[];phase=rng.random()*TAU;lift=rng.uniform(.00016,.0008)
        for j in range(48):
            t=j/47;theta=begin+(end-begin)*t
            sweep=.045*math.sin(math.pi*t)+.0015*math.sin(t*8+phi*4)*math.sin(math.pi*t)
            d=direction(theta,phi+sweep)
            hit=surface.ray_cast(center+d*.6,-d)[0]
            if hit is None or (hit-center).dot(d)<0:hit=skin(d)
            pts.append(hit+d*(.000025+smooth(t/.07)*smooth((1-t)/.07)*(.0004+lift*math.sin(math.pi*t))))
        add_fiber(pts,rng.uniform(.000075,.00012),rng.randrange(4))
    # Loose lock is a small curved bundle, not a flat pointed polygon.
    for j in range(34):
        spread=(j-16.5)*.00023
        raw=bezier([(-.025+spread,-.108,1.754),(-.059+spread,-.138,1.738),(-.062+spread,-.131,1.722),(-.080+spread*.2,-.106,1.703+rng.uniform(-.005,.003))],42)
        pts=[]
        for i,p in enumerate(raw):
            d=(p-center).normalized();hit=surface.ray_cast(center+d*.6,-d)[0]
            if hit is None or (hit-center).dot(d)<0:hit=skin(d)
            t=i/(len(raw)-1)
            # Soft fan at the root, narrowing toward separately ended tips.
            side_shift = Vector((spread * (1 - t) * .35, 0, 0))
            pts.append(hit+d*(.00002+.0035*math.sin(math.pi*t))+side_shift)
        add_fiber(pts,.00020,rng.randrange(4))
    for j in range(5):
        x=(j-2)*.007
        tip_z=1.485+[.007,-.009,.018,-.003,.024][j]
        lock('Hair_Tail_%02d'%j,
             [(x*.25,.087,1.664),(x*.70,.146,1.634),
              (x*1.5+.008,.173,1.540),
              (x*1.40+.007*math.sin(j),.113+.010*math.sin(j*1.7),tip_z)],
             .012,.009,.38)
    # Sample the visible surface of all tail locks, rather than burying fibers
    # inside independently guessed guide curves.
    tail_objects=[o for o in ctx['COL'].objects if o.type=='MESH' and o.name.startswith('Hair_Tail_')]
    tail_v=[];tail_f=[]
    for ob in tail_objects:
        base=len(tail_v);tail_v.extend(v.co.copy() for v in ob.data.vertices)
        tail_f.extend([tuple(base+i for i in poly.vertices) for poly in ob.data.polygons])
    fused=mesh('Hair_Tail_Support',tail_v,tail_f,material)
    fused.data.remesh_voxel_size=.0010
    with bpy.context.temp_override(object=fused,active_object=fused,selected_objects=[fused],selected_editable_objects=[fused]):
        bpy.ops.object.voxel_remesh()
    bm=bmesh.new();bm.from_mesh(fused.data)
    for _ in range(2):bmesh.ops.smooth_vert(bm,verts=list(bm.verts),factor=.30,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(fused.data);bm.free()
    for poly in fused.data.polygons:poly.use_smooth=True
    for ob in tail_objects:bpy.data.objects.remove(ob,do_unlink=True)
    tail_surface=BVHTree.FromPolygons([v.co.copy() for v in fused.data.vertices],[tuple(p.vertices) for p in fused.data.polygons])
    tail_center=bezier([(0,.088,1.664),(0,.149,1.634),(.009,.162,1.539),(.01,.122,1.492)],68)
    for j in range(230):
        angle=TAU*(j+rng.random()*.7)/230;pts=[]
        for k,p in enumerate(tail_center):
            t=k/(len(tail_center)-1);tan=(tail_center[min(k+1,len(tail_center)-1)]-tail_center[max(0,k-1)]).normalized()
            # Beyond this point the bundle splits into distinct tapered tips.
            # A radial ray can jump between tips and create a visible web.
            if t>.87:break
            cross=tan.cross(Vector((0,-1,0))).normalized();normal=cross.cross(tan).normalized()
            phi=angle+.06*math.sin(t*6+j*.3);direction=cross*math.cos(phi)+normal*math.sin(phi)
            hit=tail_surface.ray_cast(p+direction*.14,-direction)[0]
            if hit is None:continue
            lift=.000025+.0006*math.sin(math.pi*t)
            point=hit+direction*lift
            if pts and (point-pts[-1]).length>.010:break
            pts.append(point)
        if len(pts)>4:add_fiber(pts,rng.uniform(.00007,.000115),rng.randrange(4))
    # Fine short roots soften the uninterrupted forehead edge.
    for j in range(75):
        phi=-1.20+j*2.4/74+rng.uniform(-.009,.009);front=max(0,math.cos(phi));side=abs(math.sin(phi))
        edge=hairline(phi)
        pts=[];extent=rng.uniform(.032,.048)
        for k in range(16):
            t=k/15;theta=edge*(.965+t*extent)
            d=Vector((math.sin(theta)*math.sin(phi),-math.sin(theta)*math.cos(phi),math.cos(theta)))
            hit=skin(d);pts.append(hit+d*(.00008+.0025*(1-t)))
        add_fiber(pts,.000065,rng.randrange(4))
    fiber_v,fiber_f,fiber_uv,fiber_material,cleanup=groom_cleanup.clean(fiber_v,fiber_f,fiber_uv,fiber_material,fiber_spans)
    report_dir=ctx['ROOT']/'review'/ctx['REV'];report_dir.mkdir(parents=True,exist_ok=True)
    (report_dir/'groom-cleanup.json').write_text(json.dumps(cleanup,indent=2))
    print('GROOM_CLEANUP',cleanup['input_strands'],cleanup['kept_strands'])
    fibers=mesh('Hair_FineFibers',fiber_v,fiber_f,fiber_mats[0],fiber_uv)
    for mat in fiber_mats[1:]:fibers.data.materials.append(mat)
    for polygon,shade in zip(fibers.data.polygons,fiber_material):polygon.material_index=shade
    for k in range(3):
        verts=[];faces=[];tex=[]
        for i in range(64):
            a=TAU*i/64
            for j in range(10):
                b=TAU*j/10
                z=1.617+k*.0035
                p=min(tail_center,key=lambda q:abs(q.z-z)).copy();p.z=z
                outward=Vector((math.cos(a),math.sin(a),0))
                hit=tail_surface.ray_cast(p+outward*.14,-outward)[0]
                if hit is None:raise RuntimeError('Tie failed to meet tail surface')
                q=hit+outward*(.00055+.0011*math.cos(b))+Vector((0,0,.0011*math.sin(b)))
                verts.append(tuple(q))
                tex.append((i/64,j/10))
        for i in range(64):
            for j in range(10):faces.append((i*10+j,i*10+(j+1)%10,((i+1)%64)*10+(j+1)%10,((i+1)%64)*10+j))
        mesh('Hair_Tie_%d'%k,verts,faces,ctx['ROPE'],tex)
