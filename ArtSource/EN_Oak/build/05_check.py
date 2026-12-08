from pathlib import Path
import bpy,sys,json
ROOT=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'EN_Oak_delivery.blend'))
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-asset-qa/scripts')
import qa_check,review_shots
reports={}
for name in ('Oak','OakMiddle','OakFar'):
 reports[name]=qa_check.run(objects=[name],profile='game')
 print(name,json.dumps({k:v for k,v in reports[name].items() if k in ('pass','errors','warnings','ground_z')}))
(ROOT/'review/delivery-qa.json').write_text(json.dumps(reports,indent=2,default=str))
print(review_shots.run(objects=['Oak'],out=str(ROOT/'review/final/wire.png'),mode='wire',res=256))
