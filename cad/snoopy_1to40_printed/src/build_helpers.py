import numpy as np
def naca_pts(c, t, n=24):
    xs = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    yt = 5 * t * (0.2969 * np.sqrt(xs) - 0.1260 * xs - 0.3516 * xs ** 2 + 0.2843 * xs ** 3 - 0.1036 * xs ** 4)
    return [(x * c, y * c) for x, y in zip(xs, yt)] + [(x * c, -y * c) for x, y in zip(xs[::-1][1:-1], yt[::-1][1:-1])]
