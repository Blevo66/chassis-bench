import sys,trimesh,numpy as np
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
m=trimesh.load(sys.argv[1]); title=sys.argv[3] if len(sys.argv)>3 else ''
fig=plt.figure(figsize=(16,8),dpi=130)
for k,(el,az) in enumerate([(35,-60),(-30,120)]):
    ax=fig.add_subplot(1,2,k+1,projection='3d')
    tris=m.vertices[m.faces]; nrm=m.face_normals
    L=np.array([0.3,-0.5,0.8]);L/=np.linalg.norm(L); sh=0.35+0.65*np.abs(nrm@L)
    col=np.c_[np.outer(sh,[0.55,0.6,0.68]),np.ones(len(sh))]
    pc=Poly3DCollection(tris,facecolors=col,edgecolors='none'); ax.add_collection3d(pc)
    c=m.bounds.mean(0); r=(m.bounds[1]-m.bounds[0]).max()/2*0.62
    ax.set_xlim(c[0]-r,c[0]+r);ax.set_ylim(c[1]-r,c[1]+r);ax.set_zlim(c[2]-r,c[2]+r)
    ax.view_init(el,az); ax.set_box_aspect((1,1,1)); ax.axis('off')
fig.suptitle(title); plt.tight_layout(); plt.savefig(sys.argv[2])
