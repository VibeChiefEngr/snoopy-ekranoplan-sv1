import math, numpy as np, trimesh
TAG = {(1, 0, 0): 'fwd-joint-down', (0, 1, 0): 'root-down', (0, -1, 0): 'root-down', (0, 0, 1): 'base-down'}
def rot_to_z(up):
    up = np.asarray(up, float); up /= np.linalg.norm(up); z = np.array([0, 0, 1.0]); v = np.cross(up, z); c = up @ z
    if np.linalg.norm(v) < 1e-12: return np.eye(4) if c > 0 else trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0])
    return trimesh.transformations.rotation_matrix(math.atan2(np.linalg.norm(v), c), v / np.linalg.norm(v))
