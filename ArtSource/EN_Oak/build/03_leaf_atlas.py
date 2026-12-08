"""Locally painted leaf/bark atlas. No service calls or paid generation."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFilter

ROOT=Path(__file__).resolve().parents[1]
SIZE=512
atlas=Image.new('RGBA',(SIZE,SIZE))
colors=[(103,120,66),(119,134,76),(137,147,87),(151,157,96),
        (164,164,99),(174,152,74),(77,99,59)]
# Broad rounded lobes, a tapered base and a short petiole, based on oak002.
outline=[(.50,.94),(.43,.84),(.27,.82),(.18,.74),(.22,.66),(.34,.62),
 (.16,.59),(.12,.50),(.19,.43),(.32,.43),(.21,.36),(.23,.27),
 (.35,.24),(.39,.16),(.50,.10),(.61,.16),(.65,.24),(.77,.27),
 (.79,.36),(.68,.43),(.81,.43),(.88,.50),(.84,.59),(.66,.62),
 (.78,.66),(.82,.74),(.73,.82),(.57,.84)]
def smooth(points):
 out=[]
 for i in range(len(points)):
  a,b,c,d=[points[j%len(points)] for j in (i-1,i,i+1,i+2)]
  for k in range(8):
   t=k/8
   out.append(tuple(.5*((2*b[q])+(-a[q]+c[q])*t+(2*a[q]-5*b[q]+4*c[q]-d[q])*t*t+(-a[q]+3*b[q]-3*c[q]+d[q])*t*t*t) for q in (0,1)))
 return out
for tile,base in enumerate(colors):
 mask=Image.new('L',(512,1024));draw=ImageDraw.Draw(mask)
 draw.polygon([(x*512,y*1024) for x,y in smooth(outline)],fill=255)
 mask=mask.resize((128,256),Image.Resampling.LANCZOS)
 leaf=Image.new('RGBA',(128,256));pixels=leaf.load()
 for y in range(256):
  for x in range(128):
   u=(x+.5)/128;v=(y+.5)/256
   # Pigment variation and a restrained midrib; no painted cast shadows.
   ridge=math.exp(-((u-.5)/.022)**2)
   value=.91+.12*(1-v)+.055*ridge+.018*math.sin(u*21+v*38)
   pixels[x,y]=tuple(min(255,round(c*value)) for c in base)+(mask.getpixel((x,y)),)
 atlas.paste(leaf,((tile%4)*128,(tile//4)*256))
wood=Image.new('RGBA',(128,256));px=wood.load()
for y in range(256):
 for x in range(128):
  u=x/128;v=y/255
  ridge=.5+.5*math.sin(u*math.tau*7+.65*math.sin(v*7)+v*2)
  grain=.5+.5*math.sin(u*math.tau*21+.9*math.sin(v*10)+v*4)
  px[x,y]=(round(77+58*ridge+10*grain),round(43+41*ridge+6*grain),round(22+23*ridge+3*grain),255)
atlas.paste(wood,(384,256))
(ROOT/'textures').mkdir(exist_ok=True)
atlas.save(ROOT/'textures/T_OakAtlas.png')
print('512x512 RGBA atlas: seven leaf pigments and bark; authored locally.')
