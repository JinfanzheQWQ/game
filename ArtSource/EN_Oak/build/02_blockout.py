"""Reference-measured crown layout, unified curved woody structure. No texture details."""
from pathlib import Path
import sys,math,json
import bpy,bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
import helpers as h
ROOT=Path(__file__).resolve().parents[1]
h.open_master(str(ROOT/'EN_Oak_master.blend'))
h.OWNER_TAG='phase:02_blockout';h.clear_owned()
# Coordinates are measured screen-space composition of concept crop; depth is inferred.
# Map 1020 image pixels to inferred 4.5 m; y depth correction preserves projected z.
S=4.5/1020
E=math.radians(15)
def point(x,y,depth=0):return ((x-480)*S,depth,((1055-y)*S-depth*math.sin(E))/math.cos(E))
parts=[]
def tube(name,pixels,radii):
    p=[point(*p) for p in pixels]
    ob=h.curve_tube('EN_Oak_'+name,p,1,collection='HIGH',resolution=10,bevel_res=3)
    for node,r in zip(ob.data.splines[0].points,radii):node.radius=r
    parts.append(ob)
# Smooth S curve with an actual flare. Low fork leaves open windows under foliage.
tube('Trunk',[(480,1055,0),(455,980,0),(470,870,0),(520,750,0),(535,650,0),(490,540,.03),(438,425,.04),(460,255,.15)], [.37,.29,.26,.23,.22,.18,.12,.025])
tube('Left',[(512,720,0),(410,665,.03),(345,615,.06),(285,555,.08)], [.18,.13,.09,.025])
tube('Right',[(525,655,0),(625,608,.10),(703,550,.14),(738,450,.12)], [.17,.13,.09,.025])
tube('FarRight',[(635,607,.1),(726,594,.18),(807,550,.2)], [.095,.07,.018])
tube('UpperLeft',[(486,537,.03),(387,475,.12),(305,450,.20),(200,405,.25)], [.12,.10,.08,.025])
tube('HighRight',[(480,511,.10),(590,459,.18),(685,376,.30),(837,327,.30)], [.13,.105,.07,.025])
for i,(x,y,dep) in enumerate([(313,1035,-.05),(625,1025,.07),(470,1056,-.45),(540,1020,.45),(380,995,.28)]):
    tube('Root'+str(i),[(480,970,0),((480+x)/2,(990+y)/2,dep*.45),(x,y,dep)], [.25,.17,.025])
bpy.context.view_layer.update()
wood=h.join_meshes('EN_Oak_Wood_Blockout',parts,collection='LOW')
for ob in parts:bpy.data.objects.remove(ob,do_unlink=True)
h.remesh_voxel(wood,.028)
h.apply_all_modifiers(wood)
smooth=wood.modifiers.new('ContinuousBranchTransitions','SMOOTH');smooth.factor=1.1;smooth.iterations=4;h.apply_all_modifiers(wood)
# Flatten root contact without moving all other parts.
minimum=min(v.co.z for v in wood.data.vertices)
for v in wood.data.vertices:v.co.z=max(0,v.co.z-minimum*.8)
for p in wood.data.polygons:p.use_smooth=True
# Crown masses traced from the concept crop; each retains a distinct role/scale.
CROWNS=[('Top',475,205,.24,200,175,.78),('UpperLeft',355,235,.10,138,132,.72),
 ('Front',396,345,-.25,183,135,.75),('LeftWing',178,423,.12,154,136,.64),
 ('RightWing',821,337,.26,177,150,.74),('RightFront',667,438,-.30,148,132,.64),
 ('LowLeft',306,566,-.02,120,99,.48),('LowRight',790,556,.22,92,85,.43)]
for i,(name,x,y,depth,rx,rz,ry) in enumerate(CROWNS):
    ob=h.sphere('EN_Oak_'+name+'_Blockout',1,location=point(x,y,depth),u=20,v=12,scale=(rx*S,ry,rz*S/math.cos(E)))
    # Gentle grouped lobes break a perfect ellipsoid; no surface micro-noise.
    for v in ob.data.vertices:
        a=math.atan2(v.co.y/ry,v.co.x/(rx*S));v.co*=1+.038*math.sin(5*a+i*.67)
        if name=='Top':
            height=v.co.z/(rz*S/math.cos(E))
            v.co.x*=1.10-.53*max(0,height)
            v.co.y*=1.02-.18*max(0,height)
    for p in ob.data.polygons:p.use_smooth=True
clay=bpy.data.materials.get('M_OakBlockoutClay') or bpy.data.materials.new('M_OakBlockoutClay')
clay.diffuse_color=(.42,.42,.42,1)
for ob in bpy.data.collections['LOW'].objects:
    if ob.type=='MESH':ob.data.materials.clear();ob.data.materials.append(clay)
h.save_master(str(ROOT/'EN_Oak_master.blend'))
(ROOT/'build/crown-layout.json').write_text(json.dumps(CROWNS,indent=2))
print('Built reference-aligned blockout; no export or material approval.')
