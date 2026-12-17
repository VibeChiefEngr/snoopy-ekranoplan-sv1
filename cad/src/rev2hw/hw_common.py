import sys
sys.path[:0] = ['src/rev2hw']
from hwlib import *
def load_layout(path=None):
    L = pickle.load(open(path or os.path.join(CACHE, 'layout.pkl'), 'rb'))
    refs = L['refs']; _mc = {}
    def ref_meshes(i):
        r = refs[i]
        if r['kind'] == 'env': return r['meshes'], r['bbox']
        if i not in _mc:
            d = pickle.load(open(os.path.join(CACHE, 'mesh_' + r['key'] + '.pkl'), 'rb')); _mc[i] = (d['meshes'], d['bbox'])
        return _mc[i]
    def ref_shape(i):
        r = refs[i]
        return cq.Shape.importBrep(r['brep']) if r['kind'] == 'env' else load_brep(r['key'])
    for it in L['items']: it['meshes'], it['bbox'] = ref_meshes(it['ref'])
    return L, ref_shape
def world_meshes(it): return [(xf(v, it['M']), f) for v, f in it['meshes']]
