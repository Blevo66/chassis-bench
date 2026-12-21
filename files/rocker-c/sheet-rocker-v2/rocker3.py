# Sheet rocker v2: thin plates, boxed perimeter webs, Z-webs wrapping the joggle
import os,sys,json,pickle,numpy as np,trimesh,manifold3d as m3
from shapely.geometry import Point,LineString,Polygon
T=float(sys.argv[1]) if len(sys.argv)>1 else 3.0     # plate
TW=T                                                  # web strip thickness
INS=1.0                                               # webs set this far in from the edge (weld groove)
OFF=17.25
O=pickle.load(open('outlines.pkl','rb')); outline=O['o2'].buffer(0); E=outline.exterior
P=np.array([0,0.]); S=np.array([-166.8,64.4]); D=np.array([-100.5,-100.3])
u=np.array([-1,-1])/np.sqrt(2); wv=np.array([-1,1])/np.sqrt(2); Q1=np.array([-45.,-35.]); TMAX=70
K=0.33; ri=T; rn=ri+K*T; th=np.radians(45)
Ls=(OFF-2*rn*(1-np.cos(th)))/np.sin(th); hr=2*rn*np.sin(th)+Ls*np.cos(th)
s_a=rn*np.sin(th); s_b=s_a+Ls*np.cos(th)
def zpath(s):
    s=np.clip(s,0,hr)
    if s<=s_a: return rn-np.sqrt(rn*rn-s*s)
    if s<=s_b: return rn*(1-np.cos(th))+(s-s_a)
    t=hr-s; return OFF-(rn-np.sqrt(rn*rn-t*t))
def zj(p):
    p=np.asarray(p,float); return zpath((p-Q1)@u) if (p-Q1)@wv<TMAX else 0.0
zL=-14.6; zR=14.6-T; GAP=zR-(zL+T)
def man(t): return m3.Manifold(m3.Mesh(np.asarray(t.vertices,np.float32),np.asarray(t.faces,np.uint32)))
def tri(mf): mm=mf.to_mesh(); return trimesh.Trimesh(np.asarray(mm.vert_properties)[:,:3],np.asarray(mm.tri_verts))
def plate(z0):
    poly=outline
    for c in (P,S,D): poly=poly.difference(Point(*c).buffer(5.25,32))
    poly=poly.segmentize(1.5)
    v,f=trimesh.creation.triangulate_polygon(poly,engine='triangle',triangle_args='pq30a4')
    m=trimesh.creation.extrude_triangulation(v,f,T); vv=m.vertices.copy()
    vv[:,2]+=z0+np.array([zj(p[:2]) for p in vv]); return trimesh.Trimesh(vv,m.faces,process=True)
def tube(c,z0,z1,od=20,idd=10.5):
    o=trimesh.creation.cylinder(od/2,z1-z0,sections=48); o.apply_translation((c[0],c[1],(z0+z1)/2))
    i=trimesh.creation.cylinder(idd/2,z1-z0+4,sections=32); i.apply_translation((c[0],c[1],(z0+z1)/2))
    return man(o)-man(i)
# ---- perimeter webs: chains of straight chords between arc-length stations, set INS inside the edge
def inward(d):
    a=np.array(E.interpolate(d-1).coords[0]); b=np.array(E.interpolate(d+1).coords[0]); t=(b-a)/np.linalg.norm(b-a)
    n=np.array([-t[1],t[0]]); c=np.array(E.interpolate(d).coords[0])
    return n if outline.contains(Point(*(c+n*2))) else -n
def chain(d0,d1,maxdev=1.2):
    # greedy: longest chords whose sagitta from the edge stays under maxdev
    out=[]; a=d0
    while a<d1-1:
        b=d1
        while True:
            A=np.array(E.interpolate(a).coords[0]); B=np.array(E.interpolate(b).coords[0]); L=LineString([A,B])
            dev=max(L.distance(E.interpolate(x)) for x in np.linspace(a,b,15))
            if dev<=maxdev or b-a<12: break
            b=a+(b-a)*0.8
        out.append((a,b)); a=b
    n=len(out); st=np.linspace(d0,d1,n+1)
    return list(zip(st[:-1],st[1:]))
RANGES=[('outer, P to jog',18,33),('outer jog (Z)',33,63),('outer lower arm',63,112),
        ('inner lower arm',200,238),('inner jog (Z)',238,276),('inner C',276,340),('top arm inner',340,386),
        ('top edge',500,660)]
WEBS=[]
for name,d0,d1 in RANGES:
    segs=[(d0,d1)] if '(Z)' in name else chain(d0,d1)
    for a,b in segs:
        A=np.array(E.interpolate(a).coords[0]); B=np.array(E.interpolate(b).coords[0])
        t=(B-A)/np.linalg.norm(B-A); n=np.array([-t[1],t[0]])
        mid=np.array(E.interpolate((a+b)/2).coords[0])
        if (mid-A)@n<0: n=-n     # n points inward (towards the chord side the edge bulges from... ensure inside)
        if not outline.contains(Point(*((A+B)/2+n*(INS+TW)))): n=-n
        # face of strip that is outermost touches the farthest edge point minus INS
        sag=max(((np.array(E.interpolate(x).coords[0])-A)@(-n)) for x in np.linspace(a,b,25))
        o=sag+INS   # outer face offset from chord line, inward is +n: outer face at -sag+... 
        # outer face line = chord shifted inward so the strip clears the edge by INS everywhere
        shift=INS-0.0
        # if edge bulges outward (convex), chord is inside the edge: outer face on chord + INS inward.
        # if edge bulges inward (concave side), chord cuts outside material: shift inward by sag
        sh=max(INS, -min(((np.array(E.interpolate(x).coords[0])-A)@n) for x in np.linspace(a,b,25))+INS)
        A2=A+n*sh; B2=B+n*sh
        WEBS.append(dict(name=name,A=A2,B=B2,n=n,Z='(Z)' in name))
# trim chord ends back 1.5 mm so neighbours don't collide
for w in WEBS:
    t=(w['B']-w['A'])/np.linalg.norm(w['B']-w['A']); w['A']=w['A']+t*1.5; w['B']=w['B']-t*1.5
def web_profile(w,ns=80):
    A,B=w['A'],w['B']; Lg=np.linalg.norm(B-A); t=(B-A)/Lg
    # sample along the strip's centre line (outer face + TW/2 inward)
    aa=np.linspace(0,Lg,ns if w['Z'] else 2)
    lo=[zL+T+zj(A+t*a+w['n']*TW/2) for a in aa]
    return aa,np.array(lo),Lg,t
def web_mesh(w):
    aa,lo,Lg,t=web_profile(w)
    poly=Polygon(list(zip(aa,lo))+list(zip(aa[::-1],(lo+GAP)[::-1])))
    v,f=trimesh.creation.triangulate_polygon(poly); m=trimesh.creation.extrude_triangulation(v,f,TW)
    vv=m.vertices; X=w['A'][None,:]+vv[:,0:1]*t[None,:]+vv[:,2:3]*w['n'][None,:]
    return trimesh.Trimesh(np.c_[X,vv[:,1]],m.faces,process=True),poly
L=plate(zL); R=plate(zR)
asm=man(L)+man(R)+tube(P,zL+T,zR)+tube(S,zL+T,zR)
# doubler rings at D on the inner faces of the lower cheeks
zD=zj(D)
for z0 in (zL+T+zD, zR-T+zD):
    asm=asm+tube(D,z0,z0+T,od=25,idd=10.5)
profiles=[]
for i,w in enumerate(WEBS):
    m,poly=web_mesh(w); asm=asm+man(m); profiles.append(poly); w['len']=float(np.linalg.norm(w['B']-w['A']))
out=tri(asm); out.export(f'sheet-rocker-v2-{T:g}mm.stl')
vol=out.volume/1000
print('T',T,'gap',GAP,'webs',len(WEBS),'watertight',out.is_watertight,'vol',round(vol,1),'kg',round(vol*7.85/1000,2),'hr',round(hr,2))
for i,w in enumerate(WEBS): print(i+1,w['name'],round(w['len'],1),'Z' if w['Z'] else '')
pickle.dump(dict(WEBS=WEBS,profiles=profiles,T=T,GAP=GAP,rn=rn,hr=hr,zL=zL,zR=zR),open(f'v2_{T:g}.pkl','wb'))
