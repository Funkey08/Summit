"""Cached HTTP downloads and Overpass queries.

Every response is cached so a rebuild is offline and deterministic once the
cache is warm. The cache lives outside the repo (about 1 GB of elevation
tiles), because the repo sits in a synced OneDrive folder:
$SUMMIT_CACHE if set, otherwise ~/Library/Caches/Summit/mountains.
"""
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("SUMMIT_CACHE") or os.path.expanduser("~/Library/Caches/Summit/mountains")
USER_AGENT = ("SummitMountainBuilder/1.0 (offline data pipeline for the Summit focus app; "
              "https://github.com/Funkey08/Summit)")

OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]


class NotFound(Exception):
    pass


def cache_path(*parts):
    path = os.path.join(CACHE, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def download(url, path, timeout=180, tries=4, data=None, quiet=False):
    """Download url to path (atomically) unless it is already cached.

    A 404 is remembered with a `.missing` marker so missing ocean tiles are
    not re-requested on every build.
    """
    if os.path.exists(path):
        return path
    if os.path.exists(path + ".missing"):
        raise NotFound(url)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
            if not quiet:
                print(f"    fetch {url[:110]}", flush=True)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            tmp = f"{path}.{os.getpid()}.part"
            with open(tmp, "wb") as f:
                f.write(body)
            os.replace(tmp, path)
            return path
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                open(path + ".missing", "w").close()
                raise NotFound(url)
            last = e
        except Exception as e:  # network hiccup: back off and retry
            last = e
        time.sleep(2 + 4 * attempt)
    raise RuntimeError(f"download failed after {tries} tries: {url}: {last}")


def get_json(url, name, timeout=180):
    path = cache_path("http", name)
    download(url, path, timeout=timeout)
    with open(path) as f:
        return json.load(f)


def overpass(query, timeout=240):
    """Run an Overpass QL query, cached on disk by the hash of the query text."""
    key = hashlib.sha1(query.encode()).hexdigest()[:16]
    path = cache_path("osm", key + ".json")
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    data = urllib.parse.urlencode({"data": query}).encode()
    last = None
    for attempt in range(6):
        url = OVERPASS_MIRRORS[attempt % len(OVERPASS_MIRRORS)]
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
            print(f"    overpass {url.split('/')[2]} ({len(query)} chars)", flush=True)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            result = json.loads(body)
            if "remark" in result and "runtime error" in result["remark"]:
                raise RuntimeError(result["remark"])
            tmp = f"{path}.{os.getpid()}.part"
            with open(tmp, "wb") as f:
                f.write(body)
            os.replace(tmp, path)
            time.sleep(1.0)  # be polite to the public instances
            return result
        except Exception as e:
            last = e
            time.sleep(3 + 5 * attempt)
    raise RuntimeError(f"overpass failed: {last}")
