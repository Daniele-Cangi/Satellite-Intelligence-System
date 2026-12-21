"""Short 6-DoF Velodyne odometry using raw NCLT points alone."""

import struct
import tarfile
import zlib

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation


GRID = np.arange(-2_000_000, 12_000_001, 400_000)
PERIOD = 552.96
HEADER = struct.Struct('<8sIQI')
MOUNT = Rotation.from_euler('xyz', [.807, .166, -90.703], degrees=True).as_matrix()
ORIGIN = np.array([.002, -.004, -.957])


def packets(stream, day):
    """Read only complete packets within a known gzip prefix. Ignore the final fragment."""
    inflate = zlib.decompressobj(31)
    buf = b''
    remaining = None
    while part := stream.read(1024**2):
        buf += inflate.decompress(part)
        if remaining is None:
            member = tarfile.TarInfo.frombuf(buf[:512], 'ascii', 'strict')
            if member.name != day+'/velodyne_hits.bin' or not member.isfile():
                raise ValueError('unexpected Velodyne member')
            remaining = member.size
            buf = buf[512:]
        offset = 0
        while len(buf)-offset >= 24 and remaining:
            magic, n, t, _ = HEADER.unpack_from(buf, offset)
            size = 24+n*8
            if magic != b'\x9c\xad'*4 or n > 384 or size > remaining:
                raise ValueError('invalid packet')
            if len(buf)-offset < size:
                break
            yield t, buf[offset+24:offset+size]
            offset += size
            remaining -= size
        buf = buf[offset:]
        if not remaining:
            return


def sweeps(stream, day, first):
    """100 ms centered scans on the fixed time grid. Retain all host tag increments."""
    targets = ((first + 15*np.arange(12))[:, None]*1_000_000 + GRID).ravel()
    tags, points = [], []
    i = 0
    for t, hits in packets(stream, day):
        if tags and t <= tags[-1]:
            raise ValueError('non-increasing packet clock')
        tags.append(t)
        while t > targets[i]+50_000:
            yield points
            points = []
            i += 1
            if i == len(targets):
                return np.array(tags)
        if t >= targets[i]-50_000:
            points.append((t-targets[i], hits))
    return np.array(tags)


def cloud(samples):
    """XYZ in vehicle axes. Thin low returns to limit domination by pavement."""
    raw = np.frombuffer(b''.join(p for _, p in samples), '<u2').reshape(-1, 4)
    xyz = (raw[::3, :3]*.005-100.) @ MOUNT.T + ORIGIN
    radius = np.hypot(xyz[:, 0], xyz[:, 1])
    good = (radius >= 1.5) & (radius < 40) & (xyz[:, 2] > -6)
    xyz = xyz[good & ((xyz[:, 2] < -.25) | (np.arange(len(xyz)) % 5 == 0))]
    if len(xyz) > 4000:
        xyz = xyz[np.linspace(0, len(xyz)-1, 4000, dtype=int)]
    return xyz


def planes(points):
    """PCA normals over local patches. Omit isolated points and line-like patches."""
    dist, ix = cKDTree(points).query(points, k=10)
    around = points[ix]
    centered = around - around.mean(axis=1, keepdims=True)
    values, axes = np.linalg.eigh(centered.transpose(0, 2, 1) @ centered)
    keep = ((dist[:, -1] < 2.) & (values[:, 1] > .002)
            & (values[:, 0] < .15*values[:, 1]))
    return points[keep], axes[keep, :, 0]


def fit(old, new, rot, delta):
    """Robust point-to-plane ICP, mapping the later body frame to the earlier one."""
    ref, normals = planes(old)
    if len(ref) < 60:
        raise ValueError('few planes')
    tree = cKDTree(ref)
    sample = new[::max(1, len(new)//900)]
    for iteration in range(12):
        xyz = sample @ rot.T + delta
        dist, ix = tree.query(xyz, distance_upper_bound=1.2)
        good = np.isfinite(dist)
        x, idx = xyz[good], ix[good]
        n = normals[idx]
        err = ((ref[idx] - x)*n).sum(axis=1)
        jac = np.column_stack((n, np.cross(x, n)))
        weight = 1/(1+(err/(.3 if iteration < 3 else .09))**2)
        rhs = jac.T * weight
        info = rhs @ jac
        step = np.linalg.solve(info + np.eye(6)*1.e-6, rhs @ err)
        update = Rotation.from_rotvec(step[3:]).as_matrix()
        rot, delta = update @ rot, update @ delta + step[:3]
        if np.linalg.norm(step[:3]) + 5*np.linalg.norm(step[3:]) < .001:
            break
    # Smallest eigenvalue of translation information after eliminating rotations.
    coupling = info[:3, 3:]
    strength = np.linalg.eigvalsh(info[:3, :3] - coupling @ np.linalg.pinv(info[3:, 3:]) @ coupling.T)[0]
    return rot, delta, int((abs(err) < .15).sum()), float(strength)


def reconstruct(frames):
    position, attitude = np.zeros(3), np.eye(3)
    rot, move = np.eye(3), np.zeros(3)
    previous = None
    path = []
    for t, samples in zip(GRID, frames, strict=True):
        if len(samples) < 90 or samples[0][0] > -40_000 or samples[-1][0] < 40_000:
            raise ValueError('short sweep')
        current = cloud(samples)
        if len(current) < 100:
            raise ValueError('few points')
        count, strength = 0, 0.
        if previous is not None:
            rot, move, count, strength = fit(previous, current, rot, move)
            position = position + attitude @ move
            attitude = attitude @ rot
        path.append([int(t), *np.rint(position*1000).astype(int).tolist(),
                     *np.rint(attitude.ravel()*1.e6).astype(int).tolist(),
                     count, round(strength, 3), len(samples)])
        previous = current
    return path
