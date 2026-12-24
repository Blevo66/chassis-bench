import gmsh,numpy as np,trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
gmsh.initialize(); gmsh.option.setNumber('General.Terminal',0)
vs=gmsh.model.occ.importShapes('r.step'); gmsh.model.occ.synchronize()
vols=[v for v in vs if v[0]==3]; plates=vols[0]; strips=vols[1:]
gmsh.option.setNumber('Mesh.MeshSizeMax',1.0); gmsh.model.mesh.generate(2)
fps=[]
for s in strips:
    # gather surface triangles of this volume
    _,surfs=gmsh.model.getAdjacencies(3,s[1]); tris=[]
    for sf in surfs:
        nt,nc,_=gmsh.model.mesh.getNodes(2,sf,includeBoundary=True); P={t:c for t,c in zip(nt,nc.reshape(-1,3))}
        et,etag,en=gmsh.model.mesh.getElements(2,sf)
        for e in en[0].reshape(-1,3): tris.append(Polygon([P[i][:2] for i in e]))
    fp=unary_union([t.buffer(0.02) for t in tris if t.area>1e-6]).buffer(-0.02).simplify(0.03)
    fps.append(fp); print(s, round(fp.area,1), fp.geom_type)
gmsh.model.mesh.clear()
new=[]
for fp in fps:
    fp=fp.buffer(-0.05)
    pts=[gmsh.model.occ.addPoint(x,y,-40) for x,y in list(fp.exterior.coords)[:-1]]
    ln=[gmsh.model.occ.addLine(pts[i],pts[(i+1)%len(pts)]) for i in range(len(pts))]
    cl=gmsh.model.occ.addCurveLoop(ln); sf=gmsh.model.occ.addPlaneSurface([cl])
    ex=gmsh.model.occ.extrude([(2,sf)],0,0,100); vol=[e for e in ex if e[0]==3][0]
    pieces,_=gmsh.model.occ.cut([vol],[plates],removeObject=True,removeTool=False); gmsh.model.occ.synchronize()
    for p in pieces:
        b=gmsh.model.getBoundingBox(*p)
        if b[2]>-39 and b[5]<59: new.append(p)
        else: gmsh.model.occ.remove([p],recursive=True)
    gmsh.model.occ.synchronize()
gmsh.model.occ.remove(strips,recursive=True); gmsh.model.occ.synchronize()
print('kept',new)
out,_=gmsh.model.occ.fuse([plates],new); gmsh.model.occ.synchronize()
print('after fuse',gmsh.model.getEntities(3))
gmsh.write('fused.brep'); gmsh.finalize()
