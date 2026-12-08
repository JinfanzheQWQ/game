"""Build the coiffure and fitted garment from separate editable modules."""
import bpy,bmesh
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
