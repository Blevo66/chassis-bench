# Sheet rocker v3: 3 mm plates, 3 long hand-rolled edge strips, tab-and-slot
import sys,json,pickle,numpy as np,trimesh,manifold3d as m3,ezdxf
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import nearest_points,unary_union
from shapely import affinity
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
T=3.0; TW=3.0; INS=3.0; TABL=12.0; PITCH=38.0; CL=0.3; OFF=17.25
O=pickle.load(open('outlines.pkl','rb')); outline=O['o2'].buffer(0); E=outline.exterior
P=np.array([0,0.]); S=np.array([-166.8,64.4]); D=np.array([-100.5,-100.3])
u=np.array([-1,-1])/np.sqrt(2); wv=np.array([-1,1])/np.sqrt(2); Q1=np.array([-45.,-35.]); TMAX=70
K=0.33; ri=T; rn=ri+K*T; th=np.radians(45)
Ls=(OFF-2*rn*(1-np.cos(th)))/np.sin(th); hr=2*rn*np.sin(th)+Ls*np.cos(th); dev=2*rn*th+Ls; extra=dev-hr
s_a=rn*np.sin(th); s_b=s_a+Ls*np.cos(th)
def zpath(s):
    s=np.clip(s,0,hr)
    if s<=s_a: return rn-np.sqrt(rn*rn-s*s)
    if s<=s_b: return rn*(1-np.cos(th))+(s-s_a)
    t=hr-s; return OFF-(rn-np.sqrt(rn*rn-t*t))
def injog(p): p=np.asarray(p); return (p-Q1)@wv<TMAX
def zj(p): p=np.asarray(p,float); return zpath((p-Q1)@u) if injog(p) else 0.0
zL=-14.6; zR=14.6-T; GAP=zR-(zL+T)
def man(t): return m3.Manifold(m3.Mesh(np.asarray(t.vertices,np.float32),np.asarray(t.faces,np.uint32)))
def tri(mf): mm=mf.to_mesh(); return trimesh.Trimesh(np.asarray(mm.vert_properties)[:,:3],np.asarray(mm.tri_verts))
def prism(poly,h,z0,seg=1.0,disp=True,area='4'):
    poly=poly.segmentize(seg)
    v,f=trimesh.creation.triangulate_polygon(poly,engine='triangle',triangle_args='pq30a'+area)
    m=trimesh.creation.extrude_triangulation(v,f,h); vv=m.vertices.copy()
    vv[:,2]+=z0+(np.array([zj(p[:2]) for p in vv]) if disp else 0); return trimesh.Trimesh(vv,m.faces,process=True)
# ---- strip centre lines: outline offset in by INS+TW/2, between arc stations of the original edge
ring=outline.buffer(-(INS+TW/2),join_style=1).exterior
STRIPS=[('A outer edge (wraps joggle)',18,112),('B inner edge (wraps joggle, rolls round the C)',200,386),('C top edge',500,660)]
strips=[]
for name,d0,d1 in STRIPS:
    pts=[nearest_points(ring,E.interpolate(d))[0] for d in np.linspace(d0,d1,int((d1-d0)*1.5))]
    cl=LineString([(p.x,p.y) for p in pts]).simplify(0.05)
    L=cl.length; aa=np.linspace(0,L,int(L*2)+2)
    C=np.array([cl.interpolate(a).coords[0] for a in aa])
    tg=np.gradient(C,axis=0); tg/=np.linalg.norm(tg,axis=1)[:,None]
    lo=np.array([zL+T+zj(c) for c in C])
    # tabs: evenly pitched, clear of ends and of the joggle zone
    ok=lambda a: not (injog(cl.interpolate(a).coords[0]) and -5<(np.array(cl.interpolate(a).coords[0])-Q1)@u<hr+5)
    n=max(2,int(round((L-20)/PITCH))+1); cand=np.linspace(10+TABL/2,L-10-TABL/2,n)
    tabs=[]
    for a in cand:
        b=a
        for dd in [0,4,-4,8,-8,12,-12,16,-16,20,-20]:
            if ok(a+dd) and all(ok(a+dd+e) for e in (-TABL/2,TABL/2)) and 10+TABL/2<=a+dd<=L-10-TABL/2: b=a+dd; break
        else: continue
        if all(abs(b-t)>TABL+6 for t in tabs): tabs.append(b)
    strips.append(dict(name=name,cl=cl,L=L,aa=aa,C=C,tg=tg,lo=lo,tabs=tabs))
    print(name,'length',round(L,1),'tabs/side',len(tabs),'z jog' if np.ptp(lo)>1 else '')
def tabrect(st,a,grow=0.0):
    c=np.array(st['cl'].interpolate(a).coords[0]); c2=np.array(st['cl'].interpolate(a+0.5).coords[0]); t=(c2-c)/np.linalg.norm(c2-c)
    r=box(-(TABL+grow)/2,-(TW+grow)/2,(TABL+grow)/2,(TW+grow)/2)
    return affinity.translate(affinity.rotate(r,np.degrees(np.arctan2(t[1],t[0])),origin=(0,0)),*c)
slots=[tabrect(st,a,CL) for st in strips for a in st['tabs']]
# ---- plates with slots and holes
pl=outline
for c in (P,S,D): pl=pl.difference(Point(*c).buffer(5.25,32))
pl_sl=pl.difference(unary_union(slots))
L3=prism(pl_sl,T,zL); R3=prism(pl_sl,T,zR)
def tube(c,z0,z1,od=20,idd=10.5):
    o=trimesh.creation.cylinder(od/2,z1-z0,sections=48); o.apply_translation((c[0],c[1],(z0+z1)/2))
    i=trimesh.creation.cylinder(idd/2,z1-z0+4,sections=32); i.apply_translation((c[0],c[1],(z0+z1)/2)); return man(o)-man(i)
asm=man(L3)+man(R3)+tube(P,zL+T,zR)+tube(S,zL+T,zR)
zD=zj(D)
for z0 in (zL+T+zD,zR-T+zD): asm=asm+tube(D,z0,z0+T,od=25)
for st in strips:
    band=st['cl'].buffer(TW/2,cap_style=2,join_style=2)
    asm=asm+man(prism(band,GAP,zL+T,seg=0.8,area='2'))
    for a in st['tabs']:
        r=tabrect(st,a); c=np.array(st['cl'].interpolate(a).coords[0])
        for z0 in (zL,zR): asm=asm+man(prism(r,T,z0+zj(c),disp=False))
out=tri(asm); out.export('sheet-rocker-v3-3mm.stl')
vol=out.volume/1000; print('watertight',out.is_watertight,'kg',round(vol*7.85/1000,2))
# ---- flat pattern
def fl(x,y):
    p=np.array([x,y]); s=(p-Q1)@u; t=(p-Q1)@wv
    if t>=TMAX or s<=0: return (x,y)
    sf= s*dev/hr if s<hr else s+extra
    q=p+u*(sf-s); return (q[0],q[1])
def flp(poly): 
    poly=poly.segmentize(1.0)
    f=lambda ring:[fl(x,y) for x,y in ring.coords]
    return Polygon(f(poly.exterior),[f(r) for r in poly.interiors])
flat=flp(pl_sl)
holes={'P':P,'S':S,'D':np.array(fl(*D))}
B1=rn*th/2; B2=rn*th+Ls+rn*th/2; bl=[]
fo=flp(outline)
for b in (B1,B2):
    q=Q1+u*b; I=fo.intersection(LineString([q-70*wv,q+70*wv]))
    bl+=[g for g in getattr(I,'geoms',[I]) if (np.array(g.coords).mean(0)-Q1)@wv<TMAX]
# developed strips in (a, z): band + tabs
dev_shapes=[]
for st in strips:
    top=st['lo']+GAP
    band=Polygon(list(zip(st['aa'],st['lo']))+list(zip(st['aa'][::-1],top[::-1])))
    tb=[]
    for a in st['tabs']:
        i=np.argmin(abs(st['aa']-a)); lo=st['lo'][i]
        tb+= [box(a-TABL/2,lo-T,a+TABL/2,lo+0.01), box(a-TABL/2,lo+GAP-0.01,a+TABL/2,lo+GAP+T)]
    sh=unary_union([band]+tb).simplify(0.02); b=sh.bounds; dev_shapes.append(affinity.translate(sh,-b[0],-b[1]))
doc=ezdxf.new('R2010',setup=True); doc.units=ezdxf.units.MM; msp=doc.modelspace()
for n_,c in (('CUT',7),('PILOT_8',1),('DRILL_10.5',3),('BEND',5),('NOTES',2)): doc.layers.add(n_,color=c)
def addpoly(poly,dx=0,dy=0):
    for r in [poly.exterior]+list(poly.interiors): msp.add_lwpolyline([(x+dx,y+dy) for x,y in r.coords],close=True,dxfattribs={'layer':'CUT'})
addpoly(flat)
for k,c in holes.items(): msp.add_circle(tuple(c),4.0,dxfattribs={'layer':'PILOT_8'}); msp.add_circle(tuple(c),5.25,dxfattribs={'layer':'DRILL_10.5'})
for g in bl: msp.add_line(*[tuple(p) for p in g.coords],dxfattribs={'layer':'BEND','linetype':'DASHED'})
y0=flat.bounds[1]-15; pos=[]
for i,sh in enumerate(dev_shapes):
    h=sh.bounds[3]; y0-=h; pos.append((-195,y0)); addpoly(sh,-195,y0)
    msp.add_text(f'STRIP {"ABC"[i]}  ({sh.bounds[2]:.0f} long, roll to suit)',height=3.5,dxfattribs={'layer':'NOTES'}).set_placement((-195+sh.bounds[2]+5,y0+h/2-2)); y0-=8
ry=y0-15
for k in range(2):
    cx=-180+k*32; msp.add_circle((cx,ry),12.5,dxfattribs={'layer':'CUT'}); msp.add_circle((cx,ry),4.0,dxfattribs={'layer':'PILOT_8'}); msp.add_circle((cx,ry),5.25,dxfattribs={'layer':'DRILL_10.5'})
txt=[f'SHEET ROCKER v3 (tab + slot)  {T:g} mm mild steel.  CUT: 2 PLATES (identical), STRIPS A B C x1 each, 2 DOUBLER RINGS 25 OD',
     f'Slots {TABL+CL:.1f} x {TW+CL:.1f} (tabs {TABL:g} x {TW:g}): file to fit after plasma. Holes: 8 pilot, drill 10.5 for M10.',
     f'Tubes x2 (not on sheet): 20 OD x 10 ID, {GAP:.1f} long, drill 10.5, at P and S.',
     f'Joggle: two 45 deg bends opposite ways on BEND lines, offset {OFF} mm, inside radius ~{ri:g}. Both plates bend the SAME way.',
     'Strips: hand roll to follow the slots. The stepped (Z) end of A and B goes at the joggle. No tabs in the joggle: weld there.',
     f'Doubler rings: weld to the INSIDE faces of the lower cheeks at D (slot becomes {GAP-2*T:.1f}).']
for i,tx in enumerate(txt): msp.add_text(tx,height=3,dxfattribs={'layer':'NOTES'}).set_placement((-195,ry-22-i*5.5))
doc.saveas('sheet-rocker-v3-3mm-flat.dxf')
# ---- drawing
fig,axs=plt.subplots(1,2,figsize=(18,9.5),dpi=130)
ax=axs[0]; ax.fill(*outline.exterior.xy,color='#e3e7ec',ec='k',lw=1)
for c,l in ((P,'P'),(S,'S'),(D,'D')): ax.add_patch(plt.Circle(c,10,fc='#bbb',ec='k')); ax.add_patch(plt.Circle(c,5.25,fc='w',ec='k')); ax.text(c[0]+12,c[1]+3,l,fontsize=11,weight='bold')
ax.add_patch(plt.Circle(D,12.5,fc='none',ec='m',ls='--'))
for q in (Q1,Q1+u*hr): ax.plot(*np.array([q-45*wv,q+45*wv]).T,'b--',lw=1)
ax.text(-30,-38,'joggle',color='b',fontsize=9,rotation=45)
cols=['#c2410c','#16a34a','#2563eb']
for i,st in enumerate(strips):
    ax.plot(*np.array(st['cl'].coords).T,color=cols[i],lw=4); m=np.array(st['cl'].interpolate(st['L']/2).coords[0])
    ax.text(*m,' '+'ABC'[i],color=cols[i],fontsize=14,weight='bold')
for s_ in slots: ax.fill(*s_.exterior.xy,color='k')
ax.set_aspect('equal'); ax.grid(alpha=.3); ax.set_title('Side view: 3 strips (A, B, C) and the slots (black). Origin = pivot P, mm',fontsize=10)
ax=axs[1]; ax.fill(*flat.exterior.xy,color='#e3e7ec',ec='k',lw=1)
for r in flat.interiors: ax.fill(*r.xy,color='w',ec='k',lw=.6)
for g in bl: ax.plot(*np.array(g.coords).T,'b--',lw=1.2)
for i,sh in enumerate(dev_shapes):
    p=affinity.translate(sh,*pos[i]); ax.fill(*p.exterior.xy,color=cols[i],alpha=.25,ec='k',lw=.8); ax.text(p.bounds[2]+4,p.centroid.y,f'strip {"ABC"[i]}, {sh.bounds[2]:.0f} long',fontsize=8,va='center')
for k in range(2): ax.add_patch(plt.Circle((-180+k*32,ry),12.5,fc='#f3d1f5',ec='k')); ax.add_patch(plt.Circle((-180+k*32,ry),5.25,fc='w',ec='k'))
for i,tx in enumerate(txt): ax.text(-195,ry-22-i*7,tx,fontsize=6.3)
ax.set_ylim(ry-22-len(txt)*7-6,105); ax.set_aspect('equal'); ax.grid(alpha=.3); ax.set_title(f'Cut sheet, {T:g} mm, 1:1 mm',fontsize=10)
plt.tight_layout(); plt.savefig('sheet-rocker-v3-3mm-drawing.png')
