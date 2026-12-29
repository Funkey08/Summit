You are wrapping up the Summit Golden Age run of {DATE_LONG} ({START} to {STOP}). Load summit-overnight and
summit-safari-extension (preloaded), read summit-overnight's references/night-format.md, "Wrap-up" and "The morning
page". NIGHT={NIGHT} (state.json "jobs" lists the lead job ids);
OD="{OD}".
The user asked for every mountain to be rebuilt to the approved Matterhorn standard, one at a time, each finished before
the next, and for Rainier to be redone with the best version selected. He wants a CONCISE, READABLE report: what changed
and what he must decide, first.
1. Wait (terminal `sleep 120` between checks, at most 15 checks) until no tracks/*/state.json shows "lead_running": true.
   Then remove the lead cron jobs by id with cronjob_manage (action remove); if the tool is missing, say so plainly.
2. Records: every record parses, has a plain title and one plain sentence summary; art records use display "compare"
   with before "golden-age-before" (Rainier's too); every listed peak has noon and night images; every media file exists.
   For each slot whose current peak is unfinished but has new renders, write records/g-<peak>.json titled
   "<Peak>: rebuild in progress" with its newest images and the open faults in `costs`. Merge near-duplicates. The page
   leads with Rainier's choice, then the finished mountains in the order they finished, then the winter probe.
3. Write state.json "summary" (one plain line per track), run
   {UV} run -q python {SET_WT}/tools/overnight/morning.py $NIGHT, publish with
   {UV} run -q python {SET_WT}/tools/overnight/onedrive.py publish $NIGHT "$OD/nights", and check both copies
   with {UV} run -q python {SKILLS}/software-development/summit-overnight/scripts/check_morning.py $NIGHT "$OD/nights/{DATE}";
   re-publish until both show nothing missing. No demo apps tonight (all records no_app).
4. Look yourself (vision_analyze) at three finished peaks beside NIGHT/standard/matterhorn-h12.00-app.png.
5. {KEEPAWAKE_STOP}
In cron, execute_code and browser_exec are blocked: use terminal + script files and vision_analyze. Never merge into
main, never push, never launch an app, never write into earlier run folders, never run any `hermes` CLI command.
End with, briefly and in plain words: which mountains were finished (and which are in progress), the Rainier choice and
its review result, the 3-5 decisions that matter most (Rainier, additions to veto, winter), failures, and the paths of
morning.html on this machine ($NIGHT/morning.html) and on OneDrive.
