"""Set up a Golden Age rebuild run (Mac or Windows): integration worktree, slot worktrees, run directory, standards,
the shared peak queue, rendered lead/wrap-up prompts, and the cron job specs to create.

usage (from the main clone, e.g. ~/Code/Summit-polish):
  uv run -q python tools/ga/setup_run.py --stop 22:00 [--name 2026-12-29-pc] [--slots 3] [--heavy 2]
                                         [--build-min 60] [--base art/golden-age-set] [--dry-run]
--stop is HH:MM (the next such time) or a full "YYYY-MM-DD HH:MM".
It never deletes anything and is safe to re-run (existing worktrees, state and queue are kept).
It prints, and writes to <run>/jobs-to-create.json, the cron jobs for the agent to create with cronjob_manage.
Inputs it needs: the branch --base (from GitHub), and the OneDrive folder "Summit Overnight/handoff" with
references/, canaries/ and standard/ (copied to ~/overnight-runs/summit/ when missing there).
"""
import argparse
import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from runpaths import CURRENT, HOME, SUMMIT, onedrive  # noqa: E402

ORDER = ["kilimanjaro", "everest", "table_mountain", "half_dome", "ama_dablam", "denali", "aoraki", "robson",
         "mount_kenya", "teide", "kinabalu", "mont_blanc", "k2", "aconcagua", "cotopaxi", "elbrus", "mount_whitney",
         "toubkal", "taranaki", "villarrica", "victoria_peak", "diamond_head", "grouse_mountain", "sigiriya",
         "huayna_picchu", "ben_nevis", "arthurs_seat", "kosciuszko", "hallasan", "mount_batur", "damavand", "ararat",
         "kazbek", "mount_sinai", "pico_de_orizaba", "nevado_de_toluca", "rucu_pichincha", "huayna_potosi",
         "ojos_del_salado", "cho_oyu", "manaslu", "carstensz", "mount_stanley", "vinson", "observation_hill"]
WIN = sys.platform.startswith("win")


def fw(p):
    """Forward slashes: git-bash, Python and git all accept C:/Users/... on Windows."""
    return p.replace("\\", "/")


def sh(*a, check=True, cwd=None):
    r = subprocess.run(a, capture_output=True, text=True, cwd=cwd)
    if check and r.returncode:
        sys.exit(f"failed: {' '.join(a)}\n{r.stderr}")
    return r.stdout.strip()


def find_exe(name, extra):
    p = shutil.which(name)
    if p:
        return fw(p)
    for pat in extra:
        hits = sorted(glob.glob(os.path.expanduser(pat), recursive=True))
        if hits:
            return fw(hits[-1])
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stop", required=True, help="HH:MM local time today (or tomorrow if earlier than now)")
    ap.add_argument("--name", default=dt.date.today().isoformat())
    ap.add_argument("--slots", type=int, default=3)
    ap.add_argument("--heavy", type=int, default=2)
    ap.add_argument("--build-min", type=int, default=0)
    ap.add_argument("--base", default="art/golden-age-set")
    ap.add_argument("--repo", default=os.getcwd())
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    repo = fw(os.path.abspath(a.repo))
    sh("git", "-C", repo, "rev-parse", "--git-dir")
    now = dt.datetime.now().astimezone().replace(second=0, microsecond=0)
    if " " in a.stop.strip() or "T" in a.stop:      # a full date and time, e.g. "2026-12-30 22:00"
        stop = dt.datetime.fromisoformat(a.stop.strip().replace(" ", "T")).astimezone()
    else:
        hh, mm = (int(x) for x in a.stop.split(":"))
        stop = now.replace(hour=hh, minute=mm)
        if stop <= now:
            stop += dt.timedelta(days=1)
    hours = (stop - now).total_seconds() / 3600
    if hours < 2.5:
        sys.exit(f"only {hours:.1f} h until the stop: too short for one peak")
    build_min = a.build_min or (100 if hours >= 8 else 60)
    T = {
        "start": now, "stop": stop,
        "cutoff": stop - dt.timedelta(hours=3 if hours >= 6 else 1.5),
        "last_start": stop - dt.timedelta(minutes=90),
        "builder_cap": stop - dt.timedelta(minutes=65),
        "wrapup": stop - dt.timedelta(minutes=60),
        "backup": stop - dt.timedelta(minutes=15),
        "winter_by": stop - dt.timedelta(hours=5),
    }
    hm = {k: v.strftime("%H:%M") for k, v in T.items()}

    SN = fw(os.path.join(HOME, "Code", "summit-night"))
    NIGHT = fw(os.path.join(SUMMIT, "nights", a.name))
    SET_WT = f"{SN}/ga-set"
    TOOLS = f"{SET_WT}/tools/ga"
    OD = onedrive()
    if not OD:
        sys.exit("OneDrive folder 'Coding Projects for Fun/Summit Overnight' not found")
    OD = fw(OD)
    HO = f"{OD}/handoff"
    hermes_home = fw(os.environ.get("HERMES_HOME") or os.path.join(HOME, ".hermes"))
    SKILLS = f"{hermes_home}/skills"
    UV = find_exe("uv", ["~/.local/bin/uv.exe", "~/.local/bin/uv", "~/AppData/Local/Microsoft/WinGet/Links/uv.exe",
                         "~/AppData/Local/Microsoft/WinGet/Packages/astral-sh.uv*/**/uv.exe", "~/.cargo/bin/uv*"]) or "uv"
    FFMPEG = os.environ.get("FFMPEG") or find_exe("ffmpeg", [
        "~/AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe",
        "~/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg*/**/bin/ffmpeg.exe",
        "~/.hermes/tools/ffmpeg-*/ffmpeg"])
    if not FFMPEG:
        sys.exit("ffmpeg not found: install it (Windows: winget install Gyan.FFmpeg) and re-run")
    NICE = "nice " if shutil.which("nice") else ""
    print(f"run {a.name}: {hm['start']} -> {hm['stop']} ({hours:.1f} h), slots {a.slots}, heavy {a.heavy}, "
          f"builders {build_min} min\nuv {UV}\nffmpeg {FFMPEG}\nOneDrive {OD}\nskills {SKILLS}")
    if a.dry_run:
        return

    # references and canaries on this machine
    for sub in ("references", "canaries"):
        dst = os.path.join(SUMMIT, sub)
        if not os.path.isdir(dst):
            src = f"{HO}/{sub}"
            if not os.path.isdir(src):
                sys.exit(f"missing {dst} and {src}")
            print("copying", src, "->", dst)
            shutil.copytree(src, dst)

    # integration worktree and slot worktrees
    if not sh("git", "-C", repo, "branch", "--list", a.base):
        sh("git", "-C", repo, "fetch", "origin", f"{a.base}:{a.base}")
    if not os.path.isdir(SET_WT):
        sh("git", "-C", repo, "worktree", "add", SET_WT, a.base)
    GA = f"{SET_WT}/prototypes/render/golden-age"
    for p in ORDER:
        assert os.path.exists(f"{GA}/{p}.py"), f"missing scene {p}"
        assert os.path.isdir(os.path.join(SUMMIT, "references", p.replace("_", "-"))), f"missing references {p}"
    slots = {}
    for t, n in [("G", i) for i in range(1, a.slots + 1)] + [("R", i) for i in (1, 2, 3)]:
        wt = f"{SN}/{a.name}-{t}-{n}"
        if not os.path.isdir(wt):
            sh("git", "-C", repo, "worktree", "add", "--detach", wt, a.base)
        slots[f"{t}{n}"] = wt

    tracks = ["R"] + [f"G{i}" for i in range(1, a.slots + 1)]
    for d in ["records", "renders/golden-age-before", "media", "peaks", "standard", "tracks/G", "canaries"] + \
             [f"tracks/{t}" for t in tracks]:
        os.makedirs(f"{NIGHT}/{d}", exist_ok=True)
    std = f"{HO}/standard"
    for f in glob.glob(f"{std}/*"):
        if not os.path.exists(f"{NIGHT}/standard/{os.path.basename(f)}"):
            shutil.copy2(f, f"{NIGHT}/standard/")
    for hh_ in ("12.00", "21.00"):
        src = f"{std}/rainier-h{hh_}-app.png"
        if os.path.exists(src):
            shutil.copy2(src, f"{NIGHT}/renders/golden-age-before/rainier-h{hh_}-app.png")

    state = {"date": a.name, "trial": False, "machine": "windows" if WIN else "mac",
             "session": "Golden Age: every mountain rebuilt to the approved Matterhorn standard, one at a time per slot, "
                        "each finished (faults fixed, animated, 4K, videos) before the next; Rainier's foreground redone "
                        "as three alternatives",
             "base": a.base, "base_worktree": SET_WT, "started": T["start"].isoformat(),
             "new_peak_cutoff": T["cutoff"].isoformat(), "last_start": T["last_start"].isoformat(),
             "builder_cap": T["builder_cap"].isoformat(), "wrapup_at": T["wrapup"].isoformat(),
             "backup_wrapup_at": T["backup"].isoformat(), "stop": T["stop"].isoformat(),
             "hours": ["12.00", "21.00"], "tracks": tracks,
             "track_names": {"R": "Rainier redo and set keeper",
                             **{f"G{i}": f"Golden Age slot {i}" for i in range(1, a.slots + 1)}},
             "slots": slots, "jobs": {}, "summary": {}}
    if not os.path.exists(f"{NIGHT}/state.json"):
        json.dump(state, open(f"{NIGHT}/state.json", "w"), indent=1)
    for i in range(1, a.slots + 1):
        p = f"{NIGHT}/tracks/G{i}/state.json"
        if not os.path.exists(p):
            json.dump({"track": f"G{i}", "name": f"Golden Age slot {i}", "lead_running": False, "cycle": 0,
                       "worktree": slots[f"G{i}"], "peak": None, "stage": "claim", "round": 0, "branch": None,
                       "finished": [], "cycles": [], "next": "claim the first peak"}, open(p, "w"), indent=1)
    p = f"{NIGHT}/tracks/R/state.json"
    if not os.path.exists(p):
        json.dump({"track": "R", "name": "Rainier redo and set keeper", "lead_running": False, "cycle": 0,
                   "slots": {k: v for k, v in slots.items() if k.startswith("R")}, "stage": "build-alternatives",
                   "alternatives": {}, "leader": None, "balance_reviews": [], "winter_probe": "not started",
                   "cycles": [], "next": "cycle 1: three Rainier alternatives"}, open(p, "w"), indent=1)
    q = f"{NIGHT}/tracks/G/queue.json"
    if not os.path.exists(q):
        json.dump({"peaks": [{"peak": p_, "ref": p_.replace("_", "-"), "status": "open", "slot": None} for p_ in ORDER]},
                  open(q, "w"), indent=1)
    if not os.path.exists(f"{NIGHT}/tracks/G/balance.json"):
        json.dump([], open(f"{NIGHT}/tracks/G/balance.json", "w"))
    if not os.path.exists(f"{NIGHT}/log.md"):
        open(f"{NIGHT}/log.md", "w").write(f"# Run log {a.name}\n\n- {hm['start']} set up by tools/ga/setup_run.py.\n")

    if WIN:
        platform = ("Windows laptop. The terminal tool runs git-bash: `~` is C:/Users/fmava, write paths with forward "
                    "slashes, and never put backslash escapes in a command (a doubled backslash reaches the shell as one): "
                    "write scripts with write_file and run them. Hermes's own python has no pip: run every Python script "
                    f"with `{UV} run -q --with pillow --with numpy python <script>` (add --with skia-python for renders). "
                    "There is no caffeinate, pmset, sips or `open`; OneDrive downloads cloud-only files when they are opened. "
                    "Paths in the skills that start with /Users/fmava/ mean C:/Users/fmava/ here (~/ in git-bash); drop "
                    "`nice` from a command if git-bash has none; ffmpeg is " + FFMPEG + ".")
        keep = "Nothing to stop: the laptop's power settings keep it awake."
    else:
        platform = ("macOS. OneDrive files can be cloud-only: read them through `tools/overnight/onedrive.py hydrate` "
                    f"(run with {UV} run -q python). python3 has no numpy or PIL: use uv run --with.")
        keep = 'Stop the caffeinate process if it is still running (pkill -f "caffeinate -ims").'
    V = {"NIGHT": NIGHT, "OD": OD, "SET_WT": SET_WT, "SN": SN, "SUMMIT": fw(SUMMIT), "TOOLS": TOOLS, "UV": UV,
         "FFMPEG": FFMPEG, "NICE": NICE, "SKILLS": SKILLS, "HEAVY": str(a.heavy), "DATE": a.name,
         "DATE_LONG": now.strftime("%a %d %b %Y"), "START": hm["start"], "STOP": hm["stop"],
         "LAST_START": hm["last_start"], "BUILDER_CAP": hm["builder_cap"], "CUTOFF": hm["cutoff"],
         "BUILD_MIN": str(build_min), "WINTER_BY": hm["winter_by"], "PLATFORM_NOTE": platform, "KEEPAWAKE_STOP": keep}

    def render(name):
        t = open(f"{TOOLS}/prompts/{name}").read()
        for k, v in V.items():
            t = t.replace("{" + k + "}", v)
        return t
    open(f"{NIGHT}/tracks/G/lead-prompt.md", "w").write(render("lead-G.md"))
    open(f"{NIGHT}/tracks/R/lead-prompt.md", "w").write(render("lead-R.md"))
    open(f"{NIGHT}/wrapup-prompt.md", "w").write(render("wrapup.md"))
    os.makedirs(os.path.dirname(CURRENT), exist_ok=True)
    open(CURRENT, "w").write(NIGHT + "\n")

    fires = max(1, int((T["last_start"] - now).total_seconds() // 900) + 2)
    skills = ["summit-overnight", "summit-safari-extension"]
    rule = "Never push, never touch main or other worktrees, never run any hermes CLI command."
    jobs = [{"name": f"summit-{a.name}-lead-R", "schedule": "every 15m", "repeat": fires, "deliver": "local",
             "failure_deliver": "inbox", "skills": skills, "workdir": repo,
             "prompt": f"Lead run, Track R. Read {NIGHT}/tracks/R/lead-prompt.md in full and follow it exactly. "
                       f"If now is past {hm['last_start']} local time, reply exactly [SILENT] and do nothing else. {rule}"}]
    for i in range(1, a.slots + 1):
        jobs.append({"name": f"summit-{a.name}-lead-G{i}", "schedule": "every 15m", "repeat": fires, "deliver": "local",
                     "failure_deliver": "inbox", "skills": skills, "workdir": repo,
                     "prompt": f"Lead run, Golden Age slot G{i} (N = {i}). Read {NIGHT}/tracks/G/lead-prompt.md in full "
                               f"and follow it exactly with N = {i}. If now is past {hm['last_start']} local time, reply "
                               f"exactly [SILENT] and do nothing else. {rule}"})
    jobs.append({"name": f"summit-{a.name}-wrapup", "schedule": T["wrapup"].strftime("%Y-%m-%dT%H:%M:00"),
                 "deliver": "inbox", "skills": skills, "workdir": repo,
                 "prompt": f"Wrap-up of today's Summit Golden Age run. Read {NIGHT}/wrapup-prompt.md in full and follow "
                           f"it exactly. {rule}"})
    jobs.append({"name": f"summit-{a.name}-wrapup-backup", "schedule": T["backup"].strftime("%Y-%m-%dT%H:%M:00"),
                 "deliver": "inbox", "skills": skills, "workdir": repo,
                 "prompt": f"Backup wrap-up of today's Summit Golden Age run. If {NIGHT}/morning.html exists and is newer "
                           f"than {hm['wrapup']} today, reply exactly [SILENT]. Otherwise the main wrap-up failed: say so "
                           f"first, then read {NIGHT}/wrapup-prompt.md and do its steps 2 to 5 (skip the waiting in "
                           f"step 1). {rule}"})
    json.dump(jobs, open(f"{NIGHT}/jobs-to-create.json", "w"), indent=1)
    print(json.dumps({"night": NIGHT, "slots": slots, "jobs_file": f"{NIGHT}/jobs-to-create.json",
                      "timings": hm}, indent=1))
    print("Next: create every job in jobs-to-create.json with cronjob_manage (action create, the fields as given), "
          "then write their ids into state.json \"jobs\".")


if __name__ == "__main__":
    main()
