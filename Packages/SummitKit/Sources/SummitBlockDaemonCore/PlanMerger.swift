import Foundation

/// The plan the helper is enforcing. Domains are bare (no `www.`); the hosts
/// file and the pf table also get each domain's `www.` variant.
public struct ActivePlan: Codable, Sendable, Equatable {
    public var climbId: String
    public var startsAt: Double
    public var endsAt: Double
    public var domains: [String]

    public init(climbId: String, startsAt: Double, endsAt: Double, domains: [String]) {
        self.climbId = climbId; self.startsAt = startsAt; self.endsAt = endsAt; self.domains = domains
    }

    /// Active until the end time (the start time is informational).
    public func isActive(at now: Double) -> Bool { now < endsAt }

    /// Every host name to block: each domain and its `www.` variant, in order, once.
    public var hostnames: [String] { Hostnames.withWWW(domains) }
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
}

/// What a request did to the plan.
public enum MergeResult: Sendable, Equatable {
    /// No plan was active; this one starts.
    case started(ActivePlan)
    /// Added domains and/or a later end time to the active plan.
    case merged(ActivePlan, added: [String], extended: Bool)
    /// The request asked for nothing new (fewer domains or an earlier end are not allowed).
    case unchanged(ActivePlan)
    /// The request's end time has passed.
    case ignoredExpired

    public var plan: ActivePlan? {
        switch self {
        case .started(let p), .merged(let p, _, _), .unchanged(let p): return p
        case .ignoredExpired: return nil
        }
    }
}

/// The hard-stop rules. While a plan is active a request may only ADD domains
/// and only EXTEND the end time; it can never shrink either. A request whose end
/// time has passed is ignored. An expired current plan counts as none.
public enum PlanMerger {
    public static func merge(current: ActivePlan?, request: ValidatedRequest, now: Double) -> MergeResult {
        guard request.endsAt > now else { return .ignoredExpired }
        guard let current, current.isActive(at: now) else {
            return .started(ActivePlan(climbId: request.climbId, startsAt: request.startsAt,
                                       endsAt: request.endsAt, domains: dedupe(request.domains)))
        }
        var plan = current
        let have = Set(plan.domains)
        var added: [String] = []
        for d in request.domains where !have.contains(d) && !added.contains(d) { added.append(d) }
        let extended = request.endsAt > plan.endsAt
        guard !added.isEmpty || extended else { return .unchanged(plan) }
        if plan.domains.count + added.count > HelperConstants.maxDomains {
            added = Array(added.prefix(Swift.max(0, HelperConstants.maxDomains - plan.domains.count)))
        }
        plan.domains += added
        if extended { plan.endsAt = request.endsAt }
        if added.isEmpty && !extended { return .unchanged(plan) }
        return .merged(plan, added: added, extended: extended)
    }

    private static func dedupe(_ xs: [String]) -> [String] {
        var seen = Set<String>()
        return xs.filter { seen.insert($0).inserted }
    }
}
