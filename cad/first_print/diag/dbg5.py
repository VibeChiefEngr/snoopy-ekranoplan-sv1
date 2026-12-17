import cadquery as cq
s=cq.importers.importStep('cad_out_rev2/step/hull_seg1.step').val()
x=150.0
print('x=150 occupancy: rows z 150..60 step 6 ; cols y 0..58 step 4 (# = solid)')
print('      '+''.join(f'{y:3d}' for y in range(0,60,4)))
for z in range(150,55,-6):
    print(f'{z:4d}  '+''.join('  #' if s.isInside(cq.Vector(x,y,z),1e-3) else '  .' for y in range(0,60,4)))
