// summit-blockd: Summit's website-blocking LaunchDaemon (runs as root).
//
// Watches its inbox for request files (DispatchSource on the directory, plus a
// 60 s timer and a precise wake-up at the plan's end time) and enforces the
// plan through /etc/hosts and a pf anchor, lifting it by itself at the end
// time even if Summit has quit. All logic lives in SummitBlockDaemonCore.
//
//   summit-blockd                     run as the daemon (launchd)
//   summit-blockd --version           print the version
//   summit-blockd --cleanup           restore /etc/hosts and pf, then exit (uninstall)
//   summit-blockd --sandbox DIR       run against DIR/etc/hosts etc. and only LOG the
//                                     pfctl/dscacheutil commands (dry run, no root needed)
import Foundation
import SummitBlockDaemonCore

@Sendable func logLine(_ s: String) {
    let f = ISO8601DateFormatter()
    FileHandle.standardError.write(Data("\(f.string(from: Date())) summit-blockd: \(s)\n".utf8))
}

var args = Array(CommandLine.arguments.dropFirst())
var paths = HelperPaths.system
var runner: CommandRunner = ProcessCommandRunner()
var cleanup = false

while let a = args.first {
    args.removeFirst()
    switch a {
    case "--version":
        print(HelperConstants.version)
        exit(0)
    case "--cleanup":
        cleanup = true
    case "--sandbox":
        guard let dir = args.first else { logLine("--sandbox needs a directory"); exit(64) }
        args.removeFirst()
        paths = HelperPaths(root: URL(fileURLWithPath: dir, isDirectory: true).standardizedFileURL)
        runner = DryRunCommandRunner(log: logLine)
    default:
        logLine("unknown argument \(a)")
        exit(64)
    }
}

let isSandbox = paths != HelperPaths.system
if !isSandbox && geteuid() != 0 {
    logLine("must run as root (use --sandbox DIR for a dry run)")
    exit(77)
}
umask(0o022)

let daemon = BlockDaemon(paths: paths, runner: runner, log: logLine)

if cleanup {
    if daemon.cleanupForUninstall() {
        logLine("cleanup done")
        exit(0)
    }
    logLine("cleanup incomplete: \(daemon.lastErrorMessage ?? "unknown error")")
    exit(1)
}

/// Owns the dispatch sources. Everything runs on one serial queue, which is
/// what makes the `@unchecked Sendable` sound.
final class DaemonLoop: @unchecked Sendable {
    let daemon: BlockDaemon
    let inbox: URL
    let queue = DispatchQueue(label: "com.summit.blockd")
    private var inboxSource: DispatchSourceFileSystemObject?
    private var endTimer: DispatchSourceTimer?
    private var refreshTimer: DispatchSourceTimer?
    private var signalSources: [DispatchSourceSignal] = []

    init(daemon: BlockDaemon, inbox: URL) { self.daemon = daemon; self.inbox = inbox }

    func run() -> Never {
        queue.async {
            self.daemon.start()
            self.watchInbox()
            self.scheduleEnd()
        }
        let t = DispatchSource.makeTimerSource(queue: queue)
        t.schedule(deadline: .now() + .seconds(HelperConstants.refreshIntervalSeconds),
                   repeating: .seconds(HelperConstants.refreshIntervalSeconds), leeway: .seconds(5))
        t.setEventHandler { [self] in
            daemon.tick()
            watchInbox()
            scheduleEnd()
        }
        t.resume()
        refreshTimer = t
        for sig in [SIGTERM, SIGINT] {
            signal(sig, SIG_IGN)
            let s = DispatchSource.makeSignalSource(signal: sig, queue: queue)
            // Quitting mid-climb does not lift the block: launchd restarts us
            // (KeepAlive) and the saved state resumes it. With no climb active,
            // lift any leftovers first, in case nothing ever restarts us.
            s.setEventHandler { [self] in daemon.prepareForExit(); exit(0) }
            s.resume()
            signalSources.append(s)
        }
        dispatchMain()
    }

    /// Re-arms the precise wake-up at the active plan's end time.
    private func scheduleEnd() {
        endTimer?.cancel()
        endTimer = nil
        guard let end = daemon.nextDeadline else { return }
        let t = DispatchSource.makeTimerSource(queue: queue)
        let seconds = Swift.max(0, (end - currentTimeMs()) / 1000) + 0.5
        t.schedule(wallDeadline: .now() + seconds, leeway: .milliseconds(250))
        t.setEventHandler { [self] in daemon.tick(); scheduleEnd() }
        t.resume()
        endTimer = t
    }

    /// Watches the inbox directory; re-opens it if it was missing or replaced.
    private func watchInbox() {
        if let s = inboxSource, !s.isCancelled { return }
        let fd = open(inbox.path, O_EVTONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { return }
        let s = DispatchSource.makeFileSystemObjectSource(fileDescriptor: fd, eventMask: [.write, .delete, .rename], queue: queue)
        s.setEventHandler { [self, weak s] in
            guard let s else { return }
            if !s.data.isDisjoint(with: [.delete, .rename]) {
                s.cancel()
                return
            }
            // Give the writer a moment to finish its rename.
            queue.asyncAfter(deadline: .now() + 0.2) { [self] in
                daemon.processInbox()
                scheduleEnd()
            }
        }
        s.setCancelHandler { close(fd) }
        s.resume()
        inboxSource = s
    }
}

DaemonLoop(daemon: daemon, inbox: paths.inbox).run()
