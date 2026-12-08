"""Build optimized woodland meshes from oak-resource-kit-002.
Run paint_woodland_atlas.py first. All assets share one portable image material.
This script owns a fresh headless scene; never run against unsaved user work.
"""
import bpy
import bmesh
import math
import sys
import json
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'ArtSource/Woodland'
EXPORT = ROOT / 'ArtSource/Woodland/CandidateExport'
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
image = bpy.data.images.load(str(EXPORT / 'T_WoodlandPalette.png'))
material = bpy.data.materials.new('M_Woodland')
shader = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
shader.inputs['Roughness'].default_value = .95
texture = material.node_tree.nodes.new('ShaderNodeTexImage')
texture.image = image
material.node_tree.links.new(texture.outputs['Color'], shader.inputs['Base Color'])


class WoodlandMesh:
    def __init__(self, name):
        self.name, self.vertices, self.faces, self.uvs, self.smooth = name, [], [], [], []

    def vertex(self, position):
        self.vertices.append(tuple(position))
        return len(self.vertices) - 1

    def face(self, indices, uvs, smooth=False):
        self.faces.append(indices)
        self.uvs.append(uvs)
        self.smooth.append(smooth)

    def branch(self, points, radii, segments=8, cut=False):
        rings = []
        for j, (point, radius) in enumerate(zip(points, radii)):
            tangent = Vector(points[min(j + 1, len(points)-1)]) - Vector(points[max(0, j-1)])
            rotation = tangent.to_track_quat('Z', 'Y')
            rings.append([self.vertex(Vector(point) + rotation @ Vector((
                radius * (1 + .10 * math.cos(3*a+j*.6)) * math.cos(a),
                radius * (1 + .10 * math.cos(3*a+j*.6)) * math.sin(a), 0)))
                for a in [i * math.tau / segments for i in range(segments)]])
        for j in range(len(rings)-1):
            for i in range(segments):
                k = (i+1) % segments
                u0, u1 = .018 + .46*i/segments, .018 + .46*(i+1)/segments
                v0, v1 = .025 + .45*j/(len(rings)-1), .025 + .45*(j+1)/(len(rings)-1)
                self.face((rings[j][i], rings[j][k], rings[j+1][k], rings[j+1][i]),
                          ((u0,v0),(u1,v0),(u1,v1),(u0,v1)),True)
        for j in (0,len(rings)-1):
            center = self.vertex(points[j])
            for i in range(segments):
                k = (i+1)%segments
                angles = (i*math.tau/segments, (i+1)*math.tau/segments)
                uv = [( .75+.225*math.cos(a), .25+.225*math.sin(a)) for a in angles]
                self.face((center, rings[j][i], rings[j][k]), ((.75,.25),*uv))

    def crown(self, position, scale, segments=12, bands=6, phase=0):
        bottom = self.vertex(Vector(position) - Vector((0,0,scale[2])))
        rings = []
        for j in range(1,bands):
            latitude = -math.pi/2 + math.pi*j/bands
            ring = []
            for i in range(segments):
                angle = math.tau*i/segments
                scallop = 1 + .085*math.sin(angle*3+phase)*math.cos(latitude) + .045*math.cos(angle*5+latitude*3)
                ring.append(self.vertex(Vector(position) + Vector((
                    math.cos(latitude)*math.cos(angle)*scale[0]*scallop,
                    math.cos(latitude)*math.sin(angle)*scale[1]*scallop,
                    math.sin(latitude)*scale[2]*(1+.045*math.cos(angle*4+phase))))))
            rings.append(ring)
        top = self.vertex(Vector(position) + Vector((0,0,scale[2])))
        # Each island uses foliage half of atlas; leave gutters at both tile boundaries.
        def uv(i,j): return (.02+.96*i/segments, .53+.41*j/bands)
        for i in range(segments):
            k=(i+1)%segments
            self.face((bottom,rings[0][k],rings[0][i]), (uv(i+.5,0),uv(i+1,1),uv(i,1)),True)
            for j in range(len(rings)-1):
                self.face((rings[j][i],rings[j][k],rings[j+1][k],rings[j+1][i]),
                          (uv(i,j+1),uv(i+1,j+1),uv(i+1,j+2),uv(i,j+2)),True)
            self.face((rings[-1][i],rings[-1][k],top), (uv(i,bands-1),uv(i+1,bands-1),uv(i+.5,bands)),True)

    def leaf(self, position, normal, pigment):
        rotation=Vector(normal).to_track_quat('Z','Y')
        # Closed low-poly oak-leaf plate. Its center intersects the supporting
        # crown; the lobed perimeter contributes to the silhouette at close range.
        contour=[(-.055,-.24),(-.13,-.17),(-.09,-.08),(-.17,-.01),(-.10,.08),(-.12,.17),
                 (0,.30),(.12,.17),(.10,.08),(.17,-.01),(.09,-.08),(.13,-.17),(.055,-.24)]
        ring=[self.vertex(Vector(position)+rotation@Vector((x,y,-.02))) for x,y in contour]
        top=self.vertex(Vector(position)+rotation@Vector((0,0,.055)))
        bottom=self.vertex(Vector(position)+rotation@Vector((0,0,-.075)))
        for i in range(len(ring)):
            k=(i+1)%len(ring)
            x0,y0=contour[i];x1,y1=contour[k]
            u0,u1=pigment+x0*.12,pigment+x1*.12
            self.face((top,ring[i],ring[k]),((pigment,.984),(u0,.977+y0*.018),(u1,.977+y1*.018)),True)
            self.face((bottom,ring[k],ring[i]),((pigment,.99),(u1,.977+y1*.018),(u0,.977+y0*.018)),True)

    def finish(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        uv = mesh.uv_layers.new(name='WoodlandAtlas')
        for polygon, coordinates, smooth in zip(mesh.polygons,self.uvs,self.smooth):
            polygon.use_smooth = smooth
            for loop, coord in zip(polygon.loop_indices, coordinates): uv.data[loop].uv=coord
        bm=bmesh.new();bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        minimum=min(v.co.z for v in bm.verts)
        for v in bm.verts:v.co.z-=minimum
        bm.to_mesh(mesh);bm.free()
        obj=bpy.data.objects.new(self.name,mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(material)
        return obj


CROWNS = [
    ((-1.03,-.10,2.75),(.80,.71,.65)),
    ((.88,.24,3.12),(.91,.78,.74)),
    ((-.46,.68,3.60),(.92,.79,.73)),
    ((-.19,-.52,3.47),(.92,.79,.76)),
    ((-.15,.04,4.08),(.85,.77,.71)),
    ((-.83,.35,3.51),(.72,.66,.68)),
    ((.74,-.44,3.42),(.76,.70,.66)),
    ((-.68,-.52,2.23),(.51,.46,.48)),
    ((.65,.58,2.45),(.54,.49,.48)),
]


def tree(name, far=False):
    asset=WoodlandMesh(name)
    asset.branch([(0,0,0),(-.13,.04,.65),(.10,0,1.45),(-.09,.03,2.30),(-.18,.04,3.60)],
                 [.34,.23,.19,.135,.035],segments=6 if far else 10)
    if not far:
        for i in range(5):
            a=i*math.tau/5+.2
            asset.branch([(0,0,.24),(.31*math.cos(a),.31*math.sin(a),.12),(.51*math.cos(a),.51*math.sin(a),.055)],
                         [.14,.10,.045],segments=6)
    for i,(point,scale) in enumerate(CROWNS):
        if not far:
            p=Vector(point)
            asset.branch([(.02,0,1.35+i*.10),tuple(p*.55+Vector((0,0,.53))),tuple(p)],
                         [.10,.072,.025],segments=6)
        asset.crown(point,scale,segments=6 if far else 12,bands=3 if far else 6,phase=i*.91)
        if not far:
            for j in range(4):
                a=j*math.tau/4+i*.89
                normal=Vector((.84*math.cos(a),.84*math.sin(a),.54))
                pos=Vector(point)+Vector((normal.x*scale[0],normal.y*scale[1],normal.z*scale[2]))*.96
                asset.leaf(pos,normal,.22+.13*((i+j)%5))
    return asset.finish()


def stump():
    asset=WoodlandMesh('Stump')
    asset.branch([(0,0,0),(-.07,.02,.16),(-.10,.03,.43)],[.34,.28,.24],segments=12,cut=True)
    for i in range(5):
        a=i*math.tau/5+.2
        asset.branch([(0,0,.22),(.31*math.cos(a),.31*math.sin(a),.12),(.51*math.cos(a),.51*math.sin(a),.055)],
                     [.14,.10,.045],segments=6)
    return asset.finish()


def timber():
    asset=WoodlandMesh('Timber')
    for x,y,z in [(-.185,0,.19),(.185,.10,.19),(0,.045,.505)]:
        asset.branch([(x,y-.58,z),(x+.025,y,z+.015),(x,y+.58,z)], [.19,.195,.18],segments=10,cut=True)
    return asset.finish()


assets=[tree('Oak'),tree('OakFar',True),stump(),timber()]
scene=bpy.context.scene
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Woodland.blend'))
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-asset-qa/scripts')
import qa_check
reports={o.name:qa_check.run(objects=[o.name],profile='game') for o in assets}
(OUT/'geometry-qa.json').write_text(json.dumps(reports,indent=2,default=str))
print('QA',[(n,r.get('pass')) for n,r in reports.items()])
if not all(r.get('pass') for r in reports.values()): raise RuntimeError('Asset QA failed; export blocked')
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-game-optimization/scripts')
import mesh_stats
(OUT/'mobile-budget.json').write_text(json.dumps(mesh_stats.run(objects=[o.name for o in assets],budget='mobile'),indent=2,default=str))
sys.path.insert(0,'/Users/jinfanzhej/.codex/skills/blender-export-pipelines/scripts')
import export_asset
for obj in assets:
    print('EXPORT',obj.name,export_asset.run(preset='unity',objects=[obj.name],out=str(EXPORT/(obj.name+'.fbx')),no_anim=True))
import review_shots
for mode in ('material','wire'):
    print(review_shots.run(objects=['Oak'],out=str(OUT/('oak-'+mode+'.png')),mode=mode,res=384))
print(review_shots.run(objects=['Stump','Timber'],out=str(OUT/'harvest-material.png'),mode='material',res=384))
