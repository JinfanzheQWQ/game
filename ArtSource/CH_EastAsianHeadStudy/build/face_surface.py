"""Object-space front pigment with explicit orientation and boundary blending."""
import bpy
from pathlib import Path

def apply(ctx):
    root = Path(__file__).resolve().parents[1]
    nt = ctx['SKIN'].node_tree
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    old_color = bs.inputs['Base Color'].links[0].from_socket
    reference=nt.nodes.new('ShaderNodeAttribute'); reference.attribute_name='PigmentReferencePosition'
    split=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(reference.outputs['Vector'],split.inputs[0])
    def scalar(socket, scale, offset):
        n=nt.nodes.new('ShaderNodeMath');n.operation='MULTIPLY_ADD'
        n.inputs[1].default_value=scale;n.inputs[2].default_value=offset
        nt.links.new(socket,n.inputs[0]);return n.outputs[0]
    uv=nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(scalar(split.outputs['X'],1/.36,.5),uv.inputs['X'])
    nt.links.new(scalar(split.outputs['Z'],1/.36,.5-1.63/.36),uv.inputs['Y'])
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.name = 'Reviewed_Front_Pigment'
    tex.image = bpy.data.images.load(str(root / 'textures/T_Face_Pigment_Bound.png')); tex.image.pack(); tex.extension = 'CLIP'
    nt.links.new(uv.outputs[0], tex.inputs['Vector'])
    geo = nt.nodes.new('ShaderNodeNewGeometry'); normal = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Normal'], normal.inputs[0])
    orient = nt.nodes.new('ShaderNodeMapRange'); orient.interpolation_type = 'SMOOTHSTEP'
    orient.inputs['From Min'].default_value = -.10; orient.inputs['From Max'].default_value = -.42
    nt.links.new(normal.outputs['Y'], orient.inputs['Value'])
    weight = nt.nodes.new('ShaderNodeMath'); weight.operation = 'MULTIPLY'
    nt.links.new(orient.outputs[0], weight.inputs[0]); nt.links.new(tex.outputs['Alpha'], weight.inputs[1])
    mix = nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(weight.outputs[0], mix.inputs[0]); nt.links.new(old_color, mix.inputs[1]); nt.links.new(tex.outputs['Color'], mix.inputs[2])
    nt.links.new(mix.outputs[0], bs.inputs['Base Color'])
    # Repaint includes inspected fine brow pigment. Remove redundant black
    # eyebrow meshes instead of layering two differently shaped eyebrows.
    for name in ('Brow_L', 'Brow_R'):
        ob = bpy.data.objects.get(name)
        if ob: bpy.data.objects.remove(ob, do_unlink=True)
