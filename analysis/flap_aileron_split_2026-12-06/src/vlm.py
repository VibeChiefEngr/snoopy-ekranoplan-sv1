"""Compact horseshoe-vortex-lattice (VLM) with image method for ground effect.
Frame = body FRD (x fwd, y right, z down), origin at CG, SI units. Air relative to body: U = -(Vb + w x r).
Forces: Kutta-Joukowski on bound segments with local U (incl. rotation) + induced velocity at segment midpoints.
Ground effect: water plane {P.N = d}; each horseshoe gets an image (mirror geometry, circulation -G).
Wake: trailing legs along body -x (linearised, standard).  [METHOD: Katz & Plotkin Low-Speed Aerodynamics ch.12]"""
import numpy as np
RHO = 1.225
LFAR = 500.0

def _seg(P, A, B, eps=1e-4):
    """velocity at points P (N,3) from unit-circulation straight segments A->B (M,3): returns (N,M,3)"""
    r1 = P[:, None, :] - A[None]; r2 = P[:, None, :] - B[None]
    c = np.cross(r1, r2)
    c2 = np.sum(c * c, -1)
    l1 = np.linalg.norm(r1, axis=-1); l2 = np.linalg.norm(r2, axis=-1)
    r0 = (B - A)[None]
    dot = np.sum(r0 * (r1 / np.maximum(l1, 1e-12)[..., None] - r2 / np.maximum(l2, 1e-12)[..., None]), -1)
    k = np.where(c2 > (eps * np.linalg.norm(r0, axis=-1)) ** 2, dot / np.maximum(c2, 1e-30), 0.0)
    return k[..., None] * c / (4 * np.pi)

def horseshoe(P, A, B):
    d = np.array([-1.0, 0, 0]) * LFAR
    return _seg(P, A, B) + _seg(P, B, B + d) + _seg(P, A + d, A)

def horseshoe_img(P, A, B, N, dist):
    """image horseshoes (mirror about plane X.N = dist); circulation sign flipped by caller"""
    def m(X): return X - 2 * (np.sum(X * N, -1) - dist)[..., None] * N
    d = np.array([-1.0, 0, 0]) * LFAR
    Am, Bm = m(A), m(B); Amf, Bmf = m(A + d), m(B + d)
    return _seg(P, Am, Bm) + _seg(P, Bm, Bmf) + _seg(P, Amf, Am)

def rodrigues(n, a, th):
    a = a / np.linalg.norm(a)
    return n * np.cos(th) + np.cross(a, n) * np.sin(th) + a * np.dot(a, n) * (1 - np.cos(th))

class Lattice:
    def __init__(self):
        self.A = []; self.B = []; self.CP = []; self.N = []; self.tag = []; self.hax = []; self.comp = []; self.area = []
    def add_surface(self, comp, le, chord, rows, hinge_fn, tagfn, normal_sign=-1.0, kind='h', inc_deg=0.0, pivot=None):
        """le: (ns+1,3) LE points; chord: (ns+1) lengths along -x (aft); rows(j) -> chordwise fractions array (strip j, at both stations
        use the fraction list for the strip); tagfn(j,k) -> (tag, hinge-axis)"""
        ns = len(le) - 1
        def pt(j, f):
            p = le[j] + np.array([-1.0, 0, 0]) * chord[j] * f
            return p
        for j in range(ns):
            fr = rows(j)
            for k in range(len(fr) - 1):
                f0, f1 = fr[k], fr[k + 1]
                P00, P10 = pt(j, f0), pt(j, f1); P01, P11 = pt(j + 1, f0), pt(j + 1, f1)
                A = P00 + 0.25 * (P10 - P00); B = P01 + 0.25 * (P11 - P01)
                C = 0.5 * ((P00 + 0.75 * (P10 - P00)) + (P01 + 0.75 * (P11 - P01)))
                n = np.cross(P10 - P00 + P11 - P01, P01 - P00 + P11 - P10)
                n = n / np.linalg.norm(n)
                if n[2 if kind == 'h' else 1] * normal_sign < 0: n = -n
                # incidence (rotate about pivot axis y) : applied by caller on geometry instead
                tg, ax = tagfn(j, k)
                self.A.append(A); self.B.append(B); self.CP.append(C); self.N.append(n); self.tag.append(tg); self.hax.append(ax); self.comp.append(comp)
                self.area.append(0.5 * np.linalg.norm(np.cross(P11 - P00, P01 - P10)))
    def finish(self):
        for k in ('A', 'B', 'CP', 'N', 'hax'): setattr(self, k, np.array(getattr(self, k)))
        self.comp = np.array(self.comp); self.tag = np.array(self.tag); self.area = np.array(self.area)
        self.M = self.A.shape[0]; self.mid = 0.5 * (self.A + self.B); self.l = self.B - self.A
        return self

    def influence(self, ge=None):
        """matrix of normal velocity at control points per unit circulation (and full velocity at midpoints)"""
        V = horseshoe(self.CP, self.A, self.B)            # (M,M,3)
        Vm = horseshoe(self.mid, self.A, self.B)
        if ge is not None:
            N, d = ge
            V = V - horseshoe_img(self.CP, self.A, self.B, N, d)
            Vm = Vm - horseshoe_img(self.mid, self.A, self.B, N, d)
        self._Vcp = V; self._Vmid = Vm
        self.Amat = np.einsum('ijk,ik->ij', V, self.N)
        self._lu = np.linalg.inv(self.Amat)
        return self

    def solve(self, Vb, w, defl=None, cg=np.zeros(3), V0=None, dU=None):
        """Vb body velocity (3), w body rates, defl dict tag->deg (TE-down +). returns force (3) and moment (3) about cg [N, N m] and per-comp"""
        U = -(Vb[None] + np.cross(w[None], self.CP - cg))
        if dU is not None: U = U + dU
        Nn = self.N.copy()
        if defl:
            for i, (tg, ax) in enumerate(zip(self.tag, self.hax)):
                if tg in defl and defl[tg] != 0.0:
                    Nn[i] = rodrigues(self.N[i], ax, np.radians(defl[tg]))
        rhs = -np.sum(U * Nn, -1)
        G = self._lu @ rhs
        Umid = -(Vb[None] + np.cross(w[None], self.mid - cg)) + np.einsum('ijk,j->ik', self._Vmid, G)
        F = RHO * G[:, None] * np.cross(Umid, self.l)
        Mo = np.cross(self.mid - cg, F)
        out = {}
        for c in np.unique(self.comp):
            m = self.comp == c
            out[c] = (F[m].sum(0), Mo[m].sum(0))
        return F.sum(0), Mo.sum(0), out, G
