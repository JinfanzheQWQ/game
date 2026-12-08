"""Restrict the reviewed pigment to skin, excluding its painted background.

Deterministic local processing of the preserved 1K source. RGB is unchanged.
The soft inset keeps generated silhouette lighting off the sculpted profile.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image

root=Path(__file__).resolve().parents[1]
image=Image.open(root/'textures/T_Face_Pigment.png').convert('RGBA')
rgba=np.array(image,dtype=float)/255
skin=(rgba[:,:,0]-rgba[:,:,1]>.09)&(rgba[:,:,0]>rgba[:,:,2]*1.5)
left=[];right=[]
for row in skin:
    indices=np.flatnonzero(row)
    left.append(float(indices.min()) if indices.size else 512.)
    right.append(float(indices.max()) if indices.size else 512.)
kernel=np.exp(-np.arange(-16,17,dtype=float)**2/(2*4**2))
kernel/=kernel.sum()
left=np.convolve(np.pad(left,(16,16),mode='edge'),kernel,mode='valid')
right=np.convolve(np.pad(right,(16,16),mode='edge'),kernel,mode='valid')
x=np.arange(image.width)[None,:]
inside=np.minimum(x-left[:,None],right[:,None]-x)
fade=np.clip((inside-18)/62,0,1)
fade=fade*fade*(3-2*fade)
rgba[:,:,3]*=fade
output=root/'textures/T_Face_Pigment_Bound.png'
Image.fromarray(np.uint8(np.clip(rgba,0,1)*255)).save(output)
(root/'facepaint/boundary-mask.json').write_text(json.dumps({
    'source':'textures/T_Face_Pigment.png',
    'output':'textures/T_Face_Pigment_Bound.png',
    'rgb_unchanged':True,'resolution':[image.width,image.height],
    'method':'skin chroma silhouette; row bounds smoothed sigma4px; alpha inset18px and feather62px',
    'purpose':'prevent generated backdrop and silhouette highlight from projecting onto cheek/jaw',
    'paid_generation':False
},indent=2))
print(output)
