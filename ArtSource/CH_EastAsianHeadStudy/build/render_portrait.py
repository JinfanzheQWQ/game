"""Supplemental portrait, with the same look preset applied to before and after.
Fixed diagnostic renders are retained separately and are not overwritten.
"""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[1]
rev=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.open_mainfile(filepath=str(R/f'HeadStudy_{rev}.blend'))
sc=bpy.context.scene
for ob in bpy.data.objects:
    if ob.type=='LIGHT':ob.hide_render=True
for name,loc,power,size in [('PortraitKey',(-.9,-1.2,2.65),100,1.0),('PortraitFill',(1.0,-1.3,1.8),23,1.4),('PortraitRim',(.8,.7,2.3),35,.85)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size
    ob=bpy.data.objects.new(name,d);sc.collection.objects.link(ob);ob.location=loc
    ob.rotation_euler=(Vector((0,0,1.61))-ob.location).to_track_quat('-Z','Y').to_euler()
bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.32,.32,.32,1);bg.inputs[1].default_value=.50
cam=sc.camera;cam.data.type='ORTHO';cam.data.ortho_scale=.45
az=math.radians(-22);el=math.radians(3);target=Vector((0,-.015,1.603))
cam.location=target+Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*4;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
sc.cycles.samples=96;sc.render.resolution_x=sc.render.resolution_y=1024;sc.render.resolution_percentage=100;sc.render.film_transparent=True;sc.view_settings.exposure=-.30
sc.render.filepath=str(R/'review'/rev/'portrait.png');bpy.ops.render.render(write_still=True)
