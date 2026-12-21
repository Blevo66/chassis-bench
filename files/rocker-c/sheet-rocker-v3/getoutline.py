import ezdxf,numpy as np,pickle
from shapely.geometry import Polygon
T=5;K=0.33;ri=T;rn=ri+K*T;th=np.radians(45);OFF=17.25
Ls=(OFF-2*rn*(1-np.cos(th)))/np.sin(th); hr=2*rn*np.sin(th)+Ls*np.cos(th); dev=2*rn*th+Ls; extra=dev-hr
u=np.array([-1,-1])/np.sqrt(2); wv=np.array([-1,1])/np.sqrt(2); Q1=np.array([-45.,-35.])
d=ezdxf.readfile('sheet-rocker-5mm-flat.dxf')
pl=[e for e in d.modelspace() if e.dxftype()=='LWPOLYLINE' and len(e)>100][0]
pts=np.array([p[:2] for p in pl.get_points()])
out=[]
for p in pts:
    sf=(p-Q1)@u; t=(p-Q1)@wv
    if t>=70 or sf<=0: out.append(p); continue
    s= sf*hr/dev if sf<dev else sf-extra
    out.append(p+u*(s-sf))
poly=Polygon(out).buffer(0)
print(poly.bounds, poly.area, hr)
pickle.dump(dict(o2=poly),open('outlines.pkl','wb'))
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(10,7));ax.plot(*poly.exterior.xy)
for c in [(0,0),(-166.8,64.4),(-100.5,-100.3)]: ax.add_patch(plt.Circle(c,5,fill=False))
for s in (0,hr): q=Q1+u*s; ax.plot(*np.array([q-60*wv,q+60*wv]).T,'r--')
ax.set_aspect('equal');ax.grid();plt.savefig('outline.png',dpi=80)
