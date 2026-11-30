"""Sun position in local apparent solar time (noon = sun due south/north).

Used to place in-game clocks so that 'summit at sunrise' or 'arrive in the
golden hour' actually happens at that moment for the peak's latitude and
typical climbing date. Declination uses Spencer's (1971) series.
"""
import math
import re

_MONTH_START = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]


def day_of_year(mmdd):
    m, d = (int(v) for v in mmdd.split("-"))
    return _MONTH_START[m - 1] + d


def declination(mmdd):
    g = 2 * math.pi / 365 * (day_of_year(mmdd) - 1)
    return (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g)
            - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
            - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))


def altitude(lat, mmdd, hour):
    """Sun altitude (degrees) at a local solar hour."""
    p, dec = math.radians(lat), declination(mmdd)
    H = math.radians(15 * (hour - 12))
    s = math.sin(p) * math.sin(dec) + math.cos(p) * math.cos(dec) * math.cos(H)
    return math.degrees(math.asin(max(-1, min(1, s))))


def hour_at_altitude(lat, mmdd, alt_deg, morning):
    p, dec = math.radians(lat), declination(mmdd)
    c = (math.sin(math.radians(alt_deg)) - math.sin(p) * math.sin(dec)) / (math.cos(p) * math.cos(dec))
    if not -1 <= c <= 1:
        raise ValueError(f"sun never reaches {alt_deg} deg at lat {lat} on {mmdd}")
    H = math.degrees(math.acos(c)) / 15
    return 12 - H if morning else 12 + H


def sunrise(lat, mmdd):
    return hour_at_altitude(lat, mmdd, -0.833, True)


def sunset(lat, mmdd):
    return hour_at_altitude(lat, mmdd, -0.833, False)


def resolve(expr, lat, mmdd):
    """Turn a clock expression into a solar hour.

    Numbers pass through. Strings: 'sunrise', 'sunset', 'golden-am', 'golden-pm'
    (sun 6 degrees up), with an optional offset in hours and an optional
    '+24'-style day offset, e.g. 'sunrise-0.3+24' or 'golden-pm'.
    """
    if isinstance(expr, (int, float)):
        return float(expr)
    m = re.fullmatch(r"(sunrise|sunset|golden-am|golden-pm)([+-]\d+(?:\.\d+)?)?(?:@(\d+))?", expr.strip())
    if not m:
        raise ValueError(f"bad clock expression {expr!r}")
    ev, off, day = m.group(1), float(m.group(2) or 0), int(m.group(3) or 0)
    base = {"sunrise": lambda: sunrise(lat, mmdd),
            "sunset": lambda: sunset(lat, mmdd),
            "golden-am": lambda: hour_at_altitude(lat, mmdd, 6.0, True),
            "golden-pm": lambda: hour_at_altitude(lat, mmdd, 6.0, False)}[ev]()
    return base + off + 24 * day
