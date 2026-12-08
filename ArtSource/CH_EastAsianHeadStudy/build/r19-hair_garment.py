"""Build the coiffure and fitted garment from separate editable modules."""
import bpy,bmesh,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import hair_groom

def build(ctx):
    hair_groom.build(ctx)
    body=ctx['body'];sub=ctx['sub'];LEATHER=ctx['LEATHER']
    # Garment built from the same anatomical surface. Neck is an opening, not a separate head plug.
    me=body.data.copy();gar=bpy.data.objects.new('Garment_HideShoulders',me);body.users_collection[0].objects.link(gar)
    gar.data.materials.clear();gar.data.materials.append(LEATHER)
    bm=bmesh.new();bm.from_mesh(me)
    remove=[]
    for v in bm.verts:
        x,y,z=v.co
        neckheight=1.416+.061*min(1,abs(x)/.104)**2 + .012*max(0,min(1,(y+.02)/.08))
        if (abs(x)<.104 and z>neckheight) or z>1.481 or abs(x)>.247 or z<1.308:remove.append(v)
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
    # Put the neckline on a continuous contour before evaluating the cloth.
    for v in bm.verts:
        if v.is_boundary and abs(v.co.x)<.14 and v.co.z>1.39:
            back=max(0,min(1,(v.co.y+.015)/.10))
            target=v.co.copy();target.z=1.408+.033*(abs(v.co.x)/.115)**2+.021*back
            hit,_,_,_=ctx['bvh'].find_nearest(target)
            v.co=hit
    bm.normal_update()
    for v in bm.verts:
        v.co+=v.normal*.006
        if v.co.y<0:
            fold=.0018*math.sin(v.co.x*73+v.co.z*34)*math.exp(-((v.co.z-1.42)/.07)**2)
            v.co+=v.normal*fold
        if v.co.z<1.332:v.co.z-=.027
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    sub(gar,2)
    add_stitches(ctx,gar)
    so=gar.modifiers.new('Hide thickness','SOLIDIFY');so.thickness=.002;so.offset=-1
    # Fine material breakup only; geometry and contact must stand in clay.
    bs=next(n for n in LEATHER.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    tex=LEATHER.node_tree.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=185;tex.inputs['Detail'].default_value=2
    bump=LEATHER.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.17;bump.inputs['Distance'].default_value=.00022
    LEATHER.node_tree.links.new(tex.outputs['Fac'],bump.inputs['Height']);LEATHER.node_tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])


def add_stitches(ctx,gar):
    # Follow the actual smoothed neckline, never a guessed floating ellipse.
    bpy.context.view_layer.update();ev=gar.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
    surface=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[list(p.vertices) for p in me.polygons])
    remaining={e for e in bm.edges if e.is_boundary};loops=[]
    while remaining:
        first=remaining.pop();order=[first.verts[0],first.verts[1]];current=order[-1]
        while True:
            options=[e for e in current.link_edges if e in remaining]
            if not options:break
            e=options[0];remaining.remove(e);current=e.other_vert(current)
            if current==order[0]:break
            order.append(current)
        loops.append(order)
    candidates=[l for l in loops if max(abs(v.co.x) for v in l)<.14 and min(v.co.z for v in l)>1.39]
    if not candidates:raise RuntimeError('No closed neckline found for supported stitches')
    loop=max(candidates,key=len);points=[v.co.copy() for v in loop];normals=[v.normal.copy() for v in loop]
    print('NECKLINE',len(loop),'z',min(v.z for v in points),max(v.z for v in points))
    bm.free();ev.to_mesh_clear()
    verts=[];faces=[];uv=[]
    thread=ctx['mat']('Tunic_BastStitch',(.36,.25,.13),.91)
    length=0;lengths=[0]
    for i,p in enumerate(points):length+=(points[(i+1)%len(points)]-p).length;lengths.append(length)
    spacing=.012;count=max(8,int(length/spacing))
    for k in range(count):
        at=(k+.35)*length/count
        index=next(i for i in range(len(points)) if lengths[i+1]>=at)
        t=(at-lengths[index])/(lengths[index+1]-lengths[index]);j=(index+1)%len(points)
        p=points[index].lerp(points[j],t);normal=normals[index].lerp(normals[j],t).normalized()
        inward=Vector((0,0,-1));inward=(inward-normal*inward.dot(normal)).normalized()
        guide=[]
        for n in range(6):
            q=p+inward*(.002+n/5*.007);hit,nrm,_,_=surface.find_nearest(q)
            guide.append(hit+nrm*(.00045+.0012*math.sin(math.pi*n/5)))
        base=len(verts)
        for n,q in enumerate(guide):
            tan=(guide[min(n+1,5)]-guide[max(n-1,0)]).normalized();side=tan.cross(normal).normalized()
            for j in range(6):
                a=math.tau*j/6;verts.append(tuple(q+(side*math.cos(a)+normal*math.sin(a))*.00065));uv.append((n/5,j/6))
        for n in range(5):
            for j in range(6):a=base+n*6+j;b=base+n*6+(j+1)%6;faces.append((a,b,b+6,a+6))
        faces.append(tuple(base+j for j in reversed(range(6))));faces.append(tuple(base+30+j for j in range(6)))
    ctx['mesh']('Tunic_NecklineStitches',verts,faces,thread,uv)
