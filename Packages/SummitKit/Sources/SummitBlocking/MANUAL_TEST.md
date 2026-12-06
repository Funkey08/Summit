# Manual test: Summit's blocking layer

This guide checks the parts of blocking that unit tests cannot reach, because
they need root or a real desktop:

1. **Websites in every browser**: the `summit-blockd` root helper writes a
   marked section into `/etc/hosts` and loads a `pf` anchor, then lifts both
   by itself when the climb's end time passes, even if nothing else runs.
2. **Apps**: `AppBlocker` hides a blocked app and shows the trail-closed
   overlay (a plain placeholder screen in the CLI; the real art lives in the app).

Everything runs from the `summit-blockctl` test CLI. Allow about 15 minutes.

## 0. Before you start

- An administrator account; Safari, Chrome and Firefox (skip any browser you
  do not have).
- The test blocks `reddit.com`, `x.com` and `facebook.com` for 2 minutes.
  Only sites on the helper's pf-safe list (Meta: Facebook, Instagram,
  Messenger, Threads and their CDNs, which have their own addresses) go into
  the `pf` table; every other site, including Reddit, X, YouTube, TikTok and
  LinkedIn, is blocked through `/etc/hosts` only, because their addresses are
  shared with unrelated services (Google Docs, Drive and Calendar share
  YouTube's front ends). Facebook therefore exercises `pf`; the others do not.
- Optional safety copies (the helper never edits anything outside its
  markers, but copies cost nothing):

  ```bash
  cp /etc/hosts ~/Desktop/hosts.before
  cp /etc/pf.conf ~/Desktop/pf.conf.before
  sudo pfctl -s info | head -1 > ~/Desktop/pf.before    # usually "Status: Disabled"
  ```

## 1. Build

```bash
cd "<repo>/Packages/SummitKit"
swift build -c release --scratch-path ~/.hermes/cache/scratch/summit/blocking/build
BIN=~/.hermes/cache/scratch/summit/blocking/build/release
"$BIN/summit-blockd" --version        # 1.1.0
"$BIN/summit-blockctl" status         # helper installed: no
```

Optional dry run with no privileges at all. It writes only to a scratch
folder and logs the `pfctl` / `dscacheutil` commands instead of running them:

```bash
SB=~/.hermes/cache/scratch/summit/blocking/sandbox
rm -rf "$SB"; mkdir -p "$SB/etc/pf.anchors" "$SB/Library/Application Support/SummitBlock/inbox"
cp /etc/hosts "$SB/etc/hosts"; cp /etc/pf.conf "$SB/etc/pf.conf"
"$BIN/summit-blockd" --sandbox "$SB" 2> "$SB/daemon.log" &
"$BIN/summit-blockctl" --root "$SB" start --minutes 1 --climb A --domains reddit.com,facebook.com
cat "$SB/etc/hosts"; cat "$SB/etc/pf.anchors/com.summit.block"   # only Facebook's addresses in the table
"$BIN/summit-blockctl" --root "$SB" end                          # helper: ended - block lifted early
"$BIN/summit-blockctl" --root "$SB" start --minutes 1 --climb B --domains reddit.com
"$BIN/summit-blockctl" --root "$SB" start --minutes 1 --climb C --domains x.com    # helper: replaced - ...
sleep 65; "$BIN/summit-blockctl" --root "$SB" status     # active block: none
diff "$SB/etc/hosts" /etc/hosts && echo restored
kill %1
```

## 2. Install the helper (one password prompt)

```bash
"$BIN/summit-blockctl" install
```

- macOS shows **one** administrator prompt ("Summit wants to install its
  website blocker..."). Enter your password.
- macOS may show a "Background Items Added" notification for the helper. If
  System Settings > General > Login Items & Extensions lists it under "Allow
  in the Background", make sure it is on.
- `install` now waits until launchd reports the helper running and the
  helper has written a fresh status; if not, it fails with "the helper was
  installed but did not start" (and the script restarts whatever helper is
  in place, so a running climb is never left unenforced).
- Expected right after: `helper installed: yes`, `helper running: yes,
  version 1.1.0`, `active block: none`.

Check what was installed:

```bash
ls -l /Library/PrivilegedHelperTools/com.summit.blockd      # root wheel -rwxr-xr-x
ls -l /Library/LaunchDaemons/com.summit.blockd.plist          # root wheel -rw-r--r--
ls -ld "/Library/Application Support/SummitBlock"             # root wheel drwxr-xr-x
ls -ld "/Library/Application Support/SummitBlock/inbox"       # <you> staff drwx------
sudo launchctl print system/com.summit.blockd | grep -m1 state   # state = running
tail /var/log/summit-blockd.log
```

## 3. Start a 2-minute test block

Open the three sites in each browser first, so you also see open tabs being
cut off. Then:

```bash
"$BIN/summit-blockctl" start --minutes 2 --climb test-1 --domains reddit.com,x.com,facebook.com
```

Expected:

```
sent 10 domains for climb test-1 to the helper (request ...)
helper: started - blocking 10 domains until <time>
```

(Aliases are added: `redd.it`, `redditmedia.com`, `twitter.com`, `t.co`,
`fb.com`, `fbcdn.net`, `messenger.com`; the helper adds each domain's `www.`.)

Check the system state:

```bash
"$BIN/summit-blockctl" status            # active block, time left, "blocked addresses: N" (N > 0: Facebook's only)
sed -n '/summit-blockd begin/,/summit-blockd end/p' /etc/hosts
grep -n -A3 'summit-blockd begin' /etc/pf.conf            # the anchor hook
sudo pfctl -a com.summit.block -s rules                   # two "block return out quick" rules
sudo pfctl -a com.summit.block -t summit_block -T show | head   # 157.240.x / 57.144.x / 2a03:2880:... (Meta) only
```

## 4. Check the sites fail in every browser

In **Safari, Chrome and Firefox**, load `https://reddit.com`,
`https://www.reddit.com`, `https://x.com`, `https://twitter.com` and
`https://www.facebook.com`. Reload any tab that was already open.

- Expected: each fails ("Safari Can't Connect to the Server",
  `ERR_CONNECTION_REFUSED` / `ERR_ADDRESS_UNREACHABLE` in Chrome, "Unable to
  connect" in Firefox).
- Other sites still work: `https://wikipedia.org`, `https://google.com`,
  `https://github.com`, `https://docs.google.com`, `https://drive.google.com`
  and `https://calendar.google.com` (these broke with helper 1.0 when YouTube
  was blocked; repeat this check once with `--domains youtube.com`).
- If a browser still loads a blocked site, note the browser and whether its
  secure DNS / DNS over HTTPS is on (Chrome: Settings > Privacy and security >
  Use secure DNS; Firefox: Settings > Privacy & Security > DNS over HTTPS).
  Firefox and Chrome normally honour `/etc/hosts` even with secure DNS on, but
  please report what you see.

## 5. Check the hard stop

While the block is active:

```bash
# Try to shrink it from the same climb: the helper keeps every domain and the original end time.
"$BIN/summit-blockctl" start --minutes 1 --climb test-1 --domains reddit.com
#   -> helper: unchanged - nothing to add; a climb's block can only grow
# Try to uninstall without --force: refused.
"$BIN/summit-blockctl" uninstall
#   -> a block is active; wait for it to end or pass --force
# Restart the helper: the block survives.
sudo launchctl kickstart -k system/com.summit.blockd; sleep 2
"$BIN/summit-blockctl" status            # same active block
```

## 6. End a climb early (turning back)

The app sends an end request when the user turns back. With the block from
step 3 still active (start a new one with `--climb test-1` if it ended):

```bash
"$BIN/summit-blockctl" end --climb some-other-climb
#   -> helper: unchanged - climb some-other-climb is not the active climb; nothing ended
"$BIN/summit-blockctl" end                # ends the active climb
#   -> helper: ended - block lifted early
"$BIN/summit-blockctl" status             # active block: none; pf enabled by Summit: no
grep -c 'summit-blockd' /etc/hosts        # 0
sudo pfctl -a com.summit.block -s rules   # no rules
```

Reload the sites: they load again at once (one more reload if a browser
cached the failure).

A new climb replaces the old block instead of adding to it:

```bash
"$BIN/summit-blockctl" start --minutes 3 --climb test-2 --domains reddit.com
"$BIN/summit-blockctl" start --minutes 2 --climb test-3 --domains x.com
#   -> helper: replaced - replaced climb test-2; blocking 3 domains until <time>
#      reddit.com loads again, x.com fails
"$BIN/summit-blockctl" end
```

Then start the 2-minute block of step 3 again for step 7.

## 7. Check it lifts by itself

Wait until the 2 minutes are up. Nothing needs to be running. Within about a
second of the end time:

```bash
"$BIN/summit-blockctl" status            # active block: none; pf enabled by Summit: no
grep -c 'summit-blockd' /etc/hosts       # 0
diff /etc/hosts ~/Desktop/hosts.before   # no output
sudo pfctl -a com.summit.block -s rules  # no rules
sudo pfctl -s info | head -1             # same as ~/Desktop/pf.before
```

Reload the sites in all three browsers: they load again (a browser that
cached the failure may need one more reload).

## 8. Optional: app blocking and the trail-closed overlay

Pick an app you can safely hide (it is hidden, never quit, so nothing is
lost), e.g. Apple TV (`com.apple.TV`):

```bash
"$BIN/summit-blockctl" start --minutes 2 --apps com.apple.TV
```

- If the app is running, it is hidden at once (and covered by the overlay if
  it was in front).
- Open it from the Dock: it is hidden again and a full-screen "Trail closed"
  panel appears on that window's screen, above other windows, on every Space
  and next to full-screen apps.
- "Back to work" (or Return) closes the panel; switching to another app
  (Cmd-Tab) closes it too.
- After 2 minutes the CLI prints "climb over: apps unblocked" and exits, and
  the app opens normally. Ctrl-C ends app blocking early (the website block
  is separate and is enforced by the helper).

## 9. Updating the helper (1.0 -> 1.1)

The app compares the version of the helper it bundles (`summit-blockd
--version`) with `helperVersion` in the status file and offers "Update the
helper" when they differ. If helper 1.0 was already installed before step 2
(`status` said `version 1.0.0`), step 2 was this update. To check the update
while a climb is running, install 1.0 from an older build first, start a
block that includes `youtube.com` and `facebook.com`, then:

```bash
"$BIN/summit-blockctl" status                  # helper running: yes, version 1.0.0; active block
sudo pfctl -a com.summit.block -t summit_block -T show | wc -l   # Google + Meta addresses
"$BIN/summit-blockctl" install                 # one password prompt; replaces the binary
"$BIN/summit-blockctl" status                  # version 1.1.0, same active block and end time
sudo pfctl -a com.summit.block -t summit_block -T show           # Meta addresses only now
```

- The new helper reads the old state file, drops the addresses the old helper
  had put into `pf` and re-resolves only the pf-safe (Meta) sites; the block
  continues until the original end time.
- A cancelled password prompt changes nothing.
- The app's end-early and replace requests need 1.1: a 1.0 helper rejects an
  end request ("malformed request: unexpected key action").

## 10. Uninstall

```bash
"$BIN/summit-blockctl" uninstall        # one password prompt
"$BIN/summit-blockctl" status           # helper installed: no
ls /Library/PrivilegedHelperTools/com.summit.blockd /Library/LaunchDaemons/com.summit.blockd.plist   # No such file
grep -c summit /etc/hosts /etc/pf.conf  # 0 and 0
diff /etc/pf.conf ~/Desktop/pf.conf.before   # no output
ls /etc/pf.anchors/com.summit.block     # No such file
```

`uninstall --force` also works during an active block (and ends it early).
If anything is left behind (a hand-edited `pf.conf` that still names the
anchor, a hosts section without its end marker), uninstall now fails and
says which file to fix, instead of reporting success.

## What to report back

- The `status` output at steps 2, 3, 6 and 7.
- Whether Google Docs/Drive/Calendar stayed reachable while YouTube was blocked.
- Per browser: blocked during the climb (yes/no), loads again after (yes/no).
- How long after the end time the sites came back.
- Anything unexpected in `/var/log/summit-blockd.log`.
