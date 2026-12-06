import AppKit
import Foundation
import SummitBlockDaemonCore

/// Installs and removes the website-blocking helper. Builds the LaunchDaemon
/// plist and an install/uninstall shell script, then runs the script once with
/// administrator privileges (the standard macOS password prompt) through
/// `do shell script ... with administrator privileges`.
///
/// Install puts the helper in /Library/PrivilegedHelperTools, its plist in
/// /Library/LaunchDaemons, and creates the support directory (root-owned,
/// 0755) with an inbox owned by the installing user (0700) for request files.
/// Uninstall restores /etc/hosts and pf (via `summit-blockd --cleanup`) and
/// removes everything it installed.
public struct HelperInstaller: Sendable {
    public var paths: HelperPaths
    /// The `summit-blockd` binary to install (inside the app bundle, or next to the CLI).
    public var helperSource: URL
    /// Owner of the inbox (the user who runs Summit).
    public var userName: String

    public init(paths: HelperPaths = .system, helperSource: URL, userName: String = NSUserName()) {
        self.paths = paths; self.helperSource = helperSource; self.userName = userName
    }

    public enum InstallError: Error, Equatable, CustomStringConvertible {
        case helperMissing(String)
        case badUserName(String)
        case cancelled
        case scriptFailed(String)
        case climbActive
        case notVerified(String)
        public var description: String {
            switch self {
            case .helperMissing(let p): return "helper binary not found at \(p)"
            case .badUserName(let n): return "unexpected user name \(n)"
            case .cancelled: return "cancelled at the password prompt"
            case .scriptFailed(let why): return "the privileged script failed: \(why)"
            case .climbActive: return "a climb's block is active; uninstalling now would end it early"
            case .notVerified(let why): return "the helper was installed but did not start: \(why)"
            }
        }
    }

    public static let installPrompt =
        "Summit wants to install its website blocker. It blocks the sites you choose in every browser during a climb, and lifts the block by itself when the climb ends."
    public static let uninstallPrompt =
        "Summit wants to remove its website blocker and restore your network settings (/etc/hosts and the firewall)."

    // MARK: - Artifacts

    /// The LaunchDaemon property list: runs the helper at boot, keeps it alive.
    public func launchDaemonPlist() throws -> Data {
        let plist: [String: Any] = [
            "Label": HelperConstants.label,
            "ProgramArguments": [paths.helperBinary.path],
            "RunAtLoad": true,
            "KeepAlive": true,
            "ProcessType": "Background",
            "StandardOutPath": paths.logFile.path,
            "StandardErrorPath": paths.logFile.path,
        ]
        return try PropertyListSerialization.data(fromPropertyList: plist, format: .xml, options: 0)
    }

    /// The install script. Every path and name is single-quoted for the shell.
    ///
    /// Robust against a failed update: an EXIT trap re-bootstraps whatever plist
    /// is in place if any step fails (so a running climb is never left without
    /// its helper), `launchctl bootstrap` is retried (it fails while the old
    /// instance is still being torn down), and the script only succeeds once
    /// launchd reports the job running and the helper wrote a fresh status file.
    public func installScript(helperCopy: URL, plistCopy: URL) throws -> String {
        guard Self.isSafeUserName(userName) else { throw InstallError.badUserName(userName) }
        let q = Self.shellQuote
        let support = paths.supportDir.path, inbox = paths.inbox.path
        let job = "system/\(HelperConstants.label)"
        return """
        #!/bin/bash
        # Summit website blocker: install or update (runs once as root).
        set -euo pipefail
        umask 022
        PLIST=\(q(paths.launchDaemonPlist.path))
        STATUS=\(q(paths.statusFile.path))
        rebootstrap() {
          if ! /bin/launchctl print \(job) >/dev/null 2>&1 && [ -f "$PLIST" ]; then
            /bin/launchctl bootstrap system "$PLIST" 2>/dev/null || true
          fi
        }
        on_exit() {
          rc=$?
          if [ "$rc" -ne 0 ]; then
            echo "install failed (exit $rc); restarting the helper that is in place" >&2
            rebootstrap
          fi
        }
        trap on_exit EXIT
        /bin/launchctl bootout \(job) 2>/dev/null || true
        for _ in 1 2 3 4 5 6 7 8 9 10; do
          /bin/launchctl print \(job) >/dev/null 2>&1 || break
          /bin/sleep 0.5
        done
        /bin/mkdir -p \(q(paths.helperBinary.deletingLastPathComponent().path)) \(q(paths.launchDaemonPlist.deletingLastPathComponent().path)) \(q(paths.pfAnchorFile.deletingLastPathComponent().path))
        /usr/bin/install -o root -g wheel -m 0755 \(q(helperCopy.path)) \(q(paths.helperBinary.path))
        /usr/bin/install -o root -g wheel -m 0644 \(q(plistCopy.path)) "$PLIST"
        if [ -L \(q(support)) ] || [ -L \(q(inbox)) ]; then echo "refusing: symlinked support directory" >&2; exit 1; fi
        /bin/mkdir -p \(q(support))
        /usr/sbin/chown root:wheel \(q(support))
        /bin/chmod 0755 \(q(support))
        /bin/mkdir -p \(q(inbox))
        /usr/sbin/chown -h \(q(userName)):staff \(q(inbox))
        /bin/chmod 0700 \(q(inbox))
        STARTED=$(/bin/date +%s)
        booted=0
        for _ in 1 2 3 4 5; do
          if /bin/launchctl bootstrap system "$PLIST"; then booted=1; break; fi
          /bin/sleep 1
        done
        if [ "$booted" -ne 1 ]; then echo "launchctl bootstrap failed 5 times" >&2; exit 1; fi
        for _ in $(/usr/bin/seq 1 30); do
          if /bin/launchctl print \(job) 2>/dev/null | /usr/bin/grep -q 'state = running' \
             && [ -f "$STATUS" ] && [ "$(/usr/bin/stat -f %m "$STATUS")" -ge "$STARTED" ]; then
            echo "installed \(HelperConstants.label)"
            exit 0
          fi
          /bin/sleep 0.5
        done
        echo "the helper did not start (no fresh status after 15 s)" >&2
        exit 1
        """
    }

    /// Shell function `strip_summit_section FILE` (bash): removes Summit's marked
    /// section(s) from FILE in place, keeping its owner and mode. Refuses (returns
    /// 1) when a begin marker has no end marker, rather than cutting the rest of
    /// the file. A fallback for when `summit-blockd --cleanup` could not run.
    public static let stripSectionFunction = """
    strip_summit_section() {
      local f="$1" tmp
      [ -f "$f" ] || return 0
      /usr/bin/grep -q '^# >>> summit-blockd begin' "$f" || return 0
      if ! /usr/bin/grep -q '^# <<< summit-blockd end' "$f"; then
        echo "$f: Summit's section has no end marker; edit it by hand" >&2
        return 1
      fi
      tmp=$(/usr/bin/mktemp) || return 1
      /usr/bin/awk '/^# >>> summit-blockd begin/ { skip = 1; next } skip && /^# <<< summit-blockd end/ { skip = 0; next } !skip' "$f" > "$tmp" \
        && /bin/cat "$tmp" > "$f"
      local rc=$?
      /bin/rm -f "$tmp"
      return $rc
    }
    """

    /// The uninstall script: stop the daemon, restore hosts and pf, remove files.
    /// If the helper's own cleanup fails, the script strips the marked sections
    /// itself; the anchor file is deleted only once pf.conf no longer names it.
    /// Exits non-zero (and says why) if anything was left behind.
    public func uninstallScript(fallbackHelper: URL? = nil) -> String {
        let q = Self.shellQuote
        let bin = paths.helperBinary.path
        var cleanup = "if [ -x \(q(bin)) ]; then \(q(bin)) --cleanup || cleaned=0"
        if let fallbackHelper { cleanup += "; elif [ -x \(q(fallbackHelper.path)) ]; then \(q(fallbackHelper.path)) --cleanup || cleaned=0" }
        cleanup += "; else cleaned=0; fi"
        let pfConf = q(paths.pfConf.path), hosts = q(paths.hosts.path), anchor = q(paths.pfAnchorFile.path)
        return """
        #!/bin/bash
        # Summit website blocker: uninstall (runs once as root).
        set -uo pipefail
        problems=0
        cleaned=1
        \(Self.stripSectionFunction)
        /bin/launchctl bootout system/\(HelperConstants.label) 2>/dev/null || true
        \(cleanup)
        if [ "$cleaned" -ne 1 ]; then echo "helper cleanup did not finish; restoring files directly" >&2; fi
        strip_summit_section \(hosts) || problems=1
        if /usr/bin/grep -q '^# >>> summit-blockd begin' \(pfConf) 2>/dev/null; then
          if strip_summit_section \(pfConf); then \(SystemCommands.pfctl) -f \(pfConf) 2>/dev/null || true; else problems=1; fi
        fi
        \(SystemCommands.pfctl) -a \(HelperConstants.anchorName) -F all >/dev/null 2>&1 || true
        if /usr/bin/grep -q '"\(HelperConstants.anchorName)"' \(pfConf) 2>/dev/null; then
          echo "\(paths.pfConf.path) still references \(HelperConstants.anchorName); keeping \(paths.pfAnchorFile.path)" >&2
          problems=1
        else
          /bin/rm -f \(anchor)
        fi
        if /usr/bin/grep -q 'summit-blockd begin' \(hosts) 2>/dev/null; then
          echo "\(paths.hosts.path) still has Summit's section" >&2
          problems=1
        fi
        /bin/rm -f \(q(paths.launchDaemonPlist.path)) \(q(bin))
        /bin/rm -rf \(q(paths.supportDir.path))
        if [ "$problems" -ne 0 ]; then echo "uninstall incomplete; see the messages above" >&2; exit 1; fi
        echo "uninstalled \(HelperConstants.label)"
        """
    }

    // MARK: - Running (shows the administrator password prompt)

    /// Installs the helper. One password prompt.
    @MainActor
    public func install() throws {
        guard FileManager.default.isExecutableFile(atPath: helperSource.path) else {
            throw InstallError.helperMissing(helperSource.path)
        }
        let dir = try Self.privateTempDir()
        defer { try? FileManager.default.removeItem(at: dir) }
        let helperCopy = dir.appendingPathComponent(HelperConstants.label)
        let plistCopy = dir.appendingPathComponent("\(HelperConstants.label).plist")
        try FileManager.default.copyItem(at: helperSource, to: helperCopy)
        try launchDaemonPlist().write(to: plistCopy)
        let script = dir.appendingPathComponent("install.sh")
        try Data(installScript(helperCopy: helperCopy, plistCopy: plistCopy).utf8).write(to: script)
        let started = currentTimeMs()
        try Self.runPrivileged(script: script, prompt: Self.installPrompt)
        try verifyInstalled(since: started)
    }

    /// Checks that the helper now running is this version and alive: its
    /// status file was written after `since` (ms) and names
    /// ``HelperConstants/version``. Polls for up to `timeout` seconds.
    public func verifyInstalled(since: Double, timeout: TimeInterval = 5,
                                now: @Sendable () -> Double = currentTimeMs) throws {
        let client = HostsPFWebBlocker(paths: paths)
        let deadline = Date().addingTimeInterval(timeout)
        var last: HelperStatus?
        repeat {
            last = client.readStatus()
            if let s = last, s.updatedAt >= since - 1000, s.helperVersion == HelperConstants.version { return }
            if Date() >= deadline { break }
            Thread.sleep(forTimeInterval: 0.25)
        } while true
        guard let s = last else { throw InstallError.notVerified("no status file at \(paths.statusFile.path)") }
        if s.helperVersion != HelperConstants.version {
            throw InstallError.notVerified("helper reports version \(s.helperVersion), expected \(HelperConstants.version)")
        }
        throw InstallError.notVerified("no fresh heartbeat since the install (last \(Int((now() - s.updatedAt) / 1000)) s ago)")
    }

    /// Removes the helper and restores /etc/hosts and pf. Refuses during an
    /// active climb unless `force` (the password holder can always force it).
    @MainActor
    public func uninstall(force: Bool = false, now: Double = currentTimeMs()) throws {
        if !force, let active = HostsPFWebBlocker(paths: paths).readStatus()?.active, active.isActive(at: now) {
            throw InstallError.climbActive
        }
        let dir = try Self.privateTempDir()
        defer { try? FileManager.default.removeItem(at: dir) }
        let script = dir.appendingPathComponent("uninstall.sh")
        try Data(uninstallScript(fallbackHelper: helperSource).utf8).write(to: script)
        try Self.runPrivileged(script: script, prompt: Self.uninstallPrompt)
    }

    /// The AppleScript that runs `script` as root with `prompt`.
    public static func appleScriptSource(script: URL, prompt: String) -> String {
        "do shell script \"/bin/bash \" & quoted form of \(appleScriptString(script.path)) with prompt \(appleScriptString(prompt)) with administrator privileges"
    }

    @MainActor
    static func runPrivileged(script: URL, prompt: String) throws {
        guard let apple = NSAppleScript(source: appleScriptSource(script: script, prompt: prompt)) else {
            throw InstallError.scriptFailed("could not build the AppleScript")
        }
        var error: NSDictionary?
        apple.executeAndReturnError(&error)
        if let error {
            if (error[NSAppleScript.errorNumber] as? Int) == -128 { throw InstallError.cancelled }
            throw InstallError.scriptFailed((error[NSAppleScript.errorMessage] as? String) ?? "\(error)")
        }
    }

    // MARK: - Quoting

    /// POSIX single-quoting: `it's` -> `'it'\''s'`.
    public static func shellQuote(_ s: String) -> String {
        "'" + s.replacingOccurrences(of: "'", with: "'\\''") + "'"
    }

    /// An AppleScript string literal.
    public static func appleScriptString(_ s: String) -> String {
        "\"" + s.replacingOccurrences(of: "\\", with: "\\\\").replacingOccurrences(of: "\"", with: "\\\"") + "\""
    }

    /// macOS short user names: `[A-Za-z0-9._-]`, not starting with `-`.
    public static func isSafeUserName(_ s: String) -> Bool {
        !s.isEmpty && s.utf8.count <= 64 && !s.hasPrefix("-") && s.utf8.allSatisfy { b in
            (b >= 0x30 && b <= 0x39) || (b >= 0x41 && b <= 0x5A) || (b >= 0x61 && b <= 0x7A) || b == 0x2E || b == 0x5F || b == 0x2D
        }
    }

    private static func privateTempDir() throws -> URL {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent("summit-helper-\(UUID().uuidString)")
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false,
                                                attributes: [.posixPermissions: 0o700])
        return dir
    }
}
