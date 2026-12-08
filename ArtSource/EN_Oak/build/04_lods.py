from pathlib import Path
import bpy,sys,json
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent));import helpers as h
ROOT=Path(__file__).resolve().parents[1]
h.open_master(str(ROOT/'EN_Oak_forms.blend'))
h.OWNER_TAG='phase:04_lods';h.clear_owned()
source=list(bpy.data.collections['LOW'].objects)
mat=bpy.data.materials['M_OakAtlas']
def duplicate(ob,suffix):
 clone=ob.copy();clone.data=ob.data.copy();clone.name=ob.name.replace('LOD0',suffix);h.col('EXPORT').objects.link(clone);return clone
levels=[]
for level in range(3):
 parts=[]
 for ob in source:
  if 'Leaves' in ob.name:
   if level==2:continue
   clone=duplicate(ob,'LOD'+str(level))
   if level==1:
    # Keep every third complete leaf, replace its curved six-triangle card
    # with two triangles. Never decimate holes through an individual leaf.
    vs=[];fs=[];uvs=[]
    for leaf in range(0,len(ob.data.vertices)//8,3):
     base=len(vs);ids=[leaf*8+i for i in (0,1,7,6)]
     vs.extend(tuple(ob.data.vertices[i].co) for i in ids)
     # Recover the original per-corner atlas UVs.
     lookup={loop.vertex_index:tuple(ob.data.uv_layers.active.data[loop.index].uv) for loop in ob.data.loops if loop.vertex_index in ids}
     fs.extend([(base,base+1,base+2),(base,base+2,base+3)])
     uvs.extend([(lookup[ids[0]],lookup[ids[1]],lookup[ids[2]]),(lookup[ids[0]],lookup[ids[2]],lookup[ids[3]])])
    mesh=bpy.data.meshes.new('OakMiddleLeaves');mesh.from_pydata(vs,[],fs);mesh.update();mesh.materials.append(mat)
    uv=mesh.uv_layers.new(name='OakAtlas');uv.active_render=True
    for poly,coords in zip(mesh.polygons,uvs):
     poly.use_smooth=True
     for li,co in zip(poly.loop_indices,coords):uv.data[li].uv=co
    clone.data=mesh
  else:
   clone=duplicate(ob,'LOD'+str(level))
   if level:
    if 'Core' in ob.name:
     for v in clone.data.vertices:v.co*=1.34 if level==1 else 1.47
    mod=clone.modifiers.new('LODReduction','DECIMATE');mod.ratio=(.29 if level==1 else .10) if 'Wood' in ob.name else (1 if level==1 else .48)
    h.apply_all_modifiers(clone)
   if 'Wood' in ob.name:
    # Decimation must not lift the far trunk off the ground.
    bottom=min(v.co.z for v in clone.data.vertices)
    for v in clone.data.vertices:v.co.z-=bottom
  parts.append(clone)
 joined=h.join_meshes('Oak'+('' if level==0 else 'Middle' if level==1 else 'Far'),parts,collection='EXPORT')
 for ob in parts:bpy.data.objects.remove(ob,do_unlink=True)
 # All output pivots are at the root, with geometry baked in world coordinates.
 bpy.context.scene.cursor.location=(0,0,0);bpy.context.view_layer.objects.active=joined
 bpy.ops.object.select_all(action='DESELECT');joined.select_set(True);bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
 joined.data.update();levels.append(joined)
 # Preserve a single atlas material slot and one shared UV layout.
 joined.data.materials.clear();joined.data.materials.append(mat)
 for p in joined.data.polygons:p.material_index=0
 if joined.data.uv_layers:joined.data.uv_layers[0].active_render=True
h.save_master(str(ROOT/'EN_Oak_delivery.blend'))
print(json.dumps({o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in levels}))
