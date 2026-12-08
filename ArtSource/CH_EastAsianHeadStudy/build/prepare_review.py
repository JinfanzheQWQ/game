from pathlib import Path
from PIL import Image
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
ref=ROOT.parent/'Concepts/early-settler-east-asian-002.png'
im=Image.open(ref)
im.crop((270,48,421,243)).save(ROOT/'ref/head-reference.png')
# An approximate camera match; one small perspective concept cannot recover 3D identity.
config={'camera':{'name':'Cam'},'background':{'sample':[850,10,90,25],'threshold':55},'turnaround':{'sheet':str(ref),'panel_size':[1024,1024],'px_per_m':480,'ground_y':914,'panels':[]},'details':[{'name':'head','sheet':str(ref),'crop':[235,44,210,239],'renders':[{'name':'head34','target':[0,-.016,1.565],'az':-22,'el':3,'dist':4,'ortho':.55,'res':[630,717]}]}]}
(ROOT/'review_config.json').write_text(json.dumps(config,indent=2))
manifest={'reference':str(ref.relative_to(ROOT.parent.parent)),'sha256':hashlib.sha256(ref.read_bytes()).hexdigest(),'reference_resolution':[1024,1024],'face_effective_resolution_approx':[110,130],'observed':['warm tan skin','black swept tied hair','straight thick eyebrows','adult jaw','closed mild smile','ochre hide garment'],'inferred':['exact body scale','profile and rear','hair depth and nape attachment'],'base_mesh':'../ThirdParty/MakeHuman/base.obj','base_license':'CC0; see preserved LICENSE.ASSETS.md and provenance.json','reference_landmarks_px_approx':{'hair_crown':[351,60],'visible_ear':[306,137],'near_eye':[342,128],'far_eye':[382,129],'nose_tip':[365,151],'lip_center':[363,165],'chin':[358,198],'neckline_center':[358,245]},'reference_camera':{'azimuth_degrees':-22,'elevation_degrees':3,'status':'approximate; single concept, no true orthographic calibration'},'fixed_diagnostic_views':'r04 onwards; front/profile/back/threequarter/clay','likeness_quantitatively_verified':False,'no_new_paid_images':True}
(ROOT/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Prepared reference crop and upstream review config')
