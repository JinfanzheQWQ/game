from pathlib import Path
import bpy,bmesh,math,random,json,sys
from mathutils import Vector
R=Path(__file__).resolve().parents[1];random.seed(27)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
for n in ('REF','HIGH','LOW','EXPORT'):scene.collection.children.link(bpy.data.collections.new(n))
mat=bpy.data.materials.new('M_Shelter');bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Roughness'].default_value=.9
tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(str(R/'textures/T_ShelterAtlas.png'));mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
# Common calibrated dimensions, inferred from the perspective concept's triangular form.
W=1.88;D=1.75;H=2.85
verts=[];faces=[];uv=[]
def reset():verts.clear();faces.clear();uv.clear()
def surface(vs,fs,role='wood',texcoords=None):
 off=len(verts);verts.extend(vs)
 for f in fs:
  faces.append(tuple(off+i for i in f))
  if texcoords: uv.append([texcoords[i] for i in f])
  else:
   # Nonzero UV area for closed cap faces; trims overlap intentionally for repeated materials.
   uv.append([(0.10+(i%2)*.12, .14+(i//2%2)*.12) if role=='wood' else (.15+(i%2)*.1,.65+(i//2%2)*.12) for i in range(len(f))])
def pole(a,b,r=.09,sides=7):
 a,b=Vector(a),Vector(b);axis=(b-a).normalized();u=axis.cross(Vector((0,0,1)))
 if u.length<.01:u=axis.cross(Vector((1,0,0)))
 u.normalize();v=axis.cross(u);vs=[];uvs=[]
 for k in range(3):
  t=k/2;cen=a.lerp(b,t);cen+=u*(.028*math.sin(t*math.pi))
  for j in range(sides):
   angle=j*2*math.pi/sides;rr=r*(1-.13*t)*(1+.05*math.sin(j*4+k))
   vs.append(cen+rr*(u*math.cos(angle)+v*math.sin(angle)));uvs.append((.08+.8*j/sides,.05+.39*t))
 fs=[]
 for k in range(2):
  for j in range(sides):fs.append((k*sides+j,k*sides+(j+1)%sides,(k+1)*sides+(j+1)%sides,(k+1)*sides+j))
 fs += [tuple(reversed(range(sides))),tuple(2*sides+j for j in range(sides))]
 surface(vs,fs,texcoords=uvs)
def rope(y,z):
 # Thick crossed bindings meet the ridgepole; tiny strands handled by the trim map.
 pole((-.22,y-.10,z-.10),(.22,y+.10,z+.10),.048,5)
 pole((-.22,y+.10,z-.10),(.22,y-.10,z+.10),.048,5)
def frame(far=False):
 for y in (-D,0,D):
  for side in (-1,1):pole((side*W,y,.07),(-side*.15,y,H+.24),.098,5 if far else 7)
 pole((0,-D-.22,H),(0,D+.22,H),.125,6 if far else 8)
 for side in (-1,1):
  pole((side*1.0,-D-.01,.04),(side*.79,-D-.01,1.66),.09,6)
  if not far:
   for t in (.40,.73):pole((side*W*t,-D,H*(1-t)),(side*W*t,D,H*(1-t)),.055,5)
 if not far:
  for y in (-D,0,D):rope(y,H)
def roof_piece(side,y0,y1,t0,t1,detail=True,lift=0):
 # Closed tapered reed bundle. The top surface gently bulges; bottom serration contributes to silhouette.
 n=4 if detail else 1;vs=[];uvs=[]
 for k,t in enumerate((t0,t1)):
  for j in range(n+1):
   f=j/n;y=y0+(y1-y0)*f
   wiggle=(.025*math.sin(j*2.1+y0*6+side) if detail and k else 0)
   tt=min(.99,t+wiggle)
   x=side*(W*tt+.085+.10*math.sin(f*math.pi)+lift);z=H*(1-tt)+.1+.07*math.sin(f*math.pi)+lift*.7
   vs.append((x,y,z));uvs.append((.03+.90*f,.55+.39*k))
 # thickness is visible at reed ends, avoids single-sided roof holes.
 N=len(vs);vs += [(x-side*.09,y,z-.09) for x,y,z in vs]
 uvs += uvs.copy();fs=[]
 for j in range(n):
  fs.append((j,j+1,n+2+j,n+1+j));fs.append((N+j,N+n+1+j,N+n+2+j,N+j+1))
  fs.append((j,N+j,N+j+1,j+1));k=n+1+j;fs.append((k,k+1,N+k+1,N+k))
 fs.extend([(0,n+1,N+n+1,N),(n,N+n,N+2*n+1,2*n+1)])
 surface(vs,fs,'straw',uvs)
def roof(partial=False,far=False):
 for side in (-1,1):
  if far:
   roof_piece(side,-D-.15,D+.15,.02,1.0,False)
  else:
   # Bottom first so upper courses overlap naturally; three reference reed skirts.
   for row in (2,1,0):
    t0=.04+row*.30;t1=min(.97,t0+.40)
    for col in range(7):
     if partial and side==1 and col<4:continue
     y0=-D-.16+col*(2*D+.32)/7;y1=y0+(2*D+.32)/7+.025
     roof_piece(side,y0,y1,t0,t1,True,(2-row)*.12)
 if partial and far:
  # far partial uses uncovered near side instead; remove covered half through separate generation below
  pass

def finish(name):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();o=bpy.data.objects.new(name,mesh);bpy.data.collections['LOW'].objects.link(o);mesh.materials.append(mat)
 layer=mesh.uv_layers.new(name='UVMap')
 for poly,coords in zip(mesh.polygons,uv):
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
  name=f'Shelter{stage}'+('Far' if far else '');o=finish(name);names.append(name);o.hide_render=True
reset()
for i in range(4):
 x=-.38+(i%2)*.3;z=.12+(i//2)*.22;pole((x,-2.25,z),(x,-3.3,z),.12,6)
finish('ShelterTimber').hide_render=True;names.append('ShelterTimber')
# Calibration helpers are excluded from export.
ruler=bpy.data.objects.new('REF_3m',None);ruler.empty_display_type='ARROWS';ruler.empty_display_size=3;bpy.data.collections['REF'].objects.link(ruler)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(R/'AR_Shelter_master.blend'))
(R/'review/stats.json').write_text(json.dumps({n:{'triangles':len(bpy.data.objects[n].data.polygons),'dimensions':list(bpy.data.objects[n].dimensions)} for n in names},indent=2))
# Reference and gameplay renders, plus a construction-state lineup.
scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=768;scene.render.resolution_y=768;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('World');scene.world.color=(.7,.7,.7);scene.render.image_settings.file_format='PNG';scene.render.film_transparent=True
scene.view_settings.view_transform='Standard'
camData=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',camData);scene.collection.objects.link(cam);scene.camera=cam;camData.type='ORTHO';camData.ortho_scale=6.8
for name,loc,energy,size in [('Key',(-3,-4,8),1100,5),('Fill',(5,-1,5),600,5)]:
 data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.shape='DISK';data.size=size;o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,1.4))-o.location).to_track_quat('-Z','Y').to_euler()
def render(name,asset,az,el):
 for n in names:bpy.data.objects[n].hide_render=n!=asset
 target=Vector((0,0,1.4));a=math.radians(az);e=math.radians(el);cam.location=target+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*12;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(R/'review/final'/f'{name}.png');bpy.ops.render.render(write_still=True)
for stage in range(4):render(f'stage{stage}',f'Shelter{stage}',30,12)
render('overhead','Shelter3',35,72)
for a in (0,90,180,270):render(f'angle{a}','Shelter3',a,25)
