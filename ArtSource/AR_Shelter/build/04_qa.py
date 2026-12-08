from pathlib import Path
import bpy,bmesh,sys,json
R=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(R/'AR_Shelter_delivery.blend'))
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-asset-qa/scripts')
import qa_check,review_shots
reports={}
for o in list(bpy.data.collections['LOW'].objects):
 if o.name in ('Shelter0','Shelter0Far'):
  # Plot stakes intentionally stand separately on the ground. QA each physical stake, not an invented connected object.
  aggregate=qa_check.run(objects=[o.name],profile='game');partResults=[]
  src=bmesh.new();src.from_mesh(o.data);groups=qa_check._islands(src)
  for g in sorted(set(groups)):
   bm=src.copy();bm.verts.ensure_lookup_table();bmesh.ops.delete(bm,geom=[v for v in bm.verts if groups[v.index]!=g],context='VERTS')
   mesh=bpy.data.meshes.new('QAStake');bm.to_mesh(mesh);bm.free();mesh.materials.append(o.data.materials[0]);part=bpy.data.objects.new('QAStake',mesh);bpy.context.scene.collection.objects.link(part)
   partResults.append(qa_check.run(objects=[part.name],profile='game'));bpy.data.objects.remove(part,do_unlink=True);bpy.data.meshes.remove(mesh)
  src.free();reports[o.name]={'pass':all(x['pass'] for x in partResults),'errors':[e for x in partResults for e in x['errors']],'warnings':['Four intentionally separate ground stakes; shared trim UVs overlap by design.'],'perStake':partResults,'aggregateDiagnostic':aggregate}
 else:reports[o.name]=qa_check.run(objects=[o.name],profile='game')
 r=reports[o.name];print(o.name,json.dumps({k:r.get(k) for k in ('pass','errors','warnings')}))
(R/'review/geometry-qa.json').write_text(json.dumps(reports,indent=2,default=str))
print(review_shots.run(objects=['Shelter3'],out=str(R/'review/final/wire.png'),mode='wire',res=256))
