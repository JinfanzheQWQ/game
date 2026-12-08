"""Export the user-accepted revision, preserving source meshes and axis witnesses."""
from pathlib import Path
import bpy, sys, json, hashlib
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'AR_Shelter_delivery.blend'))
sys.path.insert(0, '/Users/jinfanzhej/.codex/skills/blender-export-pipelines/scripts')
import export_asset

qa = json.loads((ROOT / 'review/geometry-qa.json').read_text())
assert all(record['pass'] for record in qa.values()), 'Geometry review failed'
manifest = {
    'status': 'Revised texture accepted by user on 2026-12-07; engine verification separate',
    'source': 'AR_Shelter_delivery.blend',
    'sourceSha256': hashlib.sha256((ROOT / 'AR_Shelter_delivery.blend').read_bytes()).hexdigest(),
    'units': 'metres', 'sourceFront': '-Y', 'sourceUp': 'Z',
    'material': 'URP Lit, double sided straw fibres, one shared atlas, instancing',
    'textures': {'albedo': 1024, 'normal': 512, 'roughness': 512},
    'acceptedWarnings': ['Shared trim UVs overlap intentionally', 'Straw fibre cards are open and double sided', 'Plot stakes are separate grounded objects'],
    'meshes': {}
}
for obj in list(bpy.data.collections['LOW'].objects):
    if obj.type != 'MESH':
        continue
    name = obj.name
    manifest['meshes'][name] = {
        'triangles': sum(len(p.vertices) - 2 for p in obj.data.polygons),
        'size': list(obj.dimensions), 'vertices': len(obj.data.vertices), 'file': name + '.fbx'
    }
    # Empty children allow Unity to verify the actual import convention instead of guessing.
    markers = []
    for label, position in [('FrontAxis', (0, -1, 0)), ('UpAxis', (0, 0, 1))]:
        marker = bpy.data.objects.new(label, None)
        bpy.context.scene.collection.objects.link(marker)
        marker.parent = obj
        marker.location = position
        markers.append(marker)
    result = export_asset.run(preset='unity', objects=[name], out=str(ROOT / 'exports' / (name + '.fbx')), no_anim=True)
    assert result['ok'], result
    for marker in markers:
        bpy.data.objects.remove(marker, do_unlink=True)

checks = {}
for name, expected in manifest['meshes'].items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(ROOT / 'exports' / (name + '.fbx')))
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    assert len(objects) == 1
    obj = objects[0]
    points = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
    size = [max(v[i] for v in points) - min(v[i] for v in points) for i in range(3)]
    triangles = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    assert triangles == expected['triangles']
    assert all(abs(size[i] - expected['size'][i]) < .001 for i in range(3)), (name, size)
    assert len(obj.data.materials) == 1 and len(obj.data.uv_layers) == 1
    front = bpy.data.objects['FrontAxis'].matrix_world.translation - obj.matrix_world.translation
    up = bpy.data.objects['UpAxis'].matrix_world.translation - obj.matrix_world.translation
    assert (front - Vector((0, -1, 0))).length < .001 and (up - Vector((0, 0, 1))).length < .001
    checks[name] = {'pass': True, 'size': size, 'triangles': triangles, 'front': list(front), 'up': list(up)}
(ROOT / 'exports/asset-manifest.json').write_text(json.dumps(manifest, indent=2))
(ROOT / 'review/roundtrip.json').write_text(json.dumps(checks, indent=2))
print('Shelter: nine FBX roundtrips passed, including axis witnesses.')
