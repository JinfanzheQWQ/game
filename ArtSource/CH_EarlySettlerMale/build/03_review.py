"""Deterministic neutral, clay, wire and overhead review renders."""
from pathlib import Path
import sys, math, bpy, json
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
bpy.ops.wm.open_mainfile(filepath=str(ROOT/(args[0] if args and args[0].endswith('.blend') else 'CH_EarlySettlerMale_master.blend')))
SC=bpy.context.scene
coll=bpy.data.collections['LOOKDEV']
for ob in list(coll.objects):bpy.data.objects.remove(ob,do_unlink=True)
def add(ob):coll.objects.link(ob);return ob
world=bpy.data.worlds.new('W_Review');SC.world=world
next(n for n in world.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(.37,.37,.37,1)
next(n for n in world.node_tree.nodes if n.type=='BACKGROUND').inputs[1].default_value=.5
SC.render.engine='CYCLES';SC.cycles.samples=32;SC.cycles.use_denoising=True
SC.render.resolution_x=720;SC.render.resolution_y=900;SC.render.resolution_percentage=100
SC.render.image_settings.file_format='PNG';SC.render.image_settings.color_mode='RGBA';SC.render.film_transparent=True
SC.view_settings.view_transform='AgX'
cam=add(bpy.data.objects.new('CAM_Review',bpy.data.cameras.new('CAM_Review')));SC.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.05
for name,loc,power,size in [('Key',(-3,-4,5),450,4),('Fill',(3,-2,2.5),220,3),('Rim',(2,3,4),500,3)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size
    ob=add(bpy.data.objects.new(name,d));ob.location=loc;ob.rotation_euler=(Vector((0,0,1))-ob.location).to_track_quat('-Z','Y').to_euler()
def shoot(name,az,el,target=(0,0,.91),scale=2.05):
    az=math.radians(az);el=math.radians(el);t=Vector(target)
    cam.location=t+Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*5
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
    SC.render.filepath=str(ROOT/'review'/f'{name}.png');bpy.ops.render.render(write_still=True)
views=[('threequarter',20,7),('front',0,0),('side',90,0),('back',180,0),('overhead',25,72)]
if '--quick' in args:views=views[:1]
for name,az,el in views:shoot(name,az,el)
if '--quick' not in args:
    SC.render.resolution_x=720;SC.render.resolution_y=720
    shoot('portrait',10,3,(0,-.025,1.627),.48)
    clay=bpy.data.materials.new('M_ReviewClay');bs=next(n for n in clay.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(.32,.32,.32,1);bs.inputs['Roughness'].default_value=.8
    SC.view_layers[0].material_override=clay
    SC.render.resolution_x=720;SC.render.resolution_y=900
    shoot('clay',20,7);SC.view_layers[0].material_override=None
    SC.render.engine='BLENDER_WORKBENCH';SC.display.shading.light='STUDIO';SC.display.shading.color_type='SINGLE';SC.display.shading.single_color=(.5,.5,.5)
    SC.display.shading.show_shadows=True;SC.display.shading.show_cavity=True
    for ob in bpy.data.collections['LOW'].objects:
        if ob.type=='MESH':ob.show_wire=True;ob.show_all_edges=True
    shoot('wire',20,7)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'CH_EarlySettlerMale_review.blend'))
print('REVIEW_DONE')
