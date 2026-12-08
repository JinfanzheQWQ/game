"""Fixed frontal layout for a single 1K skin repaint; never overwrites the model."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(R/'HeadStudy_r19.blend'))
keep={'Body_ContinuousBust','Eye_L','Eye_R','Brow_L','Brow_R'}
for ob in bpy.data.objects:
    if ob.type=='MESH':ob.hide_render=ob.name not in keep
    if ob.type=='LIGHT':ob.hide_render=True
sc=bpy.context.scene
for name,loc,power,size in [('PaintFront',(0,-2,1.7),65,3.5),('PaintTop',(0,-1,3),30,3)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size
    ob=bpy.data.objects.new(name,d);sc.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler=(Vector((0,0,1.63))-ob.location).to_track_quat('-Z','Y').to_euler()
cam=sc.camera;cam.location=(0,-3,1.63);cam.rotation_euler=Vector((0,1,0)).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=.36
sc.render.resolution_x=sc.render.resolution_y=1024;sc.render.resolution_percentage=100;sc.render.film_transparent=False
bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.65,.65,.65,1);bg.inputs[1].default_value=.7
sc.render.filepath=str(R/'facepaint/layout-r19.png');(R/'facepaint').mkdir(exist_ok=True);bpy.ops.render.render(write_still=True)
(R/'facepaint/frame-r19.json').write_text(json.dumps({'cx':0,'cz':1.63,'size':.36,'resolution':1024,'source_revision':'r19','layout_panel_xywh':[256,128,768,768]},indent=2))
