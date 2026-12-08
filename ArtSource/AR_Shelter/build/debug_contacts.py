import bpy,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-asset-qa/scripts');import qa_check as qa
R=Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(R/'AR_Shelter_delivery.blend'))
o=bpy.data.objects['Shelter3'];m=o.data;vs=[v.co for v in m.vertices];ts=[tuple(p.vertices) for p in m.polygons];bvh=BVHTree.FromPolygons(vs,ts);pairs=set()
for i,t in enumerate(ts):
 a,b,c=[vs[x] for x in t];n=m.polygons[i].normal;cen=(a+b+c)/3
 for p in (cen,cen.lerp(a,.6),cen.lerp(b,.6),cen.lerp(c,.6)):
  for _,_,j,_ in bvh.find_nearest_range(p,.001):
   if i==j or set(t)&set(ts[j]):continue
   n2=m.polygons[j].normal
   if n.dot(n2)<.999:continue
   aa,bb,cc=[vs[x] for x in ts[j]];q=p-n2*n2.dot(p-aa)
   if qa._point_in_tri(q,aa,bb,cc,n2):pairs.add((min(i,j),max(i,j)))
for i,j in sorted(pairs)[:15]:
 print(i,j,'centers',list(m.polygons[i].center),list(m.polygons[j].center))
