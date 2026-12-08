"""Prepare the inspected 1K clean-shaven repaint for the existing head.

No new generation: align the lip seam to r19, suppress painted illumination,
retain regional pigment and surface detail, and fade at the projection boundary.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
source = ROOT.parents[1] / '.local-art/jobs/head-skin-repaint-002/output-1.png'
paint = Image.open(source).convert('RGB').crop((256, 128, 1024, 896)).resize((1024, 1024), Image.Resampling.LANCZOS)
paint.save(ROOT / 'facepaint/repaint-002-crop.png')
p = np.asarray(paint, dtype=np.float64) / 255
layout = np.asarray(Image.open(ROOT / 'facepaint/layout-r19.png').convert('RGB'), dtype=np.float64) / 255
y, x = np.mgrid[:1024, :1024]

# The generated lips retained their shape but sit above the r19 seam. Measure
# in a restricted feature region, then apply a smooth local vertical warp.
columns = np.arange(410, 615, 8)
target_rows = [int(np.argmin(layout[680:750, c].sum(1))) + 680 for c in columns]
paint_rows = [int(np.argmin(p[670:745, c].sum(1))) + 670 for c in columns]
offset = np.interp(x[0], columns, np.array(paint_rows) - target_rows)
kernel = np.exp(-np.arange(-12, 13) ** 2 / 18); kernel /= kernel.sum()
offset = np.convolve(np.pad(offset, (12, 12), mode='edge'), kernel, mode='valid')
dy = offset[None, :] * np.exp(-((y - 722) / 63) ** 4) * np.exp(-((x - 512) / 180) ** 6)
sample_y = np.clip(y + dy, 0, 1022.999)
y0 = sample_y.astype(int); fy = (sample_y - y0)[..., None]
p = p[y0, x] * (1 - fy) + p[y0 + 1, x] * fy

# Remove low-frequency luminance, rather than baking the generated lights
# into the 3D face. Keep albedo hue and the darker brows/lip pigment.
lum = p @ np.array([.2126, .7152, .0722])
blur = np.asarray(Image.fromarray(np.uint8(lum * 255)).filter(ImageFilter.GaussianBlur(48)), dtype=float) / 255
gain = np.clip(.43 / np.maximum(blur, .08), .70, 1.75) ** .85
p = np.clip(p * gain[..., None], 0, 1)
# Match the side/neck pigment, preserving moderated warm cheek variation.
patch = p[230:315, 420:604].mean((0, 1))
p *= np.array([.56, .35, .235]) / patch
p = np.clip(p, 0, 1)
# Reference brows are denser and straighter than the light generated pigment.
# Darken existing strands only, without drawing a solid replacement shape.
brow_zone = np.exp(-((y - 384) / 37) ** 6) * np.exp(-((abs(x - 512) - 118) / 99) ** 6)
brow_ink = np.clip((.34 - p.mean(2)) / .22, 0, 1) * brow_zone
p *= (1 - .48 * brow_ink[..., None])
# Moderate the generated cheek redness while retaining local color variation.
cheeks = np.exp(-((abs(x - 512) - 140) / 95) ** 2 - ((y - 550) / 95) ** 2)
p[..., 0] -= .035 * cheeks
p[..., 1] += .009 * cheeks
mask = np.clip((325 - abs(x - 512)) / 80, 0, 1)
mask = mask * mask * (3 - 2 * mask)
mask *= np.clip((950 - y) / 95, 0, 1) * np.clip((y - 130) / 80, 0, 1)
rgba = np.dstack((p, mask))
Image.fromarray(np.uint8(np.clip(rgba, 0, 1) * 255)).save(ROOT / 'textures/T_Face_Pigment.png')
# Relief is feature-neutral: it must not emboss painted brows and eyes.
gray = np.uint8(np.clip(lum, 0, 1) * 255)
low = np.asarray(Image.fromarray(gray).filter(ImageFilter.GaussianBlur(2)), dtype=float)
relief = np.clip((gray.astype(float) - low) * .8 + 128, 0, 255)
Image.fromarray(relief.astype('uint8')).save(ROOT / 'textures/T_Face_MicroRelief.png')
record = {'task_id': '2129982518664286210', 'source_resolution': [1024, 1024],
          'target_geometry': 'r19', 'projection_frame': {'cx': 0, 'cz': 1.63, 'size': .36},
          'mouth_columns': columns.tolist(), 'source_lip_rows': paint_rows,
          'target_lip_rows': target_rows, 'max_warp_px': float(np.max(abs(dy))),
          'processing': 'bounded lip alignment, low-frequency luminance suppression, color calibration, side/neck fade',
          'limitation': 'front projection for static source study; requires UV bake and side-view validation'}
(ROOT / 'facepaint/projection-preparation.json').write_text(json.dumps(record, indent=2))
print(json.dumps(record))
