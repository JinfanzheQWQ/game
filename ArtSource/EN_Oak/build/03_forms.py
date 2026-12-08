"""Reference-inspired overlapping curved foliage, shared cutout atlas, <3k tris."""
from pathlib import Path
import sys,math,random
import bpy
from mathutils import Vector,Quaternion
sys.path.insert(0,str(Path(__file__).parent));import helpers as h
ROOT=Path(__file__).resolve().parents[1]
h.open_master(str(ROOT/'EN_Oak_blockout.blend'))
h.OWNER_TAG='phase:03_forms';h.clear_owned()
rng=random.Random(41)
im=bpy.data.images.load(str(ROOT/'textures/T_OakAtlas.png'),check_existing=False)
mat=bpy.data.materials.new('M_OakAtlas')
p=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
p.inputs['Roughness'].default_value=.86;p.inputs['Specular IOR Level'].default_value=.18
tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im
mat.node_tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])
mat.node_tree.links.new(tex.outputs['Alpha'],p.inputs['Alpha'])

def atlas_uv(tile,u,v):return ((tile%4+u)/4,1-(tile//4+v)/2)
def uv_color(ob,tile):
 for old in list(ob.data.uv_layers):ob.data.uv_layers.remove(old)
 uv=ob.data.uv_layers.new(name='OakAtlas');uv.active_render=True
 for poly in ob.data.polygons:
  for k,li in enumerate(poly.loop_indices):uv.data[li].uv=atlas_uv(tile,.5+.015*math.cos(k*math.tau/len(poly.loop_indices)),.5+.015*math.sin(k*math.tau/len(poly.loop_indices)))
 ob.data.materials.clear();ob.data.materials.append(mat)
wood=bpy.data.objects['EN_Oak_Wood_Blockout'];wood.name='EN_Oak_Wood_LOD0'
d=wood.modifiers.new('WoodReduction','DECIMATE');d.ratio=.020;h.apply_all_modifiers(wood)
uv_color(wood,7);wood.data.update();uv=wood.data.uv_layers.active
for poly in wood.data.polygons:
 coords=[]
 for li in poly.loop_indices:
  v=wood.data.vertices[wood.data.loops[li].vertex_index].co
  angle=math.atan2(v.y,v.x-.14*math.sin(v.z*2-.6))/math.tau+.5
  coords.append((li,angle,v.z))
 anchor=coords[0][1]
 for li,u,z in coords:
  u=anchor+((u-anchor+.5)%1-.5)
  uv.data[li].uv=atlas_uv(7,.04+.92*(u%1),.04+.91*z/4.6)
verts=[];faces=[];face_uv=[]
def leaf(center,normal,length,pigment,twist):
 rot=normal.to_track_quat('Z','Y') @ Quaternion((0,0,1),twist)
 start=len(verts);coords=[]
 for y in (-.5,-1/6,1/6,.5):
  for x in (-.43,.43):
   verts.append(tuple(center+rot@Vector((x*length,y*length,-.46*y*y*length))))
   coords.append(atlas_uv(pigment,(x/.86+.5)*.98+.01,(.5-y)*.98+.01))
 for j in range(3):
  for ids in ((2*j,2*j+1,2*j+3),(2*j,2*j+3,2*j+2)):
   faces.append(tuple(start+i for i in ids));face_uv.append(tuple(coords[i] for i in ids))
crowns=[o for o in list(bpy.data.collections['LOW'].objects) if o!=wood]
for ci,crown in enumerate(crowns):
 center=crown.location.copy();dims=crown.dimensions*.5
 number=max(18,int(55*dims.x*dims.z/.6))
 for i in range(number):
  z=1-2*(i+.5)/number;angle=i*2.3999632297+ci*.73
  n=Vector((math.sqrt(1-z*z)*math.cos(angle),math.sqrt(1-z*z)*math.sin(angle),z))
  surface=Vector((n.x*dims.x,n.y*dims.y,n.z*dims.z))
  normal=Vector((n.x/dims.x,n.y/dims.y,max(-.25,n.z/dims.z)+.65)).normalized()
  pos=center+surface*(.80+.09*math.sin(angle*3+ci))
  length=rng.uniform(.65,.84)*(.76 if dims.x<.55 else 1)
  pigment=rng.choices([0,1,2,3,4,5],[15,30,25,18,10,2])[0]
  leaf(pos,normal,length,pigment,rng.uniform(-math.pi,math.pi))
 crown.name=crown.name.replace('_Blockout','_Core_LOD0')
 for v in crown.data.vertices:v.co*=.67
 mod=crown.modifiers.new('CoreReduction','DECIMATE');mod.ratio=.06;h.apply_all_modifiers(crown)
 uv_color(crown,0)
mesh=bpy.data.meshes.new('EN_Oak_Leaves_LOD0');mesh.from_pydata(verts,[],faces);mesh.update()
uv=mesh.uv_layers.new(name='OakAtlas');uv.active_render=True
for poly,coords in zip(mesh.polygons,face_uv):
 poly.use_smooth=True
 for li,coord in zip(poly.loop_indices,coords):uv.data[li].uv=coord
leaves=bpy.data.objects.new('EN_Oak_Leaves_LOD0',mesh);h.col('LOW').objects.link(leaves);mesh.materials.append(mat);h.own(leaves)
leaves['surface_kind']='curved alpha-clipped foliage, two-sided; intentional open boundaries'
for ob in bpy.data.collections['LOW'].objects:
 ob.location.y*=1.2
 for v in ob.data.vertices:v.co.y*=1.2
 ob.data.update()
h.save_master(str(ROOT/'EN_Oak_forms.blend'))
print('Leaves',len(faces)//6,'triangles',len(faces),'wood',sum(len(p.vertices)-2 for p in wood.data.polygons),'total',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.collections['LOW'].objects))
