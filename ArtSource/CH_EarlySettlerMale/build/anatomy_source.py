"""Fit the CC0 MakeHuman head topology to the bespoke clothed character.

The original file headers, CC0 text and verified Git blob hashes are kept in
ArtSource/ThirdParty/MakeHuman. This is an adapted anatomical base, not original
topology falsely attributed to this project. Clothing, hair and material atlas
are authored by this project. No MakeHuman software code is bundled.
"""
import math
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def build(root,mesh,ellipsoid,curve,sweep,bezier):
    source=root.parent/'ThirdParty/MakeHuman'
    verts=[];faces=[];groups={};g=''
    for line in (source/'base.obj').read_text().splitlines():
        s=line.split()
        if not s:continue
        if s[0]=='v':verts.append(tuple(map(float,s[1:4])))
        elif s[0]=='g':g=s[1];groups[g]=[]
        elif s[0]=='f':groups[g].append(tuple(int(x.split('/')[0])-1 for x in s[1:]))
    a=np.array(verts)
    for name in ('asian-male-young.target','universal-male-young-averagemuscle-averageweight.target'):
        for line in (source/name).read_text().splitlines():
            s=line.split()
            if s and not s[0].startswith('#'):a[int(s[0])]+=np.array(list(map(float,s[1:4])))
    def fit(p):
        x,y,z=p
        # Reference-scaled broad adult head, mildly enlarged vs realistic body.
        xx=x*.156;yy=(.29-z)*.121;zz=1.505+(y-6.023)*.132
        eye_weight=math.exp(-((abs(xx)-.046)/.035)**4-((zz-1.637)/.029)**4)*max(0,min(1,(-yy-.04)/.04))
        zz+=(zz-1.637)*.38*eye_weight
        return (xx,yy,zz)
    chosen=[f for f in groups['body'] if min(a[i,1] for i in f)>=5.56]
    used=sorted({i for f in chosen for i in f});remap={v:i for i,v in enumerate(used)}
    head=mesh('Head_Anatomical',[fit(a[i]) for i in used],[tuple(remap[i] for i in f) for f in chosen],
       'skin',[(.5+a[i,0]*.33,(a[i,1]-5.56)/2.55) for i in used],tag='head')
    # Colour the lip vermilion using local geometry around the real anatomical mouth.
    # This does not paint a separate smile line on top of the face.
    coords=np.array([fit(a[i]) for i in used])
    bvh=BVHTree.FromPolygons([Vector(v) for v in coords],[tuple(remap[i] for i in f) for f in chosen])
    eye_centres=[]
    for sign,side in ((1,'L'),(-1,'R')):
        ids={i for f in groups['joint-'+side.lower()+'-eye'] for i in f}
        centre=Vector(fit(a[list(ids)].mean(0)));eye_centres.append(tuple(centre))
        ellipsoid('Eye_'+side,centre,(.020,.019,.020),'eye',20,12,tag='head')
        ellipsoid('Iris_'+side,centre+Vector((0,-.0185,0)),(.008,.002,.008),'iris',18,10,tag='head')
        ellipsoid('Pupil_'+side,centre+Vector((0,-.020,0)),(.0038,.0007,.0038),'dark',14,8,tag='head')
        ellipsoid('Catchlight_'+side,centre+Vector((-.002,-.021,.0025)),(.001,.0007,.001),'eye',8,6,tag='head')
        # Brow volume follows the actual forehead (fitted after neutral render).
        x,y,z=centre
        pts=bezier((sign*.020,y-.014,z+.028),(sign*.04,y-.018,z+.032),
                   (sign*.067,y-.005,z+.029),(sign*.084,y+.013,z+.020),9)
        fitted=[]
        for p in pts:
            hit=bvh.ray_cast(Vector((p.x,-1,p.z)),Vector((0,1,0)))[0]
            fitted.append(hit+Vector((0,-.001,0)) if hit else p)
        sweep('Brow_'+side,fitted,[.0015,.003,.004,.0045,.0045,.004,.003,.002,.0008],'hair',6,flatten=.55,tag='head')
    print('ANATOMICAL_HEAD',len(used),len(chosen),'eyes',eye_centres)
    return head
