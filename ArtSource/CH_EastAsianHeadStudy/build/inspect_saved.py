"""Reopen and inventory the packed study without modifying its source."""
import bpy, sys, json
from pathlib import Path
from mathutils import Vector

root=Path(__file__).resolve().parents[1]
revision=sys.argv[sys.argv.index('--')+1]
source=root/f'HeadStudy_{revision}.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
bpy.context.view_layer.update()
objects=[o for o in bpy.data.collections['STUDY'].objects if o.type=='MESH']
points=[o.matrix_world @ Vector(p) for o in objects for p in o.bound_box]
lo=[min(p[i] for p in points) for i in range(3)]
hi=[max(p[i] for p in points) for i in range(3)]
report={'source_bytes':source.stat().st_size,'bounds_min_m':lo,'bounds_max_m':hi,
        'dimensions_m':[hi[i]-lo[i] for i in range(3)],
        'object_dimensions_m':{o.name:list(o.dimensions) for o in objects},
        'textures':{im.name:{'size':list(im.size),'packed':bool(im.packed_file)}
                    for im in bpy.data.images if im.source=='FILE'}}
(root/'review'/revision/'saved-source.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report))
