import numpy as np,trimesh
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
r=np.load('res.npz'); p=r['p']; t=r['t']; vm=r['vmn']; scale=float(__import__('sys').argv[1]) if len(__import__('sys').argv)>1 else 1
# boundary faces
f=np.vstack([t[[0,1,2]].T,t[[0,1,3]].T,t[[0,2,3]].T,t[[1,2,3]].T]); fs=np.sort(f,axis=1)
u,idx,cnt=np.unique(fs,axis=0,return_index=True,return_counts=True); bf=f[idx[cnt==1]]
V=p.T; tri=V[bf]; c=vm[bf].mean(1)*scale
fig,axs=plt.subplots(1,2,figsize=(18,8.5),dpi=120)
for ax,(side,lab) in zip(axs,((-1,'LEFT side (looking from -z)'),(1,'RIGHT side (looking from +z)'))):
    zc=tri[:,:,2].mean(1); order=np.argsort(zc*side)  # painter: far first
    pc=PolyCollection(tri[order][:,:,:2]*np.array([side*-1 if False else 1,1]),array=c[order],cmap='turbo',clim=(0,300),edgecolors='none')
    ax.add_collection(pc); ax.autoscale(); ax.set_aspect('equal'); ax.set_title(lab)
    if side==-1: ax.invert_xaxis()
    for nm,cc in (('P',(0,0)),('S',(-166.8,64.4)),('D',(-100.5,-100.3))): ax.text(cc[0],cc[1]+8,nm,fontsize=12,weight='bold',ha='center')
cb=fig.colorbar(pc,ax=axs,shrink=.8); cb.set_label('von Mises MPa (capped at 300, mild steel yield ~275)')
fig.suptitle(__import__('sys').argv[2] if len(__import__('sys').argv)>2 else '')
plt.savefig(__import__('sys').argv[3] if len(__import__('sys').argv)>3 else 'stress.png')
