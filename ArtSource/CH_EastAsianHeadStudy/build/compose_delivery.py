"""Compose actual fixed-view renders without changing their scene content."""
from PIL import Image,ImageDraw,ImageFont,ImageOps
from pathlib import Path
import argparse
ap=argparse.ArgumentParser();ap.add_argument('revision');ap.add_argument('--baseline',default='r11');a=ap.parse_args()
ROOT=Path(__file__).resolve().parents[1];P=ROOT.parent.parent;out=ROOT/'review'/a.revision
BG=(237,230,216);INK=(51,55,48)
fontpath=P/'UnityProject/Assets/TribeObserver/Fonts/NotoSansCJKsc-Regular.otf'
font=ImageFont.truetype(str(fontpath),27);small=ImageFont.truetype(str(fontpath),18)
def panel(im,w,h):
    im=ImageOps.contain(im.convert('RGBA'),(w,h),Image.Resampling.LANCZOS)
    tile=Image.new('RGBA',(w,h),BG+(255,));tile.alpha_composite(im,((w-im.width)//2,(h-im.height)//2));return tile.convert('RGB')
# Before/after share the original diagnostic camera and lights.
canvas=Image.new('RGB',(1500,700),BG);d=ImageDraw.Draw(canvas)
d.text((24,18),'人物材质修正 · 实际 Blender 渲染',fill=INK,font=font)
d.text((24,58),'左：修正前　中：当前修订　右：设计参考｜模型两版使用相同相机与灯光',fill=(106,102,91),font=small)
head_crop=(185,35,560,530)
items=[('修正前 '+a.baseline.upper(),Image.open(ROOT/'review'/a.baseline/'threequarter.png').crop(head_crop)),('当前 '+a.revision.upper()+' · 高模工作稿',Image.open(out/'threequarter.png').crop(head_crop)),('设计参考（局部放大）',Image.open(ROOT.parent/'Concepts/early-settler-east-asian-002.png').crop((280,53,410,228)))]
for i,(label,im) in enumerate(items):
    x=16+i*494;canvas.paste(panel(im,478,570),(x,96));d.text((x+15,666),label,fill=INK,font=small)
canvas.save(out/'before-after-reference.jpg',quality=95)
canvas=Image.new('RGB',(1580,700),BG);d=ImageDraw.Draw(canvas)
d.text((22,15),'当前模型 · 多角度检查',fill=INK,font=font)
for i,(label,file) in enumerate([('三分之四','threequarter'),('正面','front'),('侧面','side'),('背面','back')]):
    x=12+i*394;canvas.paste(panel(Image.open(out/(file+'.png')),382,590),(x,62));d.text((x+12,658),label,fill=INK,font=small)
canvas.save(out/'review-sheet.jpg',quality=95)
if (out/'portrait.png').exists():
    canvas=panel(Image.open(out/'portrait.png'),1024,1024);canvas.save(out/'portrait-on-paper.jpg',quality=96)
