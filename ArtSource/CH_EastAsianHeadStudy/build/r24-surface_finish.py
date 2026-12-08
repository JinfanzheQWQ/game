import bpy
"""Material-scale surface variation for the source study, to be baked for game use."""

def noise(nt, coords, scale, detail=2):
    n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail
    nt.links.new(coords,n.inputs['Vector']);return n.outputs['Fac']

def ramp(nt, source, colors, linear):
    n=nt.nodes.new('ShaderNodeValToRGB')
    n.color_ramp.elements[0].position=.20;n.color_ramp.elements[0].color=(*linear(colors[0]),1)
    n.color_ramp.elements[1].position=.80;n.color_ramp.elements[1].color=(*linear(colors[1]),1)
    nt.links.new(source,n.inputs[0]);return n.outputs['Color']

def apply(ctx):
    linear=ctx['linear']
    skin=ctx['SKIN'];nt=skin.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    tc=nt.nodes.new('ShaderNodeTexCoord')
    fine=noise(nt,tc.outputs['Object'],1900,2)
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.00012
    nt.links.new(fine,bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    rough=nt.nodes.new('ShaderNodeMapRange');rough.inputs['From Min'].default_value=.20;rough.inputs['From Max'].default_value=.80;rough.inputs['To Min'].default_value=.52;rough.inputs['To Max'].default_value=.66
    nt.links.new(fine,rough.inputs['Value']);nt.links.new(rough.outputs[0],bs.inputs['Roughness'])
    # Only a reviewed, feature-free forehead patch supplies color microdetail.
    # No generated beard, brows, eyes, lips or baked facial shadows are projected.
    from pathlib import Path
    root=Path(__file__).resolve().parents[1]
    mapping=nt.nodes.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(7,7,10)
    nt.links.new(tc.outputs['Object'],mapping.inputs[0])
    color=nt.nodes.new('ShaderNodeTexImage');color.image=bpy.data.images.load(str(root/'textures/T_Skin_MicroColor.png'));color.image.pack();color.projection='BOX';color.projection_blend=.3
    nt.links.new(mapping.outputs[0],color.inputs['Vector'])
    pigment=next(n for n in nt.nodes if n.type=='VERTEX_COLOR')
    normalized=nt.nodes.new('ShaderNodeVectorMath');normalized.operation='DIVIDE';normalized.inputs[1].default_value=linear((.56,.346,.225))
    nt.links.new(color.outputs['Color'],normalized.inputs[0])
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.80
    nt.links.new(pigment.outputs['Color'],mix.inputs[1]);nt.links.new(normalized.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
    relief=nt.nodes.new('ShaderNodeTexImage');relief.image=bpy.data.images.load(str(root/'textures/T_Skin_MicroRelief.png'));relief.image.colorspace_settings.name='Non-Color';relief.image.pack();relief.projection='BOX';relief.projection_blend=.3
    nt.links.new(mapping.outputs[0],relief.inputs['Vector']);nt.links.new(relief.outputs['Color'],bump.inputs['Height']);bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.00028

    import face_surface
    face_surface.apply(ctx)

    hide=ctx['LEATHER'];nt=hide.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    tc=nt.nodes.new('ShaderNodeTexCoord');broad=noise(nt,tc.outputs['Object'],46,3)
    color=ramp(nt,broad,[(.465,.228,.067),(.565,.319,.108)],linear);nt.links.new(color,bs.inputs['Base Color'])
    grain=noise(nt,tc.outputs['Object'],1400,2.5);micro=noise(nt,tc.outputs['Object'],4200,2)
    mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.40
    nt.links.new(grain,mix.inputs[1]);nt.links.new(micro,mix.inputs[2])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.48;bump.inputs['Distance'].default_value=.00065
    nt.links.new(mix.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    rough=nt.nodes.new('ShaderNodeMapRange');rough.inputs['To Min'].default_value=.69;rough.inputs['To Max'].default_value=.94
    nt.links.new(grain,rough.inputs['Value']);nt.links.new(rough.outputs[0],bs.inputs['Roughness'])
    bs.inputs['Specular IOR Level'].default_value=.20;bs.inputs['Sheen Weight'].default_value=.14
