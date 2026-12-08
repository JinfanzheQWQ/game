"""Reproducible original toy citizen, rigid-part skinning, ten baked action clips."""
import bpy, math, os, sys, json
from mathutils import Vector
ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'Export')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 24
scene.unit_settings.system = 'METRIC'
palette = ['#e3ad80', '#263d3e', '#377e72', '#e4c89d', '#76543e', '#232d32', '#ce6844', '#f1e3bc']
def rgb(h):
    return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))
# Shared palette texture keeps the citizen to one material and one skinned mesh.
im = bpy.data.images.new('CitizenPalette', width=64, height=8, alpha=True)
pixels=[]
for y in range(8):
    for x in range(64): pixels.extend((*rgb(palette[x//8]),1))
im.pixels=pixels; im.filepath_raw=os.path.join(OUT,'CitizenPalette.png'); im.file_format='PNG'; im.save()
mat=bpy.data.materials.new('M_Citizen'); mat.use_nodes=True
bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
bsdf.inputs['Roughness'].default_value=.83
tex=mat.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=im; tex.interpolation='Closest'
mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
parts=[]
def part(name,loc,scale,color,bone,kind='sphere'):
    if kind=='cube':
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=1,location=loc)
    ob=bpy.context.object; ob.name=name; ob.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if kind=='cube':
        mod=ob.modifiers.new('SoftCorners','BEVEL'); mod.width=.04; mod.segments=2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.data.materials.clear(); ob.data.materials.append(mat)
    uv=ob.data.uv_layers.active or ob.data.uv_layers.new()
    for p in uv.data: p.uv=((color+.5)/8,.5)
    vg=ob.vertex_groups.new(name=bone); vg.add(list(range(len(ob.data.vertices))),1,'REPLACE')
    for p in ob.data.polygons: p.use_smooth=(kind!='cube')
    parts.append(ob); return ob
part('Tunic',(0,0,.84),(.25,.18,.32),2,'Spine')
part('Belt',(0,-.002,.66),(.48,.35,.075),4,'Hips','cube')
part('Buckle',(0,-.19,.67),(.09,.04,.075),3,'Hips','cube')
part('Head',(0,-.015,1.39),(.30,.255,.30),0,'Head')
part('HairCap',(0,.025,1.55),(.305,.25,.18),1,'Head')
part('FringeL',(-.15,-.21,1.53),(.13,.08,.12),1,'Head')
part('FringeR',(.10,-.22,1.56),(.17,.075,.08),1,'Head')
for x in [-.1,.1]:
    part('Eye', (x,-.251,1.40),(.027,.018,.038),5,'Head')
part('Nose',(0,-.272,1.34),(.045,.036,.045),0,'Head')
for x in [-.29,.29]: part('Ear',(x,-.005,1.39),(.052,.05,.08),0,'Head')
part('Scarf',(0,-.01,1.08),(.24,.20,.065),6,'Spine')
part('ScarfTail',(.13,.20,1.0),(.09,.05,.19),6,'Spine','cube')
part('Pack',(0,.215,.86),(.33,.20,.40),3,'Spine','cube')
part('PackFlap',(0,.32,.96),(.34,.06,.13),4,'Spine','cube')
for side,sign in [('L',1),('R',-1)]:
    part('Sleeve'+side,(sign*.31,0,.96),(.11,.115,.18),2,'UpperArm.'+side)
    part('Forearm'+side,(sign*.345,-.01,.75),(.075,.08,.13),0,'LowerArm.'+side)
    part('Hand'+side,(sign*.345,-.015,.64),(.083,.085,.085),0,'Hand.'+side)
    part('Trouser'+side,(sign*.125,0,.43),(.105,.115,.20),1,'UpperLeg.'+side)
    part('Shin'+side,(sign*.125,0,.235),(.085,.085,.12),1,'LowerLeg.'+side)
    part('Boot'+side,(sign*.125,-.055,.095),(.10,.16,.095),4,'Foot.'+side)
arm=bpy.data.armatures.new('CitizenSkeleton'); rig=bpy.data.objects.new('CitizenRig',arm); scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
def bone(n,h,t,p=None):
    b=arm.edit_bones.new(n); b.head=h; b.tail=t
    if p: b.parent=arm.edit_bones[p]
bone('Root',(0,0,0),(0,0,.15))
bone('Hips',(0,0,.61),(0,0,.79),'Root')
bone('Spine',(0,0,.79),(0,0,1.10),'Hips')
bone('Head',(0,0,1.10),(0,0,1.65),'Spine')
for side,s in [('L',1),('R',-1)]:
    bone('UpperArm.'+side,(s*.28,0,1.06),(s*.345,0,.83),'Spine')
    bone('LowerArm.'+side,(s*.345,0,.83),(s*.345,0,.67),'UpperArm.'+side)
    bone('Hand.'+side,(s*.345,0,.67),(s*.345,0,.58),'LowerArm.'+side)
    bone('UpperLeg.'+side,(s*.125,0,.61),(s*.125,0,.32),'Hips')
    bone('LowerLeg.'+side,(s*.125,0,.32),(s*.125,0,.13),'UpperLeg.'+side)
    bone('Foot.'+side,(s*.125,0,.13),(s*.125,-.15,.07),'LowerLeg.'+side)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')
for ob in parts: ob.select_set(True)
bpy.context.view_layer.objects.active=parts[0]; bpy.ops.object.join(); mesh=bpy.context.object; mesh.name='CitizenBody'
bpy.context.scene.cursor.location=(0,0,0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
mod=mesh.modifiers.new('Skeleton','ARMATURE'); mod.object=rig; mesh.parent=rig
rig.animation_data_create()
for b in rig.pose.bones: b.rotation_mode='XYZ'
clips={'Idle':48,'Walk':24,'Run':18,'Chop':30,'Carry':30,'Gather':36,'Celebrate':36,'Attack':24,'Hit':16,'Death':36}
for name,end in clips.items():
    act=bpy.data.actions.new(name); act.use_fake_user=True; rig.animation_data.action=act
    for f in range(1,end+2):
        scene.frame_set(f); p=(f-1)/end; t=p*math.tau
        for b in rig.pose.bones: b.rotation_euler=(0,0,0); b.location=(0,0,0)
        def rot(n,x=0,y=0,z=0): rig.pose.bones[n].rotation_euler=tuple(math.radians(a) for a in (x,y,z))
        rig.pose.bones['Hips'].location.z=.012*math.sin(t)
        rot('Head',x=2*math.sin(t),z=2*math.sin(t))
        if name in ['Walk','Run','Carry']:
            a=math.sin(t); amp=34 if name!='Run' else 52
            rot('UpperLeg.L',x=amp*a); rot('UpperLeg.R',x=-amp*a)
            rot('LowerLeg.L',x=-max(0,-a)*35); rot('LowerLeg.R',x=-max(0,a)*35)
            rig.pose.bones['Hips'].location.z=.025*math.cos(2*t)
            rot('UpperArm.L',x=-amp*a*.65); rot('UpperArm.R',x=amp*a*.65)
            if name=='Carry':
                rot('UpperArm.L',x=-52,z=-8); rot('UpperArm.R',x=-52,z=8)
                rot('LowerArm.L',x=-30); rot('LowerArm.R',x=-30)
        elif name in ['Chop','Attack']:
            swing=math.sin(t)*.5+.5
            rot('Spine',x=12*swing,y=9*math.sin(t))
            rot('UpperArm.R',x=-35-105*swing,z=12)
            rot('LowerArm.R',x=-25-30*swing)
            rot('UpperArm.L',x=-20-50*swing,z=-15)
        elif name=='Gather':
            bend=(.5-.5*math.cos(t)); rot('Spine',x=35*bend)
            rot('UpperArm.L',x=-40*bend); rot('UpperArm.R',x=-55*bend)
            rot('LowerLeg.L',x=-12*bend); rot('LowerLeg.R',x=-12*bend)
        elif name=='Celebrate':
            rot('UpperArm.L',z=-145+15*math.sin(t)); rot('UpperArm.R',z=145-15*math.sin(t))
            rig.pose.bones['Hips'].location.z=.11*abs(math.sin(t))
        elif name=='Hit': rot('Spine',x=-18*math.sin(math.pi*p)); rot('Head',x=-10*math.sin(math.pi*p))
        elif name=='Death':
            v=min(1,p*1.4); rot('Root',x=-85*v); rig.pose.bones['Root'].location.z=.09*v
        for b in rig.pose.bones:
            b.keyframe_insert(data_path='rotation_euler',frame=f,group=b.name)
            if b.name in ['Hips','Root']: b.keyframe_insert(data_path='location',frame=f,group=b.name)
    rig.animation_data.action=None
    track=rig.animation_data.nla_tracks.new(); track.name=name; strip=track.strips.new(name,1,act); track.mute=True
rig.animation_data.action=bpy.data.actions['Idle']; scene.frame_set(1)
scene.frame_start=1; scene.frame_end=49
bpy.ops.object.select_all(action='DESELECT'); mesh.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,'Citizen.fbx'),use_selection=True,object_types={'MESH','ARMATURE'},global_scale=1,apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',add_leaf_bones=False,use_armature_deform_only=True,bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=False,bake_anim_simplify_factor=0,mesh_smooth_type='FACE')
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'Citizen.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS')
# Studio render for reviewing actual geometry, pose and color.
world=bpy.data.worlds.new('Studio'); scene.world=world; world.use_nodes=True; world.node_tree.nodes['Background'].inputs[0].default_value=(.30,.38,.40,1)
def light(n,p,power,size):
    d=bpy.data.lights.new(n,'AREA'); o=bpy.data.objects.new(n,d); scene.collection.objects.link(o); o.location=p; d.energy=power; d.shape='DISK'; d.size=size; o.rotation_euler=(Vector((0,0,.8))-o.location).to_track_quat('-Z','Y').to_euler()
light('Key',(-3,-4,6),400,4); light('Rim',(3,2,4),320,3)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.01)); floor=bpy.context.object; floor.name='StudioFloor'
fm=bpy.data.materials.new('StudioFloor'); fm.diffuse_color=(.18,.28,.26,1); floor.data.materials.append(fm)
camd=bpy.data.cameras.new('ReviewCamera'); cam=bpy.data.objects.new('ReviewCamera',camd); scene.collection.objects.link(cam); scene.camera=cam
cam.location=(2.4,-4,2.2); cam.rotation_euler=(Vector((0,0,.85))-cam.location).to_track_quat('-Z','Y').to_euler(); camd.type='ORTHO'; camd.ortho_scale=2.35
scene.render.engine='CYCLES'; scene.cycles.samples=32; scene.render.resolution_x=800; scene.render.resolution_y=800; scene.render.resolution_percentage=100
scene.view_settings.view_transform='Standard'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,'Citizen.blend'))
scene.render.filepath=os.path.join(ROOT,'citizen-review.png'); bpy.ops.render.render(write_still=True)
mesh.data.calc_loop_triangles()
json.dump({'triangles':len(mesh.data.loop_triangles),'bones':len(arm.bones),'materials':len(mesh.data.materials),'clips':clips,'dimensions':list(mesh.dimensions)},open(os.path.join(ROOT,'citizen-stats.json'),'w'),indent=2)
print('CITIZEN_EXPORT_OK',OUT)
