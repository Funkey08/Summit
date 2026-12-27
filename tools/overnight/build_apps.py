#!/usr/bin/env python3
"""Build a demo-mode app for every branch recorded in a night, one after another, incrementally.

    python3 tools/overnight/build_apps.py <night-dir> <main-clone> [--only slug,slug]

Uses one worktree (~/Code/summit-night/appbuild) and one DerivedData for all branches: each branch is checked
out in turn and built, so after the first full build the rest only recompile what changed (about a minute
each instead of three to five). Sets each record's `app` field to the copy in <night-dir>/apps/. Records
without a branch, and branches that no longer exist, are skipped with a note. Prints one line per branch.
"""
import json, os, subprocess, sys

night, clone = os.path.abspath(sys.argv[1]), os.path.abspath(os.path.expanduser(sys.argv[2]))
only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
here = os.path.dirname(os.path.abspath(__file__))
wt = os.path.expanduser("~/Code/summit-night/appbuild")
scratch = os.environ.get("SUMMIT_NIGHT_SCRATCH", os.path.expanduser("~/.hermes/cache/scratch/summit-night"))
env = dict(os.environ, SUMMIT_APP_DD=os.path.join(scratch, "dd-appbuild"))


def git(*a, cwd=None):
    return subprocess.run(["git", *a], cwd=cwd or clone, capture_output=True, text=True)


if not os.path.isdir(wt):
    os.makedirs(os.path.dirname(wt), exist_ok=True)
    r = git("worktree", "add", "--detach", wt)
    if r.returncode:
        sys.exit(f"cannot make {wt}: {r.stderr}")
rec_dir = os.path.join(night, "records")
built = {}  # branch -> app path relative to the night dir (several records may share one branch)
for f in sorted(os.listdir(rec_dir)):
    if not f.endswith(".json"):
        continue
    p = os.path.join(rec_dir, f)
    rec = json.load(open(p))
    slug, branch = rec.get("slug", f[:-5]), rec.get("branch")
    if only and slug not in only:
        continue
    if not branch:
        print(f"skip {slug}: no branch")
        continue
    # galleries of images made outside the app (pixel sets, new rendering methods) and audits need no app
    if rec.get("no_app") or (rec.get("kind") in ("audit", "gallery") and not rec.get("app_wanted")):
        print(f"skip {slug}: no app wanted")
        continue
    if branch in built:
        rec["app"] = built[branch]
        json.dump(rec, open(p, "w"), indent=1)
        print(f"shared {slug}: {rec['app']}")
        continue
    if git("rev-parse", "--verify", "--quiet", branch).returncode:
        print(f"skip {slug}: branch {branch} not found")
        continue
    r = git("checkout", "--detach", "--force", branch, cwd=wt)
    if r.returncode:
        print(f"FAILED {slug}: checkout: {r.stderr.strip()}")
        continue
    r = subprocess.run(["bash", os.path.join(here, "build_app.sh"), wt, slug, os.path.join(night, "apps")],
                       capture_output=True, text=True, env=env)
    if r.returncode:
        rec["app_error"] = (r.stderr or r.stdout).strip()[-600:]
        print(f"FAILED {slug}: {rec['app_error'][-200:]}")
    else:
        rec["app"] = os.path.relpath(r.stdout.strip().splitlines()[-1], night)
        built[branch] = rec["app"]
        rec.pop("app_error", None)
        print(f"built {slug}: {rec['app']}")
    json.dump(rec, open(p, "w"), indent=1)
