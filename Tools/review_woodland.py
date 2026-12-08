import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'ArtSource/Woodland';EXPORT=ROOT/'ArtSource/Woodland/CandidateExport'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Woodland.blend'))
# Real rendered palette review in addition to geometry/wire sheets.
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.world.color=(.25,.25,.25);scene.view_settings.view_transform='Standard'
ld=bpy.data.lights.new('ReviewSun','SUN');lo=bpy.data.objects.new('ReviewSun',ld);scene.collection.objects.link(lo);ld.energy=2;lo.rotation_euler=(.5,-.5,-.5)
camdata=bpy.data.cameras.new('ReviewCamera');cam=bpy.data.objects.new('ReviewCamera',camdata);scene.collection.objects.link(cam);scene.camera=cam;camdata.type='ORTHO';camdata.ortho_scale=5.8
for name in ['Oak','Stump','Timber']:
 for o in scene.objects:
  if o.type=='MESH':o.hide_render=o.name!=name
 centre=Vector((0,0,2 if name=='Oak' else .3));cam.location=centre+Vector((6,-8,6));cam.rotation_euler=(centre-cam.location).to_track_quat('-Z','Y').to_euler();camdata.ortho_scale=5.8 if name=='Oak' else 2
 scene.render.filepath=str(OUT/(name+'-color.png'));bpy.ops.render.render(write_still=True)
# Roundtrip FBX dimensions independently of the source scene.
expected={n:sorted(list(bpy.data.objects[n].dimensions)) for n in ['Oak','OakFar','Stump','Timber']}
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
report={}
for n in expected:
 before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=str(EXPORT/(n+'.fbx')))
 obs=[o for o in bpy.data.objects if o not in before and o.type=='MESH'];ob=obs[0];dims=sorted(list(ob.dimensions))
 report[n]={'dimensions':list(ob.dimensions),'triangles':sum(len(p.vertices)-2 for p in ob.data.polygons),'scale':list(ob.scale),'dimensionsMatch':all(abs(a-b)<.001 for a,b in zip(dims,expected[n]))}
(OUT/'fbx-roundtrip.json').write_text(json.dumps(report,indent=2));assert all(r['dimensionsMatch'] for r in report.values())
print('ROUNDTRIP PASS',report)
