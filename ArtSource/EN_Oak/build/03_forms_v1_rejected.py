"""Oak foliage shells and broad lobed leaves; candidate only, no engine mutation."""
from pathlib import Path
import sys,math,json,random
import bpy,bmesh
from mathutils import Vector,Quaternion
sys.path.insert(0,str(Path(__file__).parent));import helpers as h
ROOT=Path(__file__).resolve().parents[1]
h.open_master(str(ROOT/'EN_Oak_blockout.blend'))
h.OWNER_TAG='phase:03_forms';h.clear_owned()
rng=random.Random(35)
# Shared color atlas; sRGB palette sampled visually from the existing reference.
colors=[(.43,.48,.27),(.49,.54,.31),(.56,.59,.35),(.61,.63,.39),(.67,.67,.40),(.72,.66,.34),(.33,.40,.24),(.49,.32,.18),(.64,.43,.25),(.78,.58,.33)]
N=256
im=bpy.data.images.new('T_OakPalette',width=N,height=N,alpha=False)
pixels=[]
for y in range(N):
 for x in range(N):
  col=colors[min(9,x//26)]
  # Subtle pigment variation along the leaf; no baked directional lighting.
  tint=.92+.12*y/(N-1)+.018*math.sin(y*.08)
  pixels.extend([min(1,c*tint) for c in col]+[1])
im.pixels=pixels;im.filepath_raw=str(ROOT/'textures/T_OakPalette.png');im.file_format='PNG';im.save()
mat=bpy.data.materials.new('M_OakAtlas');mat.diffuse_color=(.48,.53,.30,1)
p=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Roughness'].default_value=.86;p.inputs['Specular IOR Level'].default_value=.18
tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im;mat.node_tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])

def uv_color(ob,index):
 uv=ob.data.uv_layers.new(name='OakAtlas')
 for poly in ob.data.polygons:
  for k,li in enumerate(poly.loop_indices):uv.data[li].uv=((index*26+13)/256+.018*math.cos(k*math.tau/len(poly.loop_indices)),.5+.18*math.sin(k*math.tau/len(poly.loop_indices)))
 ob.data.materials.clear();ob.data.materials.append(mat)

wood=bpy.data.objects['EN_Oak_Wood_Blockout']
wood.name='EN_Oak_Wood_LOD0'
d=wood.modifiers.new('WoodReduction','DECIMATE');d.ratio=.025;h.apply_all_modifiers(wood)
uv_color(wood,7)
# Gentle bark color ribbons follow height; no dense noisy graphic pattern.
uv=wood.data.uv_layers.active
for poly in wood.data.polygons:
 c=poly.center
 shade=7 if math.sin(c.x*11+c.z*3)+math.sin(c.y*12-c.z*2)<.8 else 8
 for k,li in enumerate(poly.loop_indices):uv.data[li].uv=((shade*26+13)/256+.018*math.cos(k*math.tau/len(poly.loop_indices)),.5+.18*math.sin(k*math.tau/len(poly.loop_indices)))

verts=[];faces=[];face_uv=[]
# Three broad lobes each side, round enough to read as oak leaves after smoothing.
outline=[(0,-.50),(-.18,-.38),(-.29,-.21),(-.18,-.10),(-.32,.06),(-.20,.18),(-.22,.34),(0,.50),(.22,.34),(.20,.18),(.32,.06),(.18,-.10),(.29,-.21),(.18,-.38)]
def leaf(center,normal,length,pigment,twist):
 rot=normal.to_track_quat('Z','Y') @ Quaternion((0,0,1),twist)
 start=len(verts)
 # Curved face fan; open back is intentional foliage, rendered double sided.
 for x,y in outline:
  z=-.13*y*y + .08*(1-abs(x)/.34)
  verts.append(tuple(center+rot@Vector((x*length,y*length,z*length))))
 verts.append(tuple(center+rot@Vector((0,0,.10*length))))
 for i in range(len(outline)):
  j=(i+1)%len(outline);faces.append((start+i,start+j,start+len(outline)))
  def uv(x,y):return ((pigment*26+13)/256+x*.05,.5+y*.70)
  face_uv.append((uv(*outline[i]),uv(*outline[j]),uv(0,0)))

crowns=[o for o in list(bpy.data.collections['LOW'].objects) if o!=wood]
for ci,crown in enumerate(crowns):
 # Preserve the silhouette role from the accepted blockout, but recess the shell
 # so overlapping leaf plates own the outline and hide the smooth balloon surface.
 center=crown.location.copy();dims=crown.dimensions*.5
 number=max(20,int(48*dims.x*dims.z/.6))
 for i in range(number):
  z=1-2*(i+.5)/number;angle=i*2.3999632297+ci*.73
  n=Vector((math.sqrt(1-z*z)*math.cos(angle),math.sqrt(1-z*z)*math.sin(angle),z))
  surface=Vector((n.x*dims.x,n.y*dims.y,n.z*dims.z))
  normal=Vector((n.x/dims.x,n.y/dims.y,n.z/dims.z)).normalized()
  pos=center+surface*.88
  length=rng.uniform(.42,.59)*(.85 if dims.x<.55 else 1)
  pigment=rng.choices([0,1,2,3,4,5],[15,30,25,18,10,2])[0]
  leaf(pos,normal,length,pigment,rng.uniform(-math.pi,math.pi))
 crown.name=crown.name.replace('_Blockout','_Core_LOD0')
 for v in crown.data.vertices:v.co*=.80
 mod=crown.modifiers.new('CoreReduction','DECIMATE');mod.ratio=.09;h.apply_all_modifiers(crown)
 uv_color(crown,0)
mesh=bpy.data.meshes.new('EN_Oak_Leaves_LOD0');mesh.from_pydata(verts,[],faces);mesh.update()
uv=mesh.uv_layers.new(name='OakAtlas')
for poly,coords in zip(mesh.polygons,face_uv):
 poly.use_smooth=True
 for li,coord in zip(poly.loop_indices,coords):uv.data[li].uv=coord
leaves=bpy.data.objects.new('EN_Oak_Leaves_LOD0',mesh);h.col('LOW').objects.link(leaves);mesh.materials.append(mat);h.own(leaves)
# Metadata gives the foliage-specific boundary exception an explicit scope.
leaves['surface_kind']='opaque two-sided leaf plates; intentional open boundaries'
h.save_master(str(ROOT/'EN_Oak_forms.blend'))
print('Leaves',len(faces)//len(outline),'triangles',len(faces),'wood triangles',sum(len(p.vertices)-2 for p in wood.data.polygons))
