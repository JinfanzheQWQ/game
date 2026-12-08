"""Editable head study from the preserved CC0 MakeHuman body topology.
Source-space morphs stay bounded; shoulders and neck remain connected.
"""
import bpy,bmesh,math,json,sys
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT.parent/'ThirdParty/MakeHuman'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
REV=args[0] if args else 'r01'
bpy.ops.wm.read_factory_settings(use_empty=True)
SC=bpy.context.scene
SC.unit_settings.system='METRIC';SC.unit_settings.scale_length=1
COL=bpy.data.collections.new('STUDY');SC.collection.children.link(COL)
LOOK=bpy.data.collections.new('LOOKDEV');SC.collection.children.link(LOOK)

def linear(c):return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c)
def mat(name,color,rough=.55):
    m=bpy.data.materials.new(name);bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(*linear(color),1);bs.inputs['Roughness'].default_value=rough
    return m
SKIN=mat('Skin_WarmTan',(.61,.39,.255),.52)
bs=next(n for n in SKIN.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
bs.inputs['Specular IOR Level'].default_value=.28;bs.inputs['Roughness'].default_value=.59
bs.inputs['Subsurface Weight'].default_value=.055;bs.inputs['Subsurface Radius'].default_value=(1,.45,.25);bs.inputs['Subsurface Scale'].default_value=.006
att=SKIN.node_tree.nodes.new('ShaderNodeVertexColor');att.layer_name='SkinPigment'
SKIN.node_tree.links.new(att.outputs['Color'],bs.inputs['Base Color'])
EYE=mat('Eye_WarmIvory',(.71,.665,.57),.21)
IRIS=mat('Eye_DarkBrown',(.115,.064,.030),.28)
PUPIL=mat('Eye_Pupil',(.019,.014,.01),.18)
HAIR=mat('Hair_Black',(.060,.055,.049),.58)
next(n for n in HAIR.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Specular IOR Level'].default_value=.25
LEATHER=mat('Hide_Ochre',(.58,.338,.13),.71)
ROPE=mat('Bast_Tie',(.36,.27,.15),.88)

def mesh(name,v,f,m,uvs=None):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    ob=bpy.data.objects.new(name,me);COL.objects.link(ob);me.materials.append(m)
    for p in me.polygons:p.use_smooth=True
    if uvs:
        uv=me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li in p.loop_indices:uv.data[li].uv=uvs[me.loops[li].vertex_index]
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    return ob

def sub(ob,n=1):
    md=ob.modifiers.new('Editable smooth cage','SUBSURF');md.levels=n;md.render_levels=n

def sphere(name,c,r,m,segs=40,rings=24):
    v=[(c[0],c[1],c[2]+r[2])];f=[];uv=[(.5,1)]
    for j in range(1,rings):
        t=math.pi*j/rings
        for i in range(segs):
            p=2*math.pi*i/segs;v.append((c[0]+r[0]*math.sin(t)*math.cos(p),c[1]+r[1]*math.sin(t)*math.sin(p),c[2]+r[2]*math.cos(t)));uv.append((i/segs,1-j/rings))
    bot=len(v);v.append((c[0],c[1],c[2]-r[2]));uv.append((.5,0))
    for i in range(segs):f.append((0,1+i,1+(i+1)%segs))
    for j in range(rings-2):
        for i in range(segs):a=1+j*segs+i;b=1+j*segs+(i+1)%segs;f.append((a,a+segs,b+segs,b))
    for i in range(segs):f.append((bot,1+(rings-2)*segs+(i+1)%segs,1+(rings-2)*segs+i))
    return mesh(name,v,f,m,uv)

# Parse original OBJ geometry and UVs without importing any helper geometry.
v=[];vt=[];groups={};g=''
for line in (SRC/'base.obj').read_text().splitlines():
    s=line.split()
    if not s:continue
    if s[0]=='v':v.append(tuple(map(float,s[1:4])))
    elif s[0]=='vt':vt.append(tuple(map(float,s[1:3])))
    elif s[0]=='g':g=s[1];groups[g]=[]
    elif s[0]=='f':groups[g].append([tuple(int(n)-1 if n else -1 for n in p.split('/')) for p in s[1:]])
a=np.array(v)
for name in ('asian-male-young.target','universal-male-young-averagemuscle-averageweight.target'):
    for line in (SRC/name).read_text().splitlines():
        s=line.split()
        if s and not s[0].startswith('#'):a[int(s[0])]+=np.array(list(map(float,s[1:4])))

def gauss(x,c,w):return math.exp(-((x-c)/w)**2)
def baseline_fit(p):
    x,y,z=p
    # Every region is measured in the unchanged source coordinates. Accumulating
    # offsets separately prevents a nose edit from moving the mouth's mask.
    face=max(0,min(1,(z-.3)/.55))
    eye=gauss(abs(x),.294,.23)*gauss(y,7.02,.20)*face
    dx=math.copysign(1,x or 1)*(abs(x)-.294)*.30*eye
    dy=(y-7.02)*.38*eye
    dz=0.0
    # Whole mouth translation uses a flat lateral mask, then a separate smile.
    mouth_mask=1.0 if abs(x)<.34 else gauss(abs(x),.34,.18)
    dy+=.070*gauss(y,6.31,.23)*mouth_mask*face
    dy+=.036*gauss(abs(x),.23,.15)*gauss(y,6.32,.14)*face
    dy+=.005*math.tanh((6.29-y)/.025)*gauss(y,6.29,.05)*mouth_mask*face
    dy+=.008*gauss(y,6.65,.19)*gauss(x,0,.30)*face
    dx+=x*.10*gauss(y,6.08,.32)*face
    dy-=.060*gauss(y,6.02,.42)*face
    dz+=.060*gauss(x,0,.18)*gauss(y,6.66,.19)*face
    dz+=.038*gauss(x,0,.10)*gauss(y,6.97,.27)*face
    dx+=x*.10*gauss(x,0,.24)*gauss(y,6.66,.18)*face
    dz+=.035*gauss(abs(x),.50,.19)*gauss(y,6.72,.18)*face
    dz-=.028*gauss(abs(x),.45,.20)*gauss(y,6.38,.20)*face
    dz+=.028*gauss(y,5.99,.16)*face
    dz-=.055*gauss(y,6.32,.19)*face
    dx+=x*.20*gauss(y,6.32,.14)*gauss(x,0,.35)*face
    return ((x+dx)*.134,(.20-z-dz)*.132,1.43+(y+dy-5.4)*.136)
sys.path.insert(0,str(ROOT/'build'))
import face_form
def fit(p):return face_form.refine(baseline_fit(p),p)
reference_coords=np.array([baseline_fit(p) for p in a])
coords=np.array([fit(p) for p in a])
faces=[f for f in groups['body'] if max(a[p[0],1] for p in f)>4.3]
used=sorted({p[0] for f in faces for p in f});idx={i:j for j,i in enumerate(used)}
body=mesh('Body_ContinuousBust',[coords[i] for i in used],[[idx[p[0]] for p in f] for f in faces],SKIN)
uv=body.data.uv_layers.new(name='UVMap')
for p,original in zip(body.data.polygons,faces):
    for li,ref in zip(p.loop_indices,original):uv.data[li].uv=vt[ref[1]]
# Bind the reviewed pigment to the baseline surface. Sculpting the mouth/lids
# now moves the corresponding pigment with the topology, rather than sliding
# the head through a fixed front-facing image projector.
paint_uv=body.data.uv_layers.new(name='FacePigmentLayout')
for p in body.data.polygons:
    for li in p.loop_indices:
        base=reference_coords[used[body.data.loops[li].vertex_index]]
        paint_uv.data[li].uv=(base[0]/.36+.5,(base[2]-1.63)/.36+.5)
# Pigment carried over face, ears, neck and shoulders, with restrained lip/cheek tone.
col=body.data.color_attributes.new(name='SkinPigment',type='FLOAT_COLOR',domain='POINT')
for i,src_idx in enumerate(used):
    x,y,z=a[src_idx];front=max(0,min(1,(z-.55)/.45))
    c=np.array([.560,.346,.225])
    cheek=gauss(abs(x),.45,.21)*gauss(y,6.78,.24)*front
    nose=gauss(x,0,.16)*gauss(y,6.72,.15)*front
    c+=(np.array([.065,-.012,-.013])*(cheek*.78+nose*.80))
    lip=gauss(x,0,.30)**2*gauss(y,6.325,.100)**2*front
    c=c*(1-lip*.73)+np.array([.49,.258,.195])*lip*.73
    col.data[i].color=(*linear(tuple(c)),1)
# Bisect gives an intentionally flat bust bottom. No neck/shoulder joins.
bm=bmesh.new();bm.from_mesh(body.data)
bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-6,plane_co=(0,0,1.305),plane_no=(0,0,1),clear_inner=True,clear_outer=False)
bound=[e for e in bm.edges if e.is_boundary and all(abs(v.co.z-1.305)<1e-4 for v in e.verts)]
if bound:bmesh.ops.holes_fill(bm,edges=bound,sides=0)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(body.data);bm.free();sub(body,1)

# Eye centres come from anatomical joint helpers; render only eyeballs.
centres={}
for sign,label in ((1,'L'),(-1,'R')):
    ids=sorted({p[0] for f in groups['joint-'+label.lower()+'-eye'] for p in f})
    c=Vector(fit(a[ids].mean(0)));centres[label]=list(c)
    # One continuous eye surface: iris/pupil are material regions, no coplanar caps.
    n=48
    angles=[0,.05,.11,.16,.24,.31,.38,.46]+[.55+i*(math.pi-.55)/24 for i in range(1,25)]
    ev=[];ef=[];euv=[];emi=[]
    forward=Vector((0,-1,-.095)).normalized();up=Vector((0,-.095,1)).normalized();right=Vector((1,0,0))
    ev.append(tuple(c+forward*.0198));euv.append((.5,1))
    for j,t in enumerate(angles[1:-1]):
        for k in range(n):
            ph=2*math.pi*k/n
            q=c+forward*(.0198*math.cos(t))+right*(.0244*math.sin(t)*math.cos(ph))+up*(.021*math.sin(t)*math.sin(ph))
            ev.append(tuple(q));euv.append((k/n,1-t/math.pi))
    pole=len(ev);ev.append(tuple(c-forward*.0198));euv.append((.5,0))
    for k in range(n):ef.append((0,1+k,1+(k+1)%n));emi.append(2)
    for j in range(len(angles)-3):
        for k in range(n):
            a0=1+j*n+k;a1=1+j*n+(k+1)%n
            ef.append((a0,a0+n,a1+n,a1));emi.append(2 if angles[j+2]<=.16 else 1 if angles[j+2]<=.46 else 0)
    for k in range(n):ef.append((pole,pole-n+(k+1)%n,pole-n+k));emi.append(0)
    eye=mesh('Eye_'+label,ev,ef,EYE,euv);eye.data.materials.append(IRIS);eye.data.materials.append(PUPIL)
    for p,index in zip(eye.data.polygons,emi):p.material_index=index

bpy.context.view_layer.update()
ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
bvh=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[list(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
# Brows use a softly tapered coverage field and fine local fibers.
BROW=mat('Brow_SoftBlack',(.095,.070,.050),.76)
nt=BROW.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
tc=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['UV'],sep.inputs[0])
ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.0;ramp.color_ramp.elements[0].color=(0,0,0,1);ramp.color_ramp.elements[1].position=.20;ramp.color_ramp.elements[1].color=(1,1,1,1)
e=ramp.color_ramp.elements.new(.78);e.color=(1,1,1,1);e=ramp.color_ramp.elements.new(1);e.color=(0,0,0,1)
nt.links.new(sep.outputs['Y'],ramp.inputs[0])
brow_tex=nt.nodes.new('ShaderNodeTexImage');brow_tex.image=bpy.data.images.load(str(ROOT/'textures/T_Brow_Fibers.png'));brow_tex.image.pack()
nt.links.new(tc.outputs['UV'],brow_tex.inputs['Vector'])
bs.inputs['Base Color'].default_value=(*linear((.060,.045,.032)),1);bs.inputs['Specular IOR Level'].default_value=.13
coverage=nt.nodes.new('ShaderNodeMath');coverage.operation='MULTIPLY';coverage.inputs[1].default_value=1.35;coverage.use_clamp=True
nt.links.new(brow_tex.outputs['Alpha'],coverage.inputs[0]);nt.links.new(coverage.outputs[0],bs.inputs['Alpha'])
# Thin tapered brows follow the actual brow/forehead surface.
for sign,label in ((1,'L'),(-1,'R')):
    vs=[];fs=[];uvs=[]
    for j in range(25):
        t=j/24;xx=sign*(.017+.061*t);zz=1.43+(7.19-5.4)*.136+.0015*math.sin(math.pi*t)-.002*t*t
        half=.0080*(.82+.18*math.sin(math.pi*t))*max(.12,min(1,(1.02-t)/.19))
        for k in range(5):
            z=zz+(k/4*2-1)*half
            hit=bvh.ray_cast(Vector((xx,-.5,z)),Vector((0,1,0)))[0]
            if hit is None:raise RuntimeError('Brow missed head')
            vs.append((xx,hit.y-.0007-.0007*math.sin(math.pi*k/4),z));uvs.append((t,k/4))
    for j in range(24):
        for k in range(4):i=j*5+k;fs.append((i,i+1,i+6,i+5))
    brow=mesh('Brow_'+label,vs,fs,BROW,uvs)
    sub(brow,1)

# Lookdev; lights frozen for every subsequent revision.
W=bpy.data.worlds.new('NeutralReview');SC.world=W
bg=next(n for n in W.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.36,.36,.36,1);bg.inputs[1].default_value=.6
for name,loc,power,size in [('Key',(-1.8,-2.5,3.6),240,2),('Fill',(1.6,-1.5,2.2),90,2),('Rim',(1.0,1.4,2.5),180,1.4)]:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size
    ob=bpy.data.objects.new(name,d);LOOK.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector((0,0,1.6))-ob.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam'));LOOK.objects.link(cam);SC.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=.59
SC.render.engine='CYCLES';SC.cycles.samples=32;SC.cycles.use_denoising=True
SC.render.resolution_x=720;SC.render.resolution_y=800;SC.render.resolution_percentage=100
SC.render.image_settings.file_format='PNG';SC.render.image_settings.color_mode='RGBA';SC.render.film_transparent=True;SC.view_settings.view_transform='AgX';SC.view_settings.exposure=-.30
SC.render.threads_mode='FIXED';SC.render.threads=6

# Optional second-stage masses are authored in a separate source file.
if '--hair' in args:
    sys.path.insert(0,str(ROOT/'build'));import hair_garment
    hair_garment.build(globals())
    import surface_finish
    surface_finish.apply(globals())

# A flat diagnostic bust cut, after smoothing, prevents wavy presentation edges.
for ob in (body,bpy.data.objects.get('Garment_HideShoulders')):
    if ob is None:continue
    bpy.context.view_layer.update()
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
    ob.modifiers.clear();ob.data=me
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-6,plane_co=(0,0,1.330),plane_no=(0,0,1),clear_inner=True)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=1e-5)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()

def shoot(name,az=0,el=2,target=(0,-.01,1.563),scale=.59):
    az=math.radians(az);el=math.radians(el);t=Vector(target)
    cam.location=t+Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*4
    cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
    SC.render.filepath=str(ROOT/'review'/REV/f'{name}.png');bpy.ops.render.render(write_still=True)
(ROOT/'review'/REV).mkdir(parents=True,exist_ok=True)
shoot('threequarter',-22,3)
if '--quick' not in args:
    for name,az,el in [('front',0,0),('side',90,0),('back',180,0),('below',-28,-15),('overhead',25,72)]:shoot(name,az,el)
    clay=mat('ReviewClay',(.55,.55,.55),.8);SC.view_layers[0].material_override=clay;shoot('clay',-22,3);SC.view_layers[0].material_override=None
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/f'HeadStudy_{REV}.blend'))
json.dump({'revision':REV,'eye_centres':centres,'body_base_vertices':len(body.data.vertices),'body_base_faces':len(body.data.polygons),'view_camera':'fixed orthographic','scope':'static head-and-shoulder study; no rig or engine export'},open(ROOT/'review'/REV/'build.json','w'),indent=2)
print('STUDY_DONE',REV)
