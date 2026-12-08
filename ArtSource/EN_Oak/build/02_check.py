from pathlib import Path
import bpy,sys,json
ROOT=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'EN_Oak_master.blend'))
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-asset-qa/scripts')
import qa_check,review_shots
names=[o.name for o in bpy.data.collections['LOW'].objects if o.type=='MESH']
r=qa_check.run(objects=names,profile='render')
(ROOT/'review/blockout-qa.json').write_text(json.dumps(r,indent=2,default=str))
print(json.dumps({k:v for k,v in r.items() if k!='objects'},indent=2))
print(review_shots.run(objects=names,out=str(ROOT/'review/blockout-wire.png'),mode='wire',res=256))
