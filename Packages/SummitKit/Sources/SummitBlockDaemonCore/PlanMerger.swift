import Foundation

/// The plan the helper is enforcing. Domains are bare (no `www.`); the hosts
/// file and the pf table also get each domain's `www.` variant.
public struct ActivePlan: Codable, Sendable, Equatable {
    public var climbId: String
    public var startsAt: Double
    public var endsAt: Double
    public var domains: [String]
    /// When the helper accepted the climb's first request (ms). The end time can
    /// never pass `acceptedAt + maxPlanDurationMs`, even through merges. Nil in
    /// state saved by helper 1.0 (``capStart`` falls back to `startsAt`).
    public var acceptedAt: Double?

    public init(climbId: String, startsAt: Double, endsAt: Double, domains: [String], acceptedAt: Double? = nil) {
        self.climbId = climbId; self.startsAt = startsAt; self.endsAt = endsAt; self.domains = domains
        self.acceptedAt = acceptedAt
    }

    /// Active until the end time (the start time is informational).
    public func isActive(at now: Double) -> Bool { now < endsAt }

    /// Every host name to block: each domain and its `www.` variant, in order, once.
    public var hostnames: [String] { Hostnames.withWWW(domains) }

    /// The moment the 12 hour cap counts from.
    public var capStart: Double { acceptedAt ?? startsAt }

    /// The latest end time this plan may ever reach.
    public var latestAllowedEnd: Double { capStart + HelperConstants.maxPlanDurationMs }
}

public enum Hostnames {
    /// `d` and `www.d` for every domain (a `www.` name is not doubled), de-duplicated.
    public static func withWWW(_ domains: [String]) -> [String] {
        var out: [String] = []
        var seen = Set<String>()
        for d in domains {
            for h in d.hasPrefix("www.") ? [d] : [d, "www." + d] where !seen.contains(h) {
                seen.insert(h)
                out.append(h)
            }
        }
        return out
    }

    /// The list without `www.x` entries whose bare `x` is also listed (the helper adds them back).
    public static func withoutWWW(_ names: [String]) -> [String] {
        let all = Set(names)
        var seen = Set<String>()
        return names.filter { n in
            if n.hasPrefix("www."), all.contains(String(n.dropFirst(4))) { return false }
            return seen.insert(n).inserted
        }
    }
}

/// What a request did to the plan.
public enum MergeResult: Sendable, Equatable {
    /// No plan was active; this one starts.
    case started(ActivePlan)
    /// Added domains and/or a later end time to the active plan (same climb).
    case merged(ActivePlan, added: [String], extended: Bool)
    /// A request from another climb replaced the active plan.
    case replaced(ActivePlan, previous: ActivePlan)
    /// An end request for the active climb: the block is lifted now.
    case ended(ActivePlan)
    /// The request changed nothing: fewer domains or an earlier end (not allowed),
    /// or an end request for a climb that is not the active one. Nil when idle.
    case unchanged(ActivePlan?)
    /// The request's end time has passed.
    case ignoredExpired

    /// The plan in force after the request.
    public var plan: ActivePlan? {
        switch self {
        case .started(let p), .merged(let p, _, _), .replaced(let p, _): return p
        case .unchanged(let p): return p
        case .ended, .ignoredExpired: return nil
        }
    }
}

/// The hard-stop rules. While a climb's plan is active, a request from the same
/// climb may only ADD domains and only EXTEND the end time (never past the
/// 12 hour cap counted from when the climb was accepted); it can never shrink
/// either. A request from another climb replaces the plan (a new climb started;
/// blocks never merge across climbs). An end request for the active climb lifts
/// it; any other end request is a no-op. A request whose end time has passed is
/// ignored. An expired current plan counts as none.
public enum PlanMerger {
    public static func merge(current: ActivePlan?, request: ValidatedRequest, now: Double) -> MergeResult {
        let active = current.flatMap { $0.isActive(at: now) ? $0 : nil }
        if request.action == .end {
            guard let active, active.climbId == request.climbId else { return .unchanged(active) }
            return .ended(active)
        }
        guard request.endsAt > now else { return .ignoredExpired }
        let fresh = ActivePlan(climbId: request.climbId, startsAt: request.startsAt,
                               endsAt: Swift.min(request.endsAt, now + HelperConstants.maxPlanDurationMs),
                               domains: dedupe(request.domains), acceptedAt: now)
        guard let active else { return .started(fresh) }
        guard active.climbId == request.climbId else { return .replaced(fresh, previous: active) }

        var plan = active
        let have = Set(plan.domains)
        var added: [String] = []
        for d in request.domains where !have.contains(d) && !added.contains(d) { added.append(d) }
        if plan.domains.count + added.count > HelperConstants.maxDomains {
            added = Array(added.prefix(Swift.max(0, HelperConstants.maxDomains - plan.domains.count)))
        }
        let newEnd = Swift.min(request.endsAt, plan.latestAllowedEnd)
        let extended = newEnd > plan.endsAt
        guard !added.isEmpty || extended else { return .unchanged(plan) }
        plan.domains += added
        if extended { plan.endsAt = newEnd }
        return .merged(plan, added: added, extended: extended)
    }

    private static func dedupe(_ xs: [String]) -> [String] {
        var seen = Set<String>()
        return xs.filter { seen.insert($0).inserted }
    }
}
