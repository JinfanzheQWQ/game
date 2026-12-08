"""Swept scalp ribbons with coherent root-to-nape flow and fine strand relief.
The solid support, locks and tail stay explicit for the later low-poly bake.
"""
import math,bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def build(ctx):
    mesh=ctx['mesh'];bvh=ctx['bvh'];sub=ctx['sub'];base=ctx['HAIR'];rope=ctx['ROPE']
    C=Vector((0,.015,1.667))
    def smooth(t):return max(0,min(1,t))**2*(3-2*max(0,min(1,t)))
    def skinpoint(d):
        d=Vector(d).normalized();hit=bvh.ray_cast(C+d*.6,-d)[0]
        if hit is None:raise RuntimeError('Scalp projection missed')
        return hit
    def bez(ctrl,n=52):
        a,b,c,d=map(Vector,ctrl)
        return [a*(1-t)**3+b*(3*(1-t)**2*t)+c*(3*(1-t)*t*t)+d*t**3 for t in [i/(n-1) for i in range(n)]]
    # UV-specific shaders retain longitudinal flow instead of vertical world stripes.
    def hairmat(name,color):
        m=ctx['mat'](name,color,.48);nt=m.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Specular IOR Level'].default_value=.27;bs.inputs['Anisotropic'].default_value=.32
        uv=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeVectorMath');mp.operation='MULTIPLY';mp.inputs[1].default_value=(2,85,1);nt.links.new(uv.outputs['UV'],mp.inputs[0])
        tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=1;tex.inputs['Detail'].default_value=2;nt.links.new(mp.outputs[0],tex.inputs['Vector'])
        bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.20;bump.inputs['Distance'].default_value=.00023
        nt.links.new(tex.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
        ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(*ctx['linear'](tuple(v*.83 for v in color)),1);ramp.color_ramp.elements[1].color=(*ctx['linear'](tuple(v*1.13 for v in color)),1)
        nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
        return m
    HM=hairmat('Hair_Groom',(.070,.061,.051));BASE=ctx['mat']('Hair_Underlayer',(.036,.032,.029),.70)
    # Hairline retreats around the temples, includes a small central dip, and covers the nape.
    N=96;R=26;vs=[tuple(skinpoint((0,0,1))+Vector((0,0,.006)))];fs=[];uvs=[(.5,1)]
    for j in range(1,R+1):
        u=j/R
        for i in range(N):
            p=2*math.pi*i/N
            side=abs(math.sin(p));front=max(0,math.cos(p))
            boundary=1.10+.90*(1-math.cos(p))/2-.16*side*front+.023*math.cos(p*11)*front
            th=u*boundary
            d=Vector((math.sin(th)*math.sin(p),-math.sin(th)*math.cos(p),math.cos(th)))
            lift=.004+.012*front*math.sin(math.pi*u)**2
            vs.append(tuple(skinpoint(d)+d*lift));uvs.append((i/N,u))
    for i in range(N):fs.append((0,1+i,1+(i+1)%N))
    for j in range(R-1):
        for i in range(N):a=1+j*N+i;b=1+j*N+(i+1)%N;fs.append((a,b,b+N,a+N))
    cap=mesh('Hair_Support',vs,fs,BASE,uvs);so=cap.modifiers.new('Inward hair thickness','SOLIDIFY');so.thickness=.007;so.offset=-1;sub(cap,1)
    bpy.context.view_layer.update();ev=cap.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    support=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[list(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
    def fitted(p):
        d=(p-C).normalized();q=support.ray_cast(C+d*.6,-d)[0]
        if q is None or (q-C).dot(d)<=0:q=skinpoint(d)
        return q,d
    def ribbon(name,ctrl,width,lift,phase=0,tail=False):
        pts=bez(ctrl);vs=[];fs=[];uvs=[];W=16;L=len(pts)
        for j,p in enumerate(pts):
            t=j/(L-1)
            tangent=(pts[min(j+1,L-1)]-pts[max(0,j-1)]).normalized()
            q,d=fitted(p) if not tail else (p,Vector((0,-1,.08)).normalized())
            cross=tangent.cross(d).normalized()
            w=width*(1-.66*t)*(.88+.12*math.sin(math.pi*t)) if not tail else width*(.68+.5*math.sin(math.pi*t))*(1-smooth((t-.78)/.22))+.00012
            for k in range(W+1):
                u=k/W;s=2*u-1
                pside=q+cross*(s*w)
                if not tail:pside,normal=fitted(pside)
                else:normal=d
                broad=max(0,math.sin(math.pi*u))**.7
                relief=.0005+lift*math.sin(math.pi*(.13+.72*t))*(.3+.7*broad)
                groove=.00032*math.sin((u*5.5+.12*math.sin(5*t+phase)+phase)*math.tau)**2*broad
                if not tail:relief*=.6+.4*math.sin(math.pi*t)
                else:relief=.0015+.005*broad
                vs.append(tuple(pside+normal*(relief-groove)));uvs.append((t,u))
        for j in range(L-1):
            for k in range(W):a=j*(W+1)+k;fs.append((a,a+1,a+W+2,a+W+1))
        ob=mesh(name,vs,fs,HM,uvs)
        sol=ob.modifiers.new('Lock underside','SOLIDIFY');sol.thickness=.002 if tail else .0025;sol.offset=-1
        return ob
    # Non-uniform roots, common crown direction, all ending at the same nape system.
    roots=[-.095,-.084,-.073,-.061,-.049,-.037,-.025,-.013,0,.013,.027,.041,.054,.067,.079,.090]
    for i,x in enumerate(roots):
        edge=abs(x)/.1;root_z=1.727-.048*edge**2
        ctrl=[(x,-.112+.037*edge**1.5,root_z),(x-.018,-.093,1.812-.018*edge),(x*.68,.065,1.84-.026*edge),(x*.20,.114,1.647)]
        ribbon('Hair_Crown_%02d'%i,ctrl,.0088,.0065+.004*(1-edge),i*.17)
    # Long diagonal temporal locks sweep around the skull instead of ending as comb teeth.
    for sign,side in [(-1,'R'),(1,'L')]:
        for j in range(7):
            z=1.662+j*.013
            ctrl=[(sign*.106,-.068+j*.003,z),(sign*.132,.00,z+.035),(sign*.091,.101,1.694+j*.005),(sign*(.012+j*.001),.116,1.628+j*.003)]
            ribbon('Hair_Temple_'+side+'_%02d'%j,ctrl,.0078,.0042,j*.13)
    # An asymmetrical, thin front lock follows the design's temple, without a pointed blade.
    ribbon('Hair_Forelock',[(.003,-.128,1.741),(-.035,-.131,1.733),(-.086,-.105,1.701),(-.101,-.068,1.660)],.0075,.0055,.1)
    # Full gathered tail with layered ends; roots are embedded in the scalp support.
    for j in range(9):
        x=(j-4)*.006
        ctrl=[(x*.8,.098,1.659),(x,.153,1.601),(x+.008,.171,1.514),(x+.007,.119+(j%3)*.01,1.467+(j%4)*.009)]
        ribbon('Hair_Tail_%02d'%j,ctrl,.0095,.004,j*.2,tail=True)
    # Tie encloses the gathered section, not an isolated empty ring.
    for k in range(3):
        vs=[];fs=[];uv=[]
        for i in range(48):
            a=math.tau*i/48
            for j in range(8):
                b=math.tau*j/8
                vs.append(((.032+.0015*math.cos(b))*math.cos(a),.132+(.021+.0015*math.cos(b))*math.sin(a),1.605+k*.003+.0015*math.sin(b)));uv.append((i/48,j/8))
        for i in range(48):
            for j in range(8):fs.append((i*8+j,i*8+(j+1)%8,((i+1)%48)*8+(j+1)%8,((i+1)%48)*8+j))
        mesh('Hair_Tie_%d'%k,vs,fs,rope,uv)
