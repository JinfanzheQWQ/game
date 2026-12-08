"""Remove redundant coincident fibers as complete strands, never broken faces.
This source-stage cleanup operates at 1 micron; broad-body QA remains separate.
It preserves a record of every removed strand for visual regression review.
"""
from collections import defaultdict
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def inside(p,a,b,c,n):
    return (b-a).cross(p-a).dot(n)>=-1e-9 and (c-b).cross(p-b).dot(n)>=-1e-9 and (a-c).cross(p-c).dot(n)>=-1e-9

def clean(vertices,faces,uv,materials,spans,eps=1.2e-6):
    verts=list(map(Vector,vertices));tri=[];meta=[]
    owner={}
    for island,(_,_,first,last) in enumerate(spans):
        for f in range(first,last):owner[f]=island
    # Use the same diagonal choice as the installed asset QA, and retain it
    # in the output so rebuild/verification cannot disagree on thin quads.
    temp=bpy.data.meshes.new('GroomCleanupTemporary');temp.from_pydata(vertices,[],faces)
    bm=bmesh.new();bm.from_mesh(temp);bm.faces.ensure_lookup_table()
    strand_layer=bm.faces.layers.int.new('strand');shade_layer=bm.faces.layers.int.new('shade')
    for fi,f in enumerate(bm.faces):f[strand_layer]=owner[fi];f[shade_layer]=materials[fi]
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.verts.index_update();bm.normal_update()
    tri_materials=[];tri_owner={}
    for fi,f in enumerate(bm.faces):
        tri.append(tuple(v.index for v in f.verts));meta.append((f[strand_layer],f.normal.copy()))
        tri_materials.append(f[shade_layer]);tri_owner[fi]=f[strand_layer]
    bm.free();bpy.data.meshes.remove(temp)
    bvh=BVHTree.FromPolygons(verts,tri);conflicts=set();self_bad=set()
    for i,t in enumerate(tri):
        a,b,c=[verts[v] for v in t];owner_i,n=meta[i]
        center=(a+b+c)/3
        for p in [center,center.lerp(a,.6),center.lerp(b,.6),center.lerp(c,.6)]:
            for _,_,j,_ in bvh.find_nearest_range(p,eps):
                # Query both directions: a sample from B can reach A even
                # when all samples from A miss B's small overlapping patch.
                if j is None or j==i or set(t)&set(tri[j]):continue
                owner_j,n2=meta[j]
                if n.dot(n2)<.999:continue
                a2,b2,c2=[verts[v] for v in tri[j]];q=p-n2*n2.dot(p-a2)
                if inside(q,a2,b2,c2,n2):
                    if owner_i==owner_j:self_bad.add(owner_i)
                    else:conflicts.add(tuple(sorted((owner_i,owner_j))))
    removed=set(self_bad)
    edges={edge for edge in conflicts if not removed.intersection(edge)}
    # Discard the fewest redundant strands greedily; never alter other geometry.
    while edges:
        count=defaultdict(int)
        for a,b in edges:count[a]+=1;count[b]+=1
        drop=max(count,key=lambda x:(count[x],x));removed.add(drop)
        edges={edge for edge in edges if drop not in edge}
    if len(removed)>len(spans)*.15:
        raise RuntimeError('Groom has excessive coincident strands; repair guides instead of stripping the hairstyle')
    kept_faces=[f for i,f in enumerate(tri) if tri_owner[i] not in removed]
    kept_mats=[m for i,m in enumerate(tri_materials) if tri_owner[i] not in removed]
    used=sorted({v for f in kept_faces for v in f});mapping={v:i for i,v in enumerate(used)}
    report={'epsilon_m':eps,'input_strands':len(spans),'removed_strands':sorted(removed),'kept_strands':len(spans)-len(removed),'conflict_pairs':len(conflicts),'self_intersecting_strands':sorted(self_bad)}
    return ([vertices[i] for i in used],[tuple(mapping[i] for i in f) for f in kept_faces],[uv[i] for i in used],kept_mats,report)
