import Foundation

public struct CommandResult: Sendable, Equatable {
    public var status: Int32
    public var stdout: String
    public var stderr: String
    public init(status: Int32, stdout: String = "", stderr: String = "") {
        self.status = status; self.stdout = stdout; self.stderr = stderr
    }
}

/// Runs a command. The daemon only ever passes argument arrays; nothing goes
/// through a shell, so no user string is ever interpolated into one.
public protocol CommandRunner: Sendable {
    func run(_ command: Command) -> CommandResult
}

/// Runs commands with `Process`, capturing output, with a timeout.
public struct ProcessCommandRunner: CommandRunner {
    public var timeout: TimeInterval
    public init(timeout: TimeInterval = 20) { self.timeout = timeout }

    public func run(_ command: Command) -> CommandResult {
        let p = Process()
        p.executableURL = URL(fileURLWithPath: command.executable)
        p.arguments = command.arguments
        p.environment = ["PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"]
        p.standardInput = FileHandle.nullDevice
        let out = Pipe(), err = Pipe()
        p.standardOutput = out
        p.standardError = err
        do { try p.run() } catch {
            return CommandResult(status: -1, stderr: "could not launch \(command.executable): \(error.localizedDescription)")
        }
        let box = OutputBox()
        let group = DispatchGroup()
        for (handle, isOut) in [(out.fileHandleForReading, true), (err.fileHandleForReading, false)] {
            group.enter()
            DispatchQueue.global().async {
                let data = handle.readDataToEndOfFile()
                box.set(data, isOut: isOut)
                group.leave()
            }
        }
        let pid = p.processIdentifier
        let deadline = DispatchTime.now() + timeout
        if group.wait(timeout: deadline) == .timedOut {
            kill(pid, SIGKILL)
            group.wait()
        }
        p.waitUntilExit()
        let (o, e) = box.get()
        return CommandResult(status: p.terminationStatus, stdout: String(decoding: o, as: UTF8.self),
                             stderr: String(decoding: e, as: UTF8.self))
    }

    private final class OutputBox: @unchecked Sendable {
        private let lock = NSLock()
        private var out = Data(), err = Data()
        func set(_ d: Data, isOut: Bool) { lock.lock(); if isOut { out = d } else { err = d }; lock.unlock() }
        func get() -> (Data, Data) { lock.lock(); defer { lock.unlock() }; return (out, err) }
    }
}

/// Logs commands instead of running them, except an allow-list of read-only
/// ones (dig). Used by `summit-blockd --sandbox` dry runs.
public struct DryRunCommandRunner: CommandRunner {
    public var log: @Sendable (String) -> Void
    public var passthrough: Set<String>
    private let real = ProcessCommandRunner(timeout: 10)

    public init(passthrough: Set<String> = [SystemCommands.dig], log: @escaping @Sendable (String) -> Void) {
        self.passthrough = passthrough; self.log = log
    }

    public func run(_ command: Command) -> CommandResult {
        if passthrough.contains(command.executable) { return real.run(command) }
        log("dry-run: \(command)")
        if command == SystemCommands.enablePF { return CommandResult(status: 0, stderr: "pf enabled\nToken : 1\n") }
        // Pretend the anchor is hooked in, so a dry run does not "reload" it every minute.
        if command == SystemCommands.showAnchors { return CommandResult(status: 0, stdout: "  com.apple\n  \(HelperConstants.anchorName)\n") }
        return CommandResult(status: 0)
    }
}

/// Finds the current addresses of host names for the pf table.
public protocol AddressResolver: Sendable {
    func addresses(for hostnames: [String]) -> [String]
}

/// Resolves with `dig`, which asks DNS directly and so is not fooled by the
/// 0.0.0.0 entries the helper itself wrote to /etc/hosts. One `dig` per batch
/// of names (A and AAAA queries); only lines that parse as IP addresses count.
public struct DigResolver: AddressResolver {
    public var runner: CommandRunner
    public var batchSize: Int
    public init(runner: CommandRunner, batchSize: Int = 40) { self.runner = runner; self.batchSize = batchSize }

    public func addresses(for hostnames: [String]) -> [String] {
        let names = hostnames.filter(RequestValidator.isHostCharset)
        var out: [String] = []
        var seen = Set<String>()
        var i = 0
        while i < names.count {
            let batch = names[i..<Swift.min(i + batchSize, names.count)]
            var args = ["+short", "+time=2", "+tries=1"]
            for n in batch { args += [n, "A", n, "AAAA"] }
            let r = runner.run(Command(SystemCommands.dig, args))
            for ip in Self.parse(r.stdout) where !seen.contains(ip) {
                seen.insert(ip)
                out.append(ip)
            }
            i += batchSize
        }
        return out
    }

    /// The IP addresses in `dig +short` output (CNAME lines and errors are skipped).
    public static func parse(_ output: String) -> [String] {
        output.split(whereSeparator: \.isNewline)
            .map { $0.trimmingCharacters(in: .whitespaces) }
            .filter { IPAddress.isIPv4($0) || IPAddress.isIPv6($0) }
    }
}
