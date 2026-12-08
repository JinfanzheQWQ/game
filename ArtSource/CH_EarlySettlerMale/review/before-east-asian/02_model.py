"""Measured/inferred construction for the early-settler representative character.

All numbers are metres. Height and front-view proportions come from asset-brief.md;
depths, hidden anatomy and reverse construction are explicitly inferred there.
This creates only this asset in a fresh background Blender process.
"""
from pathlib import Path
import bpy, bmesh, math, json, random
from mathutils import Vector
from math import sin, cos, pi, exp, sqrt

ROOT=Path(__file__).resolve().parents[1]
random.seed(733)
bpy.ops.wm.read_factory_settings(use_empty=True)
SC=bpy.context.scene
SC.unit_settings.system='METRIC'; SC.unit_settings.scale_length=1
for name in ('REF','HIGH','LOW','RIG_DEF','RIG_CTRL','SOCKETS','COLLISION','LOOKDEV'):
    c=bpy.data.collections.new(name);SC.collection.children.link(c)
RECTS=json.loads((ROOT/'textures/atlas-layout.json').read_text())
PARTS=[]

mat=bpy.data.materials.new('M_Settler_Atlas')
nodes=mat.node_tree.nodes;links=mat.node_tree.links
bs=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
bs.inputs['Metallic'].default_value=0
bs.inputs['Specular IOR Level'].default_value=.28
for suffix,socket,isdata in [('BaseColor','Base Color',False),('Roughness','Roughness',True),('Normal','Normal',True)]:
    tx=nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(ROOT/'textures'/f'T_Settler_{suffix}.png'))
    tx.image.colorspace_settings.name='Non-Color' if isdata else 'sRGB'
    tx.interpolation='Linear'
    if suffix=='Normal':
        nm=nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.45
        links.new(tx.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],bs.inputs[socket])
    else:links.new(tx.outputs['Color'],bs.inputs[socket])

def mesh(name,verts,faces,role='skin',uvs=None,collection='LOW',tag=None):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new('CH_EarlySettlerMale_'+name,me);bpy.data.collections[collection].objects.link(ob)
    me.materials.append(mat)
    uv=me.uv_layers.new(name='UVMap')
    u0,v0,u1,v1=RECTS[role];pad=.006
    for f in me.polygons:
        f.use_smooth=True
        for li in f.loop_indices:
            vi=me.loops[li].vertex_index
            if uvs: u,v=uvs[vi]
            else:
                co=me.vertices[vi].co; u=(co.x*1.8+.5)%1;v=(co.z*.8)%1
            uv.data[li].uv=(u0+pad+u*(u1-u0-2*pad),v0+pad+v*(v1-v0-2*pad))
    bm=bmesh.new();bm.from_mesh(me)
    loose=[v for v in bm.verts if not v.link_faces]
    if loose:bmesh.ops.delete(bm,geom=loose,context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    ob['part']=tag or name;ob['materialRole']=role
    if collection=='LOW':PARTS.append(ob)
    return ob

def ellipsoid(name,center,radii,role='skin',segments=16,rings=10,tag=None):
    # Single poles and deliberate rings avoid zero-area latitude faces.
    cx,cy,cz=center;rx,ry,rz=radii
    verts=[(cx,cy,cz-rz)];uvs=[(.5,0)];faces=[]
    for j in range(1,rings):
        p=-pi/2+pi*j/rings
        for i in range(segments):
            a=2*pi*i/segments
            verts.append((cx+rx*cos(p)*sin(a),cy-ry*cos(p)*cos(a),cz+rz*sin(p)))
            uvs.append((i/segments,j/rings))
    top=len(verts);verts.append((cx,cy,cz+rz));uvs.append((.5,1))
    for i in range(segments):faces.append((0,1+(i+1)%segments,1+i))
    for j in range(rings-2):
        a=1+j*segments;b=a+segments
        for i in range(segments):faces.append((a+i,a+(i+1)%segments,b+(i+1)%segments,b+i))
    a=1+(rings-2)*segments
    for i in range(segments):faces.append((a+i,a+(i+1)%segments,top))
    return mesh(name,verts,faces,role,uvs,tag=tag)

def loft(name,stations,role='skin',n=16,cap=True,tag=None):
    # stations = center, width radius, depth radius, along local +Z. Custom limb loops.
    verts=[];faces=[];uvs=[]
    for j,(c,rx,ry) in enumerate(stations):
        for i in range(n):
            a=i*2*pi/n
            verts.append((c[0]+rx*sin(a),c[1]-ry*cos(a),c[2]));uvs.append((i/n,j/(len(stations)-1)))
    for j in range(len(stations)-1):
        for i in range(n):faces.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    if cap:
        for j in (0,len(stations)-1):
            idx=len(verts);verts.append(stations[j][0]);uvs.append((.5,.5))
            for i in range(n):faces.append((idx,j*n+i,j*n+(i+1)%n))
    return mesh(name,verts,faces,role,uvs,tag=tag)

def sweep(name,points,radii,role='hair',sides=6,flatten=1,tag=None):
    verts=[];uvs=[];faces=[];pts=[Vector(p) for p in points]
    for j,p in enumerate(pts):
        tangent=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
        # A stable axis for small vertical braids and swept hair locks.
        ref=Vector((0,-1,0))
        if abs(tangent.dot(ref))>.92:ref=Vector((1,0,0))
        axis=tangent.cross(ref).normalized();other=axis.cross(tangent).normalized()
        for i in range(sides):
            a=2*pi*i/sides
            q=p+axis*(cos(a)*radii[j])+other*(sin(a)*radii[j]*flatten)
            verts.append(q);uvs.append((i/sides,j/(len(pts)-1)))
    for j in range(len(pts)-1):
        for i in range(sides):faces.append((j*sides+i,j*sides+(i+1)%sides,(j+1)*sides+(i+1)%sides,(j+1)*sides+i))
    for j in (0,len(pts)-1):
        idx=len(verts);verts.append(pts[j]);uvs.append((.5,j/(len(pts)-1)))
        for i in range(sides):faces.append((idx,j*sides+i,j*sides+(i+1)%sides))
    return mesh(name,verts,faces,role,uvs,tag=tag)

def bezier(p0,p1,p2,p3,n=10):
    out=[]
    for i in range(n):
        t=i/(n-1);s=1-t
        out.append(Vector(p0)*s**3+Vector(p1)*3*s*s*t+Vector(p2)*3*s*t*t+Vector(p3)*t**3)
    return out

def curve(name,pts,radius,role='seam',n=6,tag=None):
    return sweep(name,pts,[radius]*len(pts),role,n,tag=tag)

# Complete torso retained for editing; coverage cuts are created for the delivery later.
torso=loft('AnatomyTorso',[
 ((0,.018,.86),.139,.10),((0,.014,.94),.163,.112),((0,.01,1.03),.146,.099),
 ((0,.006,1.13),.17,.107),((0,.007,1.24),.196,.119),((0,.014,1.32),.217,.12),
 ((0,.012,1.38),.219,.103),((0,.012,1.405),.181,.087),((0,.005,1.44),.089,.068),
 ((0,.008,1.49),.073,.065),((0,.012,1.535),.072,.066)],n=24,tag='torso')
for s,side in ((1,'L'),(-1,'R')):
    specs=[(.10,.012,.92,.096,.09),(.108,.0,.84,.092,.086),(.112,-.005,.735,.08,.077),
     (.119,-.015,.60,.063,.065),(.121,-.023,.535,.058,.058),(.121,-.026,.493,.057,.055),
     (.12,-.023,.466,.054,.054),(.122,-.005,.428,.058,.062),(.124,.014,.37,.063,.069),
     (.122,.018,.31,.06,.064),(.12,.013,.235,.045,.05),(.119,.005,.155,.033,.04),
     (.119,.0,.099,.03,.036),(.119,-.012,.065,.032,.046)]
    loft('Leg_'+side,[((s*x,y,z),rx,ry) for x,y,z,rx,ry in specs],n=16,tag='leg.'+side)
    # Foot instep and flat sole; toes have their own visible silhouette, no boots.
    foot=loft('Foot_'+side,[((s*.119,-.035,.01),.043,.100),((s*.119,-.045,.025),.049,.106),
      ((s*.119,-.036,.05),.049,.102),((s*.119,-.02,.075),.038,.080),((s*.119,.0,.101),.029,.038)],n=16,tag='foot.'+side)
    for k in range(5):
        x=s*(.085+k*.0165);rr=.012 if k==0 else .010-k*.0004
        ellipsoid('Toe'+str(k)+'_'+side,(x,-.128+(k*.005),.023),(rr,.037-k*.003,.017),'skin',10,6,tag='foot.'+side)
    specs=[(.212,.011,1.396,.055,.064),(.235,.009,1.371,.07,.069),(.249,.003,1.32,.071,.065),
     (.256,-.004,1.262,.06,.059),(.269,-.009,1.202,.052,.048),(.277,-.018,1.165,.044,.045),
     (.281,-.023,1.137,.043,.043),(.286,-.027,1.107,.047,.045),(.298,-.035,1.058,.05,.046),
     (.308,-.045,1.0,.043,.039),(.319,-.053,.933,.032,.03),(.324,-.06,.883,.026,.028),
     (.326,-.063,.858,.029,.027),(.333,-.068,.838,.035,.026),
     (.338,-.071,.814,.041,.024),(.338,-.074,.79,.038,.022)]
    loft('Arm_'+side,[((s*x,y,z),rx,ry) for x,y,z,rx,ry in specs],n=16,tag='arm.'+side)
    # Individual fingers, thumb kept toward the front/inside of a relaxed hand.
    for k in range(4):
        x=s*(.310+k*.018);z=.797-abs(k-1)*.004;length=[.073,.081,.075,.059][k]
        pts=[(x,-.073,z),(x+s*.003,-.083,z-.024),(x+s*.002,-.096,z-length*.70),(x-s*.005,-.095,z-length)]
        sweep('Finger'+str(k)+'_'+side,pts,[.0105,.011,.009,.0065],'skin',8,tag='finger'+str(k)+'.'+side)
    sweep('Thumb_'+side,[(s*.307,-.064,.835),(s*.292,-.079,.82),(s*.284,-.103,.799),(s*.287,-.114,.778)],
      [.014,.014,.011,.008],'skin',8,tag='thumb.'+side)

# Smooth custom head profile, with integrated cheek, eye sockets, nose and mouth support.
head_profile=[(1.485,.045,.071,.032),(1.497,.07,.083,.022),(1.519,.09,.091,.012),
 (1.545,.101,.092,.006),(1.575,.112,.099,.003),(1.609,.122,.101,.004),
 (1.639,.121,.099,.007),(1.666,.117,.101,.012),(1.694,.116,.105,.016),
 (1.72,.112,.107,.018),(1.744,.093,.096,.019),(1.759,.056,.064,.02)]
def profile(z):
    for j in range(len(head_profile)-1):
        a,b=head_profile[j:j+2]
        if a[0]<=z<=b[0]:
            t=(z-a[0])/(b[0]-a[0]);t=t*t*(3-2*t)
            return tuple(a[i]*(1-t)+b[i]*t for i in range(1,4))
    return head_profile[0][1:] if z<head_profile[0][0] else head_profile[-1][1:]
def headpoint(a,z):
    rx,ry,cy=profile(z);x=rx*sin(a);y=cy-ry*cos(a)
    front=max(0,cos(a))**6
    # Integrated, rounded nose: bridge to tip and wings, not a glued cone.
    nose=.020*exp(-((x/.021)**2+((z-1.633)/.043)**2))+.048*exp(-((x/.025)**2+((z-1.601)/.021)**2))
    nose+=.011*exp(-((abs(x)-.025)/.012)**2-((z-1.598)/.012)**2)
    cheeks=.012*exp(-((abs(x)-.074)/.038)**2-((z-1.6)/.035)**2)
    sockets=.006*exp(-((abs(x)-.049)/.026)**2-((z-1.649)/.018)**2)
    brows=.013*exp(-((abs(x)-.05)/.037)**2-((z-1.674)/.012)**2)
    mouth=.008*exp(-(x/.047)**2-((z-1.559)/.021)**2)
    y-=front*(nose+cheeks+brows+mouth-sockets)
    return (x,y,z)
verts=[];uvs=[];faces=[];N=48;R=32
for j in range(R):
    z=1.485+(1.759-1.485)*j/(R-1)
    for i in range(N):
        a=-pi+2*pi*i/N;verts.append(headpoint(a,z));uvs.append((i/N,j/(R-1)))
for j in range(R-1):
    for i in range(N):faces.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
for j,z in ((0,1.482),(R-1,1.767)):
    idx=len(verts);verts.append((0,.02,z));uvs.append((.5,.5))
    for i in range(N):faces.append((idx,j*N+i,j*N+(i+1)%N))
head=mesh('Head',verts,faces,'skin',uvs,tag='head')
for s,side in ((1,'L'),(-1,'R')):
    ellipsoid('Ear_'+side,(s*.12,.004,1.63),(.026,.027,.048),'skin',14,10,tag='head')
    ellipsoid('EarConcha_'+side,(s*.128,-.018,1.63),(.015,.008,.03),'lip',12,8,tag='head')
    ellipsoid('Eye_'+side,(s*.047,-.088,1.65),(.027,.016,.012),'eye',20,10,tag='head')
    ellipsoid('Iris_'+side,(s*.046,-.103,1.65),(.009,.003,.01),'iris',16,8,tag='head')
    ellipsoid('Pupil_'+side,(s*.046,-.1055,1.65),(.0047,.0013,.0056),'dark',12,6,tag='head')
    ellipsoid('Catchlight_'+side,(s*.046-.003,-.1065,1.654),(.0017,.001,.0017),'eye',8,6,tag='head')
    upper=[];lower=[]
    for i in range(13):
        a=pi*i/12;x=s*.047+.027*cos(a)
        upper.append((x,-.092-.009*sin(a),1.65+.010*sin(a)))
        lower.append((x,-.092-.009*sin(a),1.65-.008*sin(a)))
    curve('UpperLid_'+side,upper,.0040,'skin',6,tag='head')
    curve('LowerLid_'+side,lower,.0036,'skin',6,tag='head')
    b=bezier((s*.014,-.100,1.685),(s*.035,-.112,1.69),(s*.067,-.1,1.691),(s*.087,-.079,1.676),9)
    sweep('Brow_'+side,b,[.004,.007,.009,.009,.009,.008,.006,.004,.002],'hair',6,flatten=.7,tag='head')
    ellipsoid('Nostril_'+side,(s*.018,-.139,1.594),(.0065,.002,.003),'dark',10,6,tag='head')
# Relaxed subtle mouth curve, beard leaves lips and the central philtrum clear.
curve('Mouth',[(-.043,-.093,1.560),(-.024,-.109,1.554),(0,-.113,1.553),(.024,-.108,1.556),(.043,-.095,1.563)],.0025,'dark',6,tag='head')
sweep('LowerLip',[(-.034,-.102,1.55),(-.018,-.113,1.546),(0,-.115,1.546),(.02,-.11,1.55),(.034,-.104,1.555)],
 [.001,.004,.0045,.004,.001],'lip',6,tag='head')

# Tunic shell: the two upper side spans are removed to create real armholes.
tr=[(.79,.226,.162),(.822,.222,.158),(.885,.21,.15),(.953,.192,.137),
 (1.013,.183,.129),(1.057,.195,.14),(1.125,.198,.142),(1.195,.208,.144),
 (1.257,.22,.143),(1.323,.222,.137),(1.39,.232,.111),(1.419,.213,.1),(1.449,.084,.079)]
def tp(i,j):
    a=2*pi*i/48;z,rx,ry=tr[j]
    fold=sin(7*a+j*.48)*.004+sin(13*a-j*.25)*.002
    strength=1.6 if j in (0,1,5,6) else .6
    x=(rx+fold*strength)*sin(a);y=.008-(ry+fold*strength)*cos(a)
    if j==0:z+=.015*sin(5*a+.7)+.010*sin(9*a)
    if j==1:z+=.006*sin(5*a+.7)
    if j in (10,11):z-=.017*abs(sin(a))
    if j==12:z-=.035*max(0,cos(a))
    return Vector((x,y,z))
verts=[];uvs=[];faces=[]
for j in range(len(tr)):
    for i in range(48):verts.append(tp(i,j));uvs.append(((i/48+.5)%1,j/(len(tr)-1)))
for j in range(len(tr)-1):
    for i in range(48):
        a=2*pi*(i+.5)/48
        limits={7:.95,8:.88,9:.81,10:.77}
        if j in limits and abs(sin(a))>limits[j]:continue
        faces.append((j*48+i,j*48+(i+1)%48,(j+1)*48+(i+1)%48,(j+1)*48+i))
tunic=mesh('HideTunic',verts,faces,'hide',uvs,tag='tunic')
sub=tunic.modifiers.new('SoftGarmentConstruction','SUBSURF');sub.levels=1;sub.render_levels=1
sol=tunic.modifiers.new('RealHideThickness','SOLIDIFY');sol.thickness=.004;sol.offset=-1

# Knee-length wrap, flaring below the belt and with a genuine overlapping front opening.
def skirtpt(i,j,n=44):
    a=-.12+(2*pi+.38)*i/n
    t=j/10;z=1.009-.434*t
    rx=.161+.064*t;ry=.103+.041*t
    pleat=(.005*sin(11*a+.7)+.003*sin(19*a+t))*(.3+.7*t)
    z+=t**6*(.008*sin(9*a)+.006*sin(17*a))
    # The two boundaries lie on different radial layers; no coincident overlap.
    offset=.010*(1-i/n)
    return Vector(((rx+pleat+offset)*sin(a),.01-(ry+pleat+offset)*cos(a),z))
verts=[];uvs=[];faces=[]
for j in range(11):
    for i in range(45):verts.append(skirtpt(i,j));uvs.append((i/44,j/10))
for j in range(10):
    for i in range(44):faces.append((j*45+i,j*45+i+1,(j+1)*45+i+1,(j+1)*45+i))
skirt=mesh('BastWrap',verts,faces,'cloth',uvs,tag='skirt')
sol=skirt.modifiers.new('RealClothThickness','SOLIDIFY');sol.thickness=.003;sol.offset=-1

# Belt with three visible twisted strands and an actual wrap knot.
for strand in range(3):
    pts=[]
    for i in range(81):
        a=2*pi*i/80;hel=a*21+2*pi*strand/3
        pts.append(((.192+.003*cos(hel))*sin(a),.004-(.147+.003*cos(hel))*cos(a),1.022+.004*sin(hel)+.010*sin(a)))
    curve('BeltStrand'+str(strand),pts,.0036,'rope',5,tag='belt')
for k in range(2):
    pts=[]
    for i in range(24):
        a=2*pi*i/23
        pts.append((.095+.015*cos(a),-.150-.010*sin(a),1.019+.01*sin(a)+.005*k))
    curve('KnotWrap'+str(k),pts,.006,'rope',6,tag='belt')
for k in range(2):
    pts=bezier((.09+k*.012,-.16,1.014),(.08+k*.02,-.175,.956),(.112+k*.007,-.176,.84),(.1+k*.016,-.18,.783),15)
    curve('BeltTail'+str(k),pts,.005,'rope',6,tag='beltTail')
    for q in range(3):
        p=pts[-1];curve('TailFray'+str(k)+str(q),[p,p+Vector(((q-1)*.004,-.003,-.02))],.0015,'seam',4,tag='beltTail')

# Pouch on wearer's right, anchored by two hide loops over the belt.
pouch=loft('Pouch',[((-.174,-.138,.855),.034,.024),((-.178,-.15,.877),.051,.029),
 ((-.176,-.154,.924),.052,.029),((-.17,-.148,.984),.042,.022)],'pouch',16,tag='pouch')
for k in range(2):
    pts=bezier((-.19+k*.034,-.154,.974),(-.194+k*.034,-.143,1.027),(-.19+k*.034,-.117,1.029),(-.19+k*.034,-.114,.986),10)
    sweep('PouchLoop'+str(k),pts,[.006]*10,'pouch',6,flatten=.45,tag='pouch')
# Rounded asymmetric lid rather than a flat triangle.
verts=[(-.217,-.174,.983),(-.17,-.186,.991),(-.126,-.177,.986),(-.130,-.184,.956),(-.173,-.19,.936),(-.214,-.18,.952)]
lid=mesh('PouchFlap',verts,[(0,1,4,5),(1,2,3,4)],'pouch',tag='pouch')
sol=lid.modifiers.new('LidThickness','SOLIDIFY');sol.thickness=.004
be=lid.modifiers.new('SoftHideEdge','BEVEL');be.width=.004;be.segments=2

# Hair cap, waved side locks and swept crown. No sphere bunches.
verts=[];uvs=[];faces=[];N=40;R=12
for j in range(R):
    t=j/(R-1)
    for i in range(N):
        a=2*pi*i/N
        end=1.37+.62*(1-cos(a))/2
        p=.09+(end-.09)*t
        ripple=1+.018*sin(9*a+p*5)
        verts.append((.130*sin(p)*sin(a)*ripple,.024-.123*sin(p)*cos(a)*ripple,1.672+.125*cos(p)))
        uvs.append((i/N,t))
for j in range(R-1):
    for i in range(N):faces.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
cap=mesh('HairCap',verts,faces,'hair',uvs,tag='head')
sol=cap.modifiers.new('HairShell','SOLIDIFY');sol.thickness=.008;sol.offset=-1
for s,side in ((1,'L'),(-1,'R')):
    for k in range(7):
        start=(s*(.002+.009*k),-.108+.011*k,1.733+.007*sin(k))
        mid1=(s*(.058+.01*k),-.128+.019*k,1.80-.004*k)
        mid2=(s*(.155+.003*k),-.04+.022*k,1.72-.012*k)
        end=(s*(.101+.003*k),.008+.018*k,1.656-.011*k)
        pts=bezier(start,mid1,mid2,end,11)
        rad=[(.020+.005*sin(pi*i/10))*(.45+.55*sin(pi*(i+1)/12)) for i in range(11)]
        rad[-1]=.0018
        sweep('SweptLock'+str(k)+'_'+side,pts,rad,'hair',8,flatten=.48,tag='head')
    for k in range(3):
        pts=bezier((s*.115,.058+k*.027,1.707-k*.01),(s*.151,.084+k*.015,1.68),
         (s*.123,.112+k*.025,1.604), (s*.056,.152,1.588-k*.012),10)
        sweep('BackLock'+str(k)+'_'+side,pts,[.014,.02,.022,.021,.019,.017,.015,.012,.007,.002],'hair',7,flatten=.7,tag='head')
# Small ponytail behind the neck.
for k in range(5):
    ang=2*pi*k/5
    pts=bezier((.018*cos(ang),.151,1.593),(.037*cos(ang),.204,1.57),
     (.021+.03*cos(ang),.189,1.494),(-.012+.025*cos(ang),.192,1.455),10)
    sweep('Ponytail'+str(k),pts,[.013,.018,.022,.025,.024,.022,.017,.012,.008,.002],'hair',7,flatten=.7,tag='head')
pts=[(.028*cos(2*pi*i/20),.151+.012*sin(2*pi*i/20),1.594+.01*sin(2*pi*i/20)) for i in range(21)]
curve('HairTie',pts,.004,'rope',6,tag='head')

# Close fitted beard shell follows the same head construction, omitting the mouth area.
verts=[];uvs=[];faces=[];NN=32;RR=7
for j in range(RR):
    t=j/(RR-1)
    for i in range(NN+1):
        a=-1.7+3.4*i/NN
        top=1.544+.104*(abs(a)/1.7)**1.25
        bottom=1.468+.105*(abs(a)/1.7)**1.65
        z=bottom*(1-t)+top*t
        q=Vector(headpoint(a,max(1.486,z)))
        q.z=z;q.x+=sin(a)*.006;q.y-=cos(a)*(.009+.006*(1-t))
        verts.append(q);uvs.append((i/NN,t))
for j in range(RR-1):
    for i in range(NN):faces.append((j*(NN+1)+i,j*(NN+1)+i+1,(j+1)*(NN+1)+i+1,(j+1)*(NN+1)+i))
beard=mesh('Beard',verts,faces,'hair',uvs,tag='head')
so=beard.modifiers.new('BeardVolume','SOLIDIFY');so.thickness=.005
for s,side in ((1,'L'),(-1,'R')):
    pts=bezier((s*.002,-.124,1.574),(s*.019,-.129,1.578),(s*.04,-.112,1.57),(s*.053,-.094,1.557),9)
    sweep('Moustache_'+side,pts,[.003,.006,.009,.01,.01,.009,.008,.005,.001],'hair',7,flatten=.55,tag='head')

# Applied geometric trim details use a modest number of sides and share the atlas.
for i in range(0,48,2):
    p=tp(i,12);q=tp((i+1)%48,12)
    p.z-=.006;q.z-=.013;p.y-=.002*cos(2*pi*i/48);q.y-=.003*cos(2*pi*(i+1)/48)
    curve('NeckStitch'+str(i),[p,q],.0017,'seam',4,tag='tunic')
for sideidx in (8,16,32,40):
    for j in range(7,11):
        p=tp(sideidx,j);q=tp(sideidx,j+1)
        t=.42;p=p.lerp(q,t);q=p+Vector((-.007 if sideidx<24 else .007,-.001,-.008))
        curve('ArmStitch'+str(sideidx)+'_'+str(j),[p,q],.0019,'seam',4,tag='tunic')
for i in range(28):
    t=i/27;z=.795+.17*t;x=-.060+.021*sin(t*4)
    y=-.159+.019*t-.004*sin(t*3)
    curve('RepairStitch'+str(i),[(x-.004,y-.012,z-.002),(x+.006,y-.012,z+.003)],.0015,'seam',4,tag='tunic')
for i in range(0,88):
    f=i/2;p=skirtpt(f,10);d=.008+random.random()*.012
    curve('HemFiber'+str(i),[p,p+Vector((.002*sin(i),.002*cos(i),-d))],.001,'cloth',3,tag='skirt')
for j in range(20):
    p=skirtpt(44,j/2);curve('WrapStitch'+str(j),[p+Vector((-.004,-.001,0)),p+Vector((.004,-.003,-.004))],.0016,'seam',4,tag='skirt')

# Smooth intentional surfaces and preserve source modifiers.
bpy.context.view_layer.update()
# Authoring reference plane (hidden by default) and a 1.80 metre scale marker.
ref=bpy.data.objects.new('REF_Concept',None);ref.empty_display_type='IMAGE';ref.data=bpy.data.images.load(str(ROOT/'ref/male-crop.png'))
bpy.data.collections['REF'].objects.link(ref);ref.location=(0,.4,.9);ref.rotation_euler=(pi/2,0,0);ref.empty_display_size=1.85
bpy.data.collections['REF'].hide_render=True;bpy.data.collections['REF'].hide_viewport=True
SC['asset']='CH_EarlySettlerMale';SC['inferred']='1.80m scale, depth, rear garment construction, anatomy under clothes, bind posture'
SC['stage']='Model candidate, before deformation and engine acceptance'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'CH_EarlySettlerMale_master.blend'))
print('MODEL_SAVED',len(PARTS),'parts',sum(len(o.data.polygons) for o in PARTS),'faces')
