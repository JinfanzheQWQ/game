"""Uneven guide ridges blended into a continuous scalp surface.

The rejected r28 freestanding ribbons remain in its frozen source. Broad
groups now share one surface so their borders cannot lift like hard plates.
"""
import math
from mathutils import Vector

def ease(x):
    x=max(0.,min(1.,x));return x*x*(3-2*x)

GUIDES = [
    (-2.50,.010,.0030,-.08),(-2.04,.012,.0040,-.05),
    (-1.65,.013,.0045,-.02),(-1.32,.014,.0050,.04),
    (-1.02,.013,.0060,.08),(-.72,.015,.0065,.11),
    (-.39,.013,.0070,.10),(-.08,.014,.0060,.09),
    (.24,.012,.0055,.08),(.53,.014,.0050,.07),
    (.86,.013,.0045,.04),(1.18,.014,.0040,.02),
    (1.52,.012,.0035,-.02),(1.92,.012,.0030,-.04),
    (2.42,.010,.0025,-.06),
]

def relief(direction):
    tilt=.27
    theta=math.acos(max(-1.,min(1.,-direction.y*math.cos(tilt)+direction.z*math.sin(tilt))))
    phi=math.atan2(direction.x,direction.y*math.sin(tilt)+direction.z*math.cos(tilt))
    t=theta/math.pi
    total=0.
    for index,(angle,width,lift,bend) in enumerate(GUIDES):
        guide=angle+bend*math.sin(math.pi*t)+.035*math.sin(t*5+index)
        delta=math.atan2(math.sin(phi-guide),math.cos(phi-guide))
        sigma=width/(.105*max(.35,math.sin(theta)))
        sigma*=.85+.22*math.sin(t*6+index*.8)
        envelope=.65+.35*math.sin(t*math.pi+index*.25)**2
        total+=lift*.53*math.exp(-(delta/sigma)**2)*envelope
    return total

def build(ctx,surface,center,direction,allowed,material):
    created=[]
    for index,(phi,width,lift,bend) in enumerate(GUIDES):
        valid=[i*math.pi/320 for i in range(1,320) if allowed(direction(i*math.pi/320,phi))]
        if len(valid)<20:continue
        start,end=min(valid),min(max(valid),math.pi-.27)
        points=[];radials=[]
        count=64;ring=24
        for j in range(count):
            t=j/(count-1);theta=start+(end-start)*t
            d=direction(theta,phi+bend*math.sin(math.pi*t)+.018*math.sin(t*5+index))
            hit=surface.ray_cast(center+d*.6,-d)[0]
            if hit is None:hit=ctx['bvh'].ray_cast(center+d*.6,-d)[0]
            if hit is None:raise RuntimeError('Primary hair root missed head surface')
            envelope=ease(t/.13)*ease((1-t)/.16)
            height=lift*envelope*(.72+.28*math.cos(t*math.pi))
            points.append(hit+d*(height-.0010));radials.append(d)
        vertices=[];faces=[];uv=[]
        for j,p in enumerate(points):
            t=j/(count-1)
            tangent=(points[min(j+1,count-1)]-points[max(j-1,0)]).normalized()
            cross=tangent.cross(radials[j]).normalized();normal=cross.cross(tangent).normalized()
            taper=.025+.975*math.sin(math.pi*t)**.55
            # Broad clumps with shallow fluting; never round ropes.
            for k in range(ring):
                a=math.tau*k/ring
                across=math.cos(a)
                flute=1+.09*math.cos(across*math.pi*3+index*.7)
                q=p+cross*(width*taper*across)+normal*(.0024*taper*math.sin(a)*flute)
                vertices.append(tuple(q));uv.append((k/ring,t))
        for j in range(count-1):
            for k in range(ring):
                a=j*ring+k;b=j*ring+(k+1)%ring
                faces.append((a,b,b+ring,a+ring))
        faces.append(tuple(reversed(range(ring))))
        faces.append(tuple((count-1)*ring+k for k in range(ring)))
        created.append(ctx['mesh']('Hair_Primary_%02d'%index,vertices,faces,material,uv))
    return created
