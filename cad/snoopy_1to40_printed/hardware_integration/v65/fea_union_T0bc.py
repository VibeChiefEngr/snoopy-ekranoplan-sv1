import cadquery as cq
b = cq.importers.importStep('v65/T0b_stub_pylon_v65.step').val(); c = cq.importers.importStep('v65/T0c_nacelle_cr2805_v65.step').val()
print('T0c zmin', c.BoundingBox().zmin, 'T0b zmax', b.BoundingBox().zmax, 'valid', b.isValid(), c.isValid())
dz = b.BoundingBox().zmax - c.BoundingBox().zmin
u = b.fuse(c.translate(cq.Vector(0, 0, dz - 0.01)))
u = u.clean() if u.clean().isValid() else u
print('union valid', u.isValid(), 'solids', len(u.Solids()), 'vol', u.Volume() / 1000)
cq.exporters.export(u, 'v65/FEA_T0bc_union_v65.step')
