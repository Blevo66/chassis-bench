import sys,pickle,numpy as np,ezdxf
from shapely.geometry import Point,LineString,Polygon
from shapely.ops import transform
from shapely import affinity
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
T=float(sys.argv[1]); V=pickle.load(open(f'v2_{T:g}.pkl','rb')); WEBS=V['WEBS']; GAP=V['GAP']
O=pickle.load(open('outlines.pkl','rb')); outline=O['o2'].buffer(0)
P=np.array([0,0.]); S=np.array([-166.8,64.4]); D=np.array([-100.5,-100.3])
u=np.array([-1,-1])/np.sqrt(2); wv=np.array([-1,1])/np.sqrt(2); Q1=np.array([-45.,-35.]); TMAX=70
OFF=17.25; K=0.33; ri=T; rn=ri+K*T; th=np.radians(45)
Ls=(OFF-2*rn*(1-np.cos(th)))/np.sin(th); hr=2*rn*np.sin(th)+Ls*np.cos(th); dev=2*rn*th+Ls; extra=dev-hr
arc=rn*th; B1=arc/2; B2=arc+Ls+arc/2
def fl(x,y):
    p=np.array([x,y]); s=(p-Q1)@u; t=(p-Q1)@wv
    if t>=TMAX or s<=0: return (x,y)
    sf= s*dev/hr if s<hr else s+extra
    q=p+u*(sf-s); return (q[0],q[1])
flat=transform(lambda x,y,z=None: tuple(np.array([fl(a,b) for a,b in zip(np.atleast_1d(x),np.atleast_1d(y))]).T), outline.segmentize(1.0))
holes={'P':P,'S':S,'D':np.array(fl(*D))}
bl=[]
for b in (B1,B2):
    q=Q1+u*b; L=flat.intersection(LineString([q-70*wv,q+70*wv]))
    bl+=[g for g in getattr(L,'geoms',[L]) if (np.array(g.coords).mean(0)-Q1)@wv<TMAX]
doc=ezdxf.new('R2010',setup=True); doc.units=ezdxf.units.MM; msp=doc.modelspace()
for n,c in (('CUT',7),('PILOT_8',1),('DRILL_10.5',3),('BEND',5),('NOTES',2)): doc.layers.add(n,color=c)
def addpoly(poly,dx=0,dy=0):
    for ring in [poly.exterior]+list(poly.interiors):
        msp.add_lwpolyline([(x+dx,y+dy) for x,y in ring.coords],close=True,dxfattribs={'layer':'CUT'})
addpoly(flat)
for k,c in holes.items():
    msp.add_circle(tuple(c),4.0,dxfattribs={'layer':'PILOT_8'}); msp.add_circle(tuple(c),5.25,dxfattribs={'layer':'DRILL_10.5'})
for g in bl: msp.add_line(*[tuple(p) for p in g.coords],dxfattribs={'layer':'BEND','linetype':'DASHED'})
# web cut shapes, laid out in rows below the plate
shapes=[]
for i,w in enumerate(WEBS):
    pr=V['profiles'][i]; b=pr.bounds; pr=affinity.translate(pr,-b[0],-b[1]); shapes.append(pr)
x0,y0,rowh=-195,flat.bounds[1]-12-GAP,0; pos=[]
for i,pr in enumerate(shapes):
    b=pr.bounds; w=b[2]; h=b[3]
    if x0+w>175: x0=-195; y0-=rowh+8; rowh=0
    pos.append((x0,y0)); addpoly(pr,x0,y0)
    msp.add_text(str(i+1),height=4,dxfattribs={'layer':'NOTES'}).set_placement((x0+w/2-2,y0+h/2-2))
    x0+=w+6; rowh=max(rowh,h)
# doubler rings
ry=y0-rowh-25
for k in range(2):
    cx=-180+k*32; msp.add_circle((cx,ry),12.5,dxfattribs={'layer':'CUT'}); msp.add_circle((cx,ry),4.0,dxfattribs={'layer':'PILOT_8'}); msp.add_circle((cx,ry),5.25,dxfattribs={'layer':'DRILL_10.5'})
txt=[f'SHEET ROCKER v2 (boxed)  {T:g} mm mild steel  CUT: 2 PLATES (identical), {len(WEBS)} WEBS (numbered), 2 DOUBLER RINGS 25 OD',
     'Holes: plasma 8 pilot, drill 10.5 for M10.  Tubes x2 (not on sheet): 20 OD x 10 ID tube, %.1f long, drill 10.5, at P and S'%GAP,
     f'Joggle: two 45 deg bends opposite ways on BEND lines, offset {OFF} mm, inside radius ~{ri:g}. Both plates bend the SAME way (jog towards you)',
     f'Webs are {GAP:.1f} tall (= gap between plates) and sit 1 mm in from the plate edge. Webs 2 and 5 are Z-shaped: they wrap the joggle.',
     'Doubler rings: weld to INSIDE faces of the lower cheeks at D (slot becomes %.1f).'%(GAP-2*T)]
ty=ry-22
for i,tx in enumerate(txt): msp.add_text(tx,height=3,dxfattribs={'layer':'NOTES'}).set_placement((-195,ty-i*5.5))
doc.saveas(f'sheet-rocker-v2-{T:g}mm-flat.dxf')
# ---- drawing: page 1 assembly plan + flat sheet
fig,axs=plt.subplots(1,2,figsize=(18,9),dpi=130)
ax=axs[0]; x,y=outline.exterior.xy; ax.fill(x,y,color='#e3e7ec',ec='k',lw=1)
for c,l in ((P,'P'),(S,'S'),(D,'D')): ax.add_patch(plt.Circle(c,10,fc='#bbb',ec='k')); ax.add_patch(plt.Circle(c,5.25,fc='w',ec='k')); ax.text(c[0]+12,c[1]+3,l,fontsize=11,weight='bold')
ax.add_patch(plt.Circle(D,12.5,fc='none',ec='m',ls='--')); ax.text(D[0]-10,D[1]-22,'doubler rings\ninside the slot',color='m',fontsize=8)
for q in (Q1,Q1+u*hr): ax.plot(*np.array([q-45*wv,q+45*wv]).T,'b--',lw=1)
ax.text(-22,-30,'joggle',color='b',fontsize=9,rotation=-45)
for i,w in enumerate(WEBS):
    t=(w['B']-w['A'])/np.linalg.norm(w['B']-w['A']); a=w['A']+w['n']*T/2; b=w['B']+w['n']*T/2
    ax.plot(*np.array([a,b]).T,color='#c2410c' if not w['Z'] else '#16a34a',lw=4,solid_capstyle='butt')
    m=(a+b)/2+w['n']*9; ax.text(*m,str(i+1),ha='center',va='center',fontsize=8,color='#c2410c' if not w['Z'] else '#16a34a',weight='bold')
ax.set_aspect('equal'); ax.grid(alpha=.3); ax.set_title(f'Where the webs go (side view, origin = pivot P, mm)\norange = flat webs, green = Z webs wrapping the joggle',fontsize=10)
ax=axs[1]; x,y=flat.exterior.xy; ax.fill(x,y,color='#e3e7ec',ec='k',lw=1)
for k,c in holes.items(): ax.add_patch(plt.Circle(c,5.25,fc='w',ec='g'))
for g in bl: ax.plot(*np.array(g.coords).T,'b--',lw=1.2)
for i,pr in enumerate(shapes):
    p=affinity.translate(pr,*pos[i]); ax.fill(*p.exterior.xy,color='#fde2cf' if not WEBS[i]['Z'] else '#d1fadf',ec='k',lw=.8)
    c=p.centroid; ax.text(c.x,c.y,str(i+1),ha='center',va='center',fontsize=7)
for k in range(2): ax.add_patch(plt.Circle((-180+k*32,ry),12.5,fc='#f3d1f5',ec='k')); ax.add_patch(plt.Circle((-180+k*32,ry),5.25,fc='w',ec='k'))
for i,tx in enumerate(txt): ax.text(-195,ty-i*7,tx,fontsize=6.5)
ax.set_ylim(ty-45,105); ax.set_aspect('equal'); ax.grid(alpha=.3); ax.set_title(f'Cut sheet, {T:g} mm (plate x2 + webs + doublers), 1:1 mm',fontsize=10)
plt.tight_layout(); plt.savefig(f'sheet-rocker-v2-{T:g}mm-drawing.png')
print('ok', len(WEBS), 'dev extra',round(extra,2))
