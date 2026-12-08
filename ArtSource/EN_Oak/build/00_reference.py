"""Local matte; isolates the tree, excluding the separate stump and floor shadow."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
import sys,json
ROOT=Path(__file__).resolve().parents[1]
im=Image.open(ROOT/'ref/oak-concept-crop.png').convert('RGBA');a=np.array(im)
r,g,b=[a[:,:,i].astype(float) for i in range(3)]
mask=(r<225)&((r+g+b)<610)
# Hand-traced ground boundary removes shadow without cutting dark root wood.
region=Image.new('L',im.size,0)
ImageDraw.Draw(region).polygon([(0,0),(1030,0),(1030,720),(620,720),(580,820),(558,900),(560,950),(586,979),(668,1002),(660,1014),(516,1019),(490,1055),(444,1060),(421,1031),(332,1040),(343,1013),(309,1001),(310,982),(357,959),(386,901),(399,826),(445,740),(445,720),(0,720)],fill=255)
mask &= np.array(region)>0
a[:,:,3]=mask*255
im=Image.fromarray(a);im.save(ROOT/'ref/oak-concept-matte.png')
bg=Image.new('RGBA',im.size,'#eeeeee');bg.alpha_composite(im);bg.convert('RGB').save(ROOT/'ref/matte-check.jpg')
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-image-to-3d/scripts');import compose_review as c
r=c.profile(im.getchannel('A'));r.pop('_img');(ROOT/'ref/profile.json').write_text(json.dumps(r,indent=2));print(r)
