#!/usr/bin/env python3
"""Track M slot 2 (c2): capture the Golden Age / Terrain looks as the app, one process at a time.

  python3 m-looks-in-app-capture.py stills <look> <hours> <peak,peak,...> [screens]
      screens: climb (08-climb-p040), ticket (01-expedition), both (default)
  python3 m-looks-in-app-capture.py frames <look> <peak> [n,fps]

Outputs: renders/m-looks-in-app/<peak>-<look>-hHH.00-app.png (climb),
         <peak>-<look>-ticket-hHH.00-app.png (ticket), 1280x820 via sips.
"""
import os, subprocess, sys, time, glob, shutil

NIGHT = "/Users/fmava/overnight-runs/summit/nights/2026-12-28"
APP = f"{NIGHT}/apps/Summit m-looks-in-app.app/Contents/MacOS/Summit"
OUT = f"{NIGHT}/renders/m-looks-in-app"
SCR = "/Users/fmava/.hermes/cache/scratch/M-2-c5/snap"
LOG = "/Users/fmava/.hermes/cache/scratch/M-2-c5/capture.log"
os.makedirs(OUT, exist_ok=True)


def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def run_app(env_extra, d, timeout=240):
    if os.path.isdir(d):
        for p in glob.glob(d + "/*.png") + glob.glob(d + "/frames/*"):
            os.remove(p)
    os.makedirs(d, exist_ok=True)
    env = dict(os.environ)
    env.update(env_extra)
    t0 = time.time()
    try:
        r = subprocess.run([APP, "--snapshot", d], env=env, capture_output=True, text=True, timeout=timeout)
        rc = r.returncode
    except subprocess.TimeoutExpired:
        rc = "timeout"
    return rc, time.time() - t0


def down(src, dst):
    subprocess.run(["sips", "-z", "820", "1280", src, "--out", dst], capture_output=True)


def stills(look, hours, peaks, screens="both"):
    only = []
    if screens in ("both", "climb"):
        only.append("08-climb-p040")
    if screens in ("both", "ticket"):
        only.append("01c-expedition-ticket-open")  # plain 01 shows the poster with the ticket closed
    for peak in peaks:
        for h in hours:
            d = f"{SCR}/{look}-{peak}-{h}"
            rc, dt = run_app({"SUMMIT_SNAPSHOT_ONLY": ",".join(only), "SUMMIT_SNAPSHOT_LOOK": look,
                              "SUMMIT_SNAPSHOT_PEAK": peak, "SUMMIT_SNAPSHOT_HOUR": str(h)}, d)
            hh = f"h{int(h):02d}.00"
            got = []
            c = f"{d}/08-climb-p040.png"
            if os.path.exists(c):
                down(c, f"{OUT}/{peak}-{look}-{hh}-app.png"); got.append("climb")
            t = f"{d}/01c-expedition-ticket-open.png"
            if os.path.exists(t):
                down(t, f"{OUT}/{peak}-{look}-ticket-{hh}-app.png"); got.append("ticket")
            log(f"stills {look} {peak} {hh}: rc={rc} {dt:.0f}s {got}")


def frames(look, peak, spec="66,11", hour=None):
    d = f"{SCR}/frames-{look}-{peak}" + (f"-h{hour}" if hour else "")
    env = {"SUMMIT_SNAPSHOT_ONLY": "zz-none", "SUMMIT_SNAPSHOT_LOOK": look,
           "SUMMIT_SNAPSHOT_PEAK": peak, "SUMMIT_SNAPSHOT_FRAMES": spec}
    if hour:
        env["SUMMIT_SNAPSHOT_HOUR"] = str(hour)
    rc, dt = run_app(env, d, timeout=600)
    n = len(glob.glob(f"{d}/frames/f*.png"))
    log(f"frames {look} {peak}: rc={rc} {dt:.0f}s {n} frames in {d}/frames")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        stills(sys.argv[2], [int(x) for x in sys.argv[3].split(",")], sys.argv[4].split(","),
               sys.argv[5] if len(sys.argv) > 5 else "both")
    elif mode == "frames":
        frames(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "66,11",
               sys.argv[5] if len(sys.argv) > 5 else None)
