"""Local reference matte and portable 1K original material atlas. No network calls."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
rng = np.random.default_rng(712)
N = 1024
# UV rectangles, inset during assignment, with generous padding between roles.
RECTS = {
    'hide': (0,.5,.5,1), 'cloth': (.5,.5,1,1),
    'skin': (0,.08,.375,.5), 'hair': (.375,.08,.625,.5),
    'rope': (.625,.08,.81,.5), 'pouch': (.81,.08,1,.5),
    'eye': (0,0,.2,.08), 'iris': (.2,0,.4,.08),
    'dark': (.4,0,.6,.08), 'lip': (.6,0,.8,.08), 'seam': (.8,0,1,.08),
}
COLORS = {'hide':(165,101,43), 'cloth':(184,162,120), 'skin':(153,94,62),
 'hair':(28,25,23), 'rope':(107,83,52), 'pouch':(91,48,25),
 'eye':(214,204,177), 'iris':(91,49,23), 'dark':(23,14,10), 'lip':(137,72,53),'seam':(180,151,105)}
def noise(w,h,scale):
    a=rng.random((max(2,h//scale),max(2,w//scale)))
    return np.asarray(Image.fromarray(np.uint8(a*255)).resize((w,h),Image.Resampling.BICUBIC),dtype=float)/255-.5

base=np.zeros((N,N,3),np.uint8)
rough=np.zeros((N,N),np.uint8)
normal=np.zeros((N,N,3),np.uint8)
normal[:]=(128,128,255)
for role,(u0,v0,u1,v1) in RECTS.items():
    x0,x1=round(u0*N),round(u1*N); y0,y1=round((1-v1)*N),round((1-v0)*N)
    w,h=x1-x0,y1-y0
    yy,xx=np.mgrid[:h,:w]
    broad=noise(w,h,65); grain=noise(w,h,3); fine=rng.normal(0,.15,(h,w))
    detail=.03*grain; variation=5*broad
    rf=.74
    if role in ('hide','pouch'):
        variation=33*broad+12*noise(w,h,20)+9*grain+3*fine
        detail=.8*grain+.25*fine
        rf=.79
    elif role=='cloth':
        a=np.sin((xx+.3*np.sin(yy*.19))*np.pi/3.8)
        b=np.sin((yy+.4*np.sin(xx*.14))*np.pi/3.8)
        weave=.45*a+.45*b+.45*a*b
        variation=10*broad+8*weave+2*fine
        detail=weave*.9+grain*.25
        rf=.94
    elif role=='hair':
        lines=np.sin((xx+3*np.sin(yy*.018)+.8*np.sin(yy*.04))*.85)
        variation=6*broad+4*lines+2*grain
        detail=.6*lines
        rf=.62
    elif role in ('rope','seam'):
        lines=np.sin(xx*.9+yy*.35)
        variation=12*lines+5*grain
        detail=.6*lines
        rf=.9
    elif role=='skin':
        variation=5*broad+1.4*grain
        detail=.1*grain
        rf=.73
    color=np.clip(np.array(COLORS[role])[None,None,:]+variation[:,:,None],0,255)
    base[y0:y1,x0:x1]=color
    rough[y0:y1,x0:x1]=np.uint8(np.clip((rf+grain*.09+broad*.04)*255,0,255))
    gy,gx=np.gradient(detail)
    nn=np.dstack((-gx,-gy,np.ones((h,w))))
    nn/=np.linalg.norm(nn,axis=2)[:,:,None]
    normal[y0:y1,x0:x1]=np.uint8((nn*.5+.5)*255)
for name,data in [('BaseColor',base),('Roughness',rough),('Normal',normal)]:
    Image.fromarray(data).save(ROOT/'textures'/f'T_Settler_{name}.png')
(ROOT/'textures/atlas-layout.json').write_text(json.dumps(RECTS,indent=2))

src=Image.open(ROOT/'ref/early-settler-east-asian-002.png').convert('RGB')
crop=src.crop((176,42,508,924))
p=np.array(crop,dtype=float)
# Colour-based foreground, excludes the pale neutral floor shadow. Hand-cleaning of this
# mask may still be required; no claim of exact metric reference geometry.
mask=(p[:,:,0]-p[:,:,2]>42)&(p.mean(2)<195)
mask|=(p.mean(2)<105)
mask[:5]=False; mask[-8:]=False
ma=Image.fromarray(np.uint8(mask)*255).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
rgba=crop.convert('RGBA');rgba.putalpha(ma)
rgba.save(ROOT/'ref/male-matte.png')
crop.save(ROOT/'ref/male-crop.png')
print(json.dumps({'atlas':1024,'referenceCrop':crop.size,'matteBBox':ma.getbbox(),'networkUsed':False}))
