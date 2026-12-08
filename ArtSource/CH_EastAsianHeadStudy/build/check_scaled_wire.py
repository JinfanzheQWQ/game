import bpy,sys,json
from pathlib import Path
R=Path(__file__).resolve().parents[1];rev=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.open_mainfile(filepath=str(R/f'HeadStudy_{rev}.blend'))
sys.path.insert(0,str(R/'build/review_tools'));import scaled_review_shots
objects=[o.name for o in bpy.data.collections['STUDY'].objects if o.type=='MESH']
result=scaled_review_shots.run(objects=objects,out=str(R/'review'/rev/'qa-wire-scaled.png'),views=['front','right','three_quarter'],mode='wire',res=512)
result.update({'thickness_m':{'structure':.00018,'fibers':.000006},'even_offset':False,'reason':'Stock whole-bust relative thickness exceeds a hair diameter and its miter creates diagnostic spikes. Scene geometry is not modified or resaved.'})
(R/'review'/rev/'qa-wire-scaled.json').write_text(json.dumps(result,indent=2))
