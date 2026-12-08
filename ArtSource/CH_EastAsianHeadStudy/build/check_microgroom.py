"""Additional scale-aware checks; preserves the original 50-micron full QA.
Hair diameters are about 0.06–0.24 mm; use 1 micron for coplanarity while
retaining 50 microns for the large structural meshes and 2 mm for attachment.
"""
import bpy,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];rev=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.open_mainfile(filepath=str(R/f'HeadStudy_{rev}.blend'))
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-asset-qa/scripts');import qa_check
all_objects=[o.name for o in bpy.data.collections['STUDY'].objects if o.type=='MESH']
structural=[n for n in all_objects if n!='Hair_FineFibers' and not n.startswith('Hair_Fibers_')]
coarse=qa_check.run(objects=structural,profile='render',eps=.00005,tol=.002,uv=True,max_tris=600000)
fine=qa_check.run(objects=all_objects,profile='render',eps=.000001,tol=.002,uv=True,max_tris=600000)
report={'structural_50um':coarse,'whole_assembly_1um':fine,'threshold_rationale':'New fine groom has individual hair diameters down to 56 microns. Preserve original full 50 micron QA, inspect fine source at 1 micron; this is not mobile/render-depth acceptance.','pass':coarse['pass'] and fine['pass']}
(R/'review'/rev/'qa-microgroom.json').write_text(json.dumps(report,indent=2))
print('MICRO_QA',json.dumps({'pass':report['pass'],'coarse_errors':coarse['errors'],'fine_errors':fine['errors'],'fine_floating':fine['floating']},ensure_ascii=False))
