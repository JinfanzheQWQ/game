"""Material isolation for the r28 side-view pigment regression; never resaves."""
import bpy, math
from pathlib import Path
from mathutils import Vector

root=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root/'HeadStudy_r28.blend'))
scene=bpy.context.scene;cam=scene.camera
target=Vector((0,-.01,1.563));cam.location=target+Vector((4,0,0))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=.59
nt=bpy.data.materials['Skin_WarmTan'].node_tree
bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
mixed=bs.inputs['Base Color'].links[0].from_socket
mix=mixed.node
nt.links.new(mix.inputs[1].links[0].from_socket,bs.inputs['Base Color'])
scene.render.filepath=str(root/'review/r28/diagnostic-no-pigment.png')
bpy.ops.render.render(write_still=True)
nt.links.new(mixed,bs.inputs['Base Color'])
old=next(n for n in nt.nodes if n.type=='ATTRIBUTE')
split=old.outputs['Vector'].links[0].to_node
coord=nt.nodes.new('ShaderNodeTexCoord')
nt.links.new(coord.outputs['Object'],split.inputs[0])
scene.render.filepath=str(root/'review/r28/diagnostic-object-projector.png')
bpy.ops.render.render(write_still=True)
print('PIGMENT_DIAGNOSTICS_DONE')
