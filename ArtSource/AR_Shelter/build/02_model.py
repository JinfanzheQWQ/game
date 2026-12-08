from pathlib import Path
import bpy,bmesh,math,random,json,sys
from mathutils import Vector
R=Path(__file__).resolve().parents[1];random.seed(27)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
for n in ('REF','HIGH','LOW','EXPORT'):scene.collection.children.link(bpy.data.collections.new(n))
mat=bpy.data.materials.new('M_Shelter');bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Roughness'].default_value=.9
tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(R/'textures/T_ShelterAtlas.png'));mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
ntex=mat.node_tree.nodes.new('ShaderNodeTexImage');ntex.image=bpy.data.images.load(str(R/'textures/T_ShelterNormal.png'));ntex.image.colorspace_settings.name='Non-Color'
nmap=mat.node_tree.nodes.new('ShaderNodeNormalMap');nmap.inputs['Strength'].default_value=.65;mat.node_tree.links.new(ntex.outputs['Color'],nmap.inputs['Color']);mat.node_tree.links.new(nmap.outputs['Normal'],bs.inputs['Normal'])
rtex=mat.node_tree.nodes.new('ShaderNodeTexImage');rtex.image=bpy.data.images.load(str(R/'textures/T_ShelterRoughness.png'));rtex.image.colorspace_settings.name='Non-Color';mat.node_tree.links.new(rtex.outputs['Color'],bs.inputs['Roughness'])

# Common calibrated dimensions, inferred from the perspective concept's triangular form.
W=1.98;D=1.9;H=2.6
verts=[];faces=[];uv=[];smooth_faces=set()
def reset():verts.clear();faces.clear();uv.clear();smooth_faces.clear()
def surface(vs,fs,role='wood',texcoords=None):
 off=len(verts);verts.extend(vs)
 for f in fs:
  faces.append(tuple(off+i for i in f))
  if texcoords: uv.append([texcoords[i] for i in f])
  else:
   # Nonzero UV area for closed cap faces; trims overlap intentionally for repeated materials.
   uv.append([(0.10+(i%2)*.12, .14+(i//2%2)*.12) if role=='wood' else (.15+(i%2)*.1,.65+(i//2%2)*.12) for i in range(len(f))])
def pole(a,b,r=.09,sides=7,role='wood'):
 a,b=Vector(a),Vector(b);axis=(b-a).normalized();u=axis.cross(Vector((0,0,1)))
 if u.length<.01:u=axis.cross(Vector((1,0,0)))
 u.normalize();v=axis.cross(u);vs=[];uvs=[]
 for k in range(3):
  t=k/2;cen=a.lerp(b,t);cen+=u*(.028*math.sin(t*math.pi))
  for j in range(sides):
   angle=j*2*math.pi/sides;rr=r*(1-.13*t)*(1+.05*math.sin(j*4+k))
   vs.append(cen+rr*(u*math.cos(angle)+v*math.sin(angle)));uvs.append((.05+.15*j/sides,.025+.44*t))
 fs=[]
 for k in range(2):
  for j in range(sides):fs.append((k*sides+j,k*sides+(j+1)%sides,(k+1)*sides+(j+1)%sides,(k+1)*sides+j))
 fs += [tuple(reversed(range(sides))),tuple(2*sides+j for j in range(sides))]
 start=len(faces);surface(vs,fs,texcoords=uvs)
 smooth_faces.update(range(start,start+2*sides))
def rope(y,z):
 for wrap in range(3):
  vs=[];uvs=[];steps=14;sides=6
  for i in range(steps):
   a=i*2*math.pi/steps
   for j in range(sides):
    b=j*2*math.pi/sides;r=.23+.039*math.cos(b)
    vs.append((r*math.cos(a),y+(wrap-1)*.076+.039*math.sin(b),z+r*math.sin(a)))
    uvs.append((.54+.4*i/steps,.05+.36*j/sides))
  fs=[]
  for i in range(steps):
   for j in range(sides):fs.append((i*sides+j,((i+1)%steps)*sides+j,((i+1)%steps)*sides+(j+1)%sides,i*sides+(j+1)%sides))
  surface(vs,fs,texcoords=uvs)
def frame(far=False):
 for y in (-D,0,D):
  for side in (-1,1):pole((side*W,y,.07),(-side*.38,y,H+.72),.098,5 if far else 7)
 pole((0,-D-.22,H+.34),(0,D+.22,H+.34),.125,6 if far else 8)
 for side in (-1,1):
  pole((side*1.0,-D-.01,.04),(side*.79,-D-.01,1.66),.09,6)
  if not far:
   for t in (.40,.73):pole((side*W*t,-D,H*(1-t)),(side*W*t,D,H*(1-t)),.055,5)
 if not far:
  for y in (-D,0,D):rope(y,H+.34)
def roof_piece(side,y0,y1,t0,t1,detail=True,lift=0):
 n=6 if detail else 1;rows=3 if detail else 2;vs=[];uvs=[];trimU=.03+(abs(y0*3.1)%1)*.77
 for k in range(rows):
  progress=k/(rows-1);t=t0+(t1-t0)*progress
  for j in range(n+1):
   f=j/n;y=y0+(y1-y0)*f
   wiggle=(.04*math.sin(j*2.1+y0*6+side) if detail and k==rows-1 else 0)
   tt=min(.99,t+wiggle);bulge=.16*math.sin(progress*math.pi*.88) if detail else 0
   x=side*(W*tt+.085+.10*math.sin(f*math.pi)+lift+bulge);z=H*(1-tt)+.1+.07*math.sin(f*math.pi)+lift*.7+bulge*.7
   vs.append((x,y,z));uvs.append((trimU+.16*f,.55+.39*progress))
 N=len(vs);vs += [(x-side*.08,y,z-.08) for x,y,z in vs];uvs += uvs.copy();fs=[]
 for k in range(rows-1):
  for j in range(n):
   q=k*(n+1)+j;fs.append((q,q+1,q+n+2,q+n+1));fs.append((N+q,N+q+n+1,N+q+n+2,N+q+1))
 boundary=list(range(n+1))+[k*(n+1)+n for k in range(1,rows)]+list(range((rows-1)*(n+1)+n-1,(rows-1)*(n+1)-1,-1))+[k*(n+1) for k in range(rows-2,0,-1)]
 for j,q in enumerate(boundary):
  r=boundary[(j+1)%len(boundary)];fs.append((q,N+q,N+r,r))
 surface(vs,fs,'straw',uvs)
 if detail:
  for strand in range(12):
   f=(strand+.4)/12;yy=y0+(y1-y0)*f;wid=random.uniform(.018,.035)
   ta=t0+random.uniform(.015,.08);tb=min(1.035,t1+random.uniform(-.015,.10));tm=ta+(tb-ta)*.52;vv=[]
   for t,w in ((ta,wid*.55),(tm,wid)):
    progress=max(0,min(1,(t-t0)/(t1-t0)));bulge=.16*math.sin(progress*math.pi*.88)
    for sign in (-1,1):
     y=yy+sign*w+math.sin(t*13+strand)*.014
     x=side*(W*t+.085+.10*math.sin(f*math.pi)+lift+.012+bulge)
     z=H*(1-t)+.1+.07*math.sin(f*math.pi)+lift*.7+.012+bulge*.7
     vv.append((x,y,z))
   vv.append((side*(W*tb+.085+.10*math.sin(f*math.pi)+lift+.015),yy+random.uniform(-.035,.035),max(.015,H*(1-tb)+.1+.07*math.sin(f*math.pi)+lift*.7)))
   u=trimU+.16*f;tt=[(u,.56),(u+.005,.56),(u,.76),(u+.005,.76),(u+.0025,.94)]
   ff=[(0,1,3,2),(2,3,4)]
   if side<0:ff=[tuple(reversed(q)) for q in ff]
   surface(vv,ff,'straw',tt)
def ridge_cap():
 vs=[];uvs=[];segments=8
 for y in (-D-.15,D+.15):
  for i in range(segments+1):
   x=-.48+.96*i/segments;z=H+.15+.16*math.cos(x/.48*math.pi/2)
   vs.append((x,y,z));uvs.append((.05+.9*i/segments,.58 if y<0 else .93))
 N=len(vs);vs += [(x,y,z-.05) for x,y,z in vs];uvs += uvs.copy();fs=[]
 for i in range(segments):
  fs.append((i,i+1,segments+2+i,segments+1+i));fs.append((N+i,N+segments+1+i,N+segments+2+i,N+i+1))
  fs.append((i,N+i,N+i+1,i+1));q=segments+1+i;fs.append((q,q+1,N+q+1,N+q))
 fs.extend([(0,segments+1,N+segments+1,N),(segments,N+segments,N+2*segments+1,2*segments+1)])
 surface(vs,fs,'straw',uvs)
def roof(partial=False,far=False):
 for side in (-1,1):
  if not far:
   if not partial:roof_piece(side,-D-.15,D+.15,.015,.985,False,-.10)
   elif side==-1:roof_piece(side,-D-.15,D+.15,.015,.985,False,-.10)
  if far:
   roof_piece(side,-D-.15,D+.15,.02,1.0,False)
  else:
   # Bottom first so upper courses overlap naturally; three reference reed skirts.
   for row in (2,1,0):
    t0=.04+row*.30;t1=min(.97,t0+.40)
    for col in range(5):
     if partial and side==1 and col<3:continue
     y0=-D-.16+col*(2*D+.32)/5+(.057 if row==1 else -.032 if row==0 else 0);y1=y0+(2*D+.32)/5+.025
     roof_piece(side,y0,y1,t0,t1,True,(2-row)*.14)
 if partial and far:
  # far partial uses uncovered near side instead; remove covered half through separate generation below
  pass

def finish(name):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new(name,mesh);bpy.data.collections['LOW'].objects.link(o);mesh.materials.append(mat)
 layer=mesh.uv_layers.new(name='UVMap')
 for i in smooth_faces:mesh.polygons[i].use_smooth=True
 for poly,coords in zip(mesh.polygons,uv):
  area=abs(sum(coords[j][0]*coords[(j+1)%len(coords)][1]-coords[(j+1)%len(coords)][0]*coords[j][1] for j in range(len(coords))))
  if area<.000001:coords=[(.2+.06*math.cos(j*2*math.pi/len(coords)),.2+.06*math.sin(j*2*math.pi/len(coords))) for j in range(len(coords))]
  for i,co in zip(poly.loop_indices,coords):layer.data[i].uv=co
 bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bmesh.ops.triangulate(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update()
 return o
names=[]
for far in (False,True):
 for stage in range(4):
  reset()
  if stage==0:
   # Reserved empty plot is represented by low stakes; delivered materials are overlaid separately in later polish.
   for x,y in [(-W,-D),(W,-D),(-W,D),(W,D)]:pole((x,y,.0),(x,y,.35),.065,5)
  else:
   frame(far)
   if stage>=2:
    if far and stage==2:roof_piece(-1,-D-.15,D+.15,.02,1.0,False)
    else:roof(stage==2,far)
    if stage==3:
     ridge_cap()
     surface([(-1.65,-D,.02),(1.65,-D,.02),(1.65,D,.02),(-1.65,D,.02),(-1.65,-D,.06),(1.65,-D,.06),(1.65,D,.06),(-1.65,D,.06)],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'straw')
     for side in (-1,1):
      vv=[(side*W,-D-.04,.04),(side*.80,-D-.04,.04),(side*.80,-D-.04,1.68)]
      vv += [(x,y+.07,z) for x,y,z in vv]
      surface(vv,[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],'straw',[(.12,.92),(.32,.92),(.32,.55),(.12,.92),(.32,.92),(.32,.55)])
  name=f'Shelter{stage}'+('Far' if far else '');o=finish(name);names.append(name);o.hide_render=True
reset()
for i in range(4):
 x=-.26+(i%2)*.20;z=.12+(i//2)*.18;pole((x,-2.25+(i%2)*.05,z),(x+.025*(i-1),-3.3+(i%2)*.05,z+.012*i),.12,6)
finish('ShelterTimber').hide_render=True;names.append('ShelterTimber')
# Calibration helpers are excluded from export.
ruler=bpy.data.objects.new('REF_3m',None);ruler.empty_display_type='ARROWS';ruler.empty_display_size=3;bpy.data.collections['REF'].objects.link(ruler)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(R/'AR_Shelter_master.blend'))
(R/'review/stats.json').write_text(json.dumps({n:{'triangles':len(bpy.data.objects[n].data.polygons),'dimensions':list(bpy.data.objects[n].dimensions)} for n in names},indent=2))
# Reference and gameplay renders, plus a construction-state lineup.
scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=768;scene.render.resolution_y=768;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('World');scene.world.color=(.35,.35,.35);scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
scene.view_settings.view_transform='AgX'
scene.world.use_nodes=True;bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.64,.58,.47,1);bg.inputs['Strength'].default_value=.5
floorMesh=bpy.data.meshes.new('ReviewGround');floorMesh.from_pydata([(-200,-200,-.03),(200,-200,-.03),(200,200,-.03),(-200,200,-.03)],[],[(0,1,2,3)]);floor=bpy.data.objects.new('ReviewGround',floorMesh);scene.collection.objects.link(floor);fm=bpy.data.materials.new('ReviewGround');fb=next(n for n in fm.node_tree.nodes if n.type=='BSDF_PRINCIPLED');fb.inputs['Base Color'].default_value=(.58,.53,.44,1);fb.inputs['Roughness'].default_value=1;floorMesh.materials.append(fm)

camData=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',camData);scene.collection.objects.link(cam);scene.camera=cam;camData.type='PERSP';camData.lens=60;camData.clip_end=500;camData.ortho_scale=6.8
for name,loc,energy,size in [('Key',(-3,-4,8),1600,4),('Fill',(5,-1,5),450,5)]:
 data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.shape='DISK';data.size=size;o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,1.4))-o.location).to_track_quat('-Z','Y').to_euler()
def render(name,asset,az,el):
 for n in names:bpy.data.objects[n].hide_render=n!=asset
 target=Vector((0,0,1.4));a=math.radians(az);e=math.radians(el);cam.location=target+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*12;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(R/'review/final'/f'{name}.png');bpy.ops.render.render(write_still=True)
for stage in range(4):render(f'stage{stage}',f'Shelter{stage}',40,22)
render('overhead','Shelter3',35,72)
for a in (0,90,180,270):render(f'angle{a}','Shelter3',a,25)

floor.hide_render=True;scene.render.film_transparent=True;render("silhouette","Shelter3",40,12)
