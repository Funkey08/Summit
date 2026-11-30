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
        public var description: String {
            switch self {
            case .helperMissing(let p): return "helper binary not found at \(p)"
            case .badUserName(let n): return "unexpected user name \(n)"
            case .cancelled: return "cancelled at the password prompt"
            case .scriptFailed(let why): return "the privileged script failed: \(why)"
            case .climbActive: return "a climb's block is active; uninstalling now would end it early"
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
    public func installScript(helperCopy: URL, plistCopy: URL) throws -> String {
        guard Self.isSafeUserName(userName) else { throw InstallError.badUserName(userName) }
        let q = Self.shellQuote
        let support = paths.supportDir.path, inbox = paths.inbox.path
        return """
        #!/bin/bash
        # Summit website blocker: install (runs once as root).
        set -euo pipefail
        umask 022
        /bin/launchctl bootout system/\(HelperConstants.label) 2>/dev/null || true
        /bin/mkdir -p \(q(paths.helperBinary.deletingLastPathComponent().path)) \(q(paths.launchDaemonPlist.deletingLastPathComponent().path)) \(q(paths.pfAnchorFile.deletingLastPathComponent().path))
        /usr/bin/install -o root -g wheel -m 0755 \(q(helperCopy.path)) \(q(paths.helperBinary.path))
        /usr/bin/install -o root -g wheel -m 0644 \(q(plistCopy.path)) \(q(paths.launchDaemonPlist.path))
        if [ -L \(q(support)) ] || [ -L \(q(inbox)) ]; then echo "refusing: symlinked support directory" >&2; exit 1; fi
        /bin/mkdir -p \(q(support))
        /usr/sbin/chown root:wheel \(q(support))
        /bin/chmod 0755 \(q(support))
        /bin/mkdir -p \(q(inbox))
        /usr/sbin/chown -h \(q(userName)):staff \(q(inbox))
        /bin/chmod 0700 \(q(inbox))
        /bin/launchctl bootstrap system \(q(paths.launchDaemonPlist.path))
        echo "installed \(HelperConstants.label)"
        """
    }

    /// The uninstall script: stop the daemon, restore hosts and pf, remove files.
    public func uninstallScript(fallbackHelper: URL? = nil) -> String {
        let q = Self.shellQuote
        let bin = paths.helperBinary.path
        var cleanup = "if [ -x \(q(bin)) ]; then \(q(bin)) --cleanup || true"
        if let fallbackHelper { cleanup += "; elif [ -x \(q(fallbackHelper.path)) ]; then \(q(fallbackHelper.path)) --cleanup || true" }
        cleanup += "; fi"
        return """
        #!/bin/bash
        # Summit website blocker: uninstall (runs once as root).
        set -uo pipefail
        /bin/launchctl bootout system/\(HelperConstants.label) 2>/dev/null || true
        \(cleanup)
        /bin/rm -f \(q(paths.launchDaemonPlist.path)) \(q(bin)) \(q(paths.pfAnchorFile.path))
        /bin/rm -rf \(q(paths.supportDir.path))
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
        try Self.runPrivileged(script: script, prompt: Self.installPrompt)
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
