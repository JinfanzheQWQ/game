"""Deterministic mobile atlas based on the accepted oak-resource-kit-002 palette.
Shared by all woodland LODs; authored pixels, no procedural engine shader needed.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import random, math
ROOT = Path(__file__).resolve().parents[1]
SIZE = 512
rng = random.Random(23)
im = Image.new('RGB', (SIZE, SIZE), '#77834e')
d = ImageDraw.Draw(im)
# Upper half: overlapping broad painted leaves, kept large enough for mipmaps.
for row in range(-1, 11):
    for col in range(-1, 15):
        x = col * 39 + (row % 2) * 19 + rng.randint(-9, 9)
        y = row * 28 + rng.randint(-7, 7)
        tile = Image.new('RGBA', (72, 44))
        t = ImageDraw.Draw(tile)
        c = rng.choice(['#7e8a51', '#8b965b', '#929b60', '#a4aa6a', '#707c48', '#89965d'])
        t.ellipse((4, 6, 65, 37), fill='#6b7848')
        t.ellipse((4, 3, 65, 32), fill=c)
        t.arc((9, 6, 60, 29), 194, 323, fill='#a1ab6c', width=1)
        tile = tile.rotate(rng.uniform(-65, 65), resample=Image.Resampling.BICUBIC)
        im.paste(tile, (x-36, y-22), tile)
# Top strip: softly varying pigment for solid silhouette leaves.
d = ImageDraw.Draw(im)
for x in range(512):
    v=x/511
    d.line((x,0,x,15),fill=(int(123+45*v),int(140+30*v),int(76+16*v)))
# Lower left: warm bark ribbons; no high contrast fine noise.
d = ImageDraw.Draw(im)
d.rectangle((0,256,255,511),fill='#805333')
for i in range(-1,15):
    x=i*20+rng.randint(-4,4)
    points=[(x+int(5*math.sin(y*.022+i)),y) for y in range(256,513,8)]
    d.line(points,fill=rng.choice(['#5e3d29','#68442b','#70472b']),width=rng.randint(3,7))
    d.line([(px+7,py) for px,py in points],fill='#a37545',width=3)
for i in range(8):
    x=rng.randint(10,240);y=rng.randint(275,490)
    d.arc((x-5,y-12,x+7,y+15),0,340,fill='#60402b',width=2)
# Lower right: concentric warm cut-end rings, off-center for organic wood.
d.rectangle((256,256,511,511),fill='#c99552')
for r in range(122,2,-5):
    pts=[]
    for k in range(129):
        a=k*2*math.pi/128
        rr=r*(1+.025*math.sin(5*a)+.015*math.cos(9*a))
        pts.append((384+rr*math.cos(a),384+rr*.96*math.sin(a)))
    d.line(pts,fill=('#ae773f' if r%10<5 else '#e4b16b'),width=2)
for angle,length in [(.32,28),(2.1,33),(4.6,23)]:
    pts=[(384+rr*math.cos(angle),384+rr*math.sin(angle)) for rr in (120,120-length)]
    d.line(pts,fill='#85532f',width=2)
im=im.filter(ImageFilter.GaussianBlur(.35))
out=ROOT/'ArtSource/Woodland/CandidateExport/T_WoodlandPalette.png'
im.save(out)
print(out)
