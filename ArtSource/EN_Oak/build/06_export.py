from pathlib import Path
import bpy,sys,json
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'EN_Oak_delivery.blend'))
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-export-pipelines/scripts')
import export_asset
qa=json.loads((ROOT/'review/delivery-qa.json').read_text())
assert all(r['pass'] for r in qa.values()),'Geometry gate failed'
manifest={'status':'development-preview candidate; final reference fidelity not approved','units':'metres','sourceUp':'Z','engineUp':'Y','engine':'Unity 2022.3 URP','texture':'T_OakAtlas.png','textureSize':[512,512],'material':'URP Lit / AlphaClip 0.45 / Cull Off / sRGB / instancing','inferred':['depth and rear branching','4.5m size','orthographic approximation of the concept camera'],'lods':{}}
for name in ('Oak','OakMiddle','OakFar'):
 o=bpy.data.objects[name]
 manifest['lods'][name]={'triangles':sum(len(p.vertices)-2 for p in o.data.polygons),'size':list(o.dimensions),'vertices':len(o.data.vertices),'file':name+'.fbx'}
 print(export_asset.run(preset='unity',objects=[name],out=str(ROOT/'exports'/f'{name}.fbx'),no_anim=True))
# Clean-scene import verifies scale, axes, triangle counts and material presence.
checks={}
for name,expected in manifest['lods'].items():
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath=str(ROOT/'exports'/f'{name}.fbx'))
 obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(obs)==1
 o=obs[0];coords=[o.matrix_world@Vector(v) for v in o.bound_box]
 dims=[max(v[i] for v in coords)-min(v[i] for v in coords) for i in range(3)]
 triangles=sum(len(p.vertices)-2 for p in o.data.polygons)
 assert triangles==expected['triangles']
 assert all(abs(dims[i]-expected['size'][i])<.01 for i in range(3)),(name,dims,expected)
 assert len(o.data.materials)==1 and len(o.data.uv_layers)==1
 checks[name]={'triangles':triangles,'size':dims,'uvMaps':len(o.data.uv_layers),'materials':len(o.data.materials),'pass':True}
(ROOT/'exports/asset-manifest.json').write_text(json.dumps(manifest,indent=2))
(ROOT/'review/roundtrip.json').write_text(json.dumps(checks,indent=2))
print('FBX roundtrip PASS')
