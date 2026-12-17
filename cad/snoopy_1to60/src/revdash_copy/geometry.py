"""geometry.py - A-90 Orlyonok 1:30 lifting-surface geometry for gevlm.

All lengths in metres (model scale), angles in degrees in the API.
See README.md for sources and every assumption.
"""
import numpy as np
from gevlm import Surface

SCALE = 30.0
# --- full-scale A-90 (sources in README) ---
FS = dict(span=31.5, area=304.6, le_sweep_deg=15.0,
          tail_area=121.0)
# --- assumptions (not published; see README) ---
ASSUME = dict(taper=0.65, dihedral_deg=0.0,
              tail_AR=2.5, tail_taper=0.5, tail_le_sweep_deg=30.0,
              tail_arm_fs=26.0,       # m, wing MAC c/4 -> tail MAC c/4 (full scale)
              tail_height_fs=11.0,    # m, tail plane above wing TE plane (full scale)
              tail_incidence_deg=-2.0)  # relative to wing chord


def cosspace(n):
    return 0.5 * (1 - np.cos(np.linspace(0, np.pi, n + 1)))


def wing_planform(span, croot, ctip, le_sweep_deg, dihedral_deg=0.0):
    """Return functions giving LE x, chord, z-offset vs y (unpitched)."""
    t = np.tan(np.radians(le_sweep_deg)); td = np.tan(np.radians(dihedral_deg))
    def le(y): return t * np.abs(y)
    def ch(y): return croot + (ctip - croot) * np.abs(y) / (span / 2)
    def dz(y): return td * np.abs(y)
    return le, ch, dz


def mac_of(span, croot, ctip, le_sweep_deg):
    lam = ctip / croot
    mac = 2 / 3 * croot * (1 + lam + lam ** 2) / (1 + lam)
    ymac = span / 6 * (1 + 2 * lam) / (1 + lam)
    xle_mac = np.tan(np.radians(le_sweep_deg)) * ymac
    return mac, ymac, xle_mac


def a90_dims(scale=SCALE, taper=None):
    taper = ASSUME['taper'] if taper is None else taper
    b = FS['span'] / scale; S = FS['area'] / scale ** 2
    cr = 2 * S / (b * (1 + taper)); ct = taper * cr
    mac, ymac, xle_mac = mac_of(b, cr, ct, FS['le_sweep_deg'])
    St = FS['tail_area'] / scale ** 2
    bt = np.sqrt(ASSUME['tail_AR'] * St)
    crt = 2 * St / (bt * (1 + ASSUME['tail_taper'])); ctt = ASSUME['tail_taper'] * crt
    mact, ymact, xlemact = mac_of(bt, crt, ctt, ASSUME['tail_le_sweep_deg'])
    lt = ASSUME['tail_arm_fs'] / scale
    # tail root LE x so that tail MAC c/4 is lt aft of wing MAC c/4
    xt0 = (xle_mac + 0.25 * mac) + lt - (xlemact + 0.25 * mact)
    return dict(b=b, S=S, cr=cr, ct=ct, AR=b ** 2 / S, cmean=S / b, mac=mac,
                xle_mac=xle_mac, ymac=ymac,
                bt=bt, St=St, crt=crt, ctt=ctt, mact=mact, xt0=xt0, lt=lt,
                zt=ASSUME['tail_height_fs'] / scale,
                Vh=St * lt / (S * mac))


def rotate_pitch(P, theta_deg, pivot):
    """Nose-up pitch by theta about the y-axis through pivot."""
    th = np.radians(theta_deg)
    x, z = P[..., 0] - pivot[0], P[..., 2] - pivot[2]
    out = P.copy()
    out[..., 0] = pivot[0] + x * np.cos(th) + z * np.sin(th)
    out[..., 2] = pivot[2] - x * np.sin(th) + z * np.cos(th)
    return out


def lifting_surface(span, croot, ctip, le_sweep, nx, ny, x0=0.0, z0=0.0,
                    dihedral=0.0, incidence=0.0):
    le, ch, dz = wing_planform(span, croot, ctip, le_sweep, dihedral)
    y = -span / 2 + span * cosspace(ny)
    s = np.linspace(0, 1, nx + 1)            # uniform chordwise (1/4-3/4 rule)
    Y, Sx = np.meshgrid(y, s)                # (nx+1, ny+1)
    X = x0 + le(Y) + Sx * ch(Y)
    Z = z0 + dz(Y) + 0 * X
    C = np.stack([X, Y, Z], -1)
    if incidence:
        piv = np.array([x0 + le(0) + 0.25 * ch(0), 0, z0])
        C = rotate_pitch(C, incidence, piv)
    return C


def endplate(wing_C, side, z_bottom, nz):
    """Vertical lattice under the wing tip chord (side=0 for -y tip, -1 for +y),
    from the tip chord line down to a horizontal bottom edge at z_bottom.
    Lattice index i chordwise, j from bottom to top for the +y tip (normal
    consistency is irrelevant for the solver)."""
    tip = wing_C[:, side, :]                 # (nx+1, 3)
    f = np.linspace(0, 1, nz + 1)
    bot = tip.copy(); bot[:, 2] = z_bottom
    C = bot[:, None, :] + f[None, :, None] * (tip - bot)[:, None, :]
    if side == 0:
        C = C[:, ::-1, :]
    return C


def build(config, h, theta_deg, nx=24, ny=30, nz=6, nxt=8, nyt=16, dims=None,
          rect=None, ep_gap=None, ep_depth=None, tail=False):
    """Build surfaces at pitch theta and TE clearance h (fraction of reference chord).
    config: 'a90' (swept tapered A-90 planform) or 'rect' (rect=(span, chord)).
    ep_gap : endplate gap / chord under a horizontal endplate bottom edge (or None).
    ep_depth: endplate depth below tip chord / chord (alternative, Fig 9.4 style).
    h is the clearance of the LOWEST wing trailing-edge point.
    Returns surfaces, cref, Sref, bref, reference point (wing MAC LE at height)."""
    if config == 'a90':
        d = dims or a90_dims()
        C = lifting_surface(d['b'], d['cr'], d['ct'], FS['le_sweep_deg'], nx, ny,
                            dihedral=ASSUME['dihedral_deg'])
        cref, Sref, bref, xle_ref = d['mac'], d['S'], d['b'], d['xle_mac']
    else:
        span, chord = rect
        C = lifting_surface(span, chord, chord, 0.0, nx, ny)
        cref, Sref, bref, xle_ref = chord, span * chord, span, 0.0
        d = None
    pivot = np.array([C[-1, :, 0].min(), 0, 0])   # root TE
    C = rotate_pitch(C, theta_deg, pivot)
    shift = h * cref - C[-1, :, 2].min()
    C[..., 2] += shift
    surfs = [Surface('wing', C)]
    if ep_gap is not None or ep_depth is not None:
        for side in (0, -1):
            if ep_gap is not None:
                zb = ep_gap * cref
            else:
                zb = C[-1, side, 2] - ep_depth * cref   # depth measured at TE
            if C[:, side, 2].min() - zb > 1e-4 * cref:
                surfs.append(Surface('endplate', endplate(C, side, zb, nz)))
    if tail:
        T = lifting_surface(d['bt'], d['crt'], d['ctt'], ASSUME['tail_le_sweep_deg'],
                            nxt, nyt, x0=d['xt0'], z0=d['zt'],
                            incidence=ASSUME['tail_incidence_deg'])
        T = rotate_pitch(T, theta_deg, pivot)
        T[..., 2] += shift
        surfs.append(Surface('tail', T))
    ref_pt = rotate_pitch(np.array([xle_ref, 0, 0.0]), theta_deg, pivot)
    ref_pt[2] += shift
    return surfs, dict(cref=cref, Sref=Sref, bref=bref, ref=ref_pt,
                       xle_ref=xle_ref, pivot=pivot)
