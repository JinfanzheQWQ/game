from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
R=Path(__file__).resolve().parents[1]
rng=np.random.default_rng(77); a=np.zeros((512,512,3),dtype=np.uint8)
# Two horizontal trim bands: warm reeds above, weathered timber below. Direction follows each strip's v coordinate.
for y in range(512):
 for x in range(512):
  if y<256:
   variation=12*np.sin(x*.55)+8*np.sin(x*1.91)+4*np.sin(y*.04+x*.09)
   c=np.array([175,131,69])+variation*np.array([1,.85,.55])
  else:
   variation=10*np.sin(x*.29)+5*np.sin(x*.81+y*.015)+5*np.sin(y*.035+x*.13)
   c=np.array([106,76,46])+variation*np.array([1,.8,.5])
  a[y,x]=np.clip(c,0,255)
im=Image.fromarray(a); d=ImageDraw.Draw(im)
for i in range(100):
 x=int(rng.integers(2,510));y=int(rng.integers(10,230));d.line([(x,y),(x+int(rng.integers(-2,3)),min(250,y+int(rng.integers(15,65))))],fill=(204,160,92),width=1)
im.save(R/'textures/T_ShelterAtlas.png')
im=Image.open(R/'ref/concept.png');im.crop((50,60,965,705)).save(R/'ref/hero.png')
