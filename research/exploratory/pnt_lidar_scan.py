"""Short planar paths using Hokuyo returns alone. Optional JIT for archive runs."""

from math import atan2, cos, sin, sqrt

import numpy as np

try:
    from numba import njit
except ImportError:
    def njit(**options):
        return lambda f: f


SCAN = np.dtype([('t', '<u8'), ('r', '<u2', (1081,))])
BEAM = np.pi / 720
RAYS = np.arange(-540, 541) * BEAM
CX, CY = np.cos(RAYS), np.sin(RAYS)


@njit(cache=True)
def points(row):
    x, y = np.zeros(1081), np.zeros(1081)
    nx, ny = np.zeros(1081), np.zeros(1081)
    for i in range(1081):
        r = row[i] * .005 - 100.
        if .45 <= r <= 29.9:
            x[i], y[i] = r * CX[i], r * CY[i]
    for i in range(2, 1079):
        if x[i] == 0 or x[i-2] == 0 or x[i+2] == 0:
            continue
        dx, dy = x[i+2] - x[i-2], y[i+2] - y[i-2]
        length = sqrt(dx*dx + dy*dy)
        if .015 < length < .25 + .035 * (row[i] * .005 - 100.):
            nx[i], ny[i] = dy / length, -dx / length
    return x, y, nx, ny


@njit(cache=True)
def register(old, new, dx, dy, yaw):
    """Point-to-line ICP. Transform the new scan into the preceding frame."""
    px, py, nx, ny = old
    x, y = new[:2]
    for iteration in range(9):
        co, si = cos(yaw), sin(yaw)
        a = b = c = d = e = f = g = h = k = 0.
        inliers = 0
        for i in range(0, 1081, 4):
            if x[i] == 0:
                continue
            rx, ry = x[i]*co - y[i]*si, x[i]*si + y[i]*co
            u, v = rx + dx, ry + dy
            j = int(round(atan2(v, u) / BEAM)) + 540
            best, index = .64, -1
            for m in range(max(2, j-16), min(j+17, 1079), 2):
                if nx[m] == 0 and ny[m] == 0:
                    continue
                dist = (u - px[m])**2 + (v - py[m])**2
                if dist < best:
                    best, index = dist, m
            if index < 0:
                continue
            l, n = nx[index], ny[index]
            z = ry*(-l) + rx*n
            err = l*(px[index] - u) + n*(py[index] - v)
            if abs(err) < .12:
                inliers += 1
            w = 1. / (1. + (err / (.20 if iteration < 2 else .075))**2)
            a += w*l*l
            b += w*l*n
            c += w*l*z
            d += w*n*n
            e += w*n*z
            f += w*z*z
            g += w*l*err
            h += w*n*err
            k += w*z*err
        # Symmetric 3x3 normal equations, with a geometry check on translation
        # after eliminating yaw (Schur complement).
        if f <= 1.e-6:
            return dx, dy, yaw, 0, 0.
        aa, bb, dd = a-c*c/f, b-c*e/f, d-e*e/f
        det = aa*dd - bb*bb
        strength = det / max(aa+dd, 1.e-9)
        if strength < .1:
            return dx, dy, yaw, inliers, strength
        p, q = g-c*k/f, h-e*k/f
        tx, ty = (dd*p - bb*q)/det, (aa*q - bb*p)/det
        rot = (k - c*tx - e*ty)/f
        dx, dy, yaw = dx + tx, dy + ty, yaw + rot
        if tx*tx + ty*ty + 25*rot*rot < 1.e-6:
            break
    return dx, dy, yaw, inliers, strength


@njit(cache=True, nogil=True)
def integrate(ranges, times):
    """Each input path starts at zero. No pose prior across windows."""
    out = np.zeros((len(times), 5))
    old = points(ranges[0])
    dx = dy = yaw = x = y = heading = 0.
    last = .2
    for i in range(1, len(times)):
        dt = (times[i] - times[i-1]) / 1.e6
        new = points(ranges[i])
        scale = dt / last
        dx, dy, yaw, count, geometry = register(old, new, dx*scale, dy*scale, yaw*scale)
        if dx*dx + dy*dy > (4.*dt)**2 or abs(yaw) > 2.*dt:
            dx = dy = yaw = 0.
            count = 0
        x += dx*cos(heading) - dy*sin(heading)
        y += dx*sin(heading) + dy*cos(heading)
        heading += yaw
        out[i, 0], out[i, 1], out[i, 2] = x, y, heading
        out[i, 3], out[i, 4] = count, geometry
        old, last = new, dt
    return out
