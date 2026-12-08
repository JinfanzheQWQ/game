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
  if x>=182:
   u=(x-182)/74;v=y/(N-1)
   ridge=.5+.5*math.sin(u*math.tau*7+.65*math.sin(v*7)+v*2)
   grain=.5+.5*math.sin(u*math.tau*21+.9*math.sin(v*10)+v*4)
   col=(.30+.23*ridge+.04*grain,.17+.16*ridge+.025*grain,.085+.09*ridge+.012*grain)
   tint=1
  pixels.extend([min(1,c*tint) for c in col]+[1])
im.pixels=pixels;im.filepath_raw=str(ROOT/'textures/T_OakPalette.png');im.file_format='PNG';im.save()
# Generated image pixels are scene-linear. Reload the authored PNG so lookdev
# and Unity both sample exactly the same sRGB file, rather than the memory buffer.
im=bpy.data.images.load(str(ROOT/'textures/T_OakPalette.png'),check_existing=False)
mat=bpy.data.materials.new('M_OakAtlas');mat.diffuse_color=(.48,.53,.30,1)
p=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Roughness'].default_value=.86;p.inputs['Specular IOR Level'].default_value=.18
tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im;mat.node_tree.links.new(tex.outputs['Color'],p.inputs['Base Color'])

def uv_color(ob,index):
 for old in list(ob.data.uv_layers):ob.data.uv_layers.remove(old)
 uv=ob.data.uv_layers.new(name='OakAtlas')
 uv.active_render=True
 for poly in ob.data.polygons:
  for k,li in enumerate(poly.loop_indices):uv.data[li].uv=((index*26+13)/256+.018*math.cos(k*math.tau/len(poly.loop_indices)),.5+.18*math.sin(k*math.tau/len(poly.loop_indices)))
 ob.data.materials.clear();ob.data.materials.append(mat)

wood=bpy.data.objects['EN_Oak_Wood_Blockout']
wood.name='EN_Oak_Wood_LOD0'
d=wood.modifiers.new('WoodReduction','DECIMATE');d.ratio=.020;h.apply_all_modifiers(wood)
uv_color(wood,7)
# Gentle bark color ribbons follow height; no dense noisy graphic pattern.
uv=wood.data.uv_layers.active
wood.data.update()
for poly in wood.data.polygons:
 coords=[]
 for li in poly.loop_indices:
  v=wood.data.vertices[wood.data.loops[li].vertex_index].co
  # Flow the stripes around the S-shaped trunk instead of per-face camouflage.
  center_x=.14*math.sin(v.z*2.0-.6)
  angle=math.atan2(v.y,v.x-center_x)/math.tau+.5
  coords.append((li,angle,v.z))
 anchor=coords[0][1]
 for li,u,z in coords:
  u=anchor+((u-anchor+.5)%1-.5)
  uv.data[li].uv=((184+(u%1)*69)/256,.04+.91*z/4.6)

verts=[];faces=[];face_uv=[]
# Three broad lobes each side, round enough to read as oak leaves after smoothing.
outline=[(0,-.50),(.18,-.40),(.29,-.26),(.28,-.14),(.17,-.09),(.34,.03),(.35,.17),(.22,.24),(.20,.39),(.09,.50),(-.09,.50),(-.20,.39),(-.22,.24),(-.35,.17),(-.34,.03),(-.17,-.09),(-.28,-.14),(-.29,-.26),(-.18,-.40)]
def leaf(center,normal,length,pigment,twist):
 rot=normal.to_track_quat('Z','Y') @ Quaternion((0,0,1),twist)
 start=len(verts)
 # Curved face fan; open back is intentional foliage, rendered double sided.
 for x,y in outline:
  z=-.32*y*y + .04*(1-abs(x)/.35)
  verts.append(tuple(center+rot@Vector((x*length,y*length,z*length))))
 verts.append(tuple(center+rot@Vector((0,0,.04*length))))
 for i in range(len(outline)):
  j=(i+1)%len(outline);faces.append((start+i,start+j,start+len(outline)))
  def uv(x,y):return ((pigment*26+13)/256+x*.05,.5+y*.70)
  face_uv.append((uv(*outline[i]),uv(*outline[j]),uv(0,0)))

crowns=[o for o in list(bpy.data.collections['LOW'].objects) if o!=wood]
for ci,crown in enumerate(crowns):
 # Preserve the silhouette role from the accepted blockout, but recess the shell
 # so overlapping leaf plates own the outline and hide the smooth balloon surface.
 center=crown.location.copy();dims=crown.dimensions*.5
 number=max(8,int(20*dims.x*dims.z/.6))
 for i in range(number):
  z=1-2*(i+.5)/number;angle=i*2.3999632297+ci*.73
  n=Vector((math.sqrt(1-z*z)*math.cos(angle),math.sqrt(1-z*z)*math.sin(angle),z))
  surface=Vector((n.x*dims.x,n.y*dims.y,n.z*dims.z))
  normal=Vector((n.x/dims.x,n.y/dims.y,max(-.25,n.z/dims.z)+.75)).normalized()
  pos=center+surface*(.76+.10*math.sin(angle*3+ci))
  length=rng.uniform(.76,.98)*(.75 if dims.x<.55 else 1)
  pigment=rng.choices([0,1,2,3,4,5],[15,30,25,18,10,2])[0]
  leaf(pos,normal,length,pigment,rng.uniform(-math.pi,math.pi))
 crown.name=crown.name.replace('_Blockout','_Core_LOD0')
 for v in crown.data.vertices:v.co*=.63
 mod=crown.modifiers.new('CoreReduction','DECIMATE');mod.ratio=.06;h.apply_all_modifiers(crown)
 uv_color(crown,0)
mesh=bpy.data.meshes.new('EN_Oak_Leaves_LOD0');mesh.from_pydata(verts,[],faces);mesh.update()
uv=mesh.uv_layers.new(name='OakAtlas')
uv.active_render=True
for poly,coords in zip(mesh.polygons,face_uv):
 poly.use_smooth=True
 for li,coord in zip(poly.loop_indices,coords):uv.data[li].uv=coord
leaves=bpy.data.objects.new('EN_Oak_Leaves_LOD0',mesh);h.col('LOW').objects.link(leaves);mesh.materials.append(mat);h.own(leaves)
# Metadata gives the foliage-specific boundary exception an explicit scope.
leaves['surface_kind']='opaque two-sided leaf plates; intentional open boundaries'
h.save_master(str(ROOT/'EN_Oak_forms.blend'))
print('Leaves',len(faces)//len(outline),'triangles',len(faces),'wood triangles',sum(len(p.vertices)-2 for p in wood.data.polygons))
