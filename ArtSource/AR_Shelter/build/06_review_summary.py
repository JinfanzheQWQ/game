from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
import json
R=Path(__file__).resolve().parents[1]
out=Image.new('RGB',(1536,620),(235,230,220));d=ImageDraw.Draw(out)
for x,source,label in [(0,R/'ref/hero.png','REFERENCE'),(512,R/'review/rejected-001/stage3.png','REJECTED'),(1024,R/'review/final/stage3.png','CURRENT - WORK IN PROGRESS')]:
 im=Image.open(source).convert('RGBA');bg=Image.new('RGBA',im.size,(235,230,220,255));bg.alpha_composite(im);im=ImageOps.contain(bg.convert('RGB'),(496,548));out.paste(im,(x+(512-im.width)//2,35+(548-im.height)//2));d.text((x+18,15),label,fill=(45,48,38))
out.save(R/'review/material-revision-comparison.jpg',quality=94)
