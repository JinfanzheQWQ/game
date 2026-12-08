from pathlib import Path
import bpy,bmesh,sys,json
from mathutils.bvhtree import BVHTree
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-asset-qa/scripts');import qa_check as qa
R=Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(R/'AR_Shelter_master.blend'));report={}
for ob in bpy.data.collections['LOW'].objects:
 bm=bmesh.new();bm.from_mesh(ob.data);bm.verts.ensure_lookup_table();bm.faces.ensure_lookup_table();groups=qa._islands(bm);sizes={}
 for g in groups:sizes[g]=sizes.get(g,0)+1
 vs=[v.co.copy() for v in bm.verts];fs=list(bm.faces);ts=[tuple(v.index for v in f.verts) for f in fs];bvh=BVHTree.FromPolygons(vs,ts);remove=set();unhandled=0
 for i,t in enumerate(ts):
  a,b,c=[vs[x] for x in t];n=fs[i].normal;cen=(a+b+c)/3
  for p in (cen,cen.lerp(a,.6),cen.lerp(b,.6),cen.lerp(c,.6)):
   for _,_,j,_ in bvh.find_nearest_range(p,.001):
    if i==j or set(t)&set(ts[j]):continue
    n2=fs[j].normal
    if n.dot(n2)<.999:continue
    aa,bb,cc=[vs[x] for x in ts[j]];q=p-n2*n2.dot(p-aa)
    if not qa._point_in_tri(q,aa,bb,cc,n2):continue
    gi,gj=groups[t[0]],groups[ts[j][0]]
    if sizes[gi]==5:remove.add(gi)
    elif sizes[gj]==5:remove.add(gj)
    else:unhandled+=1
 if remove:bmesh.ops.delete(bm,geom=[v for v in bm.verts if groups[v.index] in remove],context='VERTS')
 if bm.verts:
  ground=min(v.co.z for v in bm.verts)
  for v in bm.verts:v.co.z-=ground
 bm.to_mesh(ob.data);bm.free();ob.data.update();report[ob.name]={'removedIntersectingFiberCards':len(remove),'unhandledCoplanarPairs':unhandled}
bpy.ops.wm.save_as_mainfile(filepath=str(R/'AR_Shelter_delivery.blend'));(R/'review/cleanup.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
