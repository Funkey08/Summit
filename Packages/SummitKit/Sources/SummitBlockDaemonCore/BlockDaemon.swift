import Foundation

/// The helper's logic: reads requests, applies the hard-stop merge rules,
/// writes /etc/hosts and the pf anchor, and lifts everything at the end time.
///
/// Not thread-safe by itself: the daemon calls it from one serial queue only
/// (hence `@unchecked Sendable`). Every path, command and clock is injected,
/// so tests run it against a temp directory with fake commands.
public final class BlockDaemon: @unchecked Sendable {
    public let paths: HelperPaths
    let runner: CommandRunner
    let resolver: AddressResolver
    let now: @Sendable () -> Double
    let log: @Sendable (String) -> Void
    let bootTime: @Sendable () -> Double
    /// Whether to resolve addresses and maintain the pf table (hosts always).
    public var usePF: Bool

    public private(set) var state = DaemonState()
    private var lastError: String?

    public init(paths: HelperPaths, runner: CommandRunner, resolver: AddressResolver? = nil, usePF: Bool = true,
                now: @escaping @Sendable () -> Double = currentTimeMs,
                bootTime: @escaping @Sendable () -> Double = systemBootTimeSeconds,
                log: @escaping @Sendable (String) -> Void = { _ in }) {
        self.bootTime = bootTime
        self.paths = paths
        self.runner = runner
        self.resolver = resolver ?? DigResolver(runner: runner)
        self.usePF = usePF
        self.now = now
        self.log = log
    }

    /// The plan being enforced right now, if any.
    public var activePlan: ActivePlan? {
        guard let p = state.plan, p.isActive(at: now()) else { return nil }
        return p
    }

    /// When the daemon must next wake to lift the block (ms), if a plan is active.
    public var nextDeadline: Double? { activePlan?.endsAt }

    // MARK: - Lifecycle

    /// Daemon start (boot, or launchd restart): load the saved state, then
    /// either resume the block (reboot mid-climb) or clear it (reboot after the end).
    public func start() {
        state = loadState()
        // A pf token does not survive a reboot.
        if state.pfToken != nil, state.bootTime != bootTime() { state.pfToken = nil }
        state.bootTime = bootTime()
        log("start: helper \(HelperConstants.version), saved plan \(state.plan.map { "\($0.climbId) until \(isoTime($0.endsAt))" } ?? "none")")
        if activePlan != nil {
            apply(refreshAddresses: true)
        } else {
            clear(reason: "no active plan at start")
        }
        processInbox()
    }

    /// The periodic timer (every 60 s) and the precise end-time wake-up:
    /// expire, or refresh addresses and repair the hosts section if someone removed it.
    public func tick() {
        if state.plan != nil, activePlan == nil {
            clear(reason: "plan ended")
        } else if activePlan != nil {
            apply(refreshAddresses: true)
        } else {
            writeStatus()
        }
        processInbox()
    }

    /// Handles up to ``HelperConstants/maxRequestsPerPass`` request files.
    /// Every file is deleted once read, valid or not.
    @discardableResult
    public func processInbox() -> [RequestReceipt] {
        let fm = FileManager.default
        guard let names = try? fm.contentsOfDirectory(atPath: paths.inbox.path) else { return [] }
        let files = names.filter { !$0.hasPrefix(".") && $0.hasSuffix(".json") }.sorted().prefix(HelperConstants.maxRequestsPerPass)
        var receipts: [RequestReceipt] = []
        for name in files {
            let url = paths.inbox.appendingPathComponent(name)
            let read = SafeFile.readUntrusted(url, maxBytes: HelperConstants.maxRequestBytes)
            try? fm.removeItem(at: url)
            let receipt: RequestReceipt
            switch read {
            case .failure(.notFound):
                continue
            case .failure(let e):
                receipt = RequestReceipt(requestId: nil, outcome: .rejected, detail: "unreadable request file: \(e)", at: now())
            case .success(let data):
                receipt = handle(data)
            }
            log("request \(receipt.requestId ?? "?"): \(receipt.outcome.rawValue) (\(receipt.detail))")
            receipts.append(receipt)
            record(receipt)
        }
        if !receipts.isEmpty { saveState(); writeStatus() }
        return receipts
    }

    /// Validates and merges one request's bytes, applying the result.
    public func handle(_ data: Data) -> RequestReceipt {
        let t = now()
        switch RequestValidator.validate(data, now: t) {
        case .failure(let why):
            let id = (try? JSONDecoder().decode(IdOnly.self, from: data)).flatMap {
                RequestValidator.isSafeToken($0.requestId, maxLength: 64) ? $0.requestId : nil
            }
            return RequestReceipt(requestId: id, outcome: why == .expired ? .ignored : .rejected, detail: why.description, at: t)
        case .success(let req):
            let result = PlanMerger.merge(current: state.plan, request: req, now: t)
            switch result {
            case .ignoredExpired:
                return RequestReceipt(requestId: req.requestId, outcome: .ignored, detail: "end time already passed", at: t)
            case .unchanged:
                return RequestReceipt(requestId: req.requestId, outcome: .unchanged,
                                      detail: "nothing to add; a climb's block can only grow", at: t)
            case .started(let plan):
                state.plan = plan
                state.addresses = []
                apply(refreshAddresses: true)
                return RequestReceipt(requestId: req.requestId, outcome: .started,
                                      detail: "blocking \(plan.domains.count) domains until \(isoTime(plan.endsAt))", at: t)
            case .merged(let plan, let added, let extended):
                state.plan = plan
                apply(refreshAddresses: !added.isEmpty)
                return RequestReceipt(requestId: req.requestId, outcome: .merged,
                                      detail: "added \(added.count) domains\(extended ? ", end extended to \(isoTime(plan.endsAt))" : "")", at: t)
            }
        }
    }

    /// Uninstall: remove the hosts section, the anchor and the pf.conf include,
    /// and release pf. Runs regardless of any active plan (the admin password
    /// was already given to run it).
    public func cleanupForUninstall() {
        state = loadState()
        clear(reason: "uninstall")
        if let conf = try? Data(contentsOf: paths.pfConf) {
            let stripped = PFRules.removeInclude(from: conf)
            if stripped != conf {
                do {
                    try SafeFile.write(stripped, to: paths.pfConf, permissions: 0o644)
                    run(SystemCommands.reloadMainRuleset(conf: paths.pfConf))
                } catch { fail("could not restore pf.conf: \(error)") }
            }
        }
        try? FileManager.default.removeItem(at: paths.pfAnchorFile)
    }

    // MARK: - Enforcement

    /// Writes the hosts section and the pf anchor for the active plan.
    func apply(refreshAddresses: Bool) {
        guard let plan = activePlan else { clear(reason: "plan ended"); return }
        lastError = nil
        let hostnames = plan.hostnames
        // 1. /etc/hosts (also repairs a section someone removed).
        if writeHosts(hostnames: hostnames) {
            runAll(SystemCommands.flushDNS)
        }
        // 2. pf: addresses only grow during a plan.
        if usePF {
            ensurePFInclude()
            if refreshAddresses {
                let guardIPs = Set(resolver.addresses(for: HelperConstants.pfCollateralGuard))
                let fresh = resolver.addresses(for: hostnames).filter {
                    IPAddress.isBlockable($0) && !SharedCDN.contains($0) && !guardIPs.contains($0)
                }
                var have = Set(state.addresses)
                var newOnes: [String] = []
                for ip in fresh where !have.contains(ip) && state.addresses.count + newOnes.count < HelperConstants.maxAddresses {
                    have.insert(ip)
                    newOnes.append(ip)
                }
                state.addresses += newOnes
                writeAnchor(addresses: state.addresses, force: !newOnes.isEmpty)
                for ip in newOnes { run(SystemCommands.killStates(to: ip)) }
            } else {
                writeAnchor(addresses: state.addresses, force: false)
            }
            // pf may have been disabled behind our back (pfctl -d, or a reboot): re-enable.
            if state.pfToken != nil, run(SystemCommands.pfInfo).stdout.contains("Status: Disabled") {
                state.pfToken = nil
            }
            if state.pfToken == nil {
                let r = run(SystemCommands.enablePF)
                state.pfToken = SystemCommands.parseToken(r.stderr + "\n" + r.stdout)
                if state.pfToken == nil { fail("pfctl -E gave no token (status \(r.status))") }
            }
        }
        saveState()
        writeStatus()
    }

    /// Lifts everything: hosts section, anchor rules, pf reference.
    func clear(reason: String) {
        lastError = nil
        let hadPlan = state.plan != nil
        state.plan = nil
        state.addresses = []
        if writeHosts(hostnames: []) || hadPlan {
            runAll(SystemCommands.flushDNS)
        }
        if usePF {
            if FileManager.default.fileExists(atPath: paths.pfAnchorFile.path) || hadPlan {
                writeAnchor(addresses: [], force: false)
                run(SystemCommands.flushAnchor)
            }
            if let token = state.pfToken {
                run(SystemCommands.releasePF(token: token))
                state.pfToken = nil
            }
        }
        if hadPlan { log("cleared: \(reason)") }
        saveState()
        writeStatus()
    }

    /// Renders the hosts file; returns true when it changed.
    @discardableResult
    func writeHosts(hostnames: [String]) -> Bool {
        let original: Data
        do { original = try Data(contentsOf: paths.hosts) } catch {
            if hostnames.isEmpty { return false }
            fail("could not read hosts file: \(error.localizedDescription)")
            return false
        }
        let rendered = HostsFile.render(original, hostnames: hostnames)
        guard rendered != original else { return false }
        do {
            try SafeFile.write(rendered, to: paths.hosts, permissions: 0o644)
            return true
        } catch {
            fail("could not write hosts file: \(error.localizedDescription)")
            return false
        }
    }

    private func ensurePFInclude() {
        guard let conf = try? Data(contentsOf: paths.pfConf) else {
            fail("could not read pf.conf")
            return
        }
        let updated = PFRules.installInclude(into: conf, anchorFile: paths.pfAnchorFile)
        guard updated != conf else { return }
        // Make sure the anchor file exists before pf.conf names it.
        if !FileManager.default.fileExists(atPath: paths.pfAnchorFile.path) {
            try? SafeFile.write(Data(PFRules.anchorRules(addresses: []).utf8), to: paths.pfAnchorFile, permissions: 0o644)
        }
        do {
            try SafeFile.write(updated, to: paths.pfConf, permissions: 0o644)
            run(SystemCommands.reloadMainRuleset(conf: paths.pfConf))
        } catch { fail("could not update pf.conf: \(error.localizedDescription)") }
    }

    private func writeAnchor(addresses: [String], force: Bool) {
        let text = Data(PFRules.anchorRules(addresses: addresses).utf8)
        let current = try? Data(contentsOf: paths.pfAnchorFile)
        guard force || current != text else { return }
        do {
            try SafeFile.write(text, to: paths.pfAnchorFile, permissions: 0o644)
            let r = run(SystemCommands.loadAnchor(file: paths.pfAnchorFile))
            if r.status != 0 { fail("pfctl could not load the anchor: \(r.stderr.prefix(200))") }
        } catch { fail("could not write the pf anchor: \(error.localizedDescription)") }
    }

    // MARK: - Persistence

    private func loadState() -> DaemonState {
        guard let data = try? Data(contentsOf: paths.stateFile),
              let s = try? JSONDecoder().decode(DaemonState.self, from: data) else { return DaemonState() }
        return s
    }

    private func saveState() {
        do {
            try SafeFile.write(try JSONEncoder().encode(state), to: paths.stateFile, permissions: 0o600)
        } catch { fail("could not save state: \(error.localizedDescription)") }
    }

    /// Writes the world-readable status file.
    public func writeStatus() {
        let status = HelperStatus(updatedAt: now(), active: activePlan, recentRequests: state.recentRequests,
                                  pfEnabled: state.pfToken != nil, blockedAddressCount: state.addresses.count,
                                  lastError: lastError)
        let enc = JSONEncoder()
        enc.outputFormatting = [.prettyPrinted, .sortedKeys]
        do {
            try SafeFile.write(try enc.encode(status), to: paths.statusFile, permissions: 0o644)
        } catch { log("could not write status: \(error.localizedDescription)") }
    }

    private func record(_ r: RequestReceipt) {
        state.recentRequests.append(r)
        if state.recentRequests.count > 10 { state.recentRequests.removeFirst(state.recentRequests.count - 10) }
    }

    // MARK: - Commands

    @discardableResult
    private func run(_ c: Command) -> CommandResult {
        let r = runner.run(c)
        if r.status != 0 { log("command failed (\(r.status)): \(c) \(r.stderr.prefix(200))") }
        return r
    }

    private func runAll(_ cs: [Command]) { for c in cs { run(c) } }

    private func fail(_ message: String) {
        lastError = message
        log("error: \(message)")
    }

    private struct IdOnly: Decodable { var requestId: String }
}

/// A UTC ISO 8601 time for log and status messages.
func isoTime(_ ms: Double) -> String {
    let f = ISO8601DateFormatter()
    f.formatOptions = [.withInternetDateTime]
    return f.string(from: Date(timeIntervalSince1970: ms / 1000))
}
