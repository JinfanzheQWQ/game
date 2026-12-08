"""Broad swept hair locks and a fitted hide garment over the continuous bust."""
import math,bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def build(ctx):
    globals().update({k:ctx[k] for k in ('mesh','sub','bvh','HAIR','LEATHER','ROPE','body')})
    def hair_surface(mat,scale):
        nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        tc=nt.nodes.new('ShaderNodeTexCoord');mul=nt.nodes.new('ShaderNodeVectorMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=scale
        nt.links.new(tc.outputs['UV'],mul.inputs[0])
        noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1;noise.inputs['Detail'].default_value=2.5;noise.inputs['Roughness'].default_value=.7;nt.links.new(mul.outputs[0],noise.inputs['Vector'])
        bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.27;bump.inputs['Distance'].default_value=.0005
        nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    hair_surface(HAIR,(3,130,1))
    CAPMAT=HAIR.copy();CAPMAT.name='Hair_ScalpFlow';next(n for n in CAPMAT.node_tree.nodes if n.type=='VECT_MATH').inputs[1].default_value=(180,3,1)
    def bez(p,n=30):
        a,b,c,d=map(Vector,p)
        return [a*(1-t)**3+3*b*(1-t)**2*t+3*c*(1-t)*t*t+d*t**3 for t in [i/(n-1) for i in range(n)]]
    def lock(name,pts,widths,height,material=HAIR,profile=12):
        vs=[];fs=[];uv=[]
        for j,p in enumerate(pts):
            t=j/(len(pts)-1)
            tan=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
            radial=Vector((p.x,p.y-.018,(p.z-1.668)*.9)).normalized()
            if name.startswith('Tail'):radial=Vector((0,-1,0))
            cross=tan.cross(radial).normalized();normal=cross.cross(tan).normalized()
            # Cross section is a flat, tapering sculpted lock, not a circular tube.
            width=widths(t)
            for k in range(profile):
                a=2*math.pi*k/profile
                groove=1-.075*math.cos(6*a+2*t)
                q=p+cross*(width*math.cos(a))+normal*(height(t)*math.sin(a)*groove)
                if name.startswith('Hair_'):
                    d=(q-cent).normalized();hit=hair_bvh.ray_cast(cent+d*.5,-d)[0]
                    if hit is None or (hit-cent).dot(d)<=0:hit=bvh.ray_cast(cent+d*.5,-d)[0]
                    q=hit+d*(height(t)*(math.sin(a)+.15))
                vs.append(tuple(q));uv.append((t,k/profile))
        for j in range(len(pts)-1):
            for k in range(profile):a=j*profile+k;b=j*profile+(k+1)%profile;fs.append((a,b,b+profile,a+profile))
        fs.append(tuple(reversed(range(profile))));fs.append(tuple((len(pts)-1)*profile+k for k in range(profile)))
        ob=mesh(name,vs,fs,material,uv);sub(ob,1);return ob
    # Continuous scalp-following mass. The fringe boundary varies by anatomical region.
    cent=Vector((0,.015,1.667));N=96;R=28;pole=bvh.ray_cast(cent,Vector((0,0,1)))[0]+Vector((0,0,.004));vs=[tuple(pole)];fs=[];uv=[(.5,1)]
    for j in range(1,R+1):
        u=j/R
        for i in range(N):
            ph=2*math.pi*i/N
            maxth=1.13+.79*(1-math.cos(ph))/2+.055*math.sin(ph)*max(0,math.cos(ph))
            th=u*maxth
            d=Vector((math.sin(th)*math.sin(ph),-math.sin(th)*math.cos(ph),math.cos(th)))
            hit=bvh.ray_cast(cent,d)[0]
            if hit is None:raise RuntimeError('Hair ray missed skull')
            front=max(0,math.cos(ph));quiff=.011*front*math.sin(math.pi*u)**1.3
            off=.0025+quiff+.003*math.sin(math.pi*u)
            off+=.0018*math.sin(13*ph+3*u)**2*math.sin(math.pi*u)
            q=hit+d*off
            # Asymmetry in the broad crown, not random vertex jitter.
            q.z+=.005*max(0,-math.sin(ph))*math.sin(math.pi*u)
            vs.append(tuple(q));uv.append((i/N,1-u))
    for i in range(N):fs.append((0,1+i,1+(i+1)%N))
    for j in range(R-1):
        for i in range(N):a=1+j*N+i;b=1+j*N+(i+1)%N;fs.append((a,b,b+N,a+N))
    cap=mesh('Hair_MainMass',vs,fs,CAPMAT,uv);so=cap.modifiers.new('Hairline inward shell','SOLIDIFY');so.thickness=.010;so.offset=-1;sub(cap,1)
    bpy.context.view_layer.update()
    ev=cap.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    hair_bvh=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[list(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
    def project_lock(pts):
        out=[]
        for i,p in enumerate(pts):
            d=(p-cent).normalized();hit=hair_bvh.ray_cast(cent+d*.5,-d)[0]
            if hit is None or (hit-cent).dot(d)<=0:hit=bvh.ray_cast(cent+d*.5,-d)[0]
            t=i/(len(pts)-1);out.append(hit+d*(.0005+.0030*math.sin(math.pi*t)))
        return out
    # Large, overlapping, swept locks. Back termination is buried in the main mass.
    for i,x in enumerate([-.075,-.050,-.025,0,.025,.050,.075]):
        outer=abs(x)/.075
        pts=bez([(x,-.091+outer*.018,1.738-outer*.013),(x-.016,-.067,1.834-outer*.018),(x*.80,.054,1.834-outer*.006),(x*.52,.137,1.678)],36)
        lock('Hair_Swept_%02d'%i,project_lock(pts),lambda t,o=outer:.0008+(.022-o*.003)*math.sin(math.pi*(.04+.93*t))**.65,lambda t:.0008+.0045*math.sin(math.pi*t)**.8)
    # One off-centre curved forelock anchors the swept-back style to the concept.
    pts=bez([(-.008,-.105,1.775),(-.058,-.110,1.777),(-.086,-.109,1.696),(-.094,-.070,1.659)],36)
    lock('Hair_Forelock',project_lock(pts),lambda t:.0006+.012*math.sin(math.pi*(.06+.93*t))**.8,lambda t:.0009+.005*math.sin(math.pi*t))
    # Side masses tuck behind ears; no identical horizontal comb teeth.
    for sign,label in ((1,'L'),(-1,'R')):
        pts=bez([(sign*.085,-.070,1.750),(sign*.126,-.020,1.738),(sign*.105,.098,1.690),(sign*.040,.140,1.633)],32)
        lock('Hair_Side_'+label,project_lock(pts),lambda t:.001+.010*math.sin(math.pi*t)**.6,lambda t:.001+.0038*math.sin(math.pi*t))
    for i,x in enumerate([-.013,0,.013]):
        pts=bez([(x,.083,1.691),(x,.143,1.660),(x+.01,.151,1.540),(x+.012,.102+i*.009,1.500+i*.009)],32)
        lock('Tail_%02d'%i,pts,lambda t:.001+.018*math.sin(math.pi*(.10+.86*t))**.6,lambda t:.001+.013*math.sin(math.pi*t)**.75)
    # Fuse the sculpted hair masses to remove coplanar shells and internal faces.
    bpy.context.view_layer.update()
    masses=[o for o in body.users_collection[0].objects if o.type=='MESH' and (o.name.startswith('Hair_') or o.name.startswith('Tail_'))]
    verts=[];faces=[]
    for ob in masses:
        ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();base=len(verts)
        verts.extend([tuple(ob.matrix_world@v.co) for v in me.vertices]);faces.extend([tuple(base+i for i in p.vertices) for p in me.polygons]);ev.to_mesh_clear()
    fused=mesh('Hair_ConnectedSculpt',verts,faces,HAIR)
    for ob in masses:bpy.data.objects.remove(ob,do_unlink=True)
    fused.data.remesh_voxel_size=.0018
    with bpy.context.temp_override(object=fused,active_object=fused,selected_objects=[fused],selected_editable_objects=[fused]):
        bpy.ops.object.voxel_remesh()
    bm=bmesh.new();bm.from_mesh(fused.data)
    for _ in range(5):bmesh.ops.smooth_vert(bm,verts=list(bm.verts),factor=.35,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(fused.data);bm.free()
    for p in fused.data.polygons:p.use_smooth=True
    # Source sculpt uses generated coordinates; portable textures are a separate bake stage.
    nt=HAIR.node_tree;mul=next(n for n in nt.nodes if n.type=='VECT_MATH');tc=next(n for n in nt.nodes if n.type=='TEX_COORD')
    for link in list(mul.inputs[0].links):nt.links.remove(link)
    nt.links.new(tc.outputs['Generated'],mul.inputs[0]);mul.inputs[1].default_value=(110,110,3)
    # Simple bast fastening, separate supported material, native surface only.
    for k in range(2):
        vs=[];fs=[];uv=[]
        for i in range(48):
            a=2*math.pi*i/48
            for j in range(8):
                b=2*math.pi*j/8
                vs.append(((.031+.0019*math.cos(b))*math.cos(a),.128+(.020+.0019*math.cos(b))*math.sin(a),1.638+k*.004+.0019*math.sin(b)));uv.append((i/48,j/8))
        for i in range(48):
            for j in range(8):fs.append((i*8+j,i*8+(j+1)%8,((i+1)%48)*8+(j+1)%8,((i+1)%48)*8+j))
        mesh('Hair_Tie_%d'%k,vs,fs,ROPE,uv)
    # Garment built from the same anatomical surface. Neck is an opening, not a separate head plug.
    me=body.data.copy();gar=bpy.data.objects.new('Garment_HideShoulders',me);body.users_collection[0].objects.link(gar)
    gar.data.materials.clear();gar.data.materials.append(LEATHER)
    bm=bmesh.new();bm.from_mesh(me)
    remove=[]
    for v in bm.verts:
        x,y,z=v.co
        neckheight=1.423+.055*min(1,abs(x)/.096)**2 + .012*max(0,min(1,(y+.02)/.08))
        if (abs(x)<.096 and z>neckheight) or z>1.481 or abs(x)>.247 or z<1.308:remove.append(v)
    bmesh.ops.delete(bm,geom=remove,context='VERTS')
    islands=[];unseen=set(bm.verts)
    while unseen:
        seed=unseen.pop();island={seed};stack=[seed]
        while stack:
            v=stack.pop()
            for e in v.link_edges:
                n=e.other_vert(v)
                if n in unseen:unseen.remove(n);island.add(n);stack.append(n)
        islands.append(island)
    keep=max(islands,key=len)
    bmesh.ops.delete(bm,geom=[v for island in islands if island is not keep for v in island],context='VERTS')
    # Smooth the cut border while keeping the fitted interior silhouette.
    for _ in range(3):
        edgeverts=[v for v in bm.verts if v.is_boundary]
        bmesh.ops.smooth_vert(bm,verts=edgeverts,factor=.38,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        v.co+=v.normal*.0045
        if v.co.z<1.332:v.co.z-=.027
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    sub(gar,2);so=gar.modifiers.new('Hide thickness','SOLIDIFY');so.thickness=.002;so.offset=-1
    # Fine material breakup only; geometry and contact must stand in clay.
    bs=next(n for n in LEATHER.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    tex=LEATHER.node_tree.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=185;tex.inputs['Detail'].default_value=2
    bump=LEATHER.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.17;bump.inputs['Distance'].default_value=.00022
    LEATHER.node_tree.links.new(tex.outputs['Fac'],bump.inputs['Height']);LEATHER.node_tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
