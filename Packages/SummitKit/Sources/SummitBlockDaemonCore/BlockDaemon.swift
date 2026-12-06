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
    /// A problem found while loading the saved state; shown until a request succeeds.
    private var stateWarning: String?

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

    /// The error recorded by the last operation, if any (also in the status file).
    public var lastErrorMessage: String? { lastError }

    // MARK: - Lifecycle

    /// Daemon start (boot, or launchd restart): load the saved state, then
    /// either resume the block (reboot mid-climb) or clear it (reboot after the end).
    public func start() {
        state = loadState()
        // A pf token does not survive a reboot.
        if state.pfToken != nil, state.bootTime != bootTime() { state.pfToken = nil; state.releaseFailures = 0 }
        state.bootTime = bootTime()
        // Addresses chosen under an older policy (1.0 tabled every resolved
        // address, Google's and Akamai's shared front ends included): re-resolve.
        var forceAnchor = false
        if state.pfPolicy != HelperConstants.pfPolicyVersion {
            if !state.addresses.isEmpty { log("start: dropping \(state.addresses.count) addresses chosen under pf policy \(state.pfPolicy ?? 1)") }
            state.addresses = []
            state.pfPolicy = HelperConstants.pfPolicyVersion
            forceAnchor = true
        }
        log("start: helper \(HelperConstants.version), saved plan \(state.plan.map { "\($0.climbId) until \(isoTime($0.endsAt))" } ?? "none")")
        if dropPlanIfClockMoved() {
            // cleared
        } else if activePlan != nil {
            apply(refreshAddresses: true, forceAnchor: forceAnchor)
        } else {
            clear(reason: "no active plan at start")
        }
        processInbox()
    }

    /// The periodic timer (every 60 s) and the precise end-time wake-up:
    /// expire, or refresh addresses and repair the hosts section and the pf
    /// anchor if someone removed them; when idle, retry any lift that failed.
    public func tick() {
        if dropPlanIfClockMoved() {
            // cleared
        } else if state.plan != nil, activePlan == nil {
            clear(reason: "plan ended")
        } else if activePlan != nil {
            apply(refreshAddresses: true, reassertAnchor: true)
        } else {
            reconcileIdle()
        }
        processInbox()
    }

    /// SIGTERM/SIGINT. With a climb active the block stays (launchd restarts the
    /// helper and the saved state resumes it). With none, everything is lifted
    /// first, so a helper that is never restarted cannot leave a block behind.
    public func prepareForExit() {
        if activePlan == nil {
            clear(reason: "helper stopping")
        } else {
            saveState()
            writeStatus()
        }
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
            stateWarning = nil
            let dropped = req.droppedDomains > 0 ? "; \(req.droppedDomains) domains over the \(HelperConstants.maxDomains) limit left out" : ""
            let result = PlanMerger.merge(current: state.plan, request: req, now: t)
            switch result {
            case .ignoredExpired:
                return RequestReceipt(requestId: req.requestId, outcome: .ignored, detail: "end time already passed", at: t)
            case .unchanged(let plan):
                let detail: String
                if req.action == .end {
                    detail = plan == nil ? "no active block to end" : "climb \(req.climbId) is not the active climb; nothing ended"
                } else {
                    detail = "nothing to add; a climb's block can only grow"
                }
                return RequestReceipt(requestId: req.requestId, outcome: .unchanged, detail: detail, at: t)
            case .ended(let plan):
                clear(reason: "climb \(plan.climbId) ended early")
                return RequestReceipt(requestId: req.requestId, outcome: .ended, detail: "block lifted early", at: t)
            case .started(let plan):
                state.plan = plan
                state.addresses = []
                apply(refreshAddresses: true, forceAnchor: true)
                return RequestReceipt(requestId: req.requestId, outcome: .started,
                                      detail: "blocking \(plan.domains.count) domains until \(isoTime(plan.endsAt))\(dropped)", at: t)
            case .replaced(let plan, let previous):
                state.plan = plan
                state.addresses = []
                apply(refreshAddresses: true, forceAnchor: true)
                return RequestReceipt(requestId: req.requestId, outcome: .replaced,
                                      detail: "replaced climb \(previous.climbId); blocking \(plan.domains.count) domains until \(isoTime(plan.endsAt))\(dropped)", at: t)
            case .merged(let plan, let added, let extended):
                state.plan = plan
                apply(refreshAddresses: !added.isEmpty)
                return RequestReceipt(requestId: req.requestId, outcome: .merged,
                                      detail: "added \(added.count) domains\(extended ? ", end extended to \(isoTime(plan.endsAt))" : "")\(dropped)", at: t)
            }
        }
    }

    /// Uninstall: remove the hosts section, the anchor and the pf.conf include,
    /// and release pf. Runs regardless of any active plan (the admin password
    /// was already given to run it). Returns false if anything was left behind.
    @discardableResult
    public func cleanupForUninstall() -> Bool {
        state = loadState()
        clear(reason: "uninstall")
        var ok = lastError == nil
        if let conf = try? Data(contentsOf: paths.pfConf) {
            let stripped = PFRules.removeInclude(from: conf)
            if stripped != conf {
                do {
                    try SafeFile.write(stripped, to: paths.pfConf, permissions: 0o644)
                    run(SystemCommands.reloadMainRuleset(conf: paths.pfConf))
                } catch { fail("could not restore pf.conf: \(error)"); ok = false }
            }
        }
        // The anchor file goes only once pf.conf no longer names it (pf refuses
        // to load a pf.conf whose `load anchor` file is missing).
        if let conf = try? Data(contentsOf: paths.pfConf), PFRules.referencesAnchor(conf) {
            fail("pf.conf still references \(HelperConstants.anchorName); kept \(paths.pfAnchorFile.path)")
            ok = false
        } else {
            try? FileManager.default.removeItem(at: paths.pfAnchorFile)
        }
        if let hosts = try? Data(contentsOf: paths.hosts), HostsFile.section.contains(hosts) {
            fail("could not remove Summit's section from the hosts file")
            ok = false
        }
        writeStatus()
        return ok
    }

    // MARK: - Enforcement

    /// A wall clock set back (or a plan from a clock far in the future) would
    /// keep a block for longer than any climb: drop such a plan.
    /// Returns true when the plan was dropped.
    @discardableResult
    func dropPlanIfClockMoved() -> Bool {
        guard let plan = state.plan else { return false }
        let t = now()
        guard plan.endsAt - t > HelperConstants.maxPlanDurationMs || t < plan.capStart - HelperConstants.clockSkewMs else { return false }
        clear(reason: "the clock moved back (now \(isoTime(t)), climb accepted \(isoTime(plan.capStart)), ends \(isoTime(plan.endsAt)))")
        fail("the clock moved back; climb \(plan.climbId)'s block was lifted")
        writeStatus()
        return true
    }

    /// Writes the hosts section and the pf anchor for the active plan.
    /// Only pf-safe domains (``HelperConstants/pfSafeDomains``) reach pf; a
    /// plan without any is enforced by /etc/hosts alone and holds no pf reference.
    func apply(refreshAddresses: Bool, forceAnchor: Bool = false, reassertAnchor: Bool = false) {
        guard let plan = activePlan else { clear(reason: "plan ended"); return }
        lastError = nil
        let hostnames = plan.hostnames
        // 1. /etc/hosts (also repairs a section someone removed).
        if writeHosts(hostnames: hostnames) {
            runAll(SystemCommands.flushDNS)
        }
        // 2. pf: addresses only grow during a plan.
        if usePF {
            var newOnes: [String] = []
            let pfNames = hostnames.filter(HelperConstants.isPFSafe)
            if refreshAddresses, !pfNames.isEmpty {
                let guardIPs = Set(resolver.addresses(for: HelperConstants.pfCollateralGuard))
                let fresh = resolver.addresses(for: pfNames).filter {
                    IPAddress.isBlockable($0) && !SharedCDN.contains($0) && !guardIPs.contains($0)
                }
                var have = Set(state.addresses)
                for ip in fresh where !have.contains(ip) && state.addresses.count + newOnes.count < HelperConstants.maxAddresses {
                    have.insert(ip)
                    newOnes.append(ip)
                }
                state.addresses += newOnes
            }
            state.pfPolicy = HelperConstants.pfPolicyVersion
            if state.addresses.isEmpty {
                liftPF(force: forceAnchor)
            } else {
                ensurePFInclude()
                var reloaded = false
                if reassertAnchor {
                    let r = run(SystemCommands.showAnchors)
                    if r.status == 0, !r.stdout.contains(HelperConstants.anchorName) {
                        log("the anchor \(HelperConstants.anchorName) was missing from pf; reloading it")
                        run(SystemCommands.reloadMainRuleset(conf: paths.pfConf))
                        reloaded = true
                    }
                }
                writeAnchor(addresses: state.addresses, force: !newOnes.isEmpty || forceAnchor || reloaded)
                // pf may have been disabled behind our back (pfctl -d, or a reboot): re-enable.
                if state.pfToken != nil, run(SystemCommands.pfInfo).stdout.contains("Status: Disabled") {
                    state.pfToken = nil
                }
                if state.pfToken == nil {
                    let r = run(SystemCommands.enablePF)
                    state.pfToken = SystemCommands.parseToken(r.stderr + "\n" + r.stdout)
                    state.releaseFailures = 0
                    if state.pfToken == nil { fail("pfctl -E gave no token (status \(r.status))") }
                }
                // Persist the addresses and token before the slow part.
                saveState()
                killStates(to: newOnes)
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
        if usePF { liftPF(force: hadPlan) }
        if hadPlan { log("cleared: \(reason)") }
        saveState()
        writeStatus()
    }

    /// Idle tick: retry whatever a failed lift left behind (a hosts section,
    /// rules in the anchor, a pf reference). Does nothing when all is clean.
    func reconcileIdle() {
        let before = state
        lastError = nil
        if writeHosts(hostnames: []) {
            log("removed a leftover hosts section")
            runAll(SystemCommands.flushDNS)
        }
        if usePF { liftPF(force: false) }
        if state != before { saveState() }
        writeStatus()
    }

    /// Empties the anchor and releases Summit's pf reference. Failed steps
    /// stay recorded in the state and are retried on the next idle tick.
    private func liftPF(force: Bool) {
        let empty = Data(PFRules.anchorRules(addresses: []).utf8)
        let current = try? Data(contentsOf: paths.pfAnchorFile)
        let fileHasRules = current != nil && current != empty
        if fileHasRules {
            do { try SafeFile.write(empty, to: paths.pfAnchorFile, permissions: 0o644) } catch {
                fail("could not empty the pf anchor file: \(error.localizedDescription)")
            }
        }
        if fileHasRules || state.anchorLoaded || (force && current != nil) {
            let r = run(SystemCommands.flushAnchor)
            if r.status == 0 {
                state.anchorLoaded = false
            } else {
                state.anchorLoaded = true
                fail("pfctl could not flush the anchor (will retry): \(r.stderr.prefix(200))")
            }
        }
        if let token = state.pfToken {
            let r = run(SystemCommands.releasePF(token: token))
            if r.status == 0 {
                state.pfToken = nil
                state.releaseFailures = 0
            } else {
                state.releaseFailures += 1
                if state.releaseFailures >= 5 {
                    log("giving up on pf token \(token) after \(state.releaseFailures) failed releases")
                    state.pfToken = nil
                    state.releaseFailures = 0
                } else {
                    fail("pfctl could not release Summit's pf reference (will retry): \(r.stderr.prefix(200))")
                }
            }
        }
    }

    /// Kills open connections to newly blocked addresses, so already-open tabs
    /// stop too. Only addresses that have states, and at most a few per pass.
    private func killStates(to addresses: [String]) {
        guard !addresses.isEmpty else { return }
        let r = run(SystemCommands.showStates)
        let present: Set<String>? = r.status == 0 ? SystemCommands.parseStateAddresses(r.stdout) : nil
        var kills = 0
        for ip in addresses where present?.contains(ip) ?? true {
            guard kills < HelperConstants.maxStateKillsPerPass else { break }
            run(SystemCommands.killStates(to: ip))
            kills += 1
        }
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
            if !addresses.isEmpty { state.anchorLoaded = true }
        } catch { fail("could not write the pf anchor: \(error.localizedDescription)") }
    }

    // MARK: - Persistence

    /// The saved state, falling back to the backup copy when state.json is
    /// unreadable (a torn write, a disk error). A loss is reported in the status.
    private func loadState() -> DaemonState {
        let fm = FileManager.default
        var problems: [String] = []
        for url in [paths.stateFile, paths.stateBackupFile] {
            guard fm.fileExists(atPath: url.path) else { continue }
            do {
                let s = try JSONDecoder().decode(DaemonState.self, from: Data(contentsOf: url))
                if !problems.isEmpty {
                    stateWarning = "\(problems.joined(separator: "; ")); restored from \(url.lastPathComponent)"
                    log("warning: \(stateWarning!)")
                }
                return s
            } catch {
                problems.append("\(url.lastPathComponent) unreadable (\(error.localizedDescription))")
            }
        }
        if !problems.isEmpty {
            stateWarning = "\(problems.joined(separator: "; ")); started with an empty state"
            log("warning: \(stateWarning!)")
        }
        return DaemonState()
    }

    private func saveState() {
        do {
            let data = try JSONEncoder().encode(state)
            try SafeFile.write(data, to: paths.stateFile, permissions: 0o600)
            try SafeFile.write(data, to: paths.stateBackupFile, permissions: 0o600)
        } catch { fail("could not save state: \(error.localizedDescription)") }
    }

    /// Writes the world-readable status file.
    public func writeStatus() {
        let status = HelperStatus(updatedAt: now(), active: activePlan, recentRequests: state.recentRequests,
                                  pfEnabled: state.pfToken != nil, blockedAddressCount: state.addresses.count,
                                  lastError: lastError ?? stateWarning)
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
