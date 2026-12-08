"""Copy validated meshes and pack Unity's metallic/smoothness map from the accepted roughness."""
from pathlib import Path
import json
import shutil
from PIL import Image, ImageOps

source = Path(__file__).resolve().parents[1]
target = source.parents[1] / 'UnityProject/Assets/TribeObserver/Art/Shelter001'
checks = json.loads((source / 'review/roundtrip.json').read_text())
assert len(checks) == 9 and all(check['pass'] for check in checks.values())
target.mkdir(parents=True, exist_ok=True)
for path in (source / 'exports').glob('*.fbx'):
    shutil.copy2(path, target / path.name)
for path in (source / 'textures').glob('*.png'):
    shutil.copy2(path, target / path.name)
roughness = Image.open(source / 'textures/T_ShelterRoughness.png').convert('L')
packed = Image.new('RGBA', roughness.size, (0, 0, 0, 0))
packed.putalpha(ImageOps.invert(roughness))
packed.save(target / 'T_ShelterMetallicSmoothness.png')
print('Prepared nine FBX meshes and textures; import with SandboxShelterArt.Apply.')
