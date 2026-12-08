from pathlib import Path
import bpy,math
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(R/'AR_Shelter_delivery.blend'))
scene=bpy.context.scene
names=[o.name for o in bpy.data.collections['LOW'].objects]
# Reference and gameplay renders, plus a construction-state lineup.
scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=768;scene.render.resolution_y=768;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('World');scene.world.color=(.35,.35,.35);scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
scene.view_settings.view_transform='AgX'
scene.world.use_nodes=True;bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.64,.58,.47,1);bg.inputs['Strength'].default_value=.5
floorMesh=bpy.data.meshes.new('ReviewGround');floorMesh.from_pydata([(-200,-200,-.03),(200,-200,-.03),(200,200,-.03),(-200,200,-.03)],[],[(0,1,2,3)]);floor=bpy.data.objects.new('ReviewGround',floorMesh);scene.collection.objects.link(floor);fm=bpy.data.materials.new('ReviewGround');fb=next(n for n in fm.node_tree.nodes if n.type=='BSDF_PRINCIPLED');fb.inputs['Base Color'].default_value=(.58,.53,.44,1);fb.inputs['Roughness'].default_value=1;floorMesh.materials.append(fm)

camData=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',camData);scene.collection.objects.link(cam);scene.camera=cam;camData.type='PERSP';camData.lens=60;camData.clip_end=500;camData.ortho_scale=6.8
for name,loc,energy,size in [('Key',(-3,-4,8),1600,4),('Fill',(5,-1,5),450,5)]:
 data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.shape='DISK';data.size=size;o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,1.4))-o.location).to_track_quat('-Z','Y').to_euler()
def render(name,asset,az,el):
 for n in names:bpy.data.objects[n].hide_render=n!=asset
 target=Vector((0,0,1.4));a=math.radians(az);e=math.radians(el);cam.location=target+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*12;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(R/'review/final'/f'{name}.png');bpy.ops.render.render(write_still=True)
for stage in range(4):render(f'stage{stage}',f'Shelter{stage}',40,22)
render('overhead','Shelter3',35,72)
for a in (0,90,180,270):render(f'angle{a}','Shelter3',a,25)

floor.hide_render=True;scene.render.film_transparent=True;render("silhouette","Shelter3",40,12)
