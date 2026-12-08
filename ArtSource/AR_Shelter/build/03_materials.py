from pathlib import Path
from PIL import Image,ImageFilter,ImageEnhance
import numpy as np
R=Path(__file__).resolve().parents[1]
source=Image.open(R.parent/'Concepts/primitive-material-atlas-001.png').convert('RGB')
# Model UVs use three independent trim regions, never tile across region boundaries.
source=source.resize((1024,1024),Image.Resampling.LANCZOS).filter(ImageFilter.MedianFilter(5))
a=np.asarray(source,dtype=float)/255
# Soften photographic contrast into the project's painted material palette, retain coarse fiber/bark structure.
a=np.clip((a-.5)*.95+.5,0,1)
a[:,:,0]*=1.10;a[:,:,1]*=.95;a[:,:,2]*=.72
base=Image.fromarray(np.uint8(np.clip(a,0,1)*255)).filter(ImageFilter.GaussianBlur(.7))
base.save(R/'textures/T_ShelterAtlas.png')
# Authored relief approximation, not a photogrammetry normal bake. Suppress broad illumination before deriving micro-relief.
a=np.asarray(base.resize((512,512),Image.Resampling.LANCZOS),dtype=float)/255
l=a@np.array([.2126,.7152,.0722]);smooth=np.asarray(Image.fromarray(np.uint8(l*255)).filter(ImageFilter.GaussianBlur(7)),dtype=float)/255
h=l-smooth;dy,dx=np.gradient(h);n=np.stack((-dx*3.0,dy*3.0,np.ones_like(h)),axis=-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
Image.fromarray(np.uint8((n*.5+.5)*255)).save(R/'textures/T_ShelterNormal.png')
r=np.uint8(np.clip(.88-h*.28,.68,.98)*255)
Image.fromarray(r).save(R/'textures/T_ShelterRoughness.png')
