"""Small spherical-earth helpers shared by the mountain pipeline.

Everything is vectorised with numpy. Distances are metres, angles degrees.
A sphere is plenty for scenes a few tens of kilometres across.
"""
import math

import numpy as np

R_EARTH = 6371008.8
K_REFRACTION = 0.13                      # standard atmospheric refraction coefficient
R_EFF = R_EARTH / (1 - K_REFRACTION)     # effective radius for line-of-sight curvature


def destination(lat, lon, az_deg, d_m):
    """Great-circle destination from (lat, lon) after d_m metres on bearing az_deg.

    az_deg and d_m broadcast against each other, so a (n_az, 1) column of
    bearings and a (1, n_d) row of distances gives an (n_az, n_d) grid.
    """
    p1, l1 = math.radians(lat), math.radians(lon)
    th = np.radians(az_deg)
    dl = np.asarray(d_m, dtype=np.float64) / R_EARTH
    sp2 = math.sin(p1) * np.cos(dl) + math.cos(p1) * np.sin(dl) * np.cos(th)
    p2 = np.arcsin(np.clip(sp2, -1, 1))
    l2 = l1 + np.arctan2(np.sin(th) * np.sin(dl) * math.cos(p1), np.cos(dl) - math.sin(p1) * sp2)
    return np.degrees(p2), np.degrees(l2)


def inverse(lat1, lon1, lat2, lon2):
    """Initial bearing (degrees, 0..360) and great-circle distance (m) from point 1 to point 2."""
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dl = np.radians(np.asarray(lon2, dtype=np.float64) - lon1)
    dp = p2 - p1
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    d = 2 * R_EARTH * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
    y = np.sin(dl) * np.cos(p2)
    x = np.cos(p1) * np.sin(p2) - np.sin(p1) * np.cos(p2) * np.cos(dl)
    az = np.degrees(np.arctan2(y, x)) % 360.0
    return az, d


def elevation_angle(h, d, h0):
    """Apparent elevation angle (degrees) of terrain height h at distance d from an eye at h0.

    Includes earth curvature and standard refraction.
    """
    d = np.maximum(np.asarray(d, dtype=np.float64), 1e-6)
    return np.degrees(np.arctan2(np.asarray(h) - d * d / (2 * R_EFF) - h0, d))


def wrap180(a):
    """Wrap an angle difference into [-180, 180)."""
    return (np.asarray(a) + 180.0) % 360.0 - 180.0


def local_xy(lat, lon, lat0, lon0):
    """Metres east and north of (lat0, lon0) on a local equirectangular plane."""
    k = math.pi / 180 * R_EARTH
    x = (np.asarray(lon) - lon0) * k * math.cos(math.radians(lat0))
    y = (np.asarray(lat) - lat0) * k
    return x, y


def path_length_2d(lat, lon):
    """Cumulative horizontal length (m) along a polyline, starting at 0."""
    lat, lon = np.asarray(lat), np.asarray(lon)
    if len(lat) < 2:
        return np.zeros(len(lat))
    _, seg = inverse(lat[:-1], lon[:-1], lat[1:], lon[1:])
    return np.concatenate([[0.0], np.cumsum(seg)])
