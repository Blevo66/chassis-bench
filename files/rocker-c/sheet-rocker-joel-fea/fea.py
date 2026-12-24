import numpy as np,meshio,time,sys
from skfem import *
from skfem.models.elasticity import linear_elasticity,lame_parameters
import pyamg
m=meshio.read('r.msh'); tet=[c.data for c in m.cells if c.type=='tetra10'][0]
pts=m.points
# skfem MeshTet2 from tetra10: gmsh node order 0-3 vertices, edges 4:(0,1) 5:(1,2) 6:(2,0) 7:(3,0) 8:(3,2) 9:(3,1)
mesh=MeshTet(pts[:,:].T.copy(), tet[:,:4].T.copy())
# remove unused points
used=np.unique(tet[:,:4]); remap=-np.ones(len(pts),int); remap[used]=np.arange(len(used))
mesh=MeshTet(pts[used].T.copy(), remap[tet[:,:4]].T.copy())
print('verts',mesh.p.shape[1],'tets',mesh.t.shape[1])
e=ElementVector(ElementTetP2()); ib=Basis(mesh,e,intorder=3)
E,nu=210000.,0.3
t0=time.time(); K=asm(linear_elasticity(*lame_parameters(E,nu)),ib); print('K',K.shape,round(time.time()-t0,1))
X=ib.doflocs  # (3,ndof)
P=np.array([0,0.]); S=np.array([-166.8,64.4]); D=np.array([-100.5,-100.3])
def near(c,r): return np.hypot(X[0]-c[0],X[1]-c[1])<=r
F_S=float(sys.argv[1]) if len(sys.argv)>1 else 11000.
dS=-np.array([0.360,0.933]); dD=np.array([-0.706,0.708]); F_D=F_S*178.8/142.0
f=np.zeros(K.shape[0])
def apply(c,r,dirv,F):
    # nodes on hole surface whose outward radial dir faces the load (bolt bears on that side): radial . (-dir) > 0.3 ... bolt pushes material along dir
    idx=np.where(near(c,r))[0]; 
    rad=np.vstack([X[0,idx]-c[0],X[1,idx]-c[1]]); rad/=np.linalg.norm(rad,axis=0)+1e-12
    # bolt pushes the rocker in dirv, contact on hole side where radial points opposite to dirv
    sel=idx[(rad.T@dirv)< -0.3]
    # pick dofs: x for comp0, y for comp1 -> use dof numbering of ib: nodal dofs per component
    return sel
# separate x/y dofs
dx=ib.nodal_dofs[0]; dy=ib.nodal_dofs[1]; dz=ib.nodal_dofs[2]
# hole-surface DOF sets using all dofs (vertex+edge); work on dof positions per component
def comp_sets(c,r,dirv):
    sx=apply(c,r,dirv,0); return sx
allx=np.concatenate([ib.nodal_dofs[0],ib.edge_dofs[0]]); ally=np.concatenate([ib.nodal_dofs[1],ib.edge_dofs[1]]); allz=np.concatenate([ib.nodal_dofs[2],ib.edge_dofs[2]])
def surf_select(c,r,dirv,comp):
    pos=X[:,comp]; d=np.hypot(pos[0]-c[0],pos[1]-c[1]); k=d<=r
    rad=np.vstack([pos[0]-c[0],pos[1]-c[1]])/(d+1e-12)
    ok=k&((rad.T@dirv)<-0.3); return comp[ok]
for c,r,dv,F in ((S,5.1,dS,F_S),(D,5.5,dD,F_D)):
    sx=surf_select(c,r,dv,allx); sy=surf_select(c,r,dv,ally)
    f[sx]+=F*dv[0]/len(sx); f[sy]+=F*dv[1]/len(sy)
    print('load',c,len(sx),'dofs')
fix=np.concatenate([a[np.hypot(X[0,a]-P[0],X[1,a]-P[1])<=5.1] for a in (allx,ally,allz)])
# also kill rigid z rotation/translation via fixing z at S and D hole dofs? P fixed fully handles all 6 rigid modes (hole surface ring)
print('fixed',len(fix))
D_=fix; I=ib.complement_dofs(D_)
Kc=K.tocsr(); Ki=Kc[I][:,I]; fi=f[I]
t0=time.time()
Xi=X[:,I]; n=len(I); B=np.zeros((n,6))
comp=np.zeros(K.shape[0],int); 
for c,arr in enumerate((allx,ally,allz)): comp[arr]=c
ci=comp[I]
for c in range(3): B[ci==c,c]=1
x_,y_,z_=Xi
B[ci==0,3]=-y_[ci==0]; B[ci==1,3]=x_[ci==1]
B[ci==1,4]=-z_[ci==1]; B[ci==2,4]=y_[ci==2]
B[ci==2,5]=-x_[ci==2]; B[ci==0,5]=z_[ci==0]
ml=pyamg.smoothed_aggregation_solver(Ki.tocsr(),B=B,symmetry='hermitian',strength=('symmetric',{'theta':0.0}),max_coarse=1000)
x0=np.zeros(Ki.shape[0]); res=[]
ui=ml.solve(fi,x0=x0,tol=1e-8,accel='cg',maxiter=600,residuals=res)
print('solve',round(time.time()-t0,1),'iters',len(res),'res',res[-1]/res[0])
u=np.zeros(K.shape[0]); u[I]=ui
# stresses at element quadrature -> element mean & nodal average
lam,mu=lame_parameters(E,nu)
du=ib.interpolate(u).grad  # (3,3,nel,nqp)
eps=0.5*(du+np.transpose(du,(1,0,2,3)))
tr=np.einsum('iiek->ek',eps)
sig=2*mu*eps; 
for i in range(3): sig[i,i]+=lam*tr
s=sig
vm=np.sqrt(0.5*((s[0,0]-s[1,1])**2+(s[1,1]-s[2,2])**2+(s[2,2]-s[0,0])**2)+3*(s[0,1]**2+s[1,2]**2+s[0,2]**2))
vme=vm.mean(axis=1)
# nodal average to vertices
nv=mesh.p.shape[1]; acc=np.zeros(nv); cnt=np.zeros(nv)
for k in range(4): np.add.at(acc,mesh.t[k],vme); np.add.at(cnt,mesh.t[k],1)
vmn=acc/np.maximum(cnt,1)
disp=np.sqrt(u[ib.nodal_dofs[0]]**2+u[ib.nodal_dofs[1]]**2+u[ib.nodal_dofs[2]]**2)
cen=mesh.p[:,mesh.t].mean(axis=1)
np.savez('res.npz',p=mesh.p,t=mesh.t,vmn=vmn,vme=vme,cen=cen,disp=disp)
print('max elem VM',vme.max().round(),'p99.9',np.percentile(vme,99.9).round(),'p99',np.percentile(vme,99).round(),'max nodal',vmn.max().round(),'max disp',disp.max().round(3))
order=np.argsort(-vme)[:15]
for o in order: print(np.round(cen[:,o],1),vme[o].round())
