"""Run the installed QA implementation against the actual saved study."""
import bpy,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
rev=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'r04'
bpy.ops.wm.open_mainfile(filepath=str(ROOT/f'HeadStudy_{rev}.blend'))
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-asset-qa/scripts')
import qa_check,review_shots
objects=[o.name for o in bpy.data.collections['STUDY'].objects if o.type=='MESH']
report=qa_check.run(objects=objects,profile='render',eps=.00005,tol=.002,uv=True,max_tris=600000)
out=ROOT/'review'/rev
(out/'qa.json').write_text(json.dumps(report,indent=2))
print('QA',report['pass'],'errors',report['errors'],'warnings',report['warnings'])
summary={'evaluated_triangles':sum(x['tris'] for x in report['objects'].values()),'objects':len(objects),'materials':len({m.material.name for name in objects for m in bpy.data.objects[name].material_slots}),'per_object':{k:{q:v[q] for q in ('verts','faces','tris','islands','boundary_edges','nonmanifold_edges','degenerate_faces','inconsistent_normals_edges')} for k,v in report['objects'].items()},'profile':'render source study','eps_m':.00005,'not_game_qa':True}
(out/'metrics.json').write_text(json.dumps(summary,indent=2))
review_shots.run(objects=objects,out=str(out/'qa-random.png'),views=['front','right','back','three_quarter'],mode='random',res=384)
review_shots.run(objects=objects,out=str(out/'qa-wire.png'),views=['front','right','three_quarter'],mode='wire',res=384)
print('METRICS',summary)
