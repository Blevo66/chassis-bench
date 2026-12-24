import gmsh,sys
h=float(sys.argv[1])
gmsh.initialize(); gmsh.option.setNumber('General.Terminal',1)
gmsh.model.occ.importShapes('fused.brep'); gmsh.model.occ.synchronize()
gmsh.option.setNumber('Mesh.MeshSizeMax',h); gmsh.option.setNumber('Mesh.MeshSizeMin',h/4)
gmsh.option.setNumber('Mesh.MeshSizeFromCurvature',10)
gmsh.option.setNumber('Mesh.ElementOrder',2); gmsh.option.setNumber('Mesh.Algorithm3D',1); gmsh.option.setNumber('Mesh.SecondOrderLinear',1)
gmsh.model.addPhysicalGroup(3,[v[1] for v in gmsh.model.getEntities(3)],1)
gmsh.model.mesh.generate(3); gmsh.option.setNumber('Mesh.MshFileVersion',2.2); gmsh.write('r.msh'); gmsh.finalize()
